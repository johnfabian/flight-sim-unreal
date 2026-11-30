#if WITH_DEV_AUTOMATION_TESTS
#include "../AirportWalker.h"
#include "../FlightGame.h"
#include "../KeyWestAirfield.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "GenericPlatform/GenericPlatformInputDeviceMapper.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAirportArrivalTaxi, "Aeronaut.Airport.ArrivalTaxi",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FAirportArrivalTaxi::RunTest(const FString&) {
    UGameViewportClient* View = GEngine->GameViewport;
    UWorld* World = View ? View->GetWorld() : nullptr;
    auto* PC = World ? World->GetFirstPlayerController() : nullptr;
    auto* Plane = PC ? Cast<AFlightPawn>(PC->GetPawn()) : nullptr;
    if (!TestTrue(TEXT("Airport controller and mapped player pawn are available"),
                  Plane && Plane->Airfield && PC->PlayerInput && View->Viewport)) return false;
    const auto Device = IPlatformInputDeviceMapper::Get().GetPrimaryInputDeviceForUser(PC->GetPlatformUserId());
    if (!TestTrue(TEXT("Xbox viewport input device is valid"), Device.IsValid())) return false;
    auto Button = [View,Device](FKey Key, bool Held) {
        View->InputKey(FInputKeyEventArgs(View->Viewport, Device, Key, Held ? IE_Pressed : IE_Released,
            Held ? 1.f : 0.f, false, FPlatformTime::Cycles64()));
    };
    auto Axis = [View,Device,World](FKey Key, double Value) {
        View->InputAxis(FInputKeyEventArgs(View->Viewport, Device, Key, static_cast<float>(Value),
            World->GetDeltaSeconds(), 1, FPlatformTime::Cycles64()));
    };
    FInputAxisProperties StickProperties;
    PC->PlayerInput->GetAxisProperties(EKeys::Gamepad_LeftX, StickProperties);
    // Invert the pawn's flight-stick curve and the device settings before sending a real viewport axis event.
    auto RawStick = [Plane,StickProperties](double Steering) {
        if (std::abs(Steering) < 1.e-5) return 0.;
        const double Target = FMath::Min(1., std::abs(Steering) / FMath::Max(.01, double(Plane->BankSensitivity)));
        double Low = 0., High = 1.;
        for (int32 I = 0; I < 14; ++I) {
            const double Mid = (Low + High) * .5;
            if (FlightSim::FlightStickResponse(Mid) < Target) Low = Mid;
            else High = Mid;
        }
        const double Sensitivity = FMath::Max(.001, double(StickProperties.Sensitivity));
        const double Scaled = std::pow(FMath::Min(1., High / Sensitivity), 1. / FMath::Max(.001, double(StickProperties.Exponent)));
        const double Raw = StickProperties.DeadZone + (1. - StickProperties.DeadZone) * Scaled;
        return std::copysign(Raw, StickProperties.bInvert ? -Steering : Steering);
    };
    // Westbound landing on runway 27, left turn off at A3, then the yellow inbound lead to GA 1.
    static constexpr double Path[][2] = {
        {-978.7,1490.}, {-979.,1454.}, {-982.,1439.8}, {-991.,1431.9}, {-1004.,1429.6},
        {-1036.,1429.7}, {-1055.,1430.}, {-1064.,1434.}, {-1074.,1436.6}, {-1084.,1432.},
        {-1093.,1430.}, {-1116.,1430.}, {-1125.,1425.}, {-1129.,1416.}, {-1130.,1405.},
        {-1135.,1395.}, {-1144.,1390.}, {-1158.,1390.}, {-1173.,1390.}
    };
    enum class EPhase { Approach, Brake, Taxi, Park, Exit, Door, Board };
    struct FRun {
        EPhase Phase = EPhase::Approach;
        int32 Leg = 0;
        bool UsedTaxiway = false;
        bool ReachedApron = false;
        double Elapsed = 0.;
        double StartDistance = 0.;
        double PeakTaxiSpeed = 0.;
        FTransform Parked;
    };
    const auto Run = MakeShared<FRun>();
    const float OriginalRate = UGameplayStatics::GetGlobalTimeDilation(World);
    UGameplayStatics::SetGlobalTimeDilation(World, 3.f);
    Plane->StartAirportSession(false);
    auto Clean = [=] {
        Axis(EKeys::Gamepad_LeftX, 0.);
        Axis(EKeys::Gamepad_LeftTriggerAxis, 0.);
        Axis(EKeys::Gamepad_RightTriggerAxis, 0.);
        Button(EKeys::Gamepad_FaceButton_Right, false);
        Button(EKeys::Gamepad_FaceButton_Left, false);
        if (auto* Walker = Cast<AAirportWalker>(PC->GetPawn())) {
            PC->Possess(Plane);
            Walker->Destroy();
        }
        UGameplayStatics::SetGlobalTimeDilation(World, OriginalRate);
    };
    ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([=,this]() {
        using AirportFlight::Surface;
        const auto& S = Plane->Flight;
        const auto Ground = Plane->Airfield->SurfaceAt(S.position);
        const double Dt = FMath::Min(double(World->GetDeltaSeconds()), .25);
        Run->Elapsed += Dt;
        auto Next = [&](EPhase Phase) { Run->Phase = Phase; Run->Elapsed = 0.; };
        auto Fail = [&](const TCHAR* Reason) {
            AddError(FString::Printf(TEXT("%s, phase %d leg %d, NE(%.2f, %.2f) speed %.2f m/s, heading %.1f, power %.2f, surface %d"),
                Reason, int32(Run->Phase), Run->Leg+1, -S.position.z, S.position.x, S.speed,
                FMath::RadiansToDegrees(S.heading), S.throttle, int32(Ground)));
            Clean();
            return true;
        };
        if (S.status == FlightSim::Status::Crashed || Run->Elapsed > 45.) return Fail(TEXT("Arrival taxi stopped"));
        switch (Run->Phase) {
        case EPhase::Approach:
            if (Plane->Gear.grounded) {
                if (Ground != Surface::Runway) return Fail(TEXT("Practice wheels missed runway 27"));
                Button(EKeys::Gamepad_FaceButton_Right, true);
                Next(EPhase::Brake);
            }
            break;
        case EPhase::Brake:
            if (S.speed < .05) {
                Button(EKeys::Gamepad_FaceButton_Right, false);
                Run->StartDistance = S.distance;
                Next(EPhase::Taxi);
            }
            break;
        case EPhase::Taxi: {
            if (!Plane->Gear.grounded || Ground == Surface::Outside) return Fail(TEXT("Left the airport paving"));
            Run->UsedTaxiway |= Ground == Surface::Taxiway;
            Run->ReachedApron |= Ground == Surface::Apron;
            Run->PeakTaxiSpeed = FMath::Max(Run->PeakTaxiSpeed, S.speed);
            const bool Final = Run->Leg == UE_ARRAY_COUNT(Path) - 1;
            const FVector2D Here(-S.position.z, S.position.x);
            const FVector2D ToTarget = FVector2D(Path[Run->Leg][0],Path[Run->Leg][1]) - Here;
            const double Distance = ToTarget.Size();
            const double StoppingDistance = .45 + S.speed * Dt * 1.5 + S.speed * S.speed / 17.;
            if (Distance <= (Final ? FMath::Max(.85, StoppingDistance) : 3.)) {
                if (Final) {
                    Axis(EKeys::Gamepad_LeftX, 0.);
                    Axis(EKeys::Gamepad_RightTriggerAxis, 0.);
                    Axis(EKeys::Gamepad_LeftTriggerAxis, 1.);
                    Button(EKeys::Gamepad_FaceButton_Right, true);
                    Next(EPhase::Park);
                } else {
                    ++Run->Leg;
                    Run->Elapsed = 0.;
                }
                break;
            }
            const double Desire = std::atan2(-ToTarget.Y,ToTarget.X);
            const double HeadingError = FMath::FindDeltaAngleRadians(S.heading, Desire);
            const double Turn = 2.*std::sin(HeadingError)*(1.+FMath::Square(S.speed/7.)) /
                                (.13 * FMath::Max(4.,Distance));
            Axis(EKeys::Gamepad_LeftX, RawStick(-FMath::Clamp(Turn,-1.,1.)));
            const double TargetSpeed = Run->Leg >= 12 ? 2.9 : 4.3;
            const double DesiredPower = FMath::Clamp((.6+.0018*TargetSpeed*TargetSpeed+(TargetSpeed-S.speed)*.9)/6.2, 0., .65);
            const double Throttle = FMath::Clamp((DesiredPower-S.throttle)*5.,-1.,1.);
            Axis(EKeys::Gamepad_RightTriggerAxis, FMath::Max(0.,Throttle));
            Axis(EKeys::Gamepad_LeftTriggerAxis, FMath::Max(0.,-Throttle));
            break;
        }
        case EPhase::Park:
            if (S.speed < .02) {
                Axis(EKeys::Gamepad_LeftTriggerAxis, 0.);
                Button(EKeys::Gamepad_FaceButton_Right, false);
                const double FromStand = Plane->Airfield->DistanceToStand(S.position);
                if (!Run->UsedTaxiway || !Run->ReachedApron || Ground != Surface::Apron || FromStand > 2. ||
                    std::cos(S.heading) > -.96 || S.distance - Run->StartDistance < 270.)
                    return Fail(TEXT("Parked aircraft missed the GA 1 lead or south-facing stand"));
                Run->Parked = Plane->GetActorTransform();
                AddInfo(FString::Printf(TEXT("Xbox taxi through A3 to GA 1: %.1f m, peak %.1f kt, stopped %.2f m from stand"),
                    S.distance-Run->StartDistance, Run->PeakTaxiSpeed*1.94384, FromStand));
                Button(EKeys::Gamepad_FaceButton_Left, true);
                Next(EPhase::Exit);
            }
            break;
        case EPhase::Exit:
            if (Cast<AAirportWalker>(PC->GetPawn())) {
                Button(EKeys::Gamepad_FaceButton_Left, false);
                Next(EPhase::Door);
            }
            break;
        case EPhase::Door: {
            auto* Walker = Cast<AAirportWalker>(PC->GetPawn());
            if (Walker && Walker->CanBoard() && Run->Elapsed > 1.) {
                if (Walker->GetParkedAircraft() != Plane || !Plane->GetActorTransform().Equals(Run->Parked, .1))
                    return Fail(TEXT("Aircraft moved after disembarkation"));
                Button(EKeys::Gamepad_FaceButton_Left, true);
                Next(EPhase::Board);
            }
            break;
        }
        case EPhase::Board:
            if (PC->GetPawn() == Plane) {
                TestTrue(TEXT("Xbox X boarded the same stopped aircraft at GA 1"),
                    AirportFlight::CanPark(S,Plane->Gear) && Plane->GetActorTransform().Equals(Run->Parked,.1));
                Clean();
                return true;
            }
            break;
        }
        return false;
    }));
    ADD_LATENT_AUTOMATION_COMMAND(FWaitForEngineFramesCommand(5));
    return true;
}
#endif

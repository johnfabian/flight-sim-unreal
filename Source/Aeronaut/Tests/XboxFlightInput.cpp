#if WITH_DEV_AUTOMATION_TESTS

#include "../FlightGame.h"
#include "Camera/CameraComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/GenericPlatformInputDeviceMapper.h"
#include "InputKeyEventArgs.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FXboxFlightInputTest, "Aeronaut.Input.XboxFlight",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FXboxFlightInputTest::RunTest(const FString&) {
    UGameViewportClient* Viewport=GEngine->GameViewport;
    auto* PC=Viewport && Viewport->GetWorld()?Viewport->GetWorld()->GetFirstPlayerController():nullptr;
    auto* Pawn=PC?Cast<AFlightPawn>(PC->GetPawn()):nullptr;
    if(!Pawn || !Pawn->CoastalScene || !Viewport->Viewport) {
        AddError(TEXT("Open an Aeronaut coastal flight map with a local player before running this test."));
        return false;
    }
    if(FParse::Param(FCommandLine::Get(),TEXT("AeronautManualFlight")) && !FParse::Param(FCommandLine::Get(),TEXT("AeronautAutoTour"))) {
        TestTrue(TEXT("Everyday launcher starts manual flight in chase view"),
            Pawn->Experience==EFlightExperience::Manual && Pawn->Flight.status==FlightSim::Status::Flying && Pawn->CameraMode==0);
    }

    const FInputDeviceId Device=IPlatformInputDeviceMapper::Get().GetPrimaryInputDeviceForUser(PC->GetPlatformUserId());
    if(!TestTrue(TEXT("Local player has a mapped input device"),Device.IsValid())) return false;
    const auto* Camera=Pawn->FindComponentByClass<UCameraComponent>();
    const auto* Aircraft=Cast<USceneComponent>(Pawn->GetDefaultSubobjectByName(TEXT("Aircraft")));
    if(!TestTrue(TEXT("Camera and aircraft exist for free look checks"),Camera && Aircraft)) return false;
    auto CockpitRotation=[Camera,Aircraft] {
        return (Aircraft->GetComponentQuat().Inverse()*Camera->GetComponentQuat()).Rotator();
    };
    auto Button=[Viewport,Device](FKey Key,EInputEvent Event) {
        Viewport->InputKey(FInputKeyEventArgs(Viewport->Viewport,Device,Key,Event,
            Event==IE_Released?0.f:1.f,false,FPlatformTime::Cycles64()));
    };
    auto Axis=[Viewport,Device](FKey Key,float Value) {
        Viewport->InputAxis(FInputKeyEventArgs(Viewport->Viewport,Device,Key,Value,
            Viewport->GetWorld()->GetDeltaSeconds(),1,FPlatformTime::Cycles64()));
    };
    // The real player controller and possessed pawn must tick between events.
    auto Stage=[this,WeakPawn=TWeakObjectPtr<AFlightPawn>(Pawn)](TFunction<void(AFlightPawn&)> Check) {
        ADD_LATENT_AUTOMATION_COMMAND(FWaitForEngineFramesCommand(3));
        ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this,WeakPawn,Check=MoveTemp(Check)] {
            if(auto* Player=WeakPawn.Get()) Check(*Player);
            else AddError(TEXT("Flight pawn was destroyed during controller test."));
            return true;
        }));
    };
    auto BeforeTakeover=MakeShared<FlightSim::State>();
    const int OriginalCamera=Pawn->CameraMode;
    Pawn->CameraMode=0;
    Pawn->ResetFlight(true);
    const double InitialPower=Pawn->Flight.throttle;
    auto ChaseYaw=MakeShared<double>(0.);
    auto HeldCockpitRotation=MakeShared<FRotator>(FRotator::ZeroRotator);
    auto RelativeYaw=[Camera](const AFlightPawn& Player) {
        return FMath::FindDeltaAngleDegrees(Player.GetActorRotation().Yaw,Camera->GetComponentRotation().Yaw);
    };
    Button(EKeys::Gamepad_FaceButton_Bottom,IE_Pressed);
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("Xbox A starts flying from the briefing"),Player.Flight.status==FlightSim::Status::Flying);
        Button(EKeys::Gamepad_FaceButton_Bottom,IE_Released);
        *ChaseYaw=RelativeYaw(Player);
        Axis(EKeys::Gamepad_RightX,.9f);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("Right stick orbits the chase camera right"),RelativeYaw(Player)>*ChaseYaw+.01);
        TestTrue(TEXT("Orbiting does not steer the plane"),FMath::IsNearlyZero(Player.Flight.roll));
        Axis(EKeys::Gamepad_RightX,0);
        Button(EKeys::Gamepad_RightThumbstick,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("Clicking the right stick restores the chase framing"),FMath::Abs(RelativeYaw(Player)-*ChaseYaw)<.1);
        Button(EKeys::Gamepad_RightThumbstick,IE_Released);
        // 34% stick deflection fell completely inside the previous stacked dead zones.
        Axis(EKeys::Gamepad_LeftX,.34f);
        Axis(EKeys::Gamepad_LeftY,-.8f);
        Axis(EKeys::Gamepad_RightTriggerAxis,.8f);
        Button(EKeys::Gamepad_FaceButton_Top,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("A small rightward deflection of the left stick banks right"),Player.Flight.roll<0);
        TestTrue(TEXT("Pulling back pitches the nose up"),Player.Flight.pitch>0);
        TestTrue(TEXT("Right trigger increases power"),Player.Flight.throttle>InitialPower);
        TestEqual(TEXT("Xbox Y cycles from chase to cockpit"),Player.CameraMode,1);
        Axis(EKeys::Gamepad_LeftX,0);
        Axis(EKeys::Gamepad_LeftY,0);
        Axis(EKeys::Gamepad_RightTriggerAxis,0);
        Button(EKeys::Gamepad_FaceButton_Top,IE_Released);
        Axis(EKeys::Gamepad_RightX,.9f);
        Axis(EKeys::Gamepad_RightY,.8f);
    });
    Stage([=,this](AFlightPawn& Player) {
        *HeldCockpitRotation=CockpitRotation();
        TestTrue(TEXT("Right stick looks right and up relative to the banked cockpit"),
            HeldCockpitRotation->Yaw>0 && HeldCockpitRotation->Pitch>Player.CockpitLookPitch);
        Axis(EKeys::Gamepad_RightX,0);
        Axis(EKeys::Gamepad_RightY,0);
    });
    Stage([=,this](AFlightPawn&) {
        TestTrue(TEXT("Releasing the right stick holds the cockpit view"),CockpitRotation().Equals(*HeldCockpitRotation,.05));
        Button(EKeys::Gamepad_RightThumbstick,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("Clicking the right stick looks forward over the panel"),CockpitRotation().Equals(FRotator(Player.CockpitLookPitch,0,0),.05));
        Button(EKeys::Gamepad_RightThumbstick,IE_Released);
        Axis(EKeys::Gamepad_RightX,.9f);
    });
    Stage([=](AFlightPawn&) {
        Button(EKeys::Gamepad_Special_Left,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("Xbox View starts the guided tour"),Player.Experience==EFlightExperience::GuidedTour);
        Axis(EKeys::Gamepad_RightX,0);
        Button(EKeys::Gamepad_Special_Left,IE_Released);
        Button(EKeys::Gamepad_FaceButton_Bottom,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("Xbox A takes control while the guided aircraft is moving"),
            Player.Experience==EFlightExperience::Manual && Player.Flight.status==FlightSim::Status::Flying);
        TestTrue(TEXT("Tour takeover restores a forward manual cockpit"),CockpitRotation().Equals(FRotator(Player.CockpitLookPitch,0,0),.05));
        Button(EKeys::Gamepad_FaceButton_Bottom,IE_Released);
        Button(EKeys::Gamepad_Special_Left,IE_Pressed);
    });
    Stage([=](AFlightPawn&) {
        Button(EKeys::Gamepad_Special_Left,IE_Released);
        Button(EKeys::Gamepad_Special_Right,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("Xbox Menu pauses the tour"),Player.Flight.status==FlightSim::Status::Paused);
        *BeforeTakeover=Player.Flight;
        Button(EKeys::Gamepad_Special_Right,IE_Released);
        Button(EKeys::Gamepad_FaceButton_Bottom,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("Xbox A takes control while the guided aircraft is paused"),
            Player.Experience==EFlightExperience::Manual && Player.Flight.status==FlightSim::Status::Flying && Player.TourTime==0);
        const auto& From=BeforeTakeover->position;
        const auto& To=Player.Flight.position;
        const double Moved=FVector(To.x-From.x,To.y-From.y,To.z-From.z).Size();
        TestTrue(TEXT("Tour handoff preserves airborne position and distance"),
            Player.Flight.distance>BeforeTakeover->distance && Moved<=Player.Flight.distance-BeforeTakeover->distance+.05);
        Button(EKeys::Gamepad_FaceButton_Bottom,IE_Released);
        Player.ResetFlight(true);
        Player.CameraMode=OriginalCamera;
    });
    return true;
}
#endif

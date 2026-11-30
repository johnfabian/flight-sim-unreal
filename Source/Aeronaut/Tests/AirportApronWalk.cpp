#if WITH_DEV_AUTOMATION_TESTS
#include "../AirportWalker.h"
#include "../FlightGame.h"
#include "../KeyWestAirfield.h"
#include "Components/CapsuleComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/GenericPlatformInputDeviceMapper.h"
#include "HAL/FileManager.h"
#include "InputKeyEventArgs.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAirportApronWalk, "Aeronaut.Airport.ApronWalk",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FAirportApronWalk::RunTest(const FString&)
{
    UGameViewportClient* Viewport = GEngine->GameViewport;
    auto* PC = Viewport && Viewport->GetWorld() ? Viewport->GetWorld()->GetFirstPlayerController() : nullptr;
    AFlightPawn* Plane = PC ? Cast<AFlightPawn>(PC->GetPawn()) : nullptr;
    if (!TestTrue(TEXT("Running the saved Key West airfield with a local aircraft"),
        Plane && Plane->Airfield && Viewport->Viewport)) return false;
    const auto Device = IPlatformInputDeviceMapper::Get().GetPrimaryInputDeviceForUser(PC->GetPlatformUserId());
    if (!TestTrue(TEXT("Test player has a mapped viewport device"), Device.IsValid())) return false;

    auto Button = [Viewport, Device](FKey Key, EInputEvent Event)
    {
        Viewport->InputKey(FInputKeyEventArgs(Viewport->Viewport, Device, Key, Event,
            Event == IE_Released ? 0.f : 1.f, false, FPlatformTime::Cycles64()));
    };
    auto Axis = [Viewport, Device](FKey Key, float Value)
    {
        Viewport->InputAxis(FInputKeyEventArgs(Viewport->Viewport, Device, Key, Value,
            Viewport->GetWorld()->GetDeltaSeconds(), 1, FPlatformTime::Cycles64()));
    };
    auto Walker = [PC] { return Cast<AAirportWalker>(PC->GetPawn()); };
    auto Active = MakeShared<bool>(true);
    auto Stage = [Active](TFunction<void()> Action)
    {
        ADD_LATENT_AUTOMATION_COMMAND(FWaitForEngineFramesCommand(5));
        ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([Active, Action=MoveTemp(Action)]
        {
            if (*Active) Action();
            return true;
        }));
    };
    // Drive the real character at ground level. Targets are NE metres in the authored airport.
    auto WalkTo = [=,this](double North, double East)
    {
        const FVector2D Target(North * 100., East * 100.);
        auto Deadline = MakeShared<double>(0.);
        ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([=,this]
        {
            if (!*Active) return true;
            auto* Pilot = Walker();
            if (!Pilot)
            {
                AddError(TEXT("Walker lost possession en route to the lounge"));
                *Active = false;
                return true;
            }
            const FVector2D Delta = Target - FVector2D(Pilot->GetActorLocation());
            if (!*Deadline) *Deadline = FPlatformTime::Seconds() + 40.;
            if (Delta.Size() < 45. || FPlatformTime::Seconds() >= *Deadline)
            {
                Axis(EKeys::Gamepad_LeftX, 0);
                Axis(EKeys::Gamepad_LeftY, 0);
                if (Delta.Size() >= 45.)
                {
                    AddError(FString::Printf(TEXT("Could not walk to NE %.1f %.1f; stopped at %s"),
                        North, East, *Pilot->GetActorLocation().ToString()));
                    *Active = false;
                }
                return true;
            }
            const FVector2D WorldMove = Delta.GetSafeNormal() * FMath::Clamp(Delta.Size() / 140., .45, 1.);
            const FQuat View = FRotator(0, PC->GetControlRotation().Yaw, 0).Quaternion();
            const FVector Local = View.UnrotateVector(FVector(WorldMove.X, WorldMove.Y, 0.));
            Axis(EKeys::Gamepad_LeftX, Local.Y);
            Axis(EKeys::Gamepad_LeftY, Local.X);
            return false;
        }));
    };

    Plane->StartAirportSession(true);
    const FTransform Stand = Plane->GetActorTransform();
    const bool OriginalHUD = Plane->ShowHUD;
    auto Door = MakeShared<FVector>(FVector::ZeroVector);
    auto InitialYaw = MakeShared<double>(0.);
    FString Evidence;
    FParse::Value(FCommandLine::Get(), TEXT("AirportWalkEvidence="), Evidence);
    auto Photo = [=](FString Filename, FVector Target)
    {
        if (Evidence.IsEmpty()) return;
        auto OriginalLook = MakeShared<FRotator>(FRotator::ZeroRotator);
        Stage([=]
        {
            *OriginalLook = PC->GetControlRotation();
            Plane->ShowHUD = false;
            PC->SetControlRotation((Target - Walker()->GetPawnViewLocation()).Rotation());
        });
        Stage([=]
        {
            IFileManager::Get().MakeDirectory(*FPaths::GetPath(Filename), true);
            FScreenshotRequest::RequestScreenshot(Filename, false, false);
        });
        Stage([=]
        {
            PC->SetControlRotation(*OriginalLook);
            Plane->ShowHUD = OriginalHUD;
        });
    };

    Button(EKeys::P, IE_Pressed);
    Stage([=,this]
    {
        *Active = TestTrue(TEXT("Paused at the GA stand"), PC->GetPawn() == Plane
            && Plane->Flight.status == FlightSim::Status::Paused && Plane->Gear.grounded);
        Button(EKeys::P, IE_Released);
        Button(EKeys::Gamepad_FaceButton_Left, IE_Pressed);
    });
    Stage([=,this]
    {
        *Active = TestTrue(TEXT("Xbox X while paused preserves the parked aircraft and pose"),
            PC->GetPawn() == Plane && Plane->Flight.status == FlightSim::Status::Paused
            && Plane->Gear.grounded && Plane->GetActorTransform().Equals(Stand, .01));
        Button(EKeys::Gamepad_FaceButton_Left, IE_Released);
        Button(EKeys::Gamepad_Special_Right, IE_Pressed);
    });
    Stage([=,this]
    {
        *Active = TestTrue(TEXT("Xbox Menu resumes the same parked aircraft"),
            PC->GetPawn() == Plane && AirportFlight::CanPark(Plane->Flight, Plane->Gear));
        Button(EKeys::Gamepad_Special_Right, IE_Released);
        Button(EKeys::Gamepad_FaceButton_Left, IE_Pressed);
    });
    Stage([=,this]
    {
        auto* Pilot = Walker();
        *Active = TestTrue(TEXT("Holding Xbox X exits once and possesses a grounded walking capsule"),
            Pilot && Pilot->CanBoard() && Pilot->GetCapsuleComponent()->IsCollisionEnabled()
            && Pilot->GetParkedAircraft() == Plane && Plane->GetController() == nullptr);
        Button(EKeys::Gamepad_FaceButton_Left, IE_Released);
        if (!*Active) return;
        *Door = Pilot->GetActorLocation();
        Button(EKeys::Gamepad_DPad_Down, IE_Pressed);
    });
    Stage([=,this]
    {
        TestTrue(TEXT("D-pad down opens the controls on foot"), Plane->ShowHelp && Walker());
        Button(EKeys::Gamepad_DPad_Down, IE_Released);
        Button(EKeys::F, IE_Pressed);
        Button(EKeys::W, IE_Pressed);
    });
    Stage([=,this]
    {
        *Active = TestTrue(TEXT("Controls block walking and boarding at a cabin door"),
            Plane->ShowHelp && Walker() && Walker()->GetActorLocation().Equals(*Door, 2.));
        Button(EKeys::F, IE_Released);
        Button(EKeys::W, IE_Released);
        Button(EKeys::Gamepad_DPad_Down, IE_Pressed);
    });
    Stage([=,this]
    {
        *Active = TestTrue(TEXT("D-pad down returns to the same walking pilot"),
            !Plane->ShowHelp && Walker() && !Walker()->IsWalkPaused() && Walker()->CanBoard());
        Button(EKeys::Gamepad_DPad_Down, IE_Released);
        Button(EKeys::Gamepad_Special_Right, IE_Pressed);
    });
    Stage([=,this]
    {
        *Active = TestTrue(TEXT("Xbox Menu pauses walking and boarding"), Walker() && Walker()->IsWalkPaused()
            && !Walker()->CanBoard());
        Button(EKeys::Gamepad_Special_Right, IE_Released);
        Button(EKeys::F, IE_Pressed);
        Button(EKeys::W, IE_Pressed);
    });
    Stage([=,this]
    {
        *Active = TestTrue(TEXT("Keyboard board and movement stay paused beside the door"), Walker()
            && Walker()->GetActorLocation().Equals(*Door, 2.) && Walker()->IsWalkPaused());
        Button(EKeys::F, IE_Released);
        Button(EKeys::W, IE_Released);
        Button(EKeys::Gamepad_FaceButton_Bottom, IE_Pressed);
    });
    Stage([=,this]
    {
        *Active = TestTrue(TEXT("Xbox A resumes walking"), Walker() && !Walker()->IsWalkPaused());
        Button(EKeys::Gamepad_FaceButton_Bottom, IE_Released);
        *InitialYaw = PC->GetControlRotation().Yaw;
        Axis(EKeys::Gamepad_RightX, .85f);
    });
    Stage([=,this]
    {
        TestTrue(TEXT("Right stick turns the walk camera"), FMath::FindDeltaAngleDegrees(*InitialYaw, PC->GetControlRotation().Yaw) > .01);
        Axis(EKeys::Gamepad_RightX, 0);
        Button(EKeys::W, IE_Pressed);
    });
    Stage([=,this]
    {
        TestTrue(TEXT("W moves the walking capsule"), Walker() && FVector::Dist2D(Walker()->GetActorLocation(), *Door) > 1.);
        Button(EKeys::W, IE_Released);
    });
    WalkTo(-1184, 1397);
    Stage([=,this]
    {
        *Active = TestTrue(TEXT("Walking away exceeds the boarding radius"), Walker() && !Walker()->CanBoard()
            && Walker()->DistanceToAircraftMeters() > 5.);
        Button(EKeys::F, IE_Pressed);
    });
    Stage([=,this]
    {
        *Active = TestTrue(TEXT("F cannot board the airplane from across the apron"), Walker() != nullptr);
        Button(EKeys::F, IE_Released);
    });
    if (!Evidence.IsEmpty())
    {
        const FString Directory = FPaths::GetPath(Evidence);
        Photo(FPaths::Combine(Directory, TEXT("apron-aircraft.png")), Stand.GetLocation() + FVector(0, 0, 35));
        // An unobstructed three-quarter view of the jet bridges, 48 m north of the terminal face.
        WalkTo(-1154, 1460);
        Photo(FPaths::Combine(Directory, TEXT("concourse.png")), FVector(-120160., 154225., 880.));
        WalkTo(-1175, 1417);
    }
    WalkTo(-1187, 1370);
    Photo(Evidence, FVector(-119390., 137000., 438.));
    WalkTo(-1198, 1370);
    Stage([=,this]
    {
        auto* Pilot = Walker();
        *Active = TestTrue(TEXT("Walking capsule entered the open lounge and stands on its floor"), Pilot
            && Pilot->GetActorLocation().X < -119600. && Pilot->GetCharacterMovement()->IsMovingOnGround());
        if (Pilot)
        {
            FCollisionQueryParams Query(SCENE_QUERY_STAT(AirportLoungeWall), false, Pilot);
            const double Z = Pilot->GetActorLocation().Z + 20.;
            auto FacadeBlocks = [Pilot, &Query, Z](double East)
            {
                return Pilot->GetWorld()->LineTraceTestByChannel(FVector(-119200., East, Z),
                    FVector(-119600., East, Z), ECC_Pawn, Query);
            };
            TestTrue(TEXT("Lounge glazing beside the door blocks walking"), FacadeBlocks(136500.));
            TestFalse(TEXT("Walker's chest clears the open doorway"), FacadeBlocks(137000.));
        }
        TestTrue(TEXT("Parked aircraft stayed in its original pose throughout the visit"), Plane->GetActorTransform().Equals(Stand, .01));
        Button(EKeys::Gamepad_Special_Left, IE_Pressed);
    });
    Stage([=,this]
    {
        *Active = TestTrue(TEXT("Xbox View returns pilot beside the same door"), Walker() && Walker()->CanBoard()
            && FVector::Dist2D(Walker()->GetActorLocation(), *Door) < 10.);
        Button(EKeys::Gamepad_Special_Left, IE_Released);
        Button(EKeys::F, IE_Pressed);
    });
    Stage([=,this]
    {
        TestTrue(TEXT("Holding F boards the same aircraft without exiting again"), PC->GetPawn() == Plane
            && Plane->Gear.grounded && Plane->GetActorTransform().Equals(Stand, .01));
        Button(EKeys::F, IE_Released);
    });
    ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([=]
    {
        Axis(EKeys::Gamepad_LeftX, 0);
        Axis(EKeys::Gamepad_LeftY, 0);
        Axis(EKeys::Gamepad_RightX, 0);
        for (const FKey Key : {EKeys::P, EKeys::F, EKeys::W, EKeys::Gamepad_DPad_Down, EKeys::Gamepad_FaceButton_Left, EKeys::Gamepad_FaceButton_Bottom,
            EKeys::Gamepad_Special_Left, EKeys::Gamepad_Special_Right}) Button(Key, IE_Released);
        if (auto* Pilot = Walker())
        {
            PC->Possess(Plane);
            Pilot->Destroy();
        }
        Plane->ShowHUD = OriginalHUD;
        Plane->ShowHelp = false;
        Plane->StartAirportSession(true);
        return true;
    }));
    return true;
}
#endif

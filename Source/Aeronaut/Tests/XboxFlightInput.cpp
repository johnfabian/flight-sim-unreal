#if WITH_DEV_AUTOMATION_TESTS

#include "../FlightGame.h"
#include "Camera/CameraComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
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
    auto PowerBeforeTrigger=MakeShared<double>(InitialPower);
    auto ChaseYaw=MakeShared<double>(0.);
    auto HeldCockpitRotation=MakeShared<FRotator>(FRotator::ZeroRotator);
    auto RelativeYaw=[Camera](const AFlightPawn& Player) {
        return FMath::FindDeltaAngleDegrees(Player.GetActorRotation().Yaw,Camera->GetComponentRotation().Yaw);
    };
    const bool OriginalHUD=Pawn->ShowHUD;
    FString ControlsEvidence;
    FParse::Value(FCommandLine::Get(),TEXT("ControlsEvidence="),ControlsEvidence);
    Pawn->ShowHUD=false;
    Button(EKeys::Gamepad_DPad_Down,IE_Pressed);
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("D-pad down opens controls at the briefing with the HUD hidden"),Player.ShowHelp && !Player.ShowHUD);
        Button(EKeys::Gamepad_DPad_Down,IE_Released);
        Button(EKeys::Gamepad_FaceButton_Bottom,IE_Pressed);
        if(!ControlsEvidence.IsEmpty()) {
            IFileManager::Get().MakeDirectory(*FPaths::GetPath(ControlsEvidence),true);
            FScreenshotRequest::RequestScreenshot(ControlsEvidence,false,false);
        }
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("The controls screen consumes A at the briefing"),
            Player.ShowHelp && Player.Flight.status==FlightSim::Status::Briefing);
        Button(EKeys::Gamepad_FaceButton_Bottom,IE_Released);
        Button(EKeys::Gamepad_DPad_Down,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("D-pad down closes the controls and preserves the hidden HUD"),!Player.ShowHelp && !Player.ShowHUD);
        Player.ShowHUD=OriginalHUD;
        Button(EKeys::Gamepad_DPad_Down,IE_Released);
        Button(EKeys::Gamepad_FaceButton_Bottom,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("Xbox A starts flying from the briefing"),Player.Flight.status==FlightSim::Status::Flying);
        Button(EKeys::Gamepad_FaceButton_Bottom,IE_Released);
        Button(EKeys::H,IE_Pressed);
    });
    auto HeldDistance=MakeShared<double>(0.);
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("Keyboard H opens the same controls during flight"),Player.ShowHelp);
        *HeldDistance=Player.Flight.distance;
        Button(EKeys::H,IE_Released);
        Axis(EKeys::Gamepad_RightTriggerAxis,1.f);
        Button(EKeys::Gamepad_FaceButton_Top,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("The controls screen holds flight, throttle and camera"),
            Player.Flight.distance==*HeldDistance && Player.Flight.throttle==InitialPower && Player.CameraMode==0);
        Axis(EKeys::Gamepad_RightTriggerAxis,0);
        Button(EKeys::Gamepad_FaceButton_Top,IE_Released);
        Button(EKeys::H,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("H alone closes controls and resumes flight"),!Player.ShowHelp && Player.Flight.distance>*HeldDistance);
        Button(EKeys::H,IE_Released);
        Button(EKeys::LeftShift,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("Keyboard power works after closing controls with H"),Player.Flight.throttle>InitialPower);
        Button(EKeys::LeftShift,IE_Released);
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
        *PowerBeforeTrigger=Player.Flight.throttle;
        // 34% stick deflection fell completely inside the previous stacked dead zones.
        Axis(EKeys::Gamepad_LeftX,.34f);
        Axis(EKeys::Gamepad_LeftY,-.8f);
        Axis(EKeys::Gamepad_RightTriggerAxis,.8f);
        Button(EKeys::Gamepad_FaceButton_Top,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("A small rightward deflection of the left stick banks right"),Player.Flight.roll<0);
        TestTrue(TEXT("Pulling back pitches the nose up"),Player.Flight.pitch>0);
        TestTrue(TEXT("Right trigger increases power"),Player.Flight.throttle>*PowerBeforeTrigger);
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
        Button(EKeys::Gamepad_DPad_Down,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("Controls can open over a paused tour"),Player.ShowHelp);
        Button(EKeys::Gamepad_DPad_Down,IE_Released);
        Button(EKeys::H,IE_Pressed);
    });
    Stage([=,this](AFlightPawn& Player) {
        TestTrue(TEXT("Closing controls leaves a paused tour paused"),!Player.ShowHelp && Player.Flight.status==FlightSim::Status::Paused);
        Button(EKeys::H,IE_Released);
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
    if(Pawn->GetPlaceCount()>1) {
        auto HeldTime=MakeShared<double>(0.);
        auto HeldPosition=MakeShared<FVector>(FVector::ZeroVector);
        auto OriginalView=MakeShared<FTransform>(FTransform::Identity);
        auto OriginalFov=MakeShared<float>(0.f);
        Stage([=](AFlightPawn& Player) {
            Player.ToggleGuidedTour();
            Button(EKeys::Gamepad_DPad_Right,IE_Pressed);
        });
        Stage([=,this](AFlightPawn& Player) {
            TestEqual(TEXT("Xbox D-pad right opens the first named place"),Player.GetPlaceIndex(),0);
            TestFalse(TEXT("The place has a name"),Player.GetPlaceName().IsEmpty());
            *HeldTime=Player.TourTime;
            *HeldPosition=Player.GetActorLocation();
            Button(EKeys::Gamepad_DPad_Right,IE_Released);
            Button(EKeys::Gamepad_DPad_Down,IE_Pressed);
        });
        Stage([=,this](AFlightPawn& Player) {
            TestTrue(TEXT("Controls open inside the named-place viewer"),Player.ShowHelp);
            Button(EKeys::Gamepad_DPad_Down,IE_Released);
            Button(EKeys::Gamepad_DPad_Left,IE_Pressed);
        });
        Stage([=,this](AFlightPawn& Player) {
            TestEqual(TEXT("Controls consume landmark navigation"),Player.GetPlaceIndex(),0);
            Button(EKeys::Gamepad_DPad_Left,IE_Released);
            Button(EKeys::Gamepad_DPad_Down,IE_Pressed);
        });
        Stage([=,this](AFlightPawn& Player) {
            TestTrue(TEXT("Closing controls restores the current place"),!Player.ShowHelp && Player.GetPlaceIndex()==0);
            Button(EKeys::Gamepad_DPad_Down,IE_Released);
            Button(EKeys::Gamepad_DPad_Left,IE_Pressed);
        });
        Stage([=,this](AFlightPawn& Player) {
            TestEqual(TEXT("Previous wraps to the final place"),Player.GetPlaceIndex(),Player.GetPlaceCount()-1);
            TestEqual(TEXT("The live tour clock holds in the viewer"),Player.TourTime,*HeldTime);
            TestTrue(TEXT("The plane holds its airborne position"),Player.GetActorLocation().Equals(*HeldPosition,.001));
            Button(EKeys::Gamepad_DPad_Left,IE_Released);
            Button(EKeys::Gamepad_FaceButton_Right,IE_Pressed);
        });
        Stage([=,this](AFlightPawn& Player) {
            TestEqual(TEXT("Xbox B returns to flight"),Player.GetPlaceIndex(),INDEX_NONE);
            TestTrue(TEXT("Leaving resumes the same running tour"),
                Player.Experience==EFlightExperience::GuidedTour && Player.TourTime>*HeldTime);
            Button(EKeys::Gamepad_FaceButton_Right,IE_Released);
            Player.CameraMode=1;
            Player.ResetFlight(true);
            Player.Flight.status=FlightSim::Status::Paused;
        });
        Stage([=](AFlightPawn&) {
            *OriginalView=Camera->GetComponentTransform();
            *OriginalFov=Camera->FieldOfView;
            Button(EKeys::Gamepad_DPad_Right,IE_Pressed);
        });
        Stage([=](AFlightPawn&) {
            Button(EKeys::Gamepad_DPad_Right,IE_Released);
            Button(EKeys::Gamepad_FaceButton_Top,IE_Pressed);
        });
        Stage([=,this](AFlightPawn& Player) {
            TestEqual(TEXT("Xbox Y exits the viewer without cycling the cockpit camera"),Player.CameraMode,1);
            TestEqual(TEXT("Places closed"),Player.GetPlaceIndex(),INDEX_NONE);
            TestTrue(TEXT("Paused manual flight remains paused"),Player.Experience==EFlightExperience::Manual
                && Player.Flight.status==FlightSim::Status::Paused);
            TestTrue(TEXT("The original camera and FOV return"),Camera->GetComponentTransform().Equals(*OriginalView,.01)
                && FMath::IsNearlyEqual(Camera->FieldOfView,*OriginalFov));
            Button(EKeys::Gamepad_FaceButton_Top,IE_Released);
            Player.CameraMode=OriginalCamera;
            Player.ResetFlight(true);
        });
    }
    return true;
}
#endif

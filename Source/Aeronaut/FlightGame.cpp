#include "FlightGame.h"
#include "FlightGeometry.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SceneComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "InputCoreTypes.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "UnrealClient.h"
#include "CoastalScene.h"
#include "KeyWestAirfield.h"
#include "AirportWalker.h"
#include "Kismet/GameplayStatics.h"

AFlightGameMode::AFlightGameMode() { DefaultPawnClass=AFlightPawn::StaticClass(); HUDClass=AFlightHUD::StaticClass(); }
void AFlightGameMode::InitGame(const FString& MapName,const FString& Options,FString& ErrorMessage) {
    if(DefaultPawnClass==AFlightPawn::StaticClass() && MapName.EndsWith(TEXT("FlightMap"))) {
      if(UClass* TunedPawn=LoadClass<AFlightPawn>(nullptr,TEXT("/Game/Blueprints/BP_AeronautPawn.BP_AeronautPawn_C"))) {
        DefaultPawnClass=TunedPawn;
        UE_LOG(LogTemp,Display,TEXT("AERONAUT_BLUEPRINT_ACTIVE %s"),*TunedPawn->GetPathName());
    }
    }
    Super::InitGame(MapName,Options,ErrorMessage);
}
AFlightPawn::AFlightPawn() {
    PrimaryActorTick.bCanEverTick=true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
    Aircraft=CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Aircraft")); Aircraft->SetupAttachment(RootComponent);
    Propeller=CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Propeller")); Propeller->SetupAttachment(Aircraft);
    Camera=CreateDefaultSubobject<UCameraComponent>(TEXT("Camera")); Camera->SetupAttachment(RootComponent);
    Camera->SetFieldOfView(65);
    Camera->PostProcessSettings.bOverride_AutoExposureMethod=true;
    Camera->PostProcessSettings.AutoExposureMethod=AEM_Manual;
    Camera->PostProcessSettings.bOverride_AutoExposureApplyPhysicalCameraExposure=true;
    Camera->PostProcessSettings.AutoExposureApplyPhysicalCameraExposure=false;
    Camera->PostProcessSettings.bOverride_AutoExposureBias=true;
    Camera->PostProcessSettings.AutoExposureBias=0;
    AutoPossessPlayer=EAutoReceiveInput::Player0;
}
void AFlightPawn::BeginPlay() {
    Super::BeginPlay();
    CoastalScene=Cast<ACoastalScene>(UGameplayStatics::GetActorOfClass(GetWorld(),ACoastalScene::StaticClass()));
    Airfield=Cast<AKeyWestAirfield>(UGameplayStatics::GetActorOfClass(GetWorld(),AKeyWestAirfield::StaticClass()));
    if(!CoastalScene) BuildWorld();
    BuildAircraft(); ResetFlight(false);
    if(CoastalScene) {
        ApplyShowcasePreset();
        CaptureFlypast=CoastalScene->TrackCockpitLandmark && FParse::Param(FCommandLine::Get(),TEXT("WaterfrontFrames"));
        if(CaptureFlypast || (CoastalScene->TrackCockpitLandmark && FParse::Param(FCommandLine::Get(),TEXT("AeronautShots")))) ShowHUD=false;
        UE_LOG(LogTemp,Display,TEXT("AERONAUT_SHOWCASE_READY Parts=%d TourClearance=%s"),VisualParts.Num(),CoastalScene->ValidateTour()?TEXT("PASS"):TEXT("FAIL"));
        if(Airfield && (FParse::Param(FCommandLine::Get(),TEXT("AirportApproach")) || FParse::Param(FCommandLine::Get(),TEXT("AirportParking")))) {
            StartAirportSession(FParse::Param(FCommandLine::Get(),TEXT("AirportParking")));
        } else if(FParse::Param(FCommandLine::Get(),TEXT("AeronautAutoTour"))) {
            ToggleGuidedTour();
        } else if(FParse::Param(FCommandLine::Get(),TEXT("AeronautManualFlight"))) {
            CameraMode=0;
            StartManualFlight();
            UE_LOG(LogTemp,Display,TEXT("AERONAUT_MANUAL_FLIGHT_READY"));
        }
        if(FParse::Param(FCommandLine::Get(),TEXT("AeronautSelfTest"))) RunShowcaseChecks();
        for(int32 Index=0; Index<CoastalScene->CaptureViews.Num(); ++Index) {
            const auto& View=CoastalScene->CaptureViews[Index];
            if(View.WorldCamera && !View.PlaceName.TrimStartAndEnd().IsEmpty()
                && !View.CameraLocation.Equals(View.CameraTarget)) PlaceViews.Add(Index);
        }
        FString RequestedPlace;
        if(FParse::Value(FCommandLine::Get(),TEXT("OldTownPlace="),RequestedPlace)) {
            const FString DistrictPrefix=RequestedPlace+TEXT(" | ");
            const int32 Index=PlaceViews.IndexOfByPredicate([&](int32 ViewIndex) {
                const FString& Name=CoastalScene->CaptureViews[ViewIndex].PlaceName;
                return Name.Equals(RequestedPlace) || Name.StartsWith(DistrictPrefix);
            });
            if(Index!=INDEX_NONE) ShowPlace(Index);
            else UE_LOG(LogTemp,Warning,TEXT("Unknown Old Town place: %s"),*RequestedPlace);
        } else if(FParse::Param(FCommandLine::Get(),TEXT("OldTownScenery"))) BrowsePlace(1);
    }
}
void AFlightPawn::PawnClientRestart() {
    Super::PawnClientRestart();
    auto* PC=Cast<APlayerController>(GetController());
    if(PC && PC->IsLocalController()) {
        PC->SetInputMode(FInputModeGameOnly()); PC->bShowMouseCursor=false;
        // Development builds inherit engine view-mode shortcuts on these game keys.
        if(PC->PlayerInput) PC->PlayerInput->DebugExecBindings.RemoveAll([](const FKeyBind& Bind) {
            return Bind.Key==EKeys::F2 || Bind.Key==EKeys::F3 || Bind.Key==EKeys::F4 || Bind.Key==EKeys::F6;
        });
    }
}
void AFlightPawn::StartManualFlight() {
    using FlightSim::Status;
    if(Experience==EFlightExperience::GuidedTour) {
        // Hand over at the current point on the spline, including its airspeed and attitude.
        Experience=EFlightExperience::Manual;
        TourTime=0;
        NotifyCameraCut();
    } else if(Flight.status==Status::Crashed || Flight.status==Status::Complete) {
        ResetFlight(Flight.freeFlight);
    }
    Flight.status=Status::Flying;
}
void AFlightPawn::ResetFlight(bool Free) {
    Gear={};
    ExitBlockedSeconds=0;
    if(PlaceIndex!=INDEX_NONE) LeavePlaces();
    Flight=FlightSim::State{}; Flight.freeFlight=Free;
    Experience=EFlightExperience::Manual; TourTime=0;
    FreeLook=FRotator::ZeroRotator;
    if(CoastalScene) {
        Flight.freeFlight=true; Flight.position=ACoastalScene::ToSimulation(CoastalScene->AirborneSpawn);
        Flight.previous=Flight.position; Flight.heading=-FMath::DegreesToRadians(CoastalScene->SpawnRotation.Yaw);
    }
    CheckpointToast=0;
    SetActorLocation(FlightGeometry::Position(Flight.position.x,Flight.position.y,Flight.position.z));
    SetActorRotation(FRotator::ZeroRotator); UpdateCamera(1); NotifyCameraCut();
}
void AFlightPawn::NotifyCameraCut() {
    if(auto* PC=Cast<APlayerController>(GetController()))
        if(PC->PlayerCameraManager) PC->PlayerCameraManager->SetGameCameraCutThisFrame();
}
void AFlightPawn::StartAirportSession(bool Parked) {
    if(!Airfield || !CoastalScene) return;
    ResetFlight(true);
    CameraMode=0;
    if(Parked) {
        Flight.position={Airfield->ParkingStand.Y,Airfield->ElevationMeters+AirportFlight::GearHeight(),-Airfield->ParkingStand.X};
        Flight.previous=Flight.position;
        Flight.heading=PI;
        Flight.speed=Flight.throttle=0;
        Gear.grounded=true;
    } else {
        Flight=AirportFlight::MakeApproach(Airfield->GetRunway(),true);
        Gear.approachAssist=true;
    }
    Flight.status=FlightSim::Status::Flying;
    SetActorLocationAndRotation(ACoastalScene::ToWorld(Flight.position),FRotator(FMath::RadiansToDegrees(Flight.pitch),-FMath::RadiansToDegrees(Flight.heading),0));
    UpdateCamera(1); NotifyCameraCut();
}
FString AFlightPawn::GetPlaceName() const {
    if(!PlaceViews.IsValidIndex(PlaceIndex) || !CoastalScene
        || !CoastalScene->CaptureViews.IsValidIndex(PlaceViews[PlaceIndex])) return {};
    return CoastalScene->CaptureViews[PlaceViews[PlaceIndex]].PlaceName;
}
void AFlightPawn::BrowsePlace(int32 Direction) {
    if(PlaceViews.IsEmpty()) return;
    const bool Entering=PlaceIndex==INDEX_NONE;
    const int32 Next=Entering ? (Direction>0 ? 0 : PlaceViews.Num()-1)
        : (PlaceIndex+Direction+PlaceViews.Num())%PlaceViews.Num();
    ShowPlace(Next);
}
void AFlightPawn::ShowPlace(int32 Next) {
    if(!PlaceViews.IsValidIndex(Next) || !CoastalScene->CaptureViews.IsValidIndex(PlaceViews[Next])) return;
    if(PlaceIndex==INDEX_NONE) {
        FlightCameraBeforePlaces=Camera->GetComponentTransform();
        FlightFovBeforePlaces=Camera->FieldOfView;
    }
    PlaceIndex=Next;
    const auto& View=CoastalScene->CaptureViews[PlaceViews[PlaceIndex]];
    Camera->SetWorldLocationAndRotation(View.CameraLocation,(View.CameraTarget-View.CameraLocation).Rotation());
    Camera->SetFieldOfView(View.FieldOfView);
    NotifyCameraCut();
    UE_LOG(LogTemp,Display,TEXT("OLDTOWN_PLACE %d/%d %s"),PlaceIndex+1,PlaceViews.Num(),*View.PlaceName);
}
void AFlightPawn::LeavePlaces() {
    Camera->SetWorldTransform(FlightCameraBeforePlaces);
    Camera->SetFieldOfView(FlightFovBeforePlaces);
    PlaceIndex=INDEX_NONE;
    NotifyCameraCut();
}
bool AFlightPawn::HandleControlsScreen(APlayerController& Player, bool Walking) {
    if(Player.WasInputKeyJustPressed(EKeys::H) || Player.WasInputKeyJustPressed(EKeys::Gamepad_DPad_Down)
        || (Walking && Player.WasInputKeyJustPressed(EKeys::Gamepad_DPad_Up))) {
        ShowHelp=!ShowHelp;
        return true;
    }
    return ShowHelp;
}

void AFlightPawn::Tick(float Dt) {
    Super::Tick(Dt);
    SmoothedFrameMs=FMath::Lerp(SmoothedFrameMs,Dt*1000.f,1-FMath::Exp(-Dt*2));
    auto* PC=Cast<APlayerController>(GetController()); if(!PC) return;
    if(HandleControlsScreen(*PC)) return;
    using FlightSim::Status;
    auto Press=[&](FKey K) { return PC->WasInputKeyJustPressed(K); };
    auto Down=[&](FKey K) { return PC->IsInputKeyDown(K); };
    if(Press(EKeys::F2)) ShowHUD=!ShowHUD;
    if(Press(EKeys::F3)) ShowPerformance=!ShowPerformance;
    if(CoastalScene && Press(EKeys::F4)) ApplyShowcasePreset(true);
    if(Airfield && (Press(EKeys::F6) || Press(EKeys::Gamepad_DPad_Up))) { StartAirportSession(false); return; }
    const bool ChangeCamera=Press(EKeys::C) || Press(EKeys::Gamepad_FaceButton_Top);
    if(PlaceIndex!=INDEX_NONE && (ChangeCamera || Press(EKeys::BackSpace) || Press(EKeys::B)
        || Press(EKeys::Gamepad_FaceButton_Right))) {
        LeavePlaces();
        return;
    }
    if(Press(EKeys::V) || Press(EKeys::Gamepad_DPad_Right) || Press(EKeys::Gamepad_DPad_Left)) {
        BrowsePlace(Press(EKeys::Gamepad_DPad_Left) ? -1 : 1);
    }
    // Only the aircraft is held. The world keeps ticking traffic, water and pedestrians.
    if(PlaceIndex!=INDEX_NONE) return;
    ExitBlockedSeconds=FMath::Max(0.f,ExitBlockedSeconds-Dt);
    if(Airfield && AirportBoardFrame!=GFrameCounter && AirportFlight::CanPark(Flight,Gear) &&
       (Press(EKeys::F) || Press(EKeys::Gamepad_FaceButton_Left))) {
        if(AAirportWalker::TryExit(*this)) return;
        ExitBlockedSeconds=3.f;
    }
    if(Press(EKeys::R)) ResetFlight(Flight.freeFlight);
    if(Press(EKeys::One)) ResetFlight(false);
    if(Press(EKeys::Two)) ResetFlight(true);
    if(CoastalScene && (Press(EKeys::T) || Press(EKeys::Gamepad_Special_Left))) ToggleGuidedTour();
    const bool CenterCamera=Press(EKeys::Gamepad_RightThumbstick);
    if(ChangeCamera) CameraMode=(CameraMode+1)%3;
    if(ChangeCamera || CenterCamera) { FreeLook=FRotator::ZeroRotator; NotifyCameraCut(); }
    if(Press(EKeys::Gamepad_FaceButton_Left) && Flight.status!=Status::Flying && !Gear.grounded) ResetFlight(!Flight.freeFlight);
    if(Press(EKeys::Enter) || (Press(EKeys::SpaceBar) && !Gear.grounded) || Press(EKeys::Gamepad_FaceButton_Bottom)) {
        StartManualFlight();
    }
    if(Press(EKeys::P) || Press(EKeys::Escape) || Press(EKeys::Gamepad_Special_Right)) {
        if(Flight.status==Status::Flying) Flight.status=Status::Paused;
        else if(Flight.status==Status::Paused) Flight.status=Status::Flying;
    }
    const bool Streaming=CaptureFlypast || FParse::Param(FCommandLine::Get(),TEXT("AeronautStreaming")) || FParse::Param(FCommandLine::Get(),TEXT("AeronautBenchmark"));
    if(!Streaming && !FApp::HasFocus() && Flight.status==Status::Flying) Flight.status=Status::Paused;
    if(Experience==EFlightExperience::Manual && Flight.status==Status::Flying && CameraMode!=2
        && !ChangeCamera && !Down(EKeys::Gamepad_RightThumbstick)) {
        // Integrate in degrees/second so releasing the stick holds the view.
        // Limit a hitch to 100 ms to avoid a camera jump on resume.
        const float LookSeconds=FMath::Min(Dt,.1f);
        const double Yaw=FreeLook.Yaw+PC->GetInputAnalogKeyState(EKeys::Gamepad_RightX)*100.f*LookSeconds;
        const double Pitch=FreeLook.Pitch+PC->GetInputAnalogKeyState(EKeys::Gamepad_RightY)*70.f*LookSeconds;
        FreeLook.Yaw=CameraMode==0?FMath::UnwindDegrees(Yaw):FMath::Clamp(Yaw,-110.,110.);
        FreeLook.Pitch=FMath::Clamp(Pitch,-55.,CameraMode==0?12.:50.);
    }
    FlightSim::Input Input;
    Input.pitch=double(Down(EKeys::S)||Down(EKeys::Down))-double(Down(EKeys::W)||Down(EKeys::Up));
    Input.roll=double(Down(EKeys::D)||Down(EKeys::Right))-double(Down(EKeys::A)||Down(EKeys::Left));
    Input.yaw=double(Down(EKeys::Q))-double(Down(EKeys::E));
    Input.throttle=double(Down(EKeys::LeftShift)||Down(EKeys::RightShift))-double(Down(EKeys::LeftControl)||Down(EKeys::RightControl));
    // PlayerInput applies Unreal's configured stick dead zone before returning these values.
    Input.pitch=FMath::Clamp((Input.pitch-FlightSim::FlightStickResponse(PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftY)))*PitchSensitivity,-1.0,1.0);
    Input.roll=FMath::Clamp((Input.roll+FlightSim::FlightStickResponse(PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftX)))*BankSensitivity,-1.0,1.0);
    Input.yaw+=double(Down(EKeys::Gamepad_LeftShoulder))-double(Down(EKeys::Gamepad_RightShoulder));
    Input.throttle+=PC->GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis)-PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis);
    const int PreviousCheckpoint=Flight.checkpoint;
    LastInput=Input;
    // Fixed-size substeps preserve game speed at 20-30 FPS; discard long hitch time.
    double Remaining=FMath::Min(double(Dt),.25);
    const bool Brake=Down(EKeys::SpaceBar) || Down(EKeys::Gamepad_FaceButton_Right);
    if(CoastalScene && Experience==EFlightExperience::GuidedTour) {
        if(CaptureFlypast) TourTime=FMath::Max(0,FlypastCaptureFrame)/15.0;
        UpdateGuidedTour(CaptureFlypast?0.f:Dt);
    }
    else while(Remaining>1e-7) {
        const double Step=FMath::Min(Remaining,1.0/120.0);
        if(CoastalScene && Airfield) {
            AirportFlight::Step(Flight,Gear,Input,Step,Brake,Airfield->GetRunway(),
                [this](const FlightSim::Vec& P){return Airfield->SurfaceAt(P);},
                [this](const FlightSim::State& A,const FlightSim::State& B){return CoastalScene->Collides(A,B,this);});
        }
        else if(CoastalScene) FlightSim::Step(Flight,Input,Step,[&](const FlightSim::State& A,const FlightSim::State& B){return CoastalScene->Collides(A,B,this);});
        else FlightSim::Step(Flight,Input,Step);
        Remaining-=Step;
    }
    CheckpointToast=FMath::Max(0.f,CheckpointToast-Dt);
    if(Flight.checkpoint>PreviousCheckpoint) { CheckpointToast=3.f; OnCheckpointPassed(Flight.checkpoint,Flight.score); }
    SetActorLocation(FlightGeometry::Position(Flight.position.x,Flight.position.y,Flight.position.z));
    SetActorRotation(FRotator(FMath::RadiansToDegrees(Flight.pitch),-FMath::RadiansToDegrees(Flight.heading),0));
    if(Airfield) Airfield->UpdateWheelContact(Flight);
    Aircraft->SetRelativeRotation(FRotator(0,0,-FMath::RadiansToDegrees(Flight.roll)));
    if(Flight.status==Status::Flying || Flight.status==Status::Briefing) PropAngle+=Dt*(1700+Flight.throttle*3600);
    Propeller->SetRelativeRotation(FRotator(0,0,PropAngle));
    if(CoastalScene) UpdateRealisticAircraft();
    for(int J=0;J<Rings.Num();++J) { Rings[J]->SetVisibility(!Flight.freeFlight && J>=Flight.checkpoint && J<=Flight.checkpoint+1); }
    UpdateCamera(ChangeCamera || CenterCamera?1.f:Dt);
    if(CaptureFlypast) {
        const FString Dir=FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("FlypastFrames"),CoastalScene->EvidenceSubdirectory);
        if(FlypastCaptureFrame==0) IFileManager::Get().MakeDirectory(*Dir,true);
        if(FlypastCaptureFrame>=450) {
            UE_LOG(LogTemp,Display,TEXT("WATERFRONT_FILM_COMPLETE 450 frames at 15 fps"));
            FPlatformMisc::RequestExit(false);
        } else if(FlypastCaptureFrame>=0) {
            if(FParse::Param(FCommandLine::Get(),TEXT("RecordCameraPose"))) {
                const FVector Eye=Camera->GetComponentLocation()*.01;
                UE_LOG(LogTemp,Display,TEXT("FLYPAST_CAMERA %d | %s | %s | %s | %s | %.3f"),FlypastCaptureFrame,
                    *Eye.ToString(),*Camera->GetForwardVector().ToString(),*Camera->GetRightVector().ToString(),
                    *Camera->GetUpVector().ToString(),Camera->FieldOfView);
            }
            FScreenshotRequest::RequestScreenshot(FPaths::Combine(Dir,FString::Printf(TEXT("frame-%04d.png"),FlypastCaptureFrame)),false,false);
        }
        ++FlypastCaptureFrame;
    } else if(CoastalScene) UpdateBenchmark(Dt);
}
void AFlightPawn::UpdateCamera(float Dt) {
    const FVector Offset=CameraMode==0?FVector(-ChaseDistance,CoastalScene?180:360,CoastalScene?430:850):CameraMode==1?(CoastalScene?CockpitAnchor:FVector(170,0,130)):(CoastalScene?WingAnchor:FVector(-500,2500,500));
    FTransform CameraFrame=GetActorTransform();
    // Keep the coastal chase horizon stable during the ridge climb.
    if(CoastalScene && CameraMode==0) CameraFrame.SetRotation(FRotator(0,GetActorRotation().Yaw,0).Quaternion());
    if(CameraMode==0) CameraFrame.SetRotation(CameraFrame.GetRotation()*FreeLook.Quaternion());
    const FVector Desired=CameraFrame.TransformPosition(Offset);
    const FVector Target=CameraFrame.TransformPosition(CameraMode==1 && CoastalScene?CockpitAnchor+FVector(15000,0,0):FVector(CameraMode==1?15000:1800,0,CoastalScene?80:150));
    Camera->SetWorldLocation(FMath::VInterpTo(Camera->GetComponentLocation(),Desired,Dt,5));
    Camera->SetWorldRotation((Target-Camera->GetComponentLocation()).Rotation());
    if(CameraMode==1 && !CoastalScene) Camera->SetWorldRotation(Camera->GetComponentQuat()*FreeLook.Quaternion());
    if(CoastalScene && CameraMode==1) {
        Camera->SetWorldLocation(Aircraft->GetComponentTransform().TransformPosition(CockpitAnchor));
        Camera->SetWorldRotation(Aircraft->GetComponentQuat()*FRotator(CockpitLookPitch+FreeLook.Pitch,FreeLook.Yaw,0).Quaternion());
        if(CoastalScene->TrackCockpitLandmark && Experience==EFlightExperience::GuidedTour) {
            // Lean toward the side glass for the museum approach. The eye stays
            // inside the glazed cabin, below its 1.25 m roof lining.
            const FVector WindowEye=CockpitAnchor+FVector(8,-13,32);
            Camera->SetWorldLocation(Aircraft->GetComponentTransform().TransformPosition(WindowEye));
            const FRotator Look=(CoastalScene->TourLookTarget(TourTime)-Camera->GetComponentLocation()).Rotation();
            const float Yaw=FMath::Clamp(FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw,Look.Yaw),-72.,72.);
            Camera->SetWorldRotation(FRotator(FMath::Clamp(Look.Pitch,-36.,-4.),GetActorRotation().Yaw+Yaw,-FMath::RadiansToDegrees(Flight.roll)*.25));
        }
    }
    if(CoastalScene) Camera->SetFieldOfView(CameraMode==1?78:68);
    Aircraft->SetVisibility(CoastalScene || CameraMode!=1,true);
}



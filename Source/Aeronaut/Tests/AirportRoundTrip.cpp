#if WITH_DEV_AUTOMATION_TESTS
#include "../AirportWalker.h"
#include "../FlightGame.h"
#include "../KeyWestAirfield.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/GenericPlatformInputDeviceMapper.h"
#include "InputKeyEventArgs.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAirportRoundTrip, "Aeronaut.Airport.RunwayRoundTrip",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FAirportRoundTrip::RunTest(const FString&) {
    UGameViewportClient* View=GEngine->GameViewport;
    auto* PC=View && View->GetWorld()?View->GetWorld()->GetFirstPlayerController():nullptr;
    auto* Plane=PC?Cast<AFlightPawn>(PC->GetPawn()):nullptr;
    if(!TestTrue(TEXT("Open the saved Key West airport map"),Plane && Plane->Airfield && View->Viewport)) return false;
    const auto Device=IPlatformInputDeviceMapper::Get().GetPrimaryInputDeviceForUser(PC->GetPlatformUserId());
    auto Button=[View,Device](FKey Key,bool Held) {
        View->InputKey(FInputKeyEventArgs(View->Viewport,Device,Key,Held?IE_Pressed:IE_Released,Held?1.f:0.f,false,FPlatformTime::Cycles64()));
    };
    auto Axis=[View,Device](FKey Key,float Value) {
        View->InputAxis(FInputKeyEventArgs(View->Viewport,Device,Key,Value,View->GetWorld()->GetDeltaSeconds(),1,FPlatformTime::Cycles64()));
    };
    FString Directory;
    FParse::Value(FCommandLine::Get(),TEXT("AirportEvidence="),Directory);
    auto Photo=[Directory](const TCHAR* Name) {
        if(Directory.IsEmpty()) return;
        IFileManager::Get().MakeDirectory(*Directory,true);
        FScreenshotRequest::RequestScreenshot(FPaths::Combine(Directory,Name),false,false);
    };
    enum class Phase { Final, Rollout, Exit, Door, Board, Departure };
    struct FProgress {
        Phase Stage=Phase::Final;
        double Elapsed=0;
        FVector Parked;
        TArray<double> FrameTimes;
        double LastClock=0;
    };
    const auto Run=MakeShared<FProgress>();
    Plane->StartAirportSession(false);
    auto Clear=[Button,Axis] {
        Button(EKeys::Gamepad_FaceButton_Left,false); Button(EKeys::Gamepad_FaceButton_Right,false);
        Axis(EKeys::Gamepad_LeftY,0.f); Axis(EKeys::Gamepad_RightTriggerAxis,0.f);
    };
    ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([=,this]() {
        const double Dt=View->GetWorld()->GetDeltaSeconds();
        const double Clock=FPlatformTime::Seconds();
        if(Run->LastClock>0) Run->FrameTimes.Add(Clock-Run->LastClock);
        Run->LastClock=Clock;
        Run->Elapsed+=Dt;
        auto Advance=[&](Phase Next) { Run->Stage=Next; Run->Elapsed=0; };
        if(Plane->Flight.status==FlightSim::Status::Crashed || Run->Elapsed>45.) {
            AddError(FString::Printf(TEXT("Round trip stopped at phase %d, state %d, position %s, speed %.1f"),
                int32(Run->Stage),int32(Plane->Flight.status),*Plane->GetActorLocation().ToString(),Plane->Flight.speed));
            Clear(); return true;
        }
        switch(Run->Stage) {
        case Phase::Final:
            if(Run->Elapsed>=4. && Run->Elapsed<4.+Dt) Photo(TEXT("runway-27-final.png"));
            if(Plane->Gear.grounded) {
                TestTrue(TEXT("Actual wheels touch down on runway 27"),Plane->Airfield->SurfaceAt(Plane->Flight.position)==AirportFlight::Surface::Runway);
                Button(EKeys::Gamepad_FaceButton_Right,true);
                Advance(Phase::Rollout);
            }
            break;
        case Phase::Rollout:
            if(Plane->Flight.speed<.01) {
                Button(EKeys::Gamepad_FaceButton_Right,false);
                Run->Parked=Plane->GetActorLocation();
                Button(EKeys::Gamepad_FaceButton_Left,true);
                Advance(Phase::Exit);
            }
            break;
        case Phase::Exit:
            if(Cast<AAirportWalker>(PC->GetPawn())) {
                Button(EKeys::Gamepad_FaceButton_Left,false);
                Advance(Phase::Door);
            }
            break;
        case Phase::Door: {
            auto* Walker=Cast<AAirportWalker>(PC->GetPawn());
            if(Run->Elapsed>.8 && Walker && Walker->CanBoard()) {
                TestTrue(TEXT("The parked aircraft stayed at touchdown rollout"),Plane->GetActorLocation().Equals(Run->Parked,1.));
                Button(EKeys::Gamepad_FaceButton_Left,true);
                Advance(Phase::Board);
            }
            break;
        }
        case Phase::Board:
            if(PC->GetPawn()==Plane) {
                Button(EKeys::Gamepad_FaceButton_Left,false);
                TestTrue(TEXT("Reboarded the stopped aircraft"),Plane->Gear.grounded && Plane->Flight.speed<.1);
                Advance(Phase::Departure);
            }
            break;
        case Phase::Departure:
            Axis(EKeys::Gamepad_RightTriggerAxis,1.f);
            Axis(EKeys::Gamepad_LeftY,Plane->Flight.speed>=35.?-.85f:0.f);
            if(!Plane->Gear.grounded && Plane->Flight.position.y>Plane->Airfield->ElevationMeters+20.) {
                TestTrue(TEXT("Climbed away under player power"),Plane->Flight.verticalSpeed>0.);
                Photo(TEXT("key-west-departure.png"));
                Clear();
                if(!Run->FrameTimes.IsEmpty()) {
                    Run->FrameTimes.Sort();
                    double Total=0; for(double Frame:Run->FrameTimes) Total+=Frame;
                    UE_LOG(LogTemp,Display,TEXT("AIRPORT_ROUND_TRIP frames=%d wallSeconds=%.2f avgFPS=%.2f p99FrameMs=%.2f"),
                        Run->FrameTimes.Num(),Total,Run->FrameTimes.Num()/Total,
                        Run->FrameTimes[FMath::Clamp(FMath::CeilToInt(Run->FrameTimes.Num()*.99)-1,0,Run->FrameTimes.Num()-1)]*1000.);
                }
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

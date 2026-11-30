#include "FlightGame.h"
#include "CoastalScene.h"
#include "KeyWestAirfield.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Framework/Application/SlateApplication.h"
void AFlightHUD::DrawCoastalHUD(AFlightPawn* Pawn) {
    const auto& S=Pawn->Flight; const auto T=Pawn->GetTelemetry(); using FlightSim::Status;
    const float Scale=FMath::Min(Canvas->SizeX/1280.f,Canvas->SizeY/720.f);
    const float Ox=(Canvas->SizeX-1280*Scale)/2,Oy=(Canvas->SizeY-720*Scale)/2;
    const FLinearColor White(.88f,.91f,.85f),Muted(.61f,.68f,.63f),Warm(.88f,.62f,.30f),Panel(.018f,.025f,.023f,.76f);
    auto Box=[&](float X,float Y,float W,float H,FLinearColor C){DrawRect(C,Ox+X*Scale,Oy+Y*Scale,W*Scale,H*Scale);};
    auto Text=[&](const FString& V,float X,float Y,float Size,FLinearColor C){DrawText(V,C,Ox+X*Scale,Oy+Y*Scale,GEngine->GetMediumFont(),Size*Scale,false);};
    if(Pawn->GetPlaceIndex()!=INDEX_NONE) {
        Box(28,561,835,133,Panel); Box(28,561,3,133,Warm);
        Text(FString::Printf(TEXT("KEY WEST    /    %d OF %d"),Pawn->GetPlaceIndex()+1,Pawn->GetPlaceCount()),48,575,.70f,Warm);
        Text(Pawn->GetPlaceName(),47,600,1.50f,White);
        Text(TEXT("V / D-pad right   Next      D-pad left   Previous      C / Y or B / Backspace   Return to flight"),48,644,.71f,White);
        Text(TEXT("F2   Hide HUD"),48,670,.65f,Muted);
        return;
    }
    Box(28,26,262,68,Panel); Box(28,26,2,68,Warm);
    Text(TEXT("A E R O N A U T"),44,35,1.25f,White);
    const auto* Scene=Pawn->CoastalScene;
    Text(Scene->RegionLabel,45,66,.63f,Muted);
    const bool Tour=Pawn->Experience==EFlightExperience::GuidedTour;
    Text(Tour?TEXT("GUIDED FLYOVER"):Pawn->Gear.grounded?TEXT("GROUND OPERATIONS"):TEXT("FREE FLIGHT"),1040,34,.85f,White);
    Text(Pawn->PerformancePreset?TEXT("PERFORMANCE  /  720P"):TEXT("QUALITY  /  720P"),1040,58,.60f,Muted);
    if(Pawn->Airfield && Pawn->Gear.grounded && !Tour) {
        const auto& Field=*Pawn->Airfield;
        Box(922,91,326,117,Panel);
        Text(TEXT("EYW  /  GROUND"),934,99,.73f,White);
        Text(TEXT("N UP"),1207,101,.52f,Muted);
        const double Ratio=282./FMath::Max(1.,Field.EastThreshold.Y-Field.WestThreshold.Y);
        auto Chart=[&](FVector2D NE) {
            return FVector2D(944+(NE.Y-Field.WestThreshold.Y)*Ratio,136-(NE.X-Field.WestThreshold.X)*Ratio);
        };
        auto Stroke=[&](FVector2D A,FVector2D B,FLinearColor Color,float Width) {
            DrawLine(Ox+A.X*Scale,Oy+A.Y*Scale,Ox+B.X*Scale,Oy+B.Y*Scale,Color,Width*Scale);
        };
        for(const auto& Way:Field.Taxiways)
            for(int32 I=1; I<Way.Points.Num(); ++I) Stroke(Chart(Way.Points[I-1]),Chart(Way.Points[I]),Muted,1);
        for(const auto& Apron:Field.Aprons)
            for(int32 I=0; I<Apron.Points.Num(); ++I) Stroke(Chart(Apron.Points[I]),Chart(Apron.Points[(I+1)%Apron.Points.Num()]),Muted,1);
        Stroke(Chart(Field.WestThreshold),Chart(Field.EastThreshold),White,3);
        Text(TEXT("09"),936,119,.51f,Muted); Text(TEXT("27"),1220,119,.51f,Muted);
        const FVector2D Stand=Chart(Field.ParkingStand);
        Box(Stand.X-2,Stand.Y-2,4,4,Warm);
        Text(TEXT("GA PARKING"),Stand.X-20,Stand.Y+6,.50f,Warm);
        const FVector2D Here=Chart({-S.position.z,S.position.x});
        const FVector2D Nose(-FMath::Sin(S.heading),-FMath::Cos(S.heading));
        const FVector2D Wing(-Nose.Y,Nose.X);
        Stroke(Here-Nose*3,Here+Nose*6,White,2);
        Stroke(Here-Wing*4,Here+Wing*4,White,2);
    }
    if(Pawn->CameraMode!=1) {
        Box(28,628,565,59,Panel);
        Text(FString::Printf(TEXT("%03.0f"),T.AirspeedKnots),44,640,1.65f,White); Text(TEXT("KTS"),103,656,.6f,Muted);
        Text(FString::Printf(TEXT("%04.0f"),T.AltitudeFeet),151,640,1.65f,White); Text(TEXT("FT MSL"),225,656,.6f,Muted);
        Text(FString::Printf(TEXT("%03.0f"),T.HeadingDegrees),303,640,1.65f,White); Text(TEXT("HDG"),365,656,.6f,Muted);
        Text(FString::Printf(TEXT("%02.0f"),T.PowerPercent),444,640,1.65f,White); Text(TEXT("% POWER"),491,656,.6f,Muted);
    } else {
        // The analogue hand shows hundreds; retain an absolute altitude readout.
        Box(28,647,236,40,Panel);
        Text(FString::Printf(TEXT("%04.0f FT MSL   /   %03.0f KTS"),T.AltitudeFeet,T.AirspeedKnots),42,660,.85f,White);
    }
    Text(TEXT("C / Y  CAMERA    T / VIEW  TOUR    P / MENU  PAUSE"),797,665,.63f,White);
    if(Pawn->GetPlaceCount()>0) Text(TEXT("V / D-PAD RIGHT   EXPLORE KEY WEST"),797,639,.69f,Warm);
    if(Pawn->Airfield && !Tour && !Pawn->ShowHelp) {
        FString Hint;
        if(Pawn->Gear.grounded) {
            if(Pawn->ExitBlockedSeconds>0)
                Hint=TEXT("Cabin exit blocked. Taxi into open space and stop.");
            else if(AirportFlight::CanPark(S,Pawn->Gear))
                Hint=TEXT("F / X   Step outside     |     Shift / RT   Add power to taxi");
            else Hint=TEXT("A/D or left stick   Steer     |     Space / B   Brake     |     Pull back to rotate");
            Hint+=FString::Printf(TEXT("     GA stand  %.0f m"),Pawn->Airfield->DistanceToStand(S.position));
        } else if(Pawn->Gear.approachAssist) Hint=TEXT("Runway 27   |   Center the sticks for assisted landing. Hold Space / B to brake after touchdown.");
        else {
            const FVector2D ToField=(Pawn->Airfield->WestThreshold+Pawn->Airfield->EastThreshold)*.5-FVector2D(-S.position.z,S.position.x);
            const int Bearing=(FMath::RoundToInt(FMath::RadiansToDegrees(FMath::Atan2(ToField.Y,ToField.X)))+360)%360;
            Hint=FString::Printf(TEXT("EYW   %03d°   %.1f NM       |       F6 / D-pad up   Practice runway 27"),Bearing,ToField.Size()/1852.);
        }
        Box(28,591,740,29,Panel); Text(Hint,42,597,.69f,Warm);
    }
    Text(TEXT("F2  HIDE HUD    H  CONTROLS    F3  PERFORMANCE"),30,699,.55f,Muted);
    if(Pawn->ShowPerformance) Text(FString::Printf(TEXT("%.0f FPS  /  %.1f ms  /  DX11"),1000.f/FMath::Max(Pawn->SmoothedFrameMs,.01f),Pawn->SmoothedFrameMs),990,699,.65f,Warm);
    if(Tour) {
        Box(1040,83,209,2,Panel); Box(1040,83,209*Pawn->TourTime/FMath::Max(Scene->TourDuration,1.f),2,Warm);
        Text(TEXT("A / ENTER   TAKE CONTROL"),1040,94,.72f,Warm);
    }
    if(Pawn->ShowHelp) {
        Box(28,494,590,134,Panel);
        Text(TEXT("S/W pitch   A/D bank   Q/E rudder   Shift/Ctrl power"),44,505,.75f,White);
        Text(TEXT("Left stick bank / pitch (pull to climb)    LB/RB rudder    RT/LT power"),44,530,.68f,White);
        Text(TEXT("Right stick look in chase / cockpit    Click right stick to recenter"),44,555,.68f,White);
        Text(TEXT("Enter/A start   R reset   T/View guided tour   Alt+F4 quit"),44,580,.68f,Muted);
        if(FSlateApplication::IsInitialized()) {
            const bool Connected=FSlateApplication::Get().IsGamepadAttached();
            Text(Connected?TEXT("Gamepad connected"):TEXT("No gamepad detected"),44,605,.68f,Connected?White:Warm);
        }
    }
    if(!Scene->AttributionLine1.IsEmpty() && (Pawn->ShowHelp || S.status!=Status::Flying)) {
        Box(650,538,600,64,Panel);
        Text(Scene->AttributionLine1,665,548,.72f,White);
        Text(Scene->AttributionLine2,665,577,.68f,Muted);
    }
    if(S.stall) Text(TEXT("LOW AIRSPEED - INCREASE POWER"),455,565,.95f,Warm);
    if(S.status!=Status::Flying) {
        Box(28,248,473,243,Panel); Box(28,248,473,2,Warm);
        FString Title=Scene->BriefingTitle; FString Sub=Scene->BriefingSubtitle;
        if(S.status==Status::Paused) {Title=TEXT("Flight paused.");Sub=Tour?TEXT("P or Menu resumes the guided flyover."):TEXT("Resume when you are ready to fly.");}
        if(S.status==Status::Crashed) {Title=TEXT("Flight ended.");Sub=TEXT("Clear the terrain, buildings and water on your next flight.");}
        Text(Scene->BriefingLabel,51,273,.63f,Warm);
        Text(Title,50,306,1.7f,White); Text(Sub,51,353,.72f,Muted);
        const FString Prompt=S.status==Status::Paused
            ? (Tour?TEXT("ENTER / A    TAKE CONTROL"):TEXT("ENTER / A    RESUME FLIGHT"))
            : Scene->StartLabel;
        Text(Prompt,51,401,.95f,White);
        Text(Tour?FString(TEXT("T / VIEW     RETURN TO BRIEFING")):FString::Printf(TEXT("T / VIEW     GUIDED FLYOVER - %.0f SECONDS"),Scene->TourDuration),51,436,.83f,Warm);
        Text(Pawn->Airfield?TEXT("F6 / D-PAD UP    RESTART ON RUNWAY 27 FINAL"):TEXT("STARTS AIRBORNE  /  ASSISTED FLIGHT"),51,470,.59f,Muted);
    }
}

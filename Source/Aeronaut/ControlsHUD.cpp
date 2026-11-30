#include "FlightGame.h"
#include "CoastalScene.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Framework/Application/SlateApplication.h"

void AFlightHUD::DrawControlsScreen(const AFlightPawn& Plane)
{
    const float Scale=FMath::Min(Canvas->SizeX/1280.f,Canvas->SizeY/720.f);
    const float Left=(Canvas->SizeX-1280*Scale)*.5f, Top=(Canvas->SizeY-720*Scale)*.5f;
    const FLinearColor Ink(.95f,.97f,.94f), Secondary(.75f,.81f,.78f), Gold(1.f,.72f,.37f);
    const FLinearColor Panel(.013f,.027f,.032f,.96f), Rule(.14f,.21f,.22f,.90f);
    auto Box=[&](float X,float Y,float W,float H,FLinearColor Color) {
        DrawRect(Color,Left+X*Scale,Top+Y*Scale,W*Scale,H*Scale);
    };
    auto Text=[&](const FString& Value,float X,float Y,float Size,FLinearColor Color,float MaxWidth=0.f) {
        UFont* Font=GEngine->GetMediumFont();
        if(MaxWidth>0) {
            float W,H; GetTextSize(Value,W,H,Font,Size);
            if(W>MaxWidth) Size*=MaxWidth/W;
        }
        DrawText(Value,Color,Left+X*Scale,Top+Y*Scale,Font,Size*Scale);
    };
    DrawRect(FLinearColor(0,0,0,.45f),0,0,Canvas->SizeX,Canvas->SizeY);
    Box(24,18,1232,684,Panel);
    Box(24,18,1232,3,Gold);
    Text(TEXT("Controls"),48,32,1.95f,Ink);
    const bool Connected=FSlateApplication::IsInitialized() && FSlateApplication::Get().IsGamepadAttached();
    Text(Connected?TEXT("Gamepad connected   /   Keyboard available"):TEXT("Keyboard available   /   No controller detected"),49,74,.98f,Secondary);
    Box(1000,39,230,38,Rule);
    Text(TEXT("D-pad Down  /  H     Close"),1014,47,1.10f,Ink,204);
    Box(638,106,1,510,Rule);
    float X=48, Y=103;
    auto Headings=[&]() {
        Text(TEXT("ACTION"),X,Y,.87f,Secondary);
        Text(TEXT("XBOX"),X+206,Y,.87f,Gold);
        Text(TEXT("KEYBOARD / MOUSE"),X+397,Y,.87f,Secondary);
        Y+=23;
    };
    auto Section=[&](const TCHAR* Name) {
        Box(X,Y,566,1,Rule);
        Text(Name,X,Y+5,1.34f,Ink);
        Y+=36;
    };
    auto Row=[&](const TCHAR* Action,const TCHAR* Pad,const TCHAR* Keys) {
        Text(Action,X,Y,1.16f,Ink,196);
        Text(Pad,X+206,Y,1.16f,Gold,181);
        Text(Keys,X+397,Y,1.16f,Secondary,171);
        Y+=27;
    };
    Headings();
    Section(TEXT("Flying"));
    Row(TEXT("Pitch up / down"),TEXT("Left stick back / forward"),TEXT("S / W or Down / Up"));
    Row(TEXT("Bank left / right"),TEXT("Left stick left / right"),TEXT("A / D or Left / Right"));
    Row(TEXT("Rudder left / right"),TEXT("LB / RB"),TEXT("Q / E"));
    Row(TEXT("Power up / down"),TEXT("RT / LT"),TEXT("Shift / Ctrl"));
    Row(TEXT("Cycle camera"),TEXT("Y"),TEXT("C"));
    Row(TEXT("Look in chase / cockpit"),TEXT("Right stick"),TEXT("—"));
    Row(TEXT("Recenter view"),TEXT("Click right stick"),TEXT("—"));
    Row(TEXT("Start / resume / retry"),TEXT("A"),TEXT("Enter or Space"));
    Row(TEXT("Pause / resume"),TEXT("Menu"),TEXT("P or Esc"));
    Row(Plane.CoastalScene?TEXT("Reset to briefing *"):TEXT("Reset / select mode *"),TEXT("X"),TEXT("R or 1 / 2"));
    if(Plane.CoastalScene) {
        Section(TEXT("Guided tour"));
        Row(TEXT("Start / leave tour"),TEXT("View"),TEXT("T"));
        Row(TEXT("Take control"),TEXT("A"),TEXT("Enter or Space"));
    }

    X=663; Y=103; Headings();
    if(Plane.Airfield) {
        Section(TEXT("Runway and apron"));
        Row(TEXT("Restart runway 27 final"),TEXT("D-pad Up"),TEXT("F6"));
        Row(TEXT("Taxi left / right"),TEXT("Left stick or LB / RB"),TEXT("A / D or Q / E"));
        Row(TEXT("Hold wheel brakes"),TEXT("Hold B"),TEXT("Hold Space"));
        Row(TEXT("Step out when stopped"),TEXT("X"),TEXT("F"));
        Row(TEXT("Rotate at 74 knots"),TEXT("Pull left stick back"),TEXT("S or Down"));
        Section(TEXT("On foot"));
        Row(TEXT("Walk"),TEXT("Left stick"),TEXT("W A S D"));
        Row(TEXT("Look around"),TEXT("Right stick"),TEXT("Mouse"));
        Row(TEXT("Board at cabin door"),TEXT("X"),TEXT("F"));
        Row(TEXT("Return beside plane"),TEXT("View"),TEXT("R"));
        Row(TEXT("Pause / resume"),TEXT("Menu / A to resume"),TEXT("P / Esc / Enter"));
        Row(TEXT("Open / close controls"),TEXT("D-pad Down or Up"),TEXT("H"));
    }
    if(Plane.GetPlaceCount()>0) {
        Section(TEXT("Landmarks"));
        Row(TEXT("Next / previous place"),TEXT("D-pad Right / Left"),TEXT("V for next"));
        Row(TEXT("Return to aircraft"),TEXT("B or Y"),TEXT("B, Backspace or C"));
    }

    Box(48,618,1182,1,Rule);
    Text(Plane.Airfield?TEXT("* X resets at briefing, flight end or airborne pause. When parked, X opens the cabin.")
                       :TEXT("* X is available at briefing, flight end or airborne pause."),48,625,.91f,Secondary);
    Text(Plane.CoastalScene?TEXT("Keyboard shortcuts     F2  Hide HUD      F3  Flight performance      F4  Graphics preset      Alt+F4  Quit")
                          :TEXT("Keyboard shortcuts     1  Expedition      2  Explore      F2  Hide HUD      F3  Flight performance      Alt+F4  Quit"),48,649,.93f,Ink);
    if(Plane.CoastalScene && !Plane.CoastalScene->AttributionLine1.IsEmpty())
        Text(Plane.CoastalScene->AttributionLine1+TEXT("    ")+Plane.CoastalScene->AttributionLine2,48,678,.55f,Secondary,1182);
}

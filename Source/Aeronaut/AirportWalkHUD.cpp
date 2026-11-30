#include "AirportWalker.h"
#include "FlightGame.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"

void AFlightHUD::DrawAirportWalkHUD(AAirportWalker* Walker)
{
    const AFlightPawn* Plane = Walker->GetParkedAircraft();
    const bool bPaused = Walker->IsWalkPaused();
    if (!Canvas || !Plane || (!Plane->ShowHUD && !bPaused)) return;

    const float Scale = FMath::Min(Canvas->SizeX / 1280.f, Canvas->SizeY / 720.f);
    const float Left = (Canvas->SizeX - 1280 * Scale) / 2.f;
    const float Top = (Canvas->SizeY - 720 * Scale) / 2.f;
    const FLinearColor Panel(.008f, .027f, .034f, .85f);
    const FLinearColor White(.94f, .96f, .94f), Muted(.70f, .81f, .80f), Gold(1.f, .69f, .31f);
    auto Box = [&](float X, float Y, float W, float H, FLinearColor Color)
    {
        DrawRect(Color, Left + X * Scale, Top + Y * Scale, W * Scale, H * Scale);
    };
    auto Text = [&](const FString& Value, float X, float Y, float Size, FLinearColor Color)
    {
        DrawText(Value, Color, Left + X * Scale, Top + Y * Scale, GEngine->GetMediumFont(), Size * Scale);
    };

    if (bPaused)
    {
        Box(30, 294, 322, 82, Panel);
        Text(TEXT("On foot  /  Paused"), 47, 304, 1.10f, White);
        Text(TEXT("P / Xbox Menu   Resume"), 48, 343, .75f, Gold);
        return;
    }
    const bool bAtDoor = Walker->CanBoard();
    Box(30, 610, 370, 82, Panel);
    Box(30, 610, 3, 82, Gold);
    Text(TEXT("KEY WEST INTERNATIONAL    /    ON FOOT"), 47, 619, .59f, Muted);
    if (bAtDoor)
        Text(TEXT("F / Xbox X   Board aircraft"), 47, 639, .91f, Gold);
    else
    {
        const double Bearing = (Plane->GetActorLocation() - Walker->GetActorLocation()).Rotation().Yaw;
        const int Degrees = (FMath::RoundToInt(Bearing) + 360) % 360;
        Text(FString::Printf(TEXT("Parked aircraft    %.0f m    %03d°"), Walker->DistanceToAircraftMeters(), Degrees),
            47, 639, .91f, White);
    }
    Text(TEXT("WASD / Left stick   Walk     H / D-pad up   Controls"), 47, 668, .60f, Muted);

    if (Walker->IsHelpShown())
    {
        Box(30, 460, 370, 139, Panel);
        Text(TEXT("WALKING CONTROLS"), 47, 471, .65f, Gold);
        Text(TEXT("Mouse / Right stick       Look around"), 47, 492, .71f, White);
        Text(TEXT("F / Xbox X                     Board at a cabin door"), 47, 513, .71f, White);
        Text(TEXT("R / Xbox View               Return beside aircraft"), 47, 534, .71f, White);
        Text(TEXT("P / Xbox Menu              Pause or resume"), 47, 555, .71f, White);
        Text(TEXT("F2                                  Hide HUD"), 47, 576, .71f, White);
    }
}

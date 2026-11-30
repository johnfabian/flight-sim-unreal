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
        Box(30, 294, 322, 105, Panel);
        Text(TEXT("On foot  /  Paused"), 47, 304, 1.10f, White);
        Text(TEXT("P / Xbox Menu   Resume"), 48, 343, .75f, Gold);
        Text(TEXT("D-pad Down / H   Controls"), 48, 369, .74f, Muted);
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
    Text(TEXT("D-pad Down / H   Controls"), 47, 668, .75f, Muted);
}

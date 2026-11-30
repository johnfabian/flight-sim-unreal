#if WITH_DEV_AUTOMATION_TESTS
#include "../CoastalScene.h"
#include "../FlightGame.h"
#include "../KeyWestAirfield.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAirportTaxiRoute, "Aeronaut.Airport.TaxiRoute",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FAirportTaxiRoute::RunTest(const FString&) {
    using namespace AirportFlight;
    UGameViewportClient* View = GEngine->GameViewport;
    auto* PC = View && View->GetWorld() ? View->GetWorld()->GetFirstPlayerController() : nullptr;
    auto* Plane = PC ? Cast<AFlightPawn>(PC->GetPawn()) : nullptr;
    if (!TestTrue(TEXT("Local aircraft and saved airport are loaded"), Plane && Plane->Airfield && Plane->CoastalScene))
        return false;
    Plane->StartAirportSession(true);
    auto State = Plane->Flight;
    auto Gear = Plane->Gear;
    const Airfield Runway = Plane->Airfield->GetRunway();
    const SurfaceQuery Paving = [Plane](const Vec& P) { return Plane->Airfield->SurfaceAt(P); };
    const FlightSim::CollisionQuery Collision = [Plane](const FlightSim::State& A, const FlightSim::State& B) {
        return Plane->CoastalScene->Collides(A, B, Plane);
    };
    if (!TestTrue(TEXT("Start parked on GA 1 with the nose facing the lounge"),
            CanPark(State, Gear) && Paving(State.position) == Surface::Apron &&
            Plane->Airfield->DistanceToStand(State.position) < .1 && std::cos(State.heading) < -.99))
        return false;

    // North/east metres. The left U-turn takes the aircraft out of its nose-in stand.
    // Follow the east side of the yellow fork where A3 crosses the parallel taxiway.
    const FVector2D Targets[] = {
        {-1180.,1394.}, {-1181.,1402.}, {-1176.,1408.}, {-1164.,1409.},
        {-1141.,1409.}, {-1132.,1414.}, {-1127.,1423.}, {-1116.,1430.},
        {-1093.,1430.}, {-1084.,1432.}, {-1074.,1436.6}, {-1064.,1434.},
        {-1055.,1430.}, {-1035.,1430.}, // Hold short on the south side of the bars.
        {-1004.,1429.6}, {-991.,1427.8}, {-982.,1418.9}, {-979.5,1407.},
        {-980.,1360.}, {-980.8,1308.}
    };
    constexpr int32 HoldPoint = 13;
    constexpr double Dt = 1. / 30.;
    bool UsedTaxiway = false;
    bool HeldShort = false;
    bool EnteredRunway = false;
    double PeakTaxiSpeed = 0.;
    for (int32 Leg = 0; Leg < UE_ARRAY_COUNT(Targets); ++Leg) {
        bool Arrived = false;
        for (int32 Frame = 0; Frame < 30 * 35; ++Frame) {
            const FVector2D Here(-State.position.z, State.position.x);
            const FVector2D Delta = Targets[Leg] - Here;
            if (Delta.Size() < 3.) { Arrived = true; break; }
            const double DesiredHeading = std::atan2(-Delta.Y, Delta.X);
            const double Angle = FMath::FindDeltaAngleRadians(State.heading, DesiredHeading);
            // Pure pursuit curvature, converted to the fraction of available nosewheel steering.
            const double Steering = Clamp(2. * std::sin(Angle) * (1. + FMath::Square(State.speed / 7.)) /
                                          (.13 * FMath::Max(4., Delta.Size())), -1., 1.);
            const double TargetSpeed = Leg < 4 ? 2.3 : 4.3;
            const double TargetPower = Clamp((.6 + .0018 * TargetSpeed * TargetSpeed +
                                             (TargetSpeed - State.speed) * .95) / 6.2, 0., .65);
            FlightSim::Input Command;
            Command.roll = -Steering;
            Command.throttle = Clamp((TargetPower - State.throttle) * 6., -1., 1.);
            Step(State, Gear, Command, Dt, false, Runway, Paving, Collision);
            if (State.status == FlightSim::Status::Crashed || !Gear.grounded) break;
            PeakTaxiSpeed = FMath::Max(PeakTaxiSpeed, State.speed);
            const Surface Ground = Paving(State.position);
            UsedTaxiway |= Ground == Surface::Taxiway;
            EnteredRunway |= Ground == Surface::Runway;
        }
        if (!Arrived) {
            AddError(FString::Printf(TEXT("Taxi leg %d to NE(%.1f, %.1f) stopped at NE(%.2f, %.2f), speed %.2f, status %d, pavement %d"),
                Leg + 1, Targets[Leg].X, Targets[Leg].Y, -State.position.z, State.position.x,
                State.speed, static_cast<int32>(State.status), static_cast<int32>(Paving(State.position))));
            return false;
        }
        if (Leg == HoldPoint || Leg == UE_ARRAY_COUNT(Targets) - 1) {
            for (int32 Frame = 0; Frame < 2 * 30; ++Frame)
                Step(State, Gear, {0.,0.,0.,-1.}, Dt, true, Runway, Paving, Collision);
            if (!TestTrue(TEXT("Brakes stop the aircraft on the intended paving"), CanPark(State, Gear) &&
                    Paving(State.position) == (Leg == HoldPoint ? Surface::Taxiway : Surface::Runway)))
                return false;
            if (Leg == HoldPoint) HeldShort = !EnteredRunway;
        }
    }
    TestTrue(TEXT("Used A3 and stopped before entering runway 27"), UsedTaxiway && HeldShort && EnteredRunway);
    TestTrue(TEXT("Lined up westbound on the runway centreline"), std::cos(State.heading - Runway.Heading(true)) > .99 &&
        std::abs(Runway.Across(State.position)) < 2.);
    TestTrue(TEXT("Ground controls drove the full taxi route at walking-to-taxi speed"),
        State.distance > 300. && State.distance < 475. && PeakTaxiSpeed < 6.);
    // Continue directly from the held stop. Controls alone supply the takeoff roll and climb.
    for (int32 Frame = 0; Frame < 30 * 30 && State.position.y < Runway.start.y + 25.; ++Frame)
        Step(State, Gear, {State.speed >= 35. ? .55 : 0.,0.,0.,1.}, Dt, false, Runway, Paving, Collision);
    TestTrue(TEXT("Departed from A3 onto runway 27 and climbed 25 metres over the field"),
        State.status == FlightSim::Status::Flying && !Gear.grounded && State.position.y >= Runway.start.y + 25. &&
        State.verticalSpeed > 0.);
    AddInfo(FString::Printf(TEXT("A3 taxi and departure: %.1f total metres, %.1f simulated seconds, peak taxi speed %.1f kt"),
        State.distance, State.elapsed, PeakTaxiSpeed * 1.94384));
    return true;
}
#endif

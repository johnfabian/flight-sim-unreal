#include "../Source/Aeronaut/AirportFlightModel.h"
#include <cassert>
#include <iostream>

using namespace AirportFlight;
using FlightSim::CollisionQuery;

const Airfield field{{327.7138, 2.14, 990.9498}, {1790.9384, 2.14, 975.4757}, 30.5};
const CollisionQuery clear = [](const State&, const State&) { return false; };
const SurfaceQuery paving = [](const Vec& p) {
    if (field.ContainsRunway(p)) return Surface::Runway;
    const double along = field.Along(p);
    const double across = field.Across(p);
    if (along > 200. && along < 235. && across > 0. && across < 90.) return Surface::Taxiway;
    if (along > 120. && along < 300. && across >= 90. && across < 160.) return Surface::Apron;
    return Surface::Outside;
};

State OnGround(double along, double across = 0.) {
    State s = MakeApproach(field);
    s.position = field.Point(along, across);
    s.position.y += GearHeight();
    s.previous = s.position;
    s.pitch = s.roll = s.speed = s.throttle = s.verticalSpeed = 0.;
    return s;
}

void CheckCircuit(bool reverse, double dt) {
    State s = MakeApproach(field, reverse);
    GearState gear{false, true};
    const double originHeight = s.position.y;
    for (int i = 0; i * dt < 30. && !gear.grounded; ++i)
        Step(s, gear, {}, dt, false, field, paving, clear);
    assert(gear.grounded && !gear.approachAssist && s.status == Status::Flying);
    const double touchdown = reverse ? field.Length() - field.Along(s.position) : field.Along(s.position);
    assert(touchdown > 100. && touchdown < 190.);
    assert(originHeight > s.position.y + 30. && s.throttle == 0. && s.verticalSpeed == 0. && !CanPark(s, gear));
    const double landingDistance = s.distance;
    for (int i = 0; i * dt < 10. && s.speed > 0.; ++i)
        Step(s, gear, {}, dt, true, field, paving, clear);
    assert(CanPark(s, gear) && s.speed == 0.);
    assert(s.distance - landingDistance > 48. && s.distance - landingDistance < 98.);
    assert(std::abs(s.position.y - field.Elevation(s.position) - GearHeight(s.pitch, s.roll)) < 1e-6);
    // Brake held against full power must keep the parked aircraft stationary.
    const double parkedDistance = s.distance;
    for (int i = 0; i * dt < 4.; ++i) Step(s, gear, {0, 0, 0, 1}, dt, true, field, paving, clear);
    assert(s.throttle == 1. && s.distance == parkedDistance && CanPark(s, gear));
    for (int i = 0; i * dt < 25. && gear.grounded; ++i)
        Step(s, gear, {.45, 0, 0, 0}, dt, false, field, paving, clear);
    assert(!gear.grounded && !gear.approachAssist && !CanPark(s, gear));
    assert(s.status == Status::Flying && s.speed >= 38. && s.verticalSpeed > 0.);
    const double rotationHeight = s.position.y;
    for (int i = 0; i * dt < 2.; ++i)
        Step(s, gear, {.45, 0, 0, 0}, dt, false, field, paving, clear);
    assert(s.position.y > rotationHeight + 8. && !gear.grounded && s.status == Status::Flying);
    std::cout << "RWY " << (reverse ? "27" : "09") << " at " << 1. / dt << " Hz: touchdown "
              << touchdown << " m beyond threshold, rollout " << parkedDistance - landingDistance << " m\n";
}

State AtContact(double along, double across = 0., double pitch = -.045, double bank = 0.) {
    State s = OnGround(along, across);
    s.pitch = pitch;
    s.roll = bank;
    s.speed = 39.5;
    s.throttle = .18;
    s.position.y = field.Elevation(s.position) + GearHeight(pitch, bank) + .001;
    s.previous = s.position;
    return s;
}

void CheckArrivals() {
    auto expectCrash = [](State s, const CollisionQuery& collision) {
        GearState gear;
        Step(s, gear, {s.pitch / .47, -s.roll / 1.05, 0, 0}, .04, false, field, paving, collision);
        assert(s.status == Status::Crashed && !gear.grounded);
    };
    State manual = AtContact(160.);
    GearState gear;
    Step(manual, gear, {}, .04, false, field, paving, clear);
    assert(gear.grounded && manual.status == Status::Flying && manual.throttle > 0.);
    State fast = AtContact(160.); fast.speed = 57.;
    expectCrash(fast, clear);
    expectCrash(AtContact(160., 0., -.14), clear); // Hard sink despite acceptable pitch.
    expectCrash(AtContact(160., 0., -.045, .37), clear);
    expectCrash(AtContact(160., 14.8), clear); // Outer wheel off the runway.
    State crosswise = AtContact(160.); crosswise.heading += .7;
    expectCrash(crosswise, clear);
    expectCrash(AtContact(220., 50.), clear);  // Taxiway wheel contact.
    expectCrash(AtContact(220., 120.), clear); // Apron wheel contact.
    int impacts = 0;
    const CollisionQuery blocked = [&](const State&, const State&) { ++impacts; return true; };
    expectCrash(AtContact(160.), blocked); // An obstruction on the runway at touchdown.
    expectCrash(AtContact(160., -80.), blocked); // Terrain still supplied by the world.
    assert(impacts == 2);
    State ocean = AtContact(160., -80.);
    gear = {};
    Step(ocean, gear, {}, .04, false, field, paving, clear);
    assert(ocean.status == Status::Flying && !gear.grounded); // No infinite pavement across the world.
}

void CheckTaxi() {
    constexpr double dt = 1. / 120.;
    State s = OnGround(213., 12.);
    GearState gear{true, false};
    s.speed = 4.;
    s.throttle = .12;
    s.heading -= 1.57079632679;
    for (int i = 0; i < 26 * 120; ++i) Step(s, gear, {}, dt, false, field, paving, clear);
    assert(gear.grounded && s.status == Status::Flying && paving(s.position) == Surface::Apron);
    const double heading = s.heading;
    for (int i = 0; i < 120; ++i) Step(s, gear, {0, .5, 0, 0}, dt, false, field, paving, clear);
    assert(s.heading < heading - .1);
    const auto onApron = s;
    s.status = Status::Paused;
    Step(s, gear, {1, 1, 1, 1}, .05, false, field, paving, clear);
    assert(gear.grounded && s.distance == onApron.distance && s.elapsed == onApron.elapsed && !CanPark(s, gear));
    s.status = Status::Flying;
    s.speed = 38.;
    s.throttle = 1.;
    Step(s, gear, {1, 0, 0, 0}, dt, false, field, paving, clear);
    assert(gear.grounded && s.pitch == 0.); // Can't rotate on the apron.
    s = OnGround(field.Length() - .2);
    s.speed = 15.;
    Step(s, gear, {}, .05, false, field, paving, clear);
    assert(!gear.grounded && s.status == Status::Crashed); // Fast excursion.
    s = OnGround(field.Length() - .02);
    s.speed = 2.;
    gear = {true, false};
    const auto atEdge = s;
    Step(s, gear, {}, .05, false, field, paving, clear);
    assert(CanPark(s, gear) && s.position.x == atEdge.position.x);
    s = OnGround(400.);
    s.speed = 42.;
    s.throttle = 1.;
    s.heading += .6;
    Step(s, gear, {1, 0, 0, 0}, dt, false, field, paving, clear);
    assert(gear.grounded && s.pitch == 0.);
    Step(s, gear, {}, dt, false, field, paving, [](const State&, const State&) { return true; });
    assert(!gear.grounded && s.status == Status::Crashed);
}

void CheckAirborne() {
    State airport = MakeApproach(field, true);
    GearState gear{false, true};
    State legacy = airport;
    for (int i = 0; i < 90; ++i) {
        Input goAround{.65, .32, 0, 1};
        Step(airport, gear, goAround, .025, false, field, paving, clear);
        FlightSim::Step(legacy, goAround, .025, clear);
    }
    assert(!gear.grounded && !gear.approachAssist);
    assert(airport.position.x == legacy.position.x && airport.position.y == legacy.position.y && airport.position.z == legacy.position.z);
    assert(airport.speed == legacy.speed && airport.verticalSpeed > 0.);
    const State old = airport;
    airport.status = Status::Paused;
    gear.approachAssist = true;
    Step(airport, gear, {1, 0, 0, 1}, .025, false, field, paving, clear);
    assert(gear.approachAssist && airport.elapsed == old.elapsed);
}

int main() {
    for (const bool reverse : {false, true})
        for (const double hz : {30., 60., 120.}) CheckCircuit(reverse, 1. / hz);
    CheckArrivals();
    CheckTaxi();
    CheckAirborne();
    std::cout << "PASS: assisted and manual touchdowns, parking, taxi boundaries, collision, rotation, go-around, pause, departure\n";
}

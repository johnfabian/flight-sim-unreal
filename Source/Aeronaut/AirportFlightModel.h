#pragma once

#include "FlightSimulation.h"

namespace AirportFlight {
using FlightSim::Clamp;
using FlightSim::Damp;
using FlightSim::Input;
using FlightSim::State;
using FlightSim::Status;
using FlightSim::Vec;

enum class Surface { Outside, Runway, Taxiway, Apron };
using SurfaceQuery = std::function<Surface(const Vec&)>;

struct Airfield {
    Vec start, end; // Thresholds at pavement elevation, in simulation metres.
    double width = 30.5;

    double Length() const { return std::hypot(end.x - start.x, end.z - start.z); }
    double Heading(bool reverse = false) const {
        return std::atan2(start.x - end.x, start.z - end.z) + (reverse ? 3.141592653589793 : 0.);
    }
    double Along(const Vec& p) const {
        return ((p.x - start.x) * (end.x - start.x) + (p.z - start.z) * (end.z - start.z)) / Length();
    }
    double Across(const Vec& p) const {
        return ((p.x - start.x) * (start.z - end.z) + (p.z - start.z) * (end.x - start.x)) / Length();
    }
    double Elevation(const Vec& p) const {
        return start.y + (end.y - start.y) * Clamp(Along(p) / Length(), 0., 1.);
    }
    Vec Point(double along, double across = 0.) const {
        const double dx = (end.x - start.x) / Length();
        const double dz = (end.z - start.z) / Length();
        Vec p{start.x + along * dx - across * dz, start.y, start.z + along * dz + across * dx};
        p.y = Elevation(p);
        return p;
    }
    bool ContainsRunway(const Vec& p, double margin = 0.) const {
        const double along = Along(p);
        return along >= margin && along <= Length() - margin && std::abs(Across(p)) <= width * .5 - margin;
    }
};

struct GearState {
    bool grounded = false;
    bool approachAssist = false;
};

// The Sandpiper's main wheels sit 1.14 m either side of the centreline.
// Rotate the three wheel centres and add their tyre radii to find first contact.
inline double GearHeight(double pitch = 0., double roll = 0.) {
    const double vertical = std::cos(pitch) * std::cos(roll);
    const double mainWheel = .261 + 1.10 * vertical + .11 * std::sin(pitch)
                           + 1.14 * std::cos(pitch) * std::abs(std::sin(roll));
    const double noseWheel = .204 + 1.155 * vertical - 2.035 * std::sin(pitch);
    return std::max(mainWheel, noseWheel);
}

inline bool CanPark(const State& s, const GearState& gear) {
    return gear.grounded && s.status == Status::Flying && s.speed <= .4;
}

// Only the dedicated approach starts with this trimmed airspeed and assistance.
// Project the glide path through a point 130 m beyond the selected threshold.
constexpr double GlideSlope = .0524;
constexpr double AimPoint = 130.;
inline State MakeApproach(const Airfield& field, bool reverse = false) {
    constexpr double leadIn = 650.;
    State s;
    s.heading = field.Heading(reverse);
    s.pitch = -std::atan(GlideSlope);
    s.speed = 39.5;
    s.throttle = (s.speed - 25. + 22. * std::sin(s.pitch)) / 76.;
    s.verticalSpeed = s.speed * std::sin(s.pitch);
    s.position = field.Point(reverse ? field.Length() + leadIn : -leadIn);
    s.position.y += GearHeight() + (leadIn + AimPoint) * GlideSlope;
    s.previous = s.position;
    s.status = Status::Flying;
    s.freeFlight = true;
    return s;
}

inline Input ApproachInput(const State& s, GearState& gear, const Input& pilot, const Airfield& field) {
    if (!gear.approachAssist) return pilot;
    const double direction = std::cos(s.heading - field.Heading());
    if (std::abs(pilot.pitch) > .15 || std::abs(pilot.roll) > .5 || pilot.throttle > .3 ||
        std::abs(direction) < .94 || std::abs(field.Across(s.position)) > 80.) {
        gear.approachAssist = false;
        return pilot;
    }
    const double along = field.Along(s.position);
    const double progress = direction > 0. ? along : field.Length() - along;
    const double height = s.position.y - field.Elevation(s.position) - GearHeight();
    const double desiredHeight = std::max(0., (AimPoint - progress) * GlideSlope);
    const double nominalRate = -std::min(GlideSlope * s.speed, .75 + std::max(0., height) * .6);
    const double rate = Clamp(nominalRate + (desiredHeight - height) * .48, -4., -.55);
    Input result = pilot;
    result.pitch = std::asin(Clamp(rate / std::max(1., s.speed), -.25, .25)) / .47;
    return result;
}

inline bool RunwayAligned(const State& s, const Airfield& field) {
    // Arrival and departure are allowed toward either threshold, within 22 degrees.
    return std::abs(std::cos(s.heading - field.Heading())) >= .9272;
}

inline void GroundStep(State& s, GearState& gear, const Input& pilot, double dt, bool brake,
                       const Airfield& field, const SurfaceQuery& surface, const FlightSim::CollisionQuery& collision) {
    const State before = s;
    s.previous = s.position;
    s.elapsed += dt;
    s.throttle = Clamp(s.throttle + Clamp(pilot.throttle, -1., 1.) * dt * .28, 0., 1.);
    const double acceleration = 6.2 * s.throttle - .6 - .0018 * s.speed * s.speed - (brake ? 8.5 : 0.);
    s.speed = Clamp(s.speed + acceleration * dt, 0., 60.);
    const double meanSpeed = .5 * (before.speed + s.speed);
    const double turnRate = .13 * meanSpeed / (1. + (meanSpeed / 7.) * (meanSpeed / 7.));
    s.heading += Clamp(pilot.yaw - pilot.roll, -1., 1.) * turnRate * dt;
    const double travelled = meanSpeed * dt;
    s.position.x -= std::sin(s.heading) * travelled;
    s.position.z -= std::cos(s.heading) * travelled;
    const Surface pavement = surface(s.position);
    if (pavement == Surface::Outside) {
        s.position = before.position;
        s.heading = before.heading;
        if (meanSpeed > 9.) {
            s.status = Status::Crashed;
            gear.grounded = false;
        } else {
            // Differential steering lets the pilot turn back onto paving if the nose
            // is pressed against the low-speed boundary.
            s.heading += Clamp(pilot.yaw - pilot.roll, -1., 1.) * .4 * dt;
            s.speed = 0.;
            s.throttle = 0.;
        }
        return;
    }
    s.distance += travelled;
    const bool canRotate = pavement == Surface::Runway && field.ContainsRunway(s.position, 1.15) &&
                           RunwayAligned(s, field) && !brake && s.throttle >= .72 && s.speed >= 28. && pilot.pitch > .18;
    s.pitch = Damp(s.pitch, canRotate ? .09 + .06 * Clamp(pilot.pitch, 0., 1.) : 0., 3.5, dt);
    s.roll = Damp(s.roll, 0., 6., dt);
    s.position.y = field.Elevation(s.position) + GearHeight(s.pitch, s.roll);
    s.verticalSpeed = 0.;
    s.stall = false;
    if (collision(before, s)) {
        s.status = Status::Crashed;
        gear.grounded = false;
        return;
    }
    if (canRotate && s.speed >= 38. && s.pitch >= .055) {
        gear.grounded = false;
        s.verticalSpeed = std::sin(s.pitch) * s.speed;
    }
}

inline void Step(State& s, GearState& gear, const Input& pilot, double delta, bool brake,
                 const Airfield& field, const SurfaceQuery& surface, const FlightSim::CollisionQuery& collision) {
    if (s.status != Status::Flying || delta <= 0.) return;
    const double dt = Clamp(delta, 0., .05);
    if (gear.grounded) {
        GroundStep(s, gear, pilot, dt, brake, field, surface, collision);
        return;
    }
    const Input controls = ApproachInput(s, gear, pilot, field);
    State contact;
    bool landed = false;
    FlightSim::Step(s, controls, dt, [&](const State& before, const State& after) {
        if (after.verticalSpeed > 0. || after.position.y > std::max(field.start.y, field.end.y) + 3.)
            return collision(before, after);
        const double endClearance = after.position.y - field.Elevation(after.position) - GearHeight(after.pitch, after.roll);
        if (endClearance > 0.) return collision(before, after);
        const double startClearance = before.position.y - field.Elevation(before.position) - GearHeight(before.pitch, before.roll);
        if (startClearance < -.01) return collision(before, after);
        const double fraction = Clamp(startClearance / std::max(1e-8, startClearance - endClearance), 0., 1.);
        contact = after;
        contact.position.x = before.position.x + fraction * (after.position.x - before.position.x);
        contact.position.z = before.position.z + fraction * (after.position.z - before.position.z);
        const Surface pavement = surface(contact.position);
        if (pavement == Surface::Outside) return collision(before, after);
        if (pavement != Surface::Runway || !field.ContainsRunway(contact.position, 1.15) || !RunwayAligned(after, field) ||
            after.speed < 20. || after.speed > 53. || after.verticalSpeed < -4.5 ||
            after.pitch < -.15 || after.pitch > .26 || std::abs(after.roll) > .28) return true;
        contact.position.y = field.Elevation(contact.position) + GearHeight(contact.pitch, contact.roll);
        if (collision(before, contact)) return true;
        landed = true;
        return false;
    });
    if (landed && s.status == Status::Flying) {
        s.position = contact.position;
        s.verticalSpeed = 0.;
        s.stall = false;
        if (gear.approachAssist) s.throttle = 0.;
        gear.grounded = true;
        gear.approachAssist = false;
    }
}
}

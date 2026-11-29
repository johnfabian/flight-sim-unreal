#pragma once

#include <algorithm>
#include <cmath>

// Route distance is in world centimetres. Body and shoe offsets are unscaled rig
// centimetres. Yaw is relative to the route, shoe yaw relative to the body.
namespace PedestrianGait
{
constexpr double Pi = 3.14159265358979323846;
constexpr double AnkleHeight = 7.4;
constexpr double Heel = -7.7;
constexpr double Toe = 17.9;
constexpr double ThighLength = 42.;
constexpr double ShinLength = 40.;

struct Foot
{
    double X, Y, Z, Yaw, Pitch;
};

struct Frame
{
    double Fraction, Yaw, HipHeight, HipSway;
    double TorsoYaw, TorsoRoll, TorsoPitch;
    double ArmPitch[2], ElbowFlex[2];
    Foot Shoes[2];
};

inline double Smooth(double T)
{
    T = std::clamp(T, 0., 1.);
    return T*T*(3.-2.*T);
}

// The opening and closing half-steps gather both feet at the endpoint.
// Intermediate footholds are one step apart, in either distance or turn angle.
struct Contact
{
    int Interval;
    double U;
    double Swing;
    double Lift;
};

inline Contact ContactAt(double Progress, int Count)
{
    const int K = std::min(Count, static_cast<int>(std::floor(Progress+.5)));
    const double A = std::max(0., K-.5);
    const double B = std::min(static_cast<double>(Count), K+.5);
    const double U = std::clamp((Progress-A)/(B-A), 0., 1.);
    const double Moving = std::clamp((U-.09)/.82, 0., 1.);
    const double Arc = std::sin(Pi*Moving);
    return {K,U,Smooth(Moving),Arc*Arc};
}

inline double Footprint(const Contact& C, int Count, bool Swinging)
{
    if (!Swinging) return static_cast<double>(C.Interval);
    const double Start = std::max(0,C.Interval-1);
    const double End = std::min(Count,C.Interval+1);
    return Start+(End-Start)*C.Swing;
}

inline Frame Sample(double Seconds, double Length, double Speed, double Scale, double Phase)
{
    // Integrate a short acceleration ramp so the body arrives and leaves at rest.
    const double Ramp = std::min(.38, .5*Length/Speed);
    const double Travel = Length/Speed+Ramp;
    const double Habit = std::fmod(std::abs(Phase)*47.3+Speed*.013,1.);
    const double Turn = 1.45+.32*Habit;
    const double Leg = Travel+Turn;
    // Some walkers take a look down the street at just one end of their walk.
    // Budget that pause in the round trip, so the state is independent of tick rate.
    const bool LooksOut = Habit<.16, LooksBack = Habit>.84;
    const double Manner = std::fmod(std::abs(Phase)*11.7+Speed*.039,1.);
    const double Dwell = 1.65+1.15*Manner;
    const double Outbound = Leg+(LooksOut ? Dwell : 0.);
    const double Cycle = Outbound+Leg+(LooksBack ? Dwell : 0.);
    double Clock = std::fmod(Seconds+Phase*Cycle,Cycle);
    if (Clock<0.) Clock+=Cycle;
    const bool Returning = Clock>=Outbound;
    const double Time = Returning ? Clock-Outbound : Clock;
    const double Pause = (Returning ? LooksBack : LooksOut) ? Dwell : 0.;
    const bool Turning = Time>=Travel;
    double Distance = Length;
    if (!Turning)
    {
        if (Time<Ramp) Distance=.5*Speed*Time*Time/Ramp;
        else if (Travel-Time<Ramp)
            Distance=Length-.5*Speed*(Travel-Time)*(Travel-Time)/Ramp;
        else Distance=Speed*(Time-.5*Ramp);
    }
    const int Steps = std::max(1,static_cast<int>(std::round(Length/(Scale*(52.+12.*Habit)))));
    const double Progress = Turning ? 4.*Smooth((Time-Travel-Pause)/Turn) : Steps*Distance/Length;
    const int Count = Turning ? 4 : Steps;
    const double TurnSign = Habit<.5 ? 1. : -1.;
    const Contact C = ContactAt(Progress,Count);
    const int MovingSide = (C.Interval+(Habit<.5 ? 0 : 1))%2;
    const double Side = MovingSide ? 1. : -1.;
    const double Beat = std::sin(Pi*C.U);
    const double Moving = Smooth(std::min(Progress,Count-Progress)/.8);
    Frame F{};
    F.Fraction = Returning ? 1.-Distance/Length : Distance/Length;
    F.Yaw = (Returning ? 180. : 0.)+(Turning ? TurnSign*45.*Progress : 0.);
    F.HipSway = -Side*(Turning ? 1.8 : 2.35)*Beat*Beat*Moving;
    F.HipHeight = 88.4-Moving*((Turning ? 2.2 : 4.5)-1.65*Beat*Beat);
    F.TorsoRoll = -F.HipSway*.63;
    F.TorsoPitch = -(Turning ? .8 : 2.+1.8*Habit)*Moving;
    double Glance=0., Settle=0.;
    const double LookSide=Manner<.5 ? -1. : 1.;
    if (Turning && Time<Travel+Pause)
    {
        const double T=(Time-Travel)/Pause;
        // Transfer weight before looking; release the glance before the feet turn.
        Settle=Smooth(T/.32)*(1.-Smooth((T-.52)/.48));
        Glance=Smooth((T-.09)/.36)*(1.-Smooth((T-.59)/.31));
        F.HipSway+=LookSide*2.9*Settle;
        F.HipHeight-=1.35*Settle;
        F.TorsoRoll-=LookSide*1.9*Settle;
        F.TorsoPitch+=1.7*Glance;
    }
    const double StepLength = Length/(Steps*Scale);
    for (int I=0; I<2; ++I)
    {
        const bool Swinging = I==MovingSide;
        const double Sign = I ? 1. : -1.;
        const double Anchor = Footprint(C,Count,Swinging);
        const double HalfStance = Sign*(8.3+1.4*Habit);
        double X=0., Y=HalfStance, Yaw=0., Pitch=0.;
        double Z = Swinging ? C.Lift*(Turning ? 5.8 : (8.3+1.7*Habit)) : 0.;
        if (Turning)
        {
            Yaw=TurnSign*45.*(Anchor-Progress);
            const double Angle=Yaw*Pi/180.;
            X=-HalfStance*std::sin(Angle);
            Y=HalfStance*std::cos(Angle);
        }
        else
        {
            X=(Anchor-Progress)*StepLength;
            // A planted shoe rocks about its heel at strike, then about the toe
            // on push-off. These two contact points stay still on the pavement.
            const double Strike=11.+3.*Habit, Push=17.+4.*Habit;
            if (Swinging)
            {
                const double Away=C.Interval==0 ? 0. : -Push;
                const double Arrive=C.Interval==Steps ? 0. : Strike;
                Pitch=Away+(Arrive-Away)*C.Swing-5.*C.Lift;
                Y+=Sign*1.4*C.Lift;
            }
            else
            {
                if (C.Interval>0) Pitch+=Strike*(1.-Smooth(C.U/.26));
                if (C.Interval<Steps) Pitch-=Push*Smooth((C.U-.65)/.35);
            }
        }
        const double A=Pitch*Pi/180., Pivot=Pitch>=0. ? Heel : Toe;
        X+=Pivot*(1.-std::cos(A))-AnkleHeight*std::sin(A);
        Z+=AnkleHeight*std::cos(A)-Pivot*std::sin(A);
        F.Shoes[I]={X,Y,Z,Yaw,Pitch};
        const double SwingAngle=Turning ? Side*Sign*C.Lift*5. : std::clamp(X/StepLength,-.65,.65)*(35.+9.*Habit);
        F.ArmPitch[I]=-SwingAngle+(Sign==LookSide ? 3.2 : -2.1)*Settle;
        F.ElbowFlex[I]=13.+10.*Habit+.38*F.ArmPitch[I]+(Sign==LookSide ? 3.8 : 0.)*Glance;

        // Lower the pelvis only as much as required by both ankle targets.
        // This keeps the feet attached even at the longest late-swing reach.
        const double DY=Y-(F.HipSway+Sign*9.3);
        constexpr double Reach=ThighLength+ShinLength-.28;
        F.HipHeight=std::min(F.HipHeight,Z+std::sqrt(std::max(0.,Reach*Reach-X*X-DY*DY)));
    }
    F.TorsoYaw=Turning ? TurnSign*5.5*std::sin(Pi*Progress/4.) :
                         .13*(F.ArmPitch[0]-F.ArmPitch[1]);
    F.TorsoYaw+=LookSide*(18.+7.*Manner)*Glance;
    return F;
}
}

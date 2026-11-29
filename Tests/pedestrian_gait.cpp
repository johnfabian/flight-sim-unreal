#include "../Source/Aeronaut/PedestrianGait.h"
#include <cassert>
#include <fstream>
#include <iomanip>
#include <iostream>

using namespace PedestrianGait;

struct Point { double X,Y,Z; };

static Point ContactPoint(const Frame& F,int Side,double Length,double Scale,double Pivot)
{
    const auto& Foot=F.Shoes[Side];
    const double Pitch=Foot.Pitch*Pi/180., ToeYaw=Foot.Yaw*Pi/180., Yaw=F.Yaw*Pi/180.;
    const double RockedX=Pivot*std::cos(Pitch)+AnkleHeight*std::sin(Pitch);
    const double X=Foot.X+RockedX*std::cos(ToeYaw);
    const double Y=Foot.Y+RockedX*std::sin(ToeYaw);
    return {F.Fraction*Length+Scale*(X*std::cos(Yaw)-Y*std::sin(Yaw)),
            Scale*(X*std::sin(Yaw)+Y*std::cos(Yaw)),
            Scale*(Foot.Z+Pivot*std::sin(Pitch)-AnkleHeight*std::cos(Pitch))};
}

struct Stats
{
    int Samples=0, Routes=0, Planted=0, TurningContacts=0, PausingRoutes=0;
    double Drift=0., Penetration=0., Reach=0., PeakYawRate=0., LongestPause=0., PeakGlance=0.;
};

static void CheckRoute(double Length,double Speed,double Scale,double Phase,Stats& S)
{
    constexpr double Dt=1./120.;
    // Cover a complete outward and return pass plus both endpoint turns.
    const int Samples=static_cast<int>(std::ceil((2.*Length/Speed+9.)/Dt));
    Frame Previous=Sample(0,Length,Speed,Scale,Phase);
    int Turns=0;
    double MaxLift=0.,HighPitch=0.,LowPitch=0.,MaxSway=0.,Stopped=0.,MaxStop=0.,Glance=0.;
    bool LookedOut=false,LookedBack=false;
    for (int I=1; I<=Samples; ++I)
    {
        const Frame F=Sample(I*Dt,Length,Speed,Scale,Phase);
        assert(std::isfinite(F.HipHeight) && F.Fraction>=0. && F.Fraction<=1.);
        assert(std::abs(F.Fraction-Previous.Fraction)*Length<=Dt*Speed+1e-7);
        const double Change=std::abs(std::remainder(F.Yaw-Previous.Yaw,360.));
        S.PeakYawRate=std::max(S.PeakYawRate,Change/Dt);
        assert(Change<190.*Dt);
        assert(std::abs(F.TorsoYaw-Previous.TorsoYaw)<100.*Dt);
        assert(std::abs(F.TorsoRoll-Previous.TorsoRoll)<65.*Dt);
        const bool Stationary=(F.Fraction==0. || F.Fraction==1.) && F.Fraction==Previous.Fraction && Change<1e-9;
        Stopped=Stationary ? Stopped+Dt : 0.;
        MaxStop=std::max(Stopped,MaxStop);
        if (Stationary)
        {
            // Both feet stay flat and motionless as the person changes weight.
            for (const Foot& Shoe : F.Shoes)
                assert(std::abs(Shoe.Pitch)+std::abs(Shoe.Z-AnkleHeight)<1e-6);
            if (std::abs(F.TorsoYaw)>12.)
            {
                assert(std::abs(F.HipSway)>1. && F.HipHeight<88.);
                if (F.Fraction==1.) LookedOut=true; else LookedBack=true;
            }
            Glance=std::max(Glance,std::abs(F.TorsoYaw));
            const Frame Frozen=Sample(I*Dt,Length,Speed,Scale,Phase);
            assert(Frozen.HipSway==F.HipSway && Frozen.TorsoYaw==F.TorsoYaw && Frozen.Fraction==F.Fraction);
        }
        bool Planted=false;
        for (int Side=0; Side<2; ++Side)
        {
            const auto& Foot=F.Shoes[Side];
            const double DY=Foot.Y-(F.HipSway+(Side?9.3:-9.3));
            const double Reach=std::sqrt(Foot.X*Foot.X+DY*DY+std::pow(Foot.Z-F.HipHeight,2));
            S.Reach=std::max(S.Reach,Reach);
            assert(Reach<=ThighLength+ShinLength-.27 && Reach>std::abs(ThighLength-ShinLength));
            double Lift=1e4;
            for (double Pivot : {Heel,Toe})
            {
                const Point Now=ContactPoint(F,Side,Length,Scale,Pivot);
                const Point Last=ContactPoint(Previous,Side,Length,Scale,Pivot);
                S.Penetration=std::max(S.Penetration,-Now.Z);
                assert(Now.Z>=-1e-6);
                Lift=std::min(Lift,Now.Z);
                if (Now.Z<1e-7 && Last.Z<1e-7)
                {
                    const double Drift=std::hypot(Now.X-Last.X,Now.Y-Last.Y);
                    S.Drift=std::max(S.Drift,Drift);
                    assert(Drift<.001); // under a hundredth of a millimetre
                    if (Change>0.) ++S.TurningContacts;
                    ++S.Planted;
                }
            }
            Planted=Planted || Lift<1e-7;
            MaxLift=std::max(MaxLift,Lift);
            HighPitch=std::max(HighPitch,Foot.Pitch);
            LowPitch=std::min(LowPitch,Foot.Pitch);
        }
        assert(Planted);
        MaxSway=std::max(MaxSway,std::abs(F.HipSway));
        if (Change>0.) ++Turns;
        Previous=F;
        ++S.Samples;
    }
    assert(Turns>150 && MaxLift>5.*Scale && HighPitch>10 && LowPitch<-16 && MaxSway>2.);
    if (MaxStop>.25)
    {
        assert(MaxStop>1.5 && MaxStop<=2.81 && Glance>=17.99 && Glance<=25.01);
        assert(LookedOut!=LookedBack);
        S.LongestPause=std::max(S.LongestPause,MaxStop);
        S.PeakGlance=std::max(S.PeakGlance,Glance);
        ++S.PausingRoutes;
    }
    else assert(!LookedOut && !LookedBack);
    ++S.Routes;
}

int main(int argc,char** argv)
{
    Stats S;
    if (argc==2)
    {
        // Optional rows: route length (cm), speed (cm/s), height scale, phase.
        std::ifstream Routes(argv[1]);
        assert(Routes);
        double Length,Speed,Scale,Phase;
        while (Routes>>Length>>Speed>>Scale>>Phase) CheckRoute(Length,Speed,Scale,Phase,S);
    }
    else
    {
        for (double Scale : {.94,1.,1.065})
            for (double Speed : {99.,120.,142.})
                for (double Phase : {0.,.387,.99}) CheckRoute(1267.,Speed,Scale,Phase,S);
    }
    assert(S.Routes && S.TurningContacts && S.PausingRoutes>0 && 2*S.PausingRoutes<S.Routes);
    std::cout<<std::setprecision(8)<<"PASS "<<S.Routes<<" routes, "<<S.Samples
             <<" gait samples, "<<S.Planted<<" ground contacts (including "<<S.TurningContacts
             <<" turning), peak planted drift "<<S.Drift<<" cm, sole penetration "
             <<S.Penetration<<" cm, longest hip-ankle reach "<<S.Reach
             <<" cm, peak body turning speed "<<S.PeakYawRate<<" deg/s, "<<S.PausingRoutes
             <<" walkers glanced at one endpoint, longest observed pause "<<S.LongestPause
             <<" s, peak upper-body glance "<<S.PeakGlance<<" degrees\n";
}

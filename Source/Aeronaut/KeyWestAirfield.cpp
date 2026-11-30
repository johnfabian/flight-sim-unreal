#include "KeyWestAirfield.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"

namespace {
double SegmentDistanceSquared(FVector2D P, FVector2D A, FVector2D B) {
    const FVector2D AB=B-A;
    const double T=FVector2D::DotProduct(P-A,AB)/FMath::Max(AB.SizeSquared(),1.e-10);
    return FVector2D::DistSquared(P,A+AB*FMath::Clamp(T,0.,1.));
}
bool Contains(const TArray<FVector2D>& Ring,FVector2D P) {
    bool Inside=false;
    for(int32 I=0,J=Ring.Num()-1; I<Ring.Num(); J=I++) {
        const FVector2D A=Ring[I], B=Ring[J];
        if((A.Y>P.Y)!=(B.Y>P.Y) && P.X<(B.X-A.X)*(P.Y-A.Y)/(B.Y-A.Y)+A.X) Inside=!Inside;
    }
    return Inside;
}
}

AKeyWestAirfield::AKeyWestAirfield() {
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Airfield")));
}

AirportFlight::Airfield AKeyWestAirfield::GetRunway() const {
    return {{WestThreshold.Y,ElevationMeters,-WestThreshold.X},
            {EastThreshold.Y,ElevationMeters,-EastThreshold.X},RunwayWidthMeters};
}

AirportFlight::Surface AKeyWestAirfield::SurfaceAt(const FlightSim::Vec& Position) const {
    using AirportFlight::Surface;
    const FVector2D P(-Position.z,Position.x);
    const FVector2D Axis=EastThreshold-WestThreshold;
    const double Along=FVector2D::DotProduct(P-WestThreshold,Axis);
    if(Along>=0 && Along<=Axis.SizeSquared() &&
       SegmentDistanceSquared(P,WestThreshold,EastThreshold)<=FMath::Square(double(RunwayWidthMeters)*.5)) return Surface::Runway;
    for(const auto& Apron:Aprons) if(Contains(Apron.Points,P)) return Surface::Apron;
    for(const auto& Taxiway:Taxiways) {
        for(int32 I=1; I<Taxiway.Points.Num(); ++I) {
            const auto A=Taxiway.Points[I-1], B=Taxiway.Points[I];
            // Blender's buffered polylines have round joins and flat end caps.
            if((I==1 && FVector2D::DotProduct(P-A,B-A)<0.) ||
               (I==Taxiway.Points.Num()-1 && FVector2D::DotProduct(P-B,B-A)>0.)) continue;
            if(SegmentDistanceSquared(P,A,B)<=FMath::Square(Taxiway.WidthMeters*.5)) return Surface::Taxiway;
        }
    }
    return Surface::Outside;
}

double AKeyWestAirfield::DistanceToStand(const FlightSim::Vec& Position) const {
    return FVector2D::Distance(ParkingStand,FVector2D(-Position.z,Position.x));
}

void AKeyWestAirfield::UpdateWheelContact(const FlightSim::State& Aircraft) {
    if(!PavementActor) return;
    const double Clearance=Aircraft.position.y-ElevationMeters-AirportFlight::GearHeight(Aircraft.pitch,Aircraft.roll);
    const float Strength=1.f-FMath::SmoothStep(0.f,2.5f,float(Clearance));
    if(Strength==0.f && !bHadWheelContact) return;
    PavementActor->GetStaticMeshComponent()->SetCustomPrimitiveDataVector4f(0,FVector4f(
        float(-Aircraft.position.z),float(Aircraft.position.x),float(-Aircraft.heading),Strength));
    bHadWheelContact=Strength>0.f;
}

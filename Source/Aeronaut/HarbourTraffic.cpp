#include "HarbourTraffic.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ProceduralMeshComponent.h"

AHarbourTraffic::AHarbourTraffic() {
    PrimaryActorTick.bCanEverTick = true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("RouteOrigin")));
    Hull = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Vessel"));
    Hull->SetupAttachment(RootComponent);
    Hull->SetMobility(EComponentMobility::Movable);
    Hull->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Wake = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("SurfaceFoam"));
    Wake->SetupAttachment(RootComponent);
    Wake->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Wake->SetCastShadow(false);
}

void AHarbourTraffic::Route(double Distance,FVector& P,FVector& T) const {
    const double H = FMath::Max(1.f,StraightHalfLength);
    const double R = FMath::Max(1.f,TurnRadius);
    const double Arc = UE_PI*R;
    const double Lap = 4*H+2*Arc;
    double D = FMath::Fmod(Distance,Lap);
    if (D<0) D += Lap;
    if (D<2*H) {
        P=FVector(-H+D,-R,0); T=FVector::ForwardVector;
    } else if (D<2*H+Arc) {
        const double A=(D-2*H)/R;
        P=FVector(H+R*FMath::Sin(A),-R*FMath::Cos(A),0);
        T=FVector(FMath::Cos(A),FMath::Sin(A),0);
    } else if (D<4*H+Arc) {
        P=FVector(H-(D-2*H-Arc),R,0); T=-FVector::ForwardVector;
    } else {
        const double A=(D-4*H-Arc)/R;
        P=FVector(-H-R*FMath::Sin(A),R*FMath::Cos(A),0);
        T=FVector(-FMath::Cos(A),-FMath::Sin(A),0);
    }
}

void AHarbourTraffic::PreviewPose() {
    Age=0;
    UpdatePose();
}

void AHarbourTraffic::BeginPlay() {
    Super::BeginPlay();
    Evidence=FParse::Param(FCommandLine::Get(),TEXT("AeronautSelfTest")) ||
             FParse::Param(FCommandLine::Get(),TEXT("WaterfrontEvidence"));
    PreviewPose();
}

void AHarbourTraffic::Tick(float Dt) {
    Super::Tick(Dt);
    Age+=Dt;
    UpdatePose();
}

void AHarbourTraffic::UpdatePose() {
    const double D=InitialDistance+Speed*Age;
    FVector P=FVector::ZeroVector, T=FVector::ForwardVector;
    if (Underway) Route(D,P,T);
    const double Phase=Age*1.18+WavePhase;
    const double Roll=(Underway?1.0:1.6)*FMath::Sin(Phase);
    Hull->SetRelativeLocationAndRotation(P+FVector(0,0,4.0*FMath::Sin(Phase*.73)),
        FRotator(.48*FMath::Sin(Phase*.9),T.Rotation().Yaw,Roll));
    const int32 Bucket=FMath::FloorToInt(Age/10.0);
    if (Evidence && Bucket!=LastSample && Bucket<=3) {
        LastSample=Bucket;
        UE_LOG(LogTemp,Display,TEXT("WATERFRONT_VESSEL %s underway=%d t=%.2f xyz=%s roll=%.2f"),
            *GetName(),int32(Underway),Age,*Hull->GetComponentLocation().ToString(),Roll);
    }
    if (!Underway) return;

    // Follow the hull's actual past positions so the V bends around the turns.
    constexpr int32 Rows=13;
    const float WakeLength=FMath::Clamp(Speed*7.f,1300.f,3800.f);
    TArray<FVector> Verts;
    TArray<FVector2D> UVs;
    Verts.Reserve(2*Rows); UVs.Reserve(2*Rows);
    for (int32 I=0; I<Rows; ++I) {
        const float S=float(I)/(Rows-1);
        FVector Center,Dir;
        Route(D-HullLength*.40-WakeLength*S,Center,Dir);
        const FVector HalfWidth=FVector(-Dir.Y,Dir.X,0)*(Beam*.46+WakeLength*S*.22);
        Center.Z=10;
        Verts.Add(Center-HalfWidth); Verts.Add(Center+HalfWidth);
        UVs.Add(FVector2D(0,S)); UVs.Add(FVector2D(1,S));
    }
    if (Wake->GetNumSections()==0) {
        TArray<int32> Indices;
        for (int32 I=0; I<Rows-1; ++I) {
            const int32 K=2*I;
            Indices.Append({K,K+1,K+2,K+1,K+3,K+2});
        }
        Wake->CreateMeshSection_LinearColor(0,Verts,Indices,{},UVs,{}, {},false);
    } else {
        Wake->UpdateMeshSection_LinearColor(0,Verts,{},UVs,{}, {});
    }
}

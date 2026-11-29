#include "OldTownPedestrians.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

AOldTownPedestrians::AOldTownPedestrians()
{
    PrimaryActorTick.bCanEverTick = true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Street")));
    auto Part = [this](FName Name)
    {
        auto* Component = CreateDefaultSubobject<UInstancedStaticMeshComponent>(Name);
        Component->SetupAttachment(RootComponent);
        Component->SetMobility(EComponentMobility::Movable);
        Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Component->SetCanEverAffectNavigation(false);
        Component->SetCullDistances(48000, 65000);
        return Component;
    };
    Body=Part(TEXT("BodyMesh")); Arm=Part(TEXT("ArmMesh")); Forearm=Part(TEXT("ForearmMesh"));
    Thigh=Part(TEXT("ThighMesh")); Shin=Part(TEXT("ShinMesh")); Shoe=Part(TEXT("ShoeMesh"));
}

void AOldTownPedestrians::PreviewPose(float Seconds)
{
    for (auto& Part : Poses) Part.Reset();
    for (const auto& Walk : Walks)
    {
        const FVector Route = Walk.End-Walk.Start;
        const double Length = Route.Size2D();
        if (Length<1 || Walk.Speed<=0 || Walk.HeightScale<=0) continue;
        const double Travel = Length/Walk.Speed;
        constexpr double Turn = 1.25;
        const double Leg = Travel+Turn;
        const double Clock = FMath::Fmod(FMath::Max(0.,Seconds+Walk.Phase*2.*Leg),2.*Leg);
        const bool Returning = Clock>=Leg;
        const double Time = Returning ? Clock-Leg : Clock;
        const double Progress = FMath::Min(1.,Time/Travel);
        const double TurnAlpha = FMath::SmoothStep(0.,Turn,Time-Travel);
        const FVector Ground = Walk.Start+Route*(Returning ? 1.-Progress : Progress);
        const double Yaw = Route.Rotation().Yaw+(Returning ? 180. : 0.)+180.*TurnAlpha;
        const FQuat Facing = FRotator(0,Yaw,0).Quaternion();
        const double Scale = Walk.HeightScale;
        const double Blend = FMath::Clamp(FMath::Min(Time,Travel-Time)/.23,0.,1.);
        // The planted ankle moves backward at ground speed for half of each stride.
        const double Stride = 118.*Scale;
        const double Cycle = FMath::Fmod(Progress*Length/Stride,1.);
        const double Hip = 84.+1.4*Blend*FMath::Square(FMath::Sin(Cycle*UE_TWO_PI));
        auto Pose = [&](int32 Part, FVector P, double Pitch)
        {
            Poses[Part].Emplace(Facing*FRotator(Pitch,0,0).Quaternion(),Ground+Facing.RotateVector(P*Scale),FVector(Scale));
        };
        Pose(0,FVector(0,0,Hip),0.);
        for (int32 Side=0; Side<2; ++Side)
        {
            const double Sign = Side ? 1. : -1.;
            const double Step = FMath::Fmod(Cycle+Side*.5,1.);
            const bool Swing = Step>=.5;
            const double U = Swing ? 2.*Step-1. : 2.*Step;
            const double Extent = Stride/(4.*Scale);
            const double X = Blend*Extent*(Swing ? -1.+2.*FMath::SmoothStep(0.,1.,U) : 1.-2.*U);
            const double Lift = Swing ? 9.*Blend*FMath::Sin(U*UE_PI) : 0.;
            const double Drop = Hip-7.4-Lift;
            constexpr double Upper = 42., Lower = 40.;
            const double Reach = FMath::Clamp(FMath::Sqrt(X*X+Drop*Drop),1.,Upper+Lower-.001);
            const double Angle = FMath::Atan2(X,Drop)+FMath::Acos(FMath::Clamp((Reach*Reach+Upper*Upper-Lower*Lower)/(2.*Reach*Upper),-1.,1.));
            const FVector Knee(Upper*FMath::Sin(Angle),Sign*9.3,Hip-Upper*FMath::Cos(Angle));
            const double ShinAngle = FMath::RadiansToDegrees(FMath::Atan2(X-Knee.X,Knee.Z-7.4-Lift));
            // Unreal's positive pitch rotates a downward-facing limb toward +X.
            Pose(3,FVector(0,Sign*9.3,Hip),FMath::RadiansToDegrees(Angle));
            Pose(4,Knee,ShinAngle);
            Pose(5,FVector(X,Sign*9.3,7.4+Lift),0.);
            const double ArmAngle = -19.*Blend*FMath::Cos(Step*UE_TWO_PI);
            const double ArmRad = FMath::DegreesToRadians(ArmAngle);
            const FVector Shoulder(0,Sign*20.2,Hip+46.);
            Pose(1,Shoulder,ArmAngle);
            Pose(2,Shoulder+FVector(29.*FMath::Sin(ArmRad),0,-29.*FMath::Cos(ArmRad)),ArmAngle+16.);
        }
    }
    UInstancedStaticMeshComponent* Parts[] = {Body,Arm,Forearm,Thigh,Shin,Shoe};
    for (int32 I=0; I<UE_ARRAY_COUNT(Parts); ++I)
    {
        auto* Part=Parts[I];
        if (Part->GetInstanceCount()!=Poses[I].Num())
        {
            Part->ClearInstances();
            Part->AddInstances(Poses[I],false,false,false);
        }
        else if (!Poses[I].IsEmpty())
        {
            Part->BatchUpdateInstancesTransforms(0,Poses[I],false,true,false);
        }
    }
}

void AOldTownPedestrians::BeginPlay()
{
    Super::BeginPlay();
    for (const auto& Walk : Walks)
    {
        CrowdBounds += Walk.Start;
        CrowdBounds += Walk.End;
    }
    PreviewPose(0);
    bVerify = FParse::Param(FCommandLine::Get(),TEXT("AeronautBenchmark")) && !Poses[0].IsEmpty();
    if (bVerify) FirstPosition = Poses[0][0].GetLocation();
}

void AOldTownPedestrians::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    Elapsed += DeltaSeconds;
    if (CrowdBounds.IsValid && !bVerify)
    {
        if (const APlayerController* Player=GetWorld()->GetFirstPlayerController(); Player && Player->PlayerCameraManager)
        {
            const FVector Eye=GetActorTransform().InverseTransformPosition(Player->PlayerCameraManager->GetCameraLocation());
            if (CrowdBounds.ComputeSquaredDistanceToPoint(Eye)>FMath::Square(66000.)) return;
        }
    }
    PreviewPose(Elapsed);
    if (bVerify && Elapsed>=3.f && !Poses[0].IsEmpty())
    {
        UE_LOG(LogTemp,Display,TEXT("OLDTOWN_WALKERS count=%d first_travel_cm=%.1f"),Walks.Num(),
               FVector::Distance(FirstPosition,Poses[0][0].GetLocation()));
        bVerify=false;
    }
}

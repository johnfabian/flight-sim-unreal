#include "OldTownPedestrians.h"
#include "PedestrianGait.h"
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
        const double Scale = Walk.HeightScale;
        const auto Gait = PedestrianGait::Sample(Seconds,Length,Walk.Speed,Scale,Walk.Phase);
        const FVector Ground = Walk.Start+Route*Gait.Fraction;
        const FQuat Facing = FRotator(0,Route.Rotation().Yaw+Gait.Yaw,0).Quaternion();
        auto Pose = [&](int32 Part, const FVector& Position, const FQuat& Rotation)
        {
            Poses[Part].Emplace(Facing*Rotation,Ground+Facing.RotateVector(Position*Scale),FVector(Scale));
        };
        const FVector Pelvis(0,Gait.HipSway,Gait.HipHeight);
        const FQuat Torso = FRotator(Gait.TorsoPitch,Gait.TorsoYaw,Gait.TorsoRoll).Quaternion();
        Pose(0,Pelvis,Torso);
        for (int32 Side=0; Side<2; ++Side)
        {
            const double Sign = Side ? 1. : -1.;
            const auto& Foot = Gait.Shoes[Side];
            const FVector Ankle(Foot.X,Foot.Y,Foot.Z);
            const FVector Hip = Pelvis+FVector(0,Sign*9.3,0);
            constexpr double Upper=PedestrianGait::ThighLength, Lower=PedestrianGait::ShinLength;
            const FVector Target = Ankle-Hip;
            const double Reach = Target.Size();
            const FVector Axis = Target/Reach;
            const double Along = (Reach*Reach+Upper*Upper-Lower*Lower)/(2.*Reach);
            const FVector Bend = FVector::VectorPlaneProject(FVector::ForwardVector,Axis).GetSafeNormal();
            const FVector Knee = Hip+Axis*Along+Bend*FMath::Sqrt(FMath::Max(0.,Upper*Upper-Along*Along));
            // Each mesh is authored along -Z. Preserve its lateral axis while
            // aiming at the joint, including the side shift of the planted leg.
            Pose(3,Hip,FRotationMatrix::MakeFromZY(Hip-Knee,FVector::RightVector).ToQuat());
            Pose(4,Knee,FRotationMatrix::MakeFromZY(Knee-Ankle,FVector::RightVector).ToQuat());
            Pose(5,Ankle,FRotator(Foot.Pitch,Foot.Yaw,0).Quaternion());

            const FVector Shoulder = Pelvis+Torso.RotateVector(FVector(0,Sign*20.2,46.));
            const FQuat ArmRotation = Torso*FRotator(Gait.ArmPitch[Side],0,Sign*2.3).Quaternion();
            const FVector Elbow = Shoulder+ArmRotation.RotateVector(FVector(0,0,-29.));
            Pose(1,Shoulder,ArmRotation);
            Pose(2,Elbow,ArmRotation*FRotator(Gait.ElbowFlex[Side],0,0).Quaternion());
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

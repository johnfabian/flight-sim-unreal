#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "OldTownPedestrians.generated.h"

class UInstancedStaticMeshComponent;

USTRUCT(BlueprintType)
struct FOldTownWalk
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere) FVector Start = FVector::ZeroVector;
    UPROPERTY(EditAnywhere) FVector End = FVector::ZeroVector;
    UPROPERTY(EditAnywhere) float Speed = 120;
    UPROPERTY(EditAnywhere) float Phase = 0;
    UPROPERTY(EditAnywhere) float HeightScale = 1;
};

/** A street crowd sharing one outfit, rendered in six instanced draws. */
UCLASS()
class AERONAUT_API AOldTownPedestrians : public AActor
{
    GENERATED_BODY()
public:
    AOldTownPedestrians();
    UPROPERTY(EditAnywhere) TArray<FOldTownWalk> Walks;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Body;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Arm;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Forearm;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Thigh;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Shin;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Shoe;
    UFUNCTION(BlueprintCallable,Category="Old Town") void PreviewPose(float Seconds);
    virtual void Tick(float DeltaSeconds) override;
protected:
    virtual void BeginPlay() override;
private:
    TArray<FTransform> Poses[6];
    float Elapsed = 0;
    bool bVerify = false;
    FVector FirstPosition = FVector::ZeroVector;
    FBox CrowdBounds = FBox(ForceInit);
};

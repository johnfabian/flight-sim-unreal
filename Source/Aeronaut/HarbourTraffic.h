#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HarbourTraffic.generated.h"

class UProceduralMeshComponent;
class UStaticMeshComponent;

/** One decorative vessel. Distances are centimetres in its local harbour frame. */
UCLASS()
class AERONAUT_API AHarbourTraffic : public AActor {
    GENERATED_BODY()
public:
    AHarbourTraffic();
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Harbour") UStaticMeshComponent* Hull;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Harbour") UProceduralMeshComponent* Wake;
    UPROPERTY(EditAnywhere, Category="Harbour") bool Underway = true;
    UPROPERTY(EditAnywhere, Category="Harbour") float StraightHalfLength = 6000;
    UPROPERTY(EditAnywhere, Category="Harbour") float TurnRadius = 2800;
    UPROPERTY(EditAnywhere, Category="Harbour") float Speed = 350;
    UPROPERTY(EditAnywhere, Category="Harbour") float InitialDistance = 0;
    UPROPERTY(EditAnywhere, Category="Harbour") float HullLength = 950;
    UPROPERTY(EditAnywhere, Category="Harbour") float Beam = 330;
    UPROPERTY(EditAnywhere, Category="Harbour") float WavePhase = 0;
    UFUNCTION(BlueprintCallable, Category="Harbour") void PreviewPose();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
private:
    double Age = 0;
    bool Evidence = false;
    int32 LastSample = -1;
    void Route(double Distance,FVector& Position,FVector& Forward) const;
    void UpdatePose();
};

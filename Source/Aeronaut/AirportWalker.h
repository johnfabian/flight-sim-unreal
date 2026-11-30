#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AirportWalker.generated.h"

class AFlightPawn;
class UBoxComponent;
class UCameraComponent;

UCLASS()
class AERONAUT_API AAirportWalker : public ACharacter
{
    GENERATED_BODY()
public:
    AAirportWalker();
    static bool TryExit(AFlightPawn& Aircraft);
    bool TryBoard();
    UFUNCTION(BlueprintPure, Category="Aeronaut|Airport") bool CanBoard() const;
    UFUNCTION(BlueprintPure, Category="Aeronaut|Airport") float DistanceToAircraftMeters() const;
    AFlightPawn* GetParkedAircraft() const { return ParkedAircraft; }
    bool IsWalkPaused() const { return bWalkPaused; }
    bool IsHelpShown() const { return bHelpShown; }
    virtual void Tick(float DeltaSeconds) override;
    virtual void PawnClientRestart() override;
protected:
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
private:
    UPROPERTY(VisibleAnywhere, Category="Aeronaut|Airport") TObjectPtr<UCameraComponent> WalkingCamera;
    UPROPERTY(Transient) TObjectPtr<AFlightPawn> ParkedAircraft;
    UPROPERTY(Transient) TArray<TObjectPtr<UBoxComponent>> ParkedCollision;
    bool bAwaitInteractRelease = true;
    bool bWalkPaused = false;
    bool bHelpShown = false;
    double PreferredExitSide = -1.;

    void AddParkedCollision();
    void RemoveParkedCollision();
    bool ReturnToDoor();
    void SetWalkPaused(bool bPause);
};

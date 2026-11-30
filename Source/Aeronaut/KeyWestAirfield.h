#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AirportFlightModel.h"
#include "KeyWestAirfield.generated.h"
class AStaticMeshActor;

// Geographical metres from the scenery origin, X north and Y east.
USTRUCT(BlueprintType)
struct FAirportPavementPath {
    GENERATED_BODY()
    UPROPERTY(EditAnywhere, Category="Airfield") TArray<FVector2D> Points;
    UPROPERTY(EditAnywhere, Category="Airfield") float WidthMeters=12.f;
};

UCLASS()
class AERONAUT_API AKeyWestAirfield : public AActor {
    GENERATED_BODY()
public:
    AKeyWestAirfield();
    UPROPERTY(EditAnywhere, Category="Airfield") FVector2D WestThreshold=FVector2D(-990.9498,327.7138);
    UPROPERTY(EditAnywhere, Category="Airfield") FVector2D EastThreshold=FVector2D(-975.4757,1790.9384);
    UPROPERTY(EditAnywhere, Category="Airfield") float RunwayWidthMeters=30.5f;
    UPROPERTY(EditAnywhere, Category="Airfield") float ElevationMeters=2.14f;
    UPROPERTY(EditAnywhere, Category="Airfield") FVector2D ParkingStand=FVector2D(-1173,1390);
    UPROPERTY(EditAnywhere, Category="Airfield") TArray<FAirportPavementPath> Taxiways;
    UPROPERTY(EditAnywhere, Category="Airfield") TArray<FAirportPavementPath> Aprons;
    UPROPERTY(EditAnywhere, Category="Airfield") TObjectPtr<AStaticMeshActor> PavementActor;
    AirportFlight::Airfield GetRunway() const;
    AirportFlight::Surface SurfaceAt(const FlightSim::Vec& Position) const;
    double DistanceToStand(const FlightSim::Vec& Position) const;
    void UpdateWheelContact(const FlightSim::State& Aircraft);
private:
    bool bHadWheelContact=false;
};

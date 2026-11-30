#include "AirportWalker.h"
#include "FlightGame.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
    constexpr float CapsuleRadius = 34.f;
    constexpr float CapsuleHalfHeight = 88.f;
    constexpr float BoardingRange = 260.f;

    FVector DoorLocation(const AFlightPawn& Plane, const double Side)
    {
        // Sandpiper cabin doors sit between x=-0.47 and 0.92 m, alongside the front seats.
        return Plane.GetActorTransform().TransformPosition(FVector(25., Side * 58., 0.));
    }

    bool FindExit(const AFlightPawn& Plane, const AActor* Walker, double& Side, FVector& Out)
    {
        UWorld* World = Plane.GetWorld();
        FCollisionQueryParams Query(SCENE_QUERY_STAT(AirportExit), false, &Plane);
        if (Walker) Query.AddIgnoredActor(Walker);
        for (const double TrySide : {Side, -Side})
        {
            const FVector Door = DoorLocation(Plane, TrySide);
            const FVector Step = Door + Plane.GetActorRightVector() * (TrySide * 164.);
            FHitResult Floor;
            if (!World->LineTraceSingleByChannel(Floor, Step + FVector(0, 0, 40), Step - FVector(0, 0, 220), ECC_Pawn, Query)
                || Floor.ImpactNormal.Z < .72 || FMath::Abs(Floor.ImpactPoint.Z -
                    (Plane.GetActorLocation().Z - 100. * AirportFlight::GearHeight(Plane.Flight.pitch, Plane.Flight.roll))) > 75.)
                continue;
            const FVector Position = Floor.ImpactPoint + FVector(0, 0, CapsuleHalfHeight + 3.f);
            if (World->LineTraceTestByChannel(Door, Step, ECC_Pawn, Query)
                || World->OverlapBlockingTestByChannel(Position, FQuat::Identity, ECC_Pawn,
                    FCollisionShape::MakeCapsule(CapsuleRadius, CapsuleHalfHeight), Query))
                continue;
            Out = Position;
            Side = TrySide;
            return true;
        }
        return false;
    }
}

AAirportWalker::AAirportWalker()
{
    PrimaryActorTick.bCanEverTick = true;
    GetCapsuleComponent()->InitCapsuleSize(CapsuleRadius, CapsuleHalfHeight);
    bUseControllerRotationYaw = true;
    BaseEyeHeight = 76.f;
    WalkingCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("WalkingCamera"));
    WalkingCamera->SetupAttachment(GetCapsuleComponent());
    WalkingCamera->SetRelativeLocation(FVector(0, 0, BaseEyeHeight));
    WalkingCamera->bUsePawnControlRotation = true;
    WalkingCamera->FieldOfView = 84.f;
    UCharacterMovementComponent* Movement = GetCharacterMovement();
    Movement->MaxWalkSpeed = 320.f;
    Movement->MaxAcceleration = 1100.f;
    Movement->BrakingDecelerationWalking = 1450.f;
    Movement->MaxStepHeight = 32.f;
    Movement->bCanWalkOffLedges = false;
    Movement->bEnablePhysicsInteraction = false;
}

bool AAirportWalker::TryExit(AFlightPawn& Aircraft)
{
    APlayerController* Controller = Cast<APlayerController>(Aircraft.GetController());
    if (!Controller || Controller->GetPawn() != &Aircraft || Aircraft.AirportBoardFrame == GFrameCounter
        || !Aircraft.Airfield || !AirportFlight::CanPark(Aircraft.Flight, Aircraft.Gear))
        return false;
    FVector Position;
    double Side = -1.;
    if (!FindExit(Aircraft, nullptr, Side, Position)) return false;

    const FRotator Facing(0, Aircraft.GetActorRotation().Yaw, 0);
    FActorSpawnParameters Spawn;
    Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::DontSpawnIfColliding;
    auto* Walker = Aircraft.GetWorld()->SpawnActor<AAirportWalker>(StaticClass(), Position, Facing, Spawn);
    if (!Walker) return false;
    Walker->PreferredExitSide = Side;
    Walker->ParkedAircraft = &Aircraft;
    if (const auto* AircraftCamera = Aircraft.FindComponentByClass<UCameraComponent>())
    {
        Walker->WalkingCamera->PostProcessSettings = AircraftCamera->PostProcessSettings;
        Walker->WalkingCamera->PostProcessBlendWeight = AircraftCamera->PostProcessBlendWeight;
    }
    Walker->AddParkedCollision();
    Controller->Possess(Walker);
    if (Controller->GetPawn() != Walker)
    {
        Walker->Destroy();
        return false;
    }
    Controller->SetControlRotation(Facing);
    Controller->SetViewTarget(Walker);
    if (Controller->PlayerCameraManager) Controller->PlayerCameraManager->SetGameCameraCutThisFrame();
    Aircraft.Flight.speed = 0.;
    Aircraft.Flight.throttle = 0.;
    return true;
}

void AAirportWalker::PawnClientRestart()
{
    Super::PawnClientRestart();
    if (auto* Player = Cast<APlayerController>(GetController()))
    {
        Player->SetInputMode(FInputModeGameOnly());
        Player->bShowMouseCursor = false;
    }
}

void AAirportWalker::AddParkedCollision()
{
    // These simple volumes follow the parked FBX. Flight uses its separate sweep model.
    auto AddBox = [this](const FVector& Position, const FVector& Extent)
    {
        auto* Box = NewObject<UBoxComponent>(ParkedAircraft);
        Box->SetupAttachment(ParkedAircraft->GetRootComponent());
        Box->SetRelativeLocation(Position);
        Box->InitBoxExtent(Extent);
        Box->SetCanEverAffectNavigation(false);
        Box->SetGenerateOverlapEvents(false);
        Box->CanCharacterStepUpOn = ECB_No;
        Box->SetCollisionObjectType(ECC_WorldDynamic);
        Box->SetCollisionResponseToAllChannels(ECR_Ignore);
        Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
        Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Box->RegisterComponent();
        ParkedCollision.Add(Box);
    };
    AddBox(FVector(42, 0, 14), FVector(176, 55, 71));
    AddBox(FVector(-241, 0, 44), FVector(111, 25, 37));
    for (float Side : {-1.f, 1.f})
    {
        AddBox(FVector(-11, Side * 114, -108), FVector(27, 10, 27));
        AddBox(FVector(0, Side * 302, 125), FVector(72, 239, 9));
    }
}

void AAirportWalker::RemoveParkedCollision()
{
    for (UBoxComponent* Box : ParkedCollision)
        if (IsValid(Box)) Box->DestroyComponent();
    ParkedCollision.Reset();
}

void AAirportWalker::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    RemoveParkedCollision();
    Super::EndPlay(EndPlayReason);
}

float AAirportWalker::DistanceToAircraftMeters() const
{
    if (!IsValid(ParkedAircraft)) return 0.f;
    const FVector Position = GetActorLocation();
    return FMath::Min(FVector::Dist(Position, DoorLocation(*ParkedAircraft, -1)),
        FVector::Dist(Position, DoorLocation(*ParkedAircraft, 1))) * .01f;
}

bool AAirportWalker::CanBoard() const
{
    if (bWalkPaused || !IsValid(ParkedAircraft) || ParkedAircraft->ShowHelp || !GetCharacterMovement()->IsMovingOnGround()) return false;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(AirportBoard), false, this);
    Query.AddIgnoredActor(ParkedAircraft);
    const FVector Position = GetActorLocation();
    // Check the door on this side of the fuselage. A wall between the pilot and door blocks boarding.
    const double Side = ParkedAircraft->GetActorTransform().InverseTransformPosition(Position).Y >= 0 ? 1. : -1.;
    const FVector Door = DoorLocation(*ParkedAircraft, Side);
    return FVector::DistSquared(Position, Door) <= FMath::Square(BoardingRange)
        && !GetWorld()->LineTraceTestByChannel(Position, Door, ECC_Pawn, Query);
}

bool AAirportWalker::TryBoard()
{
    auto* Player = Cast<APlayerController>(GetController());
    if (!Player || !CanBoard()) return false;
    RemoveParkedCollision();
    Player->Possess(ParkedAircraft);
    if (Player->GetPawn() != ParkedAircraft)
    {
        AddParkedCollision();
        return false;
    }
    ParkedAircraft->AirportBoardFrame = GFrameCounter;
    Player->SetControlRotation(FRotator(0, ParkedAircraft->GetActorRotation().Yaw, 0));
    Player->SetViewTarget(ParkedAircraft);
    if (Player->PlayerCameraManager) Player->PlayerCameraManager->SetGameCameraCutThisFrame();
    Destroy();
    return true;
}

bool AAirportWalker::ReturnToDoor()
{
    FVector Position;
    if (!IsValid(ParkedAircraft) || !FindExit(*ParkedAircraft, this, PreferredExitSide, Position)) return false;
    GetCharacterMovement()->StopMovementImmediately();
    SetActorLocation(Position, false, nullptr, ETeleportType::TeleportPhysics);
    GetController()->SetControlRotation(FRotator(0, ParkedAircraft->GetActorRotation().Yaw, 0));
    return true;
}

void AAirportWalker::SetWalkPaused(bool bPause)
{
    bWalkPaused = bPause;
    GetCharacterMovement()->StopMovementImmediately();
    if (bPause) GetCharacterMovement()->DisableMovement();
    else GetCharacterMovement()->SetMovementMode(MOVE_Walking);
}

void AAirportWalker::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    auto* Player = Cast<APlayerController>(GetController());
    if (!Player || !IsValid(ParkedAircraft)) return;
    if (ParkedAircraft->HandleControlsScreen(*Player, true))
    {
        ConsumeMovementInputVector();
        GetCharacterMovement()->StopMovementImmediately();
        return;
    }
    auto Press = [Player](FKey Key) { return Player->WasInputKeyJustPressed(Key); };
    auto Down = [Player](FKey Key) { return Player->IsInputKeyDown(Key); };
    auto Axis = [Player](FKey Key) { return Player->GetInputAnalogKeyState(Key); };

    if (Press(EKeys::F2)) ParkedAircraft->ShowHUD = !ParkedAircraft->ShowHUD;
    if (Press(EKeys::P) || Press(EKeys::Escape) || Press(EKeys::Gamepad_Special_Right)) SetWalkPaused(!bWalkPaused);
    else if (bWalkPaused && (Press(EKeys::Enter) || Press(EKeys::Gamepad_FaceButton_Bottom))) SetWalkPaused(false);
    static const bool bBackground = FParse::Param(FCommandLine::Get(), TEXT("unattended"))
        || FParse::Param(FCommandLine::Get(), TEXT("AeronautBenchmark"))
        || FParse::Param(FCommandLine::Get(), TEXT("AeronautStreaming"));
    if (!bBackground && !FApp::HasFocus() && !bWalkPaused) SetWalkPaused(true);

    const bool bInteractPressed = Press(EKeys::F) || Press(EKeys::Gamepad_FaceButton_Left);
    if (!bInteractPressed && !Down(EKeys::F) && !Down(EKeys::Gamepad_FaceButton_Left)) bAwaitInteractRelease = false;
    if (bWalkPaused) return;
    if (!bAwaitInteractRelease && bInteractPressed && TryBoard()) return;
    if (Press(EKeys::R) || Press(EKeys::Gamepad_Special_Left)
        || GetActorLocation().Z < ParkedAircraft->GetActorLocation().Z - 345.)
    {
        ReturnToDoor();
        return;
    }

    float MouseX, MouseY;
    Player->GetInputMouseDelta(MouseX, MouseY);
    const float LookSeconds = FMath::Min(DeltaSeconds, .1f);
    FRotator Look = Player->GetControlRotation().GetNormalized();
    // GetInputMouseDelta already applies Unreal's mouse sensitivity (0.07 by default).
    Look.Yaw = FRotator::NormalizeAxis(Look.Yaw + MouseX * 2. + Axis(EKeys::Gamepad_RightX) * 110. * LookSeconds);
    Look.Pitch = FMath::Clamp(Look.Pitch + MouseY * 2. + Axis(EKeys::Gamepad_RightY) * 85. * LookSeconds, -80., 80.);
    Look.Roll = 0.;
    Player->SetControlRotation(Look);

    const FVector2D Input(Axis(EKeys::Gamepad_LeftY) + Down(EKeys::W) - Down(EKeys::S),
        Axis(EKeys::Gamepad_LeftX) + Down(EKeys::D) - Down(EKeys::A));
    const FVector2D Move = Input.GetClampedToMaxSize(1.);
    const FRotationMatrix Heading(FRotator(0., Look.Yaw, 0.));
    AddMovementInput(Heading.GetUnitAxis(EAxis::X), Move.X);
    AddMovementInput(Heading.GetUnitAxis(EAxis::Y), Move.Y);
}

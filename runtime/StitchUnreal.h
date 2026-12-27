// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "CoreMinimal.h"
#include "ProceduralMeshComponent.h"
#include "KismetProceduralMeshLibrary.h"
#include "stitch.hpp"

// Own one instance in a ticking actor. Pass a movable ProceduralMeshComponent.
struct FStitchCloth {
    stitch::Cloth Solver;
    TArray<FVector> Positions,Normals;
    TArray<FProcMeshTangent> Tangents;
    TArray<int32> Indices;
    bool Load(const FString& Path,UProceduralMeshComponent* Target){
        if(!Target || !Solver.read(TCHAR_TO_UTF8(*Path)))return false;
        Indices.Reset();
        for(int i:Solver.indices)Indices.Add(i);
        Positions.SetNum(Solver.p.size());
        Update(Target,0,0,true);
        return true;
    }
    void Update(UProceduralMeshComponent* Target,float Seconds,float Zip,bool Init=false){
        if(!Target || Solver.p.empty())return;
        Solver.zip=Zip;
        Solver.advance(Seconds);
        for(int32 i=0;i<Positions.Num();++i){
            auto p=Solver.p[i];
            Positions[i]=FVector(p.z,p.x,p.y)*100.;
        }
        TArray<FVector2D> UV;
        TArray<FColor> Colors;
        UKismetProceduralMeshLibrary::CalculateTangentsForMesh(Positions,Indices,UV,Normals,Tangents);
        if(Init)Target->CreateMeshSection(0,Positions,Indices,Normals,UV,Colors,Tangents,false);
        else Target->UpdateMeshSection(0,Positions,Normals,UV,Colors,Tangents);
    }
};

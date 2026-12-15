# Las 9 funciones Julia que estaban definidas dos veces (functions.jl y un J4XCL-*.jl) tienen ahora una sola
# definicion y devuelven lo mismo que antes (salidas capturadas del arbol e14844f en data/nombres/julia_antes.json).
# Ejecutar con la sysimage de NEVEN:
#   julia -J C:\NEVEN\neven_julia.dll src\tests\test_duplicados_julia.jl
using Test
include(joinpath(@__DIR__, "data", "nombres", "julia_harness.jl"))

lib = joinpath(@__DIR__, "..", "libreria", "JULIA")
const DUPLICADAS = ["JC_Transformar", "Transformar", "JC_Utilidades", "JML_Clustering", "JML_Estadistica",
                    "JM_Calculo", "JM_EDO", "JO_Optimizar", "KNN"]

@testset "una sola definicion por funcion" begin
    for n in DUPLICADAS
        defs = String[]
        for f in readdir(lib)
            endswith(f, ".jl") || continue
            for l in eachline(joinpath(lib, f); keep = false)
                if match(Regex("^function\\s+" * n * "\\("), l) !== nothing ||
                   match(Regex("^" * n * "\\(a\\.\\.\\.\\)\\s*="), l) !== nothing ||
                   match(Regex("^@neven_alias\\s+" * n * "\\s"), l) !== nothing
                    push!(defs, f)
                end
            end
        end
        @test length(defs) == 1
    end
end

@testset "JML_Clasificacion y Clasificacion ya no existen" begin
    cargar_carpeta(lib)
    @test !isdefined(Main, :JML_Clasificacion)
    @test !isdefined(Main, :Clasificacion)
    @test !isdefined(Main, :PROC_CLASIFICACION)
end
@testset "mismas salidas que antes" begin
    cargar_carpeta(lib)
    antes = leer_json(joinpath(@__DIR__, "data", "nombres", "julia_antes.json"))
    # JML_Clasificacion se elimino (depuracion-2, decision del autor): sus casos salen de la comparacion
    filter!(kv -> !startswith(kv.first, "JML_Clasificacion:"), antes)
    @test !isempty(antes)
    ahora = codificar(capturar())
    @test sort(collect(keys(ahora))) == sort(collect(keys(antes)))
    for (k, v) in antes
        @test get(ahora, k, nothing) == v
    end
end

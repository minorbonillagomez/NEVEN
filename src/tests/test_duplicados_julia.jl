# Las 9 funciones Julia que estaban definidas dos veces (functions.jl y un J4XCL-*.jl) tienen ahora una sola
# definicion y devuelven lo mismo que antes (salidas capturadas del arbol e14844f en data/nombres/julia_antes.json).
# Ejecutar con la sysimage de NEVEN:
#   julia src\tests\test_duplicados_julia.jl   (anteponer -J C:\NEVEN\neven_julia.dll solo si esa imagen opcional existe)
using Test
include(joinpath(@__DIR__, "data", "nombres", "julia_harness.jl"))

lib = joinpath(@__DIR__, "..", "libreria", "JULIA")
const DUPLICADAS = ["JC_Transformar", "Transformar", "JC_Utilidades", "Utilidades", "JC_Archivos", "Archivos", "JML_Clasificacion", "Clasificacion", "JML_Clustering", "JML_Estadistica",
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

@testset "JML_Clasificacion y Clasificacion siguen invocables por nombre (registradas con macro type 0, fuera del Asistente)" begin
    cargar_carpeta(lib)
    @test isdefined(Main, :JML_Clasificacion)
    @test Clasificacion(_X, _Y, 3, 0) == JML_Clasificacion(_X, _Y, 3, 0)
end
@testset "mismas salidas que antes" begin
    cargar_carpeta(lib)
    antes = leer_json(joinpath(@__DIR__, "data", "nombres", "julia_antes.json"))
    @test !isempty(antes)
    ahora = codificar(capturar())
    @test sort(collect(keys(ahora))) == sort(collect(keys(antes)))
    for (k, v) in antes
        @test get(ahora, k, nothing) == v
    end
end

# ListFunctions de Julia (asistente de funciones de Excel): nombres de parametros y descripcion limpia.
# Ejecutar desde src, con la sysimage de NEVEN:
#   julia -J C:\NEVEN\neven_julia.dll tests/test_listfunctions_jl.jl
# Sale con 1 si algo falla.
using Test
home = mktempdir()
ENV["NEVEN_HOME"] = home
lib = joinpath(@__DIR__, "..", "libreria", "JULIA")
include(joinpath(@__DIR__, "..", "startup", "startup.jl"))
for f in ("functions.jl", "J4XCL-0-Contrato.jl", "J4XCL-AD-ACP.jl", "J4XCL-ML-Avanzado.jl", "J4XCL-OP-Optimizacion.jl")
    @test NEVEN.ReadScriptFile(joinpath(lib, f)) == true
end
# funciones de prueba: defaults, sin argumentos y con docstring largo
"""
    Dummy0()
Sin argumentos.
"""
function Dummy0() 1 end
"""
    DummyLargo(a)
$(repeat("texto largo ", 40))
"""
DummyLargo(a, b=2) = a + b
SinDoc(x, y=1, z=2) = x
const LISTA = NEVEN.ListFunctions()
entrada(n) = only(filter(e -> e[1] == n, LISTA))
@testset "ListFunctions" begin
    @test all(e -> e isa Vector{String} && length(e) >= 3 && e[3] == "Julia", LISTA)
    @test !any(e -> startswith(e[1], "_"), LISTA)
    acp = entrada("ACP")
    @test acp[4:end] == ["SetDatosX", "SetDatosY", "Escala", "Categorica", "Filtro", "TipoOutput", "SetDatosPredecir"]
    @test startswith(acp[2], "Analisis de Componentes Principales")
    @test !occursin("```", acp[2]) && !occursin('\n', acp[2])
    knn = entrada("KNN")
    @test knn[4:end] == ["SetDatosX", "SetDatosY", "K", "TipoOutput"]
    @test !occursin("```", knn[2])
    opt = entrada("Optimizar")      # funcion real (el alias es JO_Optimizar)
    @test opt[4:end] == ["Matriz", "Vector", "Parametro", "MaxIter", "TipoOutput"]
    @test startswith(opt[2], "Optimizaci")
    @test entrada("Dummy0")[4:end] == String[]
    @test entrada("Dummy0")[2] == "Sin argumentos."
    @test entrada("SinDoc")[4:end] == ["x", "y", "z"]
    @test entrada("SinDoc")[2] == ""
    largo = entrada("DummyLargo")
    @test largo[4:end] == ["a", "b"]
    @test length(largo[2]) <= 253 && endswith(largo[2], "...")
    @test all(e -> length(e[2]) <= 253 && !occursin("```", e[2]) && !occursin('\n', e[2]), LISTA)
end

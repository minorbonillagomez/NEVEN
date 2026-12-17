# ListFunctions de Julia (asistente de funciones de Excel): nombres de parametros y descripcion limpia.
# Ejecutar desde src, con la sysimage de NEVEN:
#   julia tests/test_listfunctions_jl.jl   (anteponer -J C:\NEVEN\neven_julia.dll solo si esa imagen opcional existe)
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
"""
    ConArgs(datos, k=2)
Funcion con ayuda por argumento.

# Arguments
- `datos`: Rango con encabezado en la fila 1
- `k`: Numero de grupos (2:Default)
"""
ConArgs(datos, k=2) = datos
@neven_alias AliasConArgs ConArgs
OtroAlias(a...) = ConArgs(a...)
const LISTA = NEVEN.ListFunctions()
entrada(n) = only(filter(e -> e[1] == n, LISTA))
nombres_arg(e) = [first(split(a, '\x1f')) for a in e[4:end]]
@testset "ListFunctions" begin
    @test all(e -> e isa Vector{String} && length(e) >= 3 && e[3] == "Julia", LISTA)
    @test !any(e -> startswith(e[1], "_"), LISTA)
    # las macros (p. ej. @neven_alias) no son funciones de Excel
    @test !any(e -> startswith(e[1], "@"), LISTA)
    @test isempty(filter(e -> e[1] == "@neven_alias", LISTA))
    acp = entrada("ACP")
    @test nombres_arg(acp) == ["SetDatosX", "SetDatosY", "Escala", "Categorica", "Filtro", "TipoOutput", "SetDatosPredecir"]
    @test startswith(acp[2], "An\u00e1lisis de Componentes Principales")
    @test !occursin("```", acp[2]) && !occursin('\n', acp[2])
    @test occursin("num\u00e9ricas", acp[2]) && any(a -> occursin("num\u00e9ricos", a), acp[4:end])
    knn = entrada("KNN")
    @test nombres_arg(knn) == ["SetDatosX", "SetDatosY", "K", "TipoOutput"]
    @test !occursin("```", knn[2])
    opt = entrada("Optimizar")      # funcion real (el alias es JO_Optimizar)
    @test nombres_arg(opt) == ["Matriz", "Vector", "Tasa", "MaxIter", "TipoOutput"]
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
@testset "ListFunctions: ayuda por argumento y alias" begin
    c = entrada("ConArgs")
    @test c[4:end] == ["datos\x1fRango con encabezado en la fila 1", "k\x1fNumero de grupos (2:Default)"]
    @test startswith(c[2], "Funcion con ayuda por argumento")
    # un alias hereda nombres, descripcion y ayuda del destino y no muestra 'a'
    al = entrada("AliasConArgs")
    @test al[2:end] == [c[2]; c[3:end]] || (al[2] == c[2] && al[4:end] == c[4:end])
    @test !("a" in al[4:end])
    # alias de una linea sin macro (otros archivos J4XCL): se detecta por su cuerpo
    ot = entrada("OtroAlias")
    @test ot[4:end] == c[4:end] && ot[2] == c[2]
    @test entrada("JML_KNN")[4:end] == entrada("KNN")[4:end]
    @test entrada("Regresion")[4:end] == entrada("RegresionLineal")[4:end]
    # compatibilidad: una funcion sin bloque Arguments entrega solo nombres, sin \x1f
    @test !any(occursin('\x1f', s) for s in entrada("SinDoc"))
    # una funcion visible con bloque Arguments (FEAT-005) entrega ayuda para cada argumento
    @test all(occursin('\x1f', s) for s in entrada("ACP")[4:end])
end
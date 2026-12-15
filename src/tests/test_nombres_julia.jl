# Nombres nuevos de las funciones Julia (FEAT-003): el nombre nuevo es la funcion y el anterior es un alias que
# devuelve lo mismo. Ejecutar con la sysimage de NEVEN:
#   julia -J C:\NEVEN\neven_julia.dll src\tests\test_nombres_julia.jl
using Test
include(joinpath(@__DIR__, "data", "nombres", "julia_harness.jl"))
lib = joinpath(@__DIR__, "..", "libreria", "JULIA")
cargar_carpeta(lib)
# (alias anterior, nombre nuevo, argumentos sin TipoOutput, TipoOutput posibles, argumentos finales)
const PARES = [
    ("JML_Clustering", "KMedias", () -> (_X, 2, 12345), 0:6),
    ("Clustering", "KMedias", () -> (_X, 2, 12345), 0:6),
    ("JML_Estadistica", "Descriptiva", () -> (_X, _Y), 0:8),
    ("Estadistica", "Descriptiva", () -> (_X, _Y), 0:8),
    ("JML_Regresion", "RegresionLineal", () -> (_X, _Y, 0), 0:5),
    ("Regresion", "RegresionLineal", () -> (_X, _Y, 0), 0:5),
    ("JML_KNN", "KNN", () -> (_X, _Y, 3), 0:5),
    ("JM_Cholesky", "Cholesky", () -> (_A,), 0:4),
    ("JM_EDO", "EDO", () -> (_V, _W, 0.1), 0:4),
    ("EDO", "EDO", () -> (_V, _W, 0.1), 0:4),
    ("JO_Optimizar", "Optimizar", () -> (_A, _B, 0.01, 200), 0:7),
    ("Optimizar", "Optimizar", () -> (_A, _B, 0.01, 200), 0:7),
]
llamar(n, args, t) = Base.invokelatest(getfield(Main, Symbol(n)), args..., t)
@testset "alias == nombre nuevo (isequal)" begin
    for (viejo, nuevo, args, tos) in PARES
        @test isdefined(Main, Symbol(viejo)) && isdefined(Main, Symbol(nuevo))
        for t in tos
            a = try llamar(viejo, args(), t) catch e; "ERROR:" * string(typeof(e)) end
            b = try llamar(nuevo, args(), t) catch e; "ERROR:" * string(typeof(e)) end
            @test isequal(a, b)
        end
    end
end
@testset "nombre nuevo == salida de antes (julia_antes.json)" begin
    antes = leer_json(joinpath(@__DIR__, "data", "nombres", "julia_antes.json"))
    nuevos = Dict(
        "JML_Clustering:X,2,12345,\$t" => t -> KMedias(_X, 2, 12345, t),
        "JML_Estadistica:X,Y,\$t" => t -> Descriptiva(_X, _Y, t),
        "JM_EDO:V,W,0.1,\$t" => t -> EDO(_V, _W, 0.1, t),
        "JO_Optimizar:A,B,0.01,200,\$t" => t -> Optimizar(_A, _B, 0.01, 200, t))
    for (plantilla, f) in nuevos, t in 0:9
        clave = replace(plantilla, "\$t" => string(t))
        r = try string(Base.invokelatest(f, t)) catch e; "ERROR:" * string(typeof(e)) end
        @test haskey(antes, _esc(clave))  || haskey(antes, clave)
        @test get(codificar([clave => r]), _esc(clave), nothing) == get(antes, clave, get(antes, _esc(clave), nothing))
    end
    # KNN: la unica implementacion es la de J4XCL-ML-Avanzado.jl
    @test KNN(_X, _Y, 3, 1) isa Any
    for t in 0:9
        clave = "KNN:X,Y,3,$t"
        r = try string(Base.invokelatest(KNN, _X, _Y, 3, t)) catch e; "ERROR:" * string(typeof(e)) end
        @test codificar([clave => r])[_esc(clave)] == antes[clave]
    end
end
@testset "una sola definicion de KNN" begin
    defs = String[]
    for f in readdir(lib)
        endswith(f, ".jl") || continue
        for l in eachline(joinpath(lib, f))
            match(r"^function\s+KNN\(", l) !== nothing && push!(defs, f)
            match(r"^(JML_)?KNN\(a\.\.\.\)\s*=", l) !== nothing && f != "functions.jl" && push!(defs, f)
        end
    end
    @test defs == ["J4XCL-ML-Avanzado.jl"]
end
@testset "ListFunctions devuelve las categorias" begin
    lista = NEVEN.ListFunctions()
    cat(n) = only(filter(e -> e[1] == n, lista))[3]
    CATEGORIAS = Set(["An\u00e1lisis de datos", "Regresi\u00f3n", "Series de tiempo", "\u00c1lgebra lineal",
        "C\u00e1lculo num\u00e9rico", "Ecuaciones diferenciales", "Optimizaci\u00f3n", "Aprendizaje autom\u00e1tico",
        "Manejo de datos", "Gr\u00e1ficos y mapas", "Probabilidad y simulaci\u00f3n", "Miner\u00eda de texto",
        "Sistema y utilidades", "Ejemplos"])
    @test cat("KMedias") == "An\u00e1lisis de datos"
    @test cat("JML_Clustering") == cat("KMedias")
    @test cat("Descriptiva") == "An\u00e1lisis de datos"
    @test cat("RegresionLineal") == "Regresi\u00f3n"
    @test cat("Regresion") == cat("RegresionLineal")
    @test cat("KNN") == "Aprendizaje autom\u00e1tico"
    @test cat("Cholesky") == "\u00c1lgebra lineal"
    @test cat("JM_Cholesky") == cat("Cholesky")
    @test cat("EDO") == "Ecuaciones diferenciales"
    @test cat("Optimizar") == "Optimizaci\u00f3n"
    @test cat("Instalar") == "Sistema y utilidades"
    @test cat("InteresCompuesto") == "Ejemplos"
    @test all(v -> v in CATEGORIAS, values(_neven_categorias))
    @test cat("Cholesky") != "Julia"
end
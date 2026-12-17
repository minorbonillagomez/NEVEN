# Nombres nuevos de las funciones Julia (FEAT-003): el nombre nuevo es la funcion y el anterior es un alias que
# devuelve lo mismo. Ejecutar con la sysimage de NEVEN:
#   julia src\tests\test_nombres_julia.jl   (anteponer -J C:\NEVEN\neven_julia.dll solo si esa imagen opcional existe)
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
@testset "Transformar es la funcion real y JC_Transformar su alias" begin
    @test isequal(Transformar(_D, 1, 1.0, 2), JC_Transformar(_D, 1, 1.0, 2))
    @test any(l -> occursin(r"^function\s+Transformar\(", l), eachline(joinpath(lib, "J4XCL-CN-Conectividad.jl")))
    @test any(l -> occursin(r"^@neven_alias\s+JC_Transformar\s+Transformar\b", l), eachline(joinpath(lib, "functions.jl")))
end
@testset "JM_Calculo y Calculo delegan en Derivada, Integral, Raices, Interpolacion y Taylor (8 TipoOutput)" begin
    col(n, v) = vcat(Any[n], Any[x for x in v])   # rango de Excel: encabezado en la fila 1
    xs = [1.0, 2.0, 3.0, 4.0, 5.0]; ys = xs .^ 2
    X = col("x", xs); Y = col("y", ys)
    casos = [
        (1, (xs, ys, 0.0),                  () -> Derivada(X, Y, 0, 0, nothing, 1)),
        (2, (xs, ys, 0.0),                  () -> Integral(X, Y, 0, 0, nothing, 1)),
        (3, (xs, ys, 0.0),                  () -> Integral(X, Y, 0, 0, nothing, 2)),
        (4, ([0.0, 1.0], [-1.0, 1.0], 1e-4), () -> Raices(col("x", [0.0, 1.0]), col("f", [-1.0, 1.0]), 0, 0, nothing, 1, nothing, 1e-4)),
        (5, ([1.0], [2.0, 4.0], 0.0),       () -> Raices(col("x", [1.0]), col("f", [2.0, 4.0]), 0, 0, nothing, 2)),
        (6, (xs, ys, 2.5),                  () -> Interpolacion(X, Y, 0, 0, nothing, 1, nothing, 2.5)),
        (7, (xs, ys, 2.5),                  () -> Interpolacion(X, Y, 0, 0, nothing, 2, nothing, 2.5)),
        (8, ([0.0], [1.0, 1.0, 0.5], 1.0),  () -> Taylor(col("a", [0.0]), col("c", [1.0, 1.0, 0.5]), 0, 0, nothing, 1, nothing, 1.0)),
    ]
    for (t, args, nuevo) in casos
        viejo = JM_Calculo(args..., t)
        @test isequal(viejo, nuevo())
        @test isequal(Calculo(args..., t), viejo)
    end
    @test Integral(X, Y, 0, 0, nothing, 1) == 42.0
    @test Interpolacion(X, Y, 0, 0, nothing, 2, nothing, 2.5) == 6.25
    @test Taylor(col("a", [0.0]), col("c", [1.0, 1.0, 0.5]), 0, 0, nothing, 1, nothing, 1.0) == 2.5
    # TipoOutput 0 (por defecto) lista las salidas de cada funcion
    for f in (Derivada, Integral, Raices, Interpolacion, Taylor)
        @test f() isa Vector{String} && !isempty(f())
        @test f(X, Y) == f()
    end
    @test length(Integral()) == 2 && length(Raices()) == 2 && length(Interpolacion()) == 2
    # errores de entrada con el formato del contrato
    @test startswith(Integral(X, Y, 0, 0, nothing, 3), "#NEVEN! J.Integral:")
    @test startswith(Derivada(xs, ys, 0, 0, nothing, 1), "#NEVEN! J.Derivada:")   # sin encabezado
    @test startswith(Derivada(X, nothing, 0, 0, nothing, 1), "#NEVEN! J.Derivada:")
    @test startswith(Interpolacion(X, Y, 0, 0, nothing, 1, nothing, "a"), "#NEVEN! J.Interpolacion:")
    # JM_Calculo conserva su firma y sus salidas de ayuda y de error
    @test JM_Calculo(xs, ys, 0, 0) == PROC_CALCULO
    @test isequal(JM_Calculo(xs, ys, 0, 9), "TipoOutput no v\u00e1lido. Use 0 para ver procedimientos disponibles.")
    @test JM_Calculo(xs, nothing, 0, 1) == "Error: VectorY (valores f(x)) es requerido"
end
@testset "ListFunctions incluye las funciones de calculo y Clasificacion (el XLL la registra con macro type 0)" begin
    nombres = Set(e[1] for e in NEVEN.ListFunctions())
    for n in ("Derivada", "Integral", "Raices", "Interpolacion", "Taylor", "JM_Calculo", "Calculo", "Transformar", "JC_Transformar")
        @test n in nombres
    end
    @test "Clasificacion" in nombres
    @test "JML_Clasificacion" in nombres
    cat(n) = only(filter(e -> e[1] == n, NEVEN.ListFunctions()))[3]
    for n in ("Derivada", "Integral", "Raices", "Interpolacion", "Taylor")
        @test cat(n) == cat("JM_Calculo")
    end
    @test cat("Transformar") == cat("JC_Transformar")
end
@testset "Archivos y Utilidades son las funciones; JC_Archivos y JC_Utilidades son alias con la misma salida" begin
    @test isdefined(Main, :Archivos) && isdefined(Main, :JC_Archivos) && isdefined(Main, :Utilidades) && isdefined(Main, :JC_Utilidades)
    tmp = tempname() * ".csv"
    try
        Base.invokelatest(Archivos, tmp, [1.0 2.0; 3.0 4.0], ",", 2)
        for t in (0, 1, 3, 4)
            a = try llamar("JC_Archivos", (tmp, nothing, ","), t) catch e; "ERROR:" * string(typeof(e)) end
            b = try llamar("Archivos", (tmp, nothing, ","), t) catch e; "ERROR:" * string(typeof(e)) end
            @test isequal(a, b)
        end
        @test Base.invokelatest(Archivos, tmp, nothing, ",", 1) == [1.0 2.0; 3.0 4.0]
    finally
        rm(tmp; force = true)
    end
    # TipoOutput 1 (fecha y hora), 3 y 4 (aleatorios) cambian entre llamadas: se comparan los demas
    for (args, t) in (((0, 0, 0), 0), ((1, 10, 2), 2), (([1.0, 2.0, 1.0], [1.0, 2.0, 2.0], 0), 5), ((1.2345, 2, 0), 7))
        a = try llamar("JC_Utilidades", args, t) catch e; "ERROR:" * string(typeof(e)) end
        b = try llamar("Utilidades", args, t) catch e; "ERROR:" * string(typeof(e)) end
        @test isequal(a, b)
    end
    @test Base.invokelatest(Utilidades, 1, 5, 2, 2) == [1.0, 3.0, 5.0]
end
@testset "ListFunctions: Archivos y Utilidades una sola vez, JC_* heredan la ayuda y la categoria" begin
    lf = NEVEN.ListFunctions()
    ent(n) = only(filter(e -> e[1] == n, lf))
    @test count(e -> e[1] == "Utilidades", lf) == 1 && count(e -> e[1] == "Archivos", lf) == 1
    for (viejo, nuevo) in (("JC_Archivos", "Archivos"), ("JC_Utilidades", "Utilidades"))
        @test ent(viejo)[3] == ent(nuevo)[3] == "Manejo de datos"
        @test ent(viejo)[2] == ent(nuevo)[2]
        @test ent(viejo)[4:end] == ent(nuevo)[4:end]
        @test length(ent(nuevo)[2]) <= 255
    end
    @test [split(a, '\x1f')[1] for a in ent("Archivos")[4:end]] == ["Ruta", "Datos", "Delimitador", "TipoOutput"]
    @test [split(a, '\x1f')[1] for a in ent("Utilidades")[4:end]] == ["Dato1", "Dato2", "Dato3", "TipoOutput"]
end
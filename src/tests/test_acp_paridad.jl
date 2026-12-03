# Paridad de J.ACP con R.ACP: compara contra los valores de referencia de tests/data/acp (generados por R con tests/acp_golden.R).
# Sin Excel ni sysimage. Ejecutar:  julia src/tests/test_acp_paridad.jl
using Test, Statistics
const _LIB = joinpath(@__DIR__, "..", "libreria", "JULIA")
const _DAT = joinpath(@__DIR__, "data", "acp")
# Sustituto de _ml_html_report (vive en J4XCL-ML-Avanzado.jl): evita escribir en C:/NEVEN en las pruebas
const _INFORME = Ref{Any}(nothing)
_ml_html_report(args...) = (_INFORME[] = args; "ruta-informe")
include(joinpath(_LIB, "J4XCL-0-Contrato.jl"))
include(joinpath(_LIB, "J4XCL-Visor.jl"))
include(joinpath(_LIB, "J4XCL-AD-ACP.jl"))
const TOL = 1e-8
function leer_csv(f)
    filas = Vector{Vector{String}}()
    txt = read(joinpath(_DAT, f), String)
    i = 1; n = lastindex(txt)
    fila = String[]; cel = IOBuffer(); entre = false
    while i <= n
        c = txt[i]
        if entre
            if c == '"'
                if i < n && txt[nextind(txt, i)] == '"'
                    write(cel, '"'); i = nextind(txt, i)
                else
                    entre = false
                end
            else
                write(cel, c)
            end
        elseif c == '"'
            entre = true
        elseif c == ','
            push!(fila, String(take!(cel)))
        elseif c == '\n'
            push!(fila, String(take!(cel))); push!(filas, fila); fila = String[]
        elseif c != '\r'
            write(cel, c)
        end
        i = nextind(txt, i)
    end
    return filas
end
function rango(f)
    m = leer_csv(f)
    R = Matrix{Any}(undef, length(m), length(m[1]))
    for (i, fila) in enumerate(m), (j, c) in enumerate(fila)
        R[i, j] = i == 1 ? c : parse(Float64, c)
    end
    return R
end
function comparar(obt, esp)
    size(obt) == (length(esp), length(esp[1])) || return "dimensiones $(size(obt)) vs $((length(esp), length(esp[1])))"
    for i in 1:length(esp), j in 1:length(esp[1])
        o = obt[i, j]; e = esp[i][j]; ne = tryparse(Float64, e)
        if ne !== nothing && o isa Real
            abs(o - ne) <= TOL || return "celda [$i,$j]: $o vs $e"
        elseif string(o) != e
            return "celda [$i,$j]: '$o' vs '$e'"
        end
    end
    return nothing
end
const MAN = leer_csv("casos.csv")[2:end]
const XS = Dict("iris" => rango("iris.csv"), "sint" => rango("sint.csv"))
@testset "J.ACP reproduce los valores de referencia de R" begin
    for c in MAN
        d, _, esc, fil, pred, sal, arch = c
        Fl = fil == "1" ? rango(d * "_filtro.csv") : nothing
        Nw = pred == "1" ? rango(d * "_nuevo.csv") : nothing
        r = ACP(XS[d], nothing, parse(Float64, esc), 0.0, Fl, parse(Float64, sal), Nw)
        @test !(r isa AbstractString) || (println(r); false)
        r isa AbstractString || @test comparar(r, leer_csv(arch)) === nothing
    end
end
@testset "ayuda, argumentos omitidos y firma" begin
    ayuda = leer_csv("ayuda_t0.csv")
    @test ACP() == String[a[1] for a in ayuda]
    @test length(ACP(nothing, nothing, 0.0, 0.0, nothing, 0.0)) == 14
    @test ACP(nothing, nothing, nothing, nothing, nothing, nothing, nothing) == ACP()
    @test comparar(ACP(XS["iris"], nothing, nothing, nothing, nothing, 1.0), leer_csv("iris_esc0_t1.csv")) === nothing
    @test comparar(ACP(XS["iris"], missing, missing, missing, missing, 1.0, missing), leer_csv("iris_esc0_t1.csv")) === nothing
    m = first(filter(m -> m.nargs == 8, collect(methods(ACP))))
    @test String.(Base.method_argnames(m))[2:end] == ["SetDatosX", "SetDatosY", "Escala", "Categorica", "Filtro", "TipoOutput", "SetDatosPredecir"]
end
@testset "propiedades" begin
    X = XS["iris"]
    cos2 = ACP(X, nothing, 0.0, 0.0, nothing, 6.0)
    @test all(abs.(sum(Float64.(cos2[2:end, :]), dims=2) .- 1) .< 1e-12)
    contrib = ACP(X, nothing, 0.0, 0.0, nothing, 7.0)
    @test all(abs.(sum(Float64.(contrib[2:end, :]), dims=1) .- 100) .< 1e-9)
    @test ACP(X, nothing, 0.0, 0.0, nothing, 11.0)[2:end, :] == ACP(X, nothing, 0.0, 0.0, nothing, 5.0)[2:end, :]
end
@testset "errores de entrada (D5)" begin
    X = XS["iris"]
    e(args...) = ACP(args...)
    @test e(X, nothing, 0.0, 0.0, nothing, 17.0) == "#NEVEN! J.ACP: TipoOutput 17 no existe; use 0 para ver las salidas"
    @test e(X, nothing, 0.0, 0.0, nothing, -1.0) == "#NEVEN! J.ACP: TipoOutput -1 no existe; use 0 para ver las salidas"
    @test e(X, nothing, 0.0, 0.0, nothing, 99.0) == "#NEVEN! J.ACP: TipoOutput 99 no existe; use 0 para ver las salidas"
    @test e(X, nothing, 0.0, 0.0, nothing, 1.5) == "#NEVEN! J.ACP: TipoOutput debe ser un numero entero"
    @test e(X, nothing, 2.0, 0.0, nothing, 1.0) == "#NEVEN! J.ACP: Escala debe ser 0 o 1"
    @test e(X, nothing, 0.0, 3.0, nothing, 1.0) == "#NEVEN! J.ACP: Categorica debe estar entre 0 y 2"
    @test e(nothing, nothing, 0.0, 0.0, nothing, 1.0) == "#NEVEN! J.ACP: SetDatosX es obligatorio"
    @test e(X[2:end, :], nothing, 0.0, 0.0, nothing, 1.0) == "#NEVEN! J.ACP: SetDatosX debe incluir el encabezado en la primera fila (D4)"
    @test e(X[1:1, :], nothing, 0.0, 0.0, nothing, 1.0) == "#NEVEN! J.ACP: SetDatosX debe incluir el encabezado en la primera fila (D4) y al menos una fila de datos"
    @test e(5.0, nothing, 0.0, 0.0, nothing, 1.0) == "#NEVEN! J.ACP: SetDatosX debe ser un rango de celdas con el encabezado en la primera fila (D4)"
    Xt = copy(X); Xt[3, 2] = "abc"
    @test e(Xt, nothing, 0.0, 0.0, nothing, 1.0) == "#NEVEN! J.ACP: Categorica aun no esta disponible en J.ACP; use solo columnas numericas"
    Xv = copy(X); Xv[4, 3] = nothing
    @test e(Xv, nothing, 0.0, 0.0, nothing, 1.0) == "#NEVEN! J.ACP: SetDatosX fila 4, variable 'Petal.Length': valor no numerico"
    Xn = copy(X); Xn[5, 1] = NaN
    @test occursin("valor no numerico", e(Xn, nothing, 0.0, 0.0, nothing, 1.0))
    @test e(X, nothing, 0.0, 0.0, X[1:10, 1:1], 1.0) == "#NEVEN! J.ACP: Filtro debe tener la misma cantidad de filas que SetDatosX (con encabezado)"
    @test e(X, nothing, 0.0, 0.0, X[:, 1:2], 1.0) == "#NEVEN! J.ACP: Filtro debe ser una sola columna"
    @test e(X, nothing, 0.0, 0.0, nothing, 11.0, X[1:4, 1:3]) == "#NEVEN! J.ACP: SetDatosPredecir debe tener las mismas columnas que SetDatosX"
    Xc = copy(X); Xc[2:end, 2] .= 3.0
    @test e(Xc, nothing, 0.0, 0.0, nothing, 1.0) == "#NEVEN! J.ACP: la variable 'Sepal.Width' es constante"
    Fall = Matrix{Any}(vcat(["Filtro"], fill(1.0, 150))[:, :])
    @test startswith(e(X, nothing, 0.0, 0.0, Fall, 1.0), "#NEVEN! J.ACP: quedan 0 filas y 4 variables")
    Xp = X[1:4, :]
    @test startswith(e(Xp, nothing, 0.0, 0.0, nothing, 1.0), "#NEVEN! J.ACP: quedan 3 filas y 4 variables")
    @test length(e(X, nothing, 0.0, 0.0, nothing, 17.0)) <= 300
end
@testset "Filtro: celdas vacias, texto y numeros como texto" begin
    X = XS["iris"]
    base = ACP(X, nothing, 0.0, 0.0, nothing, 5.0)
    F = Matrix{Any}(vcat(["Filtro"], fill(0.0, 150))[:, :])
    F[2, 1] = nothing; F[3, 1] = ""; F[4, 1] = NaN; F[5, 1] = "x"
    @test ACP(X, nothing, 0.0, 0.0, F, 5.0) == base
    F[6, 1] = "1"
    @test size(ACP(X, nothing, 0.0, 0.0, F, 5.0), 1) == 150
    F2 = Matrix{Any}(vcat(["Filtro"], fill(0.0, 150))[:, :]); F2[7, 1] = 2.0
    @test size(ACP(X, nothing, 0.0, 0.0, F2, 5.0), 1) == 150
end
@testset "datos de los graficos 3 y 12" begin
    a = _acp_ajustar(Float64.(XS["iris"][2:end, :]), ["a", "b", "c", "d"])
    @test _acp_datos_correlaciones(a) == a.R
    b = _acp_datos_biplot(a)
    @test size(b.coordenadas) == (150, 2) && size(b.cargas) == (4, 2)
    @test b.varianza_pct == [73.0, 22.9]
    @test maximum(abs.(b.cargas)) ≈ maximum(abs.(b.coordenadas)) * 0.8
end
@testset "salidas 3 y 12 publican en el visor" begin
    withenv("NEVEN_HOME" => mktempdir()) do
        X = XS["iris"]
        @test ACP(X, nothing, 0.0, 0.0, nothing, 3.0) == "Grafico en el visor: Grafico de correlaciones"
        @test ACP(X, nothing, 0.0, 0.0, nothing, 12.0) == "Grafico en el visor: Biplot ACP"
        @test length(filter(n -> startswith(n, "J.ACP."), readdir(_neven_visor_dir()))) == 2
    end
end
@testset "salida 14: informe con los mismos datos que R" begin
    r = ACP(XS["iris"], nothing, 0.0, 0.0, nothing, 14.0)
    @test r == "ruta-informe"
    nombre, metricas, imp, _, _, params = _INFORME[]
    @test nombre == "ACP (PCA)"
    @test Dict(metricas)["Componentes"] == 4 && Dict(metricas)["N"] == 150 && Dict(metricas)["VarPC1"] == 72.96
    @test length(imp) == 4 && imp[1] == ("PC1", 0.7296)
    @test Dict(params)["Plataforma"] == "Julia / LinearAlgebra"
end
@testset "ayudantes del contrato" begin
    @test _def(nothing, 3) == 3 && _def(missing, 3) == 3 && _def(0, 3) == 0
    @test _entero(nothing, 7, "x") == 7 && _entero(5.0, 0, "x") == 5
    @test_throws _NevenError _entero("a", 0, "x")
    @test_throws _NevenError _entero(2.0, 0, "x"; minimo=0, maximo=1)
    @test _ejecutar("J", "T", () -> throw(_NevenError("malo"))) == "#NEVEN! J.T: malo"
    r = redirect_stderr(devnull) do
        _ejecutar("J", "T", () -> error("fallo\nsegunda linea"))
    end
    @test r == "#NEVEN! J.T: error interno: ErrorException(\"fallo\")" || startswith(r, "#NEVEN! J.T: error interno: ")
    @test !occursin('\n', r)
    @test length(_err("J", "T", "x" ^ 500)) == 300
end
@testset "la forma antigua (numero en la posicion 2) da un error claro" begin
    Xn = Float64.(XS["iris"][2:end, :])
    msg = "#NEVEN! J.ACP: la posicion 2 es SetDatosY (rango); use =J.ACP(Datos,,Escala,,,TipoOutput)"
    @test ACP(Xn, 2.0, 0.0) == msg
    @test ACP(Xn, 2, 1) == msg
    @test length(ACP(XS["iris"], nothing, 0.0, 0.0, nothing, 0.0)) == 14
end

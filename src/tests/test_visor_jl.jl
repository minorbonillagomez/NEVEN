# Visor de graficos (D11): helper Julia _neven_visor. Ejecutar desde src:
#   julia tests/test_visor_jl.jl
# Requiere JSON3 (ya presente en la sysimage de NEVEN). Termina con codigo 1 si algo falla.
using Test
using JSON3

home = mktempdir()
ENV["NEVEN_HOME"] = home
include(joinpath(@__DIR__, "..", "libreria", "JULIA", "J4XCL-Visor.jl"))
vdir = joinpath(home, "bridge", "visor")
leer(clave) = JSON3.read(read(joinpath(vdir, clave * ".json"), String))
fig(y = [1, 2, 3]) = Dict("data" => [Dict("type" => "scatter", "x" => [1, 2, 3], "y" => y)], "layout" => Dict("title" => Dict("text" => "t")))

@testset "visor Julia" begin
    txt = _neven_visor(fig(); nombre = "ACP.12", titulo = "Biplot", huella = ["a", "b"])
    @test txt == "Grafico en el visor: Biplot"
    fs = filter(f -> endswith(f, ".json"), readdir(vdir))
    @test length(fs) == 1
    env = JSON3.read(read(joinpath(vdir, fs[1]), String))
    @test env.v == 1 && env.tipo == "plotly" && env.motor == "J" && env.proc == "ACP"
    @test occursin(r"^J\.ACP\.12\.[0-9a-f]{8}$", env.clave)
    @test occursin(r"^[0-9a-f]{32}$", env.hash)
    @test startswith(env.valor, "<neven-plotly>")

    _neven_visor(fig(); nombre = "Estable", titulo = "T")
    ruta = joinpath(vdir, "J.Estable.json")
    touch(ruta, 1.5778368e9)
    antes = mtime(ruta)
    _neven_visor(fig(); nombre = "Estable", titulo = "T")
    @test mtime(ruta) == antes
    h1 = leer("J.Estable").hash
    _neven_visor(fig([3, 2, 1]); nombre = "Estable", titulo = "T")
    @test leer("J.Estable").hash != h1

    _neven_visor("<h1>x</h1>"; nombre = "Texto")
    @test leer("J.Texto").tipo == "html"
    @test_throws ErrorException _neven_visor(fig(); nombre = "")
    @test_throws ErrorException _neven_visor(42; nombre = "Malo")
    @test_throws ErrorException _neven_visor("<html>" * "x"^(5 * 1024 * 1024 + 10) * "</html>"; nombre = "Enorme")
    @test !isfile(joinpath(vdir, "J.Enorme.json"))

    _neven_visor(Dict("data" => [Dict("type" => "bar", "x" => ["a\u00f1o"], "y" => [1])]); nombre = "Acentos")
    crudo = String(base64decode(replace(leer("J.Acentos").valor, r"</?neven-plotly>" => "")))
    @test all(c -> UInt32(c) < 0x80, crudo)

    for i in 1:15
        _neven_visor(fig(); nombre = "Lote$i")
    end
    @test count(f -> endswith(f, ".json"), readdir(vdir)) <= 12
end

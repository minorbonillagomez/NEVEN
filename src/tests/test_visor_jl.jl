# Visor de graficos (D11): helper Julia _neven_visor. Ejecutar desde src, con la sysimage de NEVEN:
#   julia tests/test_visor_jl.jl   (anteponer -J C:\NEVEN\neven_julia.dll solo si esa imagen opcional existe)
# Solo usa stdlib (el entorno de ControlJulia no trae JSON3). Los .json se validan con Python (json).
# Ademas comprueba que J4XCL-AD-ACP.jl carga junto al visor y que un fichero con un paquete ausente
# falla solo (NEVEN.ReadScriptFile devuelve false) sin impedir cargar el resto. Sale con 1 si algo falla.
using Test
using Base64
home = mktempdir()
ENV["NEVEN_HOME"] = home
lib = joinpath(@__DIR__, "..", "libreria", "JULIA")
include(joinpath(@__DIR__, "..", "startup", "startup.jl"))
@testset "carga robusta" begin
    malo = joinpath(home, "malo.jl")
    write(malo, "using PaqueteQueNoExiste\nfuncion_malo() = 1\n")
    @test NEVEN.ReadScriptFile(malo) == false
    @test !isdefined(Main, :funcion_malo)
    @test NEVEN.ReadScriptFile(joinpath(lib, "J4XCL-Visor.jl")) == true
    @test NEVEN.ReadScriptFile(joinpath(lib, "J4XCL-0-Contrato.jl")) == true
    @test NEVEN.ReadScriptFile(joinpath(lib, "J4XCL-AD-ACP.jl")) == true
    @test isdefined(Main, :_neven_visor)
end
const PY = Sys.which("python") === nothing ? "python3" : "python"
vdir = joinpath(home, "bridge", "visor")
# Devuelve el JSON del fichero tal como lo ve Python; falla si no es JSON valido.
function leer(clave)
    ruta = joinpath(vdir, clave * ".json")
    cod = "import json,sys; d=json.load(open(sys.argv[1], encoding='utf-8')); print(json.dumps(d))"
    return read(`$PY -c $cod $ruta`, String)
end
campo(clave, k) = strip(read(`$PY -c "import json,sys; v=json.load(open(sys.argv[1], encoding='utf-8'))[sys.argv[2]]; print(v)" $(joinpath(vdir, clave * ".json")) $k`, String))
fig(y = [1, 2, 3]) = Dict("data" => [Dict("type" => "scatter", "x" => [1, 2, 3], "y" => y)], "layout" => Dict("title" => Dict("text" => "t")))
@testset "visor Julia" begin
    txt = _neven_visor(fig(); nombre = "ACP.12", titulo = "Biplot", huella = ["a", "b"])
    @test txt == "Grafico en el visor: Biplot"
    fs = filter(f -> endswith(f, ".json"), readdir(vdir))
    @test length(fs) == 1
    clave = replace(fs[1], r"\.json$" => "")
    @test campo(clave, "v") == "1" && campo(clave, "tipo") == "plotly" && campo(clave, "motor") == "J" && campo(clave, "proc") == "ACP"
    @test occursin(r"^J\.ACP\.12\.[0-9a-f]{8}$", campo(clave, "clave"))
    @test occursin(r"^[0-9a-f]{32}$", campo(clave, "hash"))
    @test startswith(campo(clave, "valor"), "<neven-plotly>")
    _neven_visor(fig(); nombre = "Estable", titulo = "T")
    ruta = joinpath(vdir, "J.Estable.json")
    antes = mtime(ruta)
    sleep(1.1)  # mismo hash: no reescribe, el mtime no cambia
    _neven_visor(fig(); nombre = "Estable", titulo = "T")
    @test mtime(ruta) == antes
    h1 = campo("J.Estable", "hash")
    _neven_visor(fig([3, 2, 1]); nombre = "Estable", titulo = "T")
    @test campo("J.Estable", "hash") != h1
    _neven_visor("<h1>x</h1>"; nombre = "Texto")
    @test campo("J.Texto", "tipo") == "html"
    @test_throws ErrorException _neven_visor(fig(); nombre = "")
    @test_throws ErrorException _neven_visor(42; nombre = "Malo")
    @test_throws ErrorException _neven_visor("<html>" * "x"^(5 * 1024 * 1024 + 10) * "</html>"; nombre = "Enorme")
    @test !isfile(joinpath(vdir, "J.Enorme.json"))
    _neven_visor(Dict("data" => [Dict("type" => "bar", "x" => ["a\u00f1o"], "y" => [1])]); nombre = "Acentos")
    crudo = String(base64decode(replace(campo("J.Acentos", "valor"), r"</?neven-plotly>" => "")))
    @test all(c -> UInt32(c) < 0x80, crudo)
    for i in 1:15
        _neven_visor(fig(); nombre = "Lote$i")
    end
    @test count(f -> endswith(f, ".json"), readdir(vdir)) <= 12
end
@testset "serializador JSON propio" begin
    # Escapes, NaN/Inf como null, matrices por filas, nothing, Symbol, tuplas y claves no texto.
    g = Dict("data" => [Dict("type" => "heatmap", "z" => [1.0 NaN; Inf 2.5], "x" => (1, 2), "name" => "co\"mi\\lla\n\t\u0001 \u00f1 \U1F600",
                              "t" => :sym, "n" => nothing, "ok" => true, "big" => 12345678901234, "e" => 1.0e-7)],
             "layout" => Dict(1 => "uno"))
    _neven_visor(g; nombre = "Serial", titulo = "S")
    py = leer("J.Serial")
    @test occursin("\"tipo\": \"plotly\"", py)
    js = String(base64decode(replace(campo("J.Serial", "valor"), r"</?neven-plotly>" => "")))
    ruta = joinpath(home, "fig.json")
    write(ruta, js)
    cod = "import json,sys; d=json.load(open(sys.argv[1], encoding='utf-8')); t=d['data'][0]; " *
          "assert t['z']==[[1.0,None],[None,2.5]], t['z']; assert t['x']==[1,2]; assert t['t']=='sym'; assert t['n'] is None; " *
          "assert t['ok'] is True and t['big']==12345678901234 and t['e']==1e-07; " *
          "assert t['name']=='co\"mi\\\\lla\\n\\t\\x01 \\u00f1 \\U0001F600', repr(t['name']); assert d['layout']=={'1':'uno'}; print('OK')"
    @test strip(read(`$PY -c $cod $ruta`, String)) == "OK"
    @test _nv_json_write([]) == "[]" && _nv_json_write(Dict()) == "{}" && _nv_json_write(NaN) == "null"
end
@testset "ACP + visor" begin
    # Grafico Plotly armado con las cargas de ACP (TipoOutput=4, filas de las variables) y publicado con _neven_visor.
    X = Any["a" "b" "c"; 1.0 2.0 3.1; 2.0 1.0 4.0; 3.0 5.0 1.0; 4.0 3.0 2.0; 5.0 4.0 6.0]
    cargas = ACP(X, nothing, 0, 0, nothing, 4)
    @test cargas isa AbstractMatrix && cargas[1, 2] == "Comp.1"
    g = Dict("data" => [Dict("type" => "scatter", "mode" => "markers+text", "x" => Float64.(cargas[2:4, 2]),
                             "y" => Float64.(cargas[2:4, 3]), "text" => String.(cargas[2:4, 1]))],
             "layout" => Dict("title" => Dict("text" => "Cargas ACP")))
    @test _neven_visor(g; nombre = "ACP.4", titulo = "Cargas") == "Grafico en el visor: Cargas"
    js = String(base64decode(replace(campo("J.ACP.4", "valor"), r"</?neven-plotly>" => "")))
    ruta = joinpath(home, "acp.json")
    write(ruta, js)
    cod = "import json,sys; d=json.load(open(sys.argv[1], encoding='utf-8')); print(len(d['data'][0]['x']), d['data'][0]['text'])"
    @test strip(read(`$PY -c $cod $ruta`, String)) == "3 ['a', 'b', 'c']"
end
@testset "constructores del biplot y del mapa de calor" begin
    coord = [1.0 2.0; -1.0 0.5; 0.25 -1.5]
    cargas = [0.8 0.1; -0.2 0.9]
    bp = _nv_biplot(coord, cargas, [73.0, 22.9], ["a", "b"], "Biplot ACP")
    @test bp["data"][1]["type"] == "scatter" && bp["data"][1]["text"] == ["1", "2", "3"]
    @test bp["data"][1]["meta"]["neven"] == Dict("color" => "categorical", "index" => 0)
    @test bp["layout"]["meta"]["neven"]["annotations"]["index"] == 1
    @test bp["layout"]["xaxis"]["title"]["text"] == "PC1 (73%)" && bp["layout"]["yaxis"]["title"]["text"] == "PC2 (22.9%)"
    @test length(bp["layout"]["annotations"]) == 2 && bp["layout"]["annotations"][1]["text"] == "<b>a</b>"
    @test _neven_visor(bp; nombre = "Bp", titulo = "Biplot ACP") == "Grafico en el visor: Biplot ACP"
    hm = _nv_heatmap([1.0 0.5; 0.5 1.0], ["a", "b"], ["a", "b"]; titulo = "Grafico de correlaciones", zmin = -1, zmax = 1)
    t = hm["data"][1]
    @test t["type"] == "heatmap" && t["zmin"] == -1 && t["zmax"] == 1 && t["texttemplate"] == "%{z:.2f}"
    @test t["meta"]["neven"] == Dict("color" => "sequential") && hm["layout"]["yaxis"]["autorange"] == "reversed"
    @test_throws ErrorException _nv_biplot(coord[:, 1:1], cargas[:, 1:1], [1.0, 2.0], ["a", "b"])
    _neven_visor(hm; nombre = "Hm", titulo = "Grafico de correlaciones")
    @test occursin("\"tipo\": \"plotly\"", leer("J.Hm"))
end
@testset "informes de ML al visor" begin
    @test NEVEN.ReadScriptFile(joinpath(lib, "J4XCL-ML-Avanzado.jl")) == true
    X = Float64[1 2; 1 3; 2 2; 8 9; 9 8; 9 9]
    y = ["a", "a", "a", "b", "b", "b"]
    @test KNN(X, y, 3, 5) == "Grafico en el visor: Informe KNN"
    @test campo("J.ML.KNN", "tipo") == "html" && campo("J.ML.KNN", "proc") == "ML"
    @test startswith(campo("J.ML.KNN", "valor"), "<!DOCTYPE html>")
    @test RandomForest(X, y, 5, 5) == "Grafico en el visor: Informe Random Forest"
    @test isfile(joinpath(vdir, "J.ML.Random_Forest.json"))
end


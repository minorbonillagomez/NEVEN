# Arnes de captura de salidas de las funciones Julia con nombre duplicado (FEAT-001).
# Carga los .jl de una carpeta en el orden de AutoLoader/LoadFunctionFiles (FindFirstFile en NTFS:
# nombre sin distinguir mayusculas) y evalua cada funcion con entradas fijas.
# Uso para regenerar julia_antes.json desde el arbol base:
#   julia julia_harness.jl   (anteponer -J C:\NEVEN\neven_julia.dll solo si esa imagen opcional existe) <carpeta JULIA> <salida.json>

const OMITIR_CARGA = ("NEVEN-export-data.jl",)

function cargar_carpeta(dir::AbstractString)
    if !isdefined(Main, :NEVEN)
        ENV["NEVEN_HOME"] = mktempdir()
        Base.include(Main, joinpath(dir, "..", "..", "startup", "startup.jl"))
    end
    archivos = sort(filter(f -> endswith(lowercase(f), ".jl") && !(f in OMITIR_CARGA), readdir(dir)); by = lowercase)
    for f in archivos
        try
            raw = read(joinpath(dir, f), String)
            startswith(raw, "\ufeff") && (raw = raw[4:end])
            Base.include_string(Main, raw, joinpath(dir, f))
        catch e
            println(stderr, "harness: no se pudo cargar ", f, ": ", sprint(showerror, e))
        end
    end
    return archivos
end

const _X = [1.0 2.0; 2.0 1.5; 3.0 3.5; 4.0 3.0; 5.0 5.5; 6.0 5.0; 7.0 7.5; 8.0 8.0]
const _Y = [1.0, 1.0, 1.0, 1.0, 2.0, 2.0, 2.0, 2.0]
const _V = [1.0, 2.0, 3.0, 4.0, 5.0]
const _W = [2.0, 4.1, 5.9, 8.2, 9.8]
const _D = [3.0 10.0; 1.0 20.0; 2.0 10.0; 1.0 30.0]
const _A = [4.0 1.0; 1.0 3.0]
const _B = [1.0, 2.0]

function casos()
    c = Tuple{String,Function}[]
    for t in 0:9
        push!(c, ("JML_Clasificacion:X,Y,3,$t", () -> JML_Clasificacion(_X, _Y, 3, t)))
        push!(c, ("JML_Clustering:X,2,12345,$t", () -> JML_Clustering(_X, 2, 12345, t)))
        push!(c, ("JML_Estadistica:X,Y,$t", () -> JML_Estadistica(_X, _Y, t)))
        push!(c, ("JM_Calculo:V,W,0.5,$t", () -> JM_Calculo(_V, _W, 0.5, t)))
        push!(c, ("JM_EDO:V,W,0.1,$t", () -> JM_EDO(_V, _W, 0.1, t)))
        push!(c, ("JO_Optimizar:A,B,0.01,200,$t", () -> JO_Optimizar(_A, _B, 0.01, 200, t)))
        push!(c, ("JC_Transformar:D,1,1,$t", () -> JC_Transformar(_D, 1, 1.0, t)))
        # TipoOutput 1, 3 y 4 dependen de la hora o del azar sin semilla: no son comparables
        t in (1, 3, 4) || push!(c, ("JC_Utilidades:1,2,3,$t", () -> JC_Utilidades(1, 2, 3, t)))
        push!(c, ("KNN:X,Y,3,$t", () -> KNN(_X, _Y, 3, t)))
    end
    push!(c, ("KNN:X,Y", () -> KNN(_X, _Y)))
    return c
end

function _esc(s::AbstractString)
    io = IOBuffer()
    for ch in s
        if ch == '"'; print(io, "\\\"")
        elseif ch == '\\'; print(io, "\\\\")
        elseif ch == '\n'; print(io, "\\n")
        elseif ch == '\r'; print(io, "\\r")
        elseif ch == '\t'; print(io, "\\t")
        elseif isascii(ch) && (isprint(ch) || ch == ' '); print(io, ch)
        else print(io, "\\u", string(UInt32(ch), base = 16, pad = 4))
        end
    end
    return String(take!(io))
end

function capturar()
    out = Pair{String,String}[]
    for (k, f) in casos()
        r = try
            string(Base.invokelatest(f))
        catch e
            "ERROR:" * string(typeof(e))
        end
        push!(out, k => r)
    end
    return out
end

# Una entrada por linea: "clave": "valor", para poder leerlo sin paquetes JSON.
function escribir_json(path::AbstractString, caps)
    open(path, "w") do io
        println(io, "{")
        for (i, (k, v)) in enumerate(caps)
            println(io, "  \"", _esc(k), "\": \"", _esc(v), "\"", i < length(caps) ? "," : "")
        end
        println(io, "}")
    end
end

function leer_json(path::AbstractString)
    d = Dict{String,String}()
    for l in eachline(path)
        m = match(r"^  \"((?:[^\"\\]|\\.)*)\": \"((?:[^\"\\]|\\.)*)\",?$", l)
        m === nothing && continue
        d[m.captures[1]] = m.captures[2]
    end
    return d
end

# Misma codificacion que escribir_json, para comparar sin decodificar.
codificar(caps) = Dict(_esc(k) => _esc(v) for (k, v) in caps)

if abspath(PROGRAM_FILE) == @__FILE__
    length(ARGS) == 2 || error("uso: julia_harness.jl <carpeta JULIA> <salida.json>")
    cargar_carpeta(ARGS[1])
    escribir_json(ARGS[2], capturar())
    println("escrito ", ARGS[2])
end

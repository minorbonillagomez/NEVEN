# NEVEN visor (D11): unico punto de salida grafica de las funciones Julia.
#
# _neven_visor(grafico; nombre, titulo, huella, celda) publica el grafico como
# <NEVEN_HOME>\bridge\visor\<clave>.json (esquema v:1, docs/CONTRATO_FUNCIONES.md) y devuelve el
# texto de la celda. La pestana Visor del TaskPane lo muestra y lo reemplaza en el mismo sitio
# cuando la funcion se recalcula. El prefijo "_" lo oculta del registro de Excel.
#
# `grafico` acepta: un Dict Plotly con la clave "data" (se arma a mano; no hace falta PlotlyJS),
# un texto HTML (empieza por "<") o la ruta a un .png/.jpg/.gif/.svg/.html.
# Es el unico lugar donde se permite guardar una figura (regla CF-14 del lint).
#
# Color y paleta: para que el grafico siga la paleta de NEVEN Studio, cada traza declara su tipo de color
# con la clave "meta" de Plotly: Dict("neven" => Dict("color" => "categorical", "index" => 0)) en la traza
# ("categorical" = color de la paleta, "sequential" = escala continua, "fixed" o sin meta = no se toca).
# Para flechas y etiquetas, la misma meta en layout["meta"]["neven"]["annotations"]. Ver plotly-palette.js.

using SHA
using Base64
using Dates

const _NV_LIMITE_BYTES = 5 * 1024 * 1024
const _NV_MAX_CLAVES = 12
const _NV_MAX_DIAS = 7
# Serializador JSON minimo (solo Base): el entorno de ControlJulia no trae JSON3 ni JSON.
# Dict/Vector/Tuple/Matrix/Number/String/Symbol/Bool/nothing/missing; NaN e Inf salen como null.
function _nv_json_str(io::IO, s::AbstractString)
    write(io, '"')
    for c in s
        if c == '"'
            write(io, "\\\"")
        elseif c == '\\'
            write(io, "\\\\")
        elseif c == '\n'
            write(io, "\\n")
        elseif c == '\r'
            write(io, "\\r")
        elseif c == '\t'
            write(io, "\\t")
        elseif c < ' '
            write(io, "\\u" * lpad(string(UInt32(c), base = 16), 4, '0'))
        else
            write(io, c)
        end
    end
    write(io, '"')
end
function _nv_json_lista(io::IO, xs)
    write(io, '[')
    primero = true
    for x in xs
        primero || write(io, ',')
        primero = false
        _nv_json(io, x)
    end
    write(io, ']')
end
function _nv_json(io::IO, x)
    if x === nothing || x === missing
        write(io, "null")
    elseif x isa Bool
        write(io, x ? "true" : "false")
    elseif x isa Integer
        write(io, string(x))
    elseif x isa Real
        f = Float64(x)
        write(io, isfinite(f) ? string(f) : "null")
    elseif x isa AbstractString || x isa Symbol || x isa AbstractChar
        _nv_json_str(io, string(x))
    elseif x isa AbstractDict
        write(io, '{')
        primero = true
        for (k, v) in x
            primero || write(io, ',')
            primero = false
            _nv_json_str(io, string(k))
            write(io, ':')
            _nv_json(io, v)
        end
        write(io, '}')
    elseif x isa NamedTuple
        _nv_json(io, Dict(string(k) => v for (k, v) in pairs(x)))
    elseif x isa AbstractMatrix
        _nv_json_lista(io, (x[i, :] for i in axes(x, 1)))
    elseif x isa AbstractArray || x isa Tuple || x isa AbstractSet
        _nv_json_lista(io, x)
    else
        _nv_json_str(io, string(x))
    end
end
function _nv_json_write(x)
    io = IOBuffer()
    _nv_json(io, x)
    return String(take!(io))
end
_neven_visor_dir() = joinpath(get(ENV, "NEVEN_HOME", "C:/NEVEN"), "bridge", "visor")

function _nv_nombre(nombre::AbstractString)
    x = replace(String(nombre), r"[^A-Za-z0-9_.-]" => "_")
    x = replace(x, r"\.{2,}" => "_")
    return first(x, 60)
end

_nv_hash(txt::AbstractString) = bytes2hex(sha256(codeunits(txt)))[1:32]

# Escapa lo que no es ASCII como \uXXXX: el navegador decodifica el base64 con atob().
function _nv_ascii_json(json::AbstractString)
    io = IOBuffer()
    for c in json
        if UInt32(c) < 0x80
            write(io, c)
        elseif UInt32(c) <= 0xFFFF
            write(io, "\\u" * lpad(string(UInt32(c), base = 16), 4, '0'))
        else
            v = UInt32(c) - 0x10000
            write(io, "\\u" * lpad(string(0xD800 + (v >> 10), base = 16), 4, '0'))
            write(io, "\\u" * lpad(string(0xDC00 + (v & 0x3FF), base = 16), 4, '0'))
        end
    end
    return String(take!(io))
end

function _nv_plotly(fig)
    js = _nv_ascii_json(_nv_json_write(fig))
    return "<neven-plotly>" * base64encode(js) * "</neven-plotly>"
end

_nv_data_uri(raw::Vector{UInt8}, mime::AbstractString) = "data:" * mime * ";base64," * base64encode(raw)

function _nv_clasificar(grafico)
    if grafico isa AbstractDict && (haskey(grafico, "data") || haskey(grafico, :data))
        return ("plotly", _nv_plotly(grafico))
    elseif grafico isa AbstractString
        if startswith(lstrip(grafico), "<")
            return ("html", String(grafico))
        elseif length(grafico) < 1000 && !occursin('\n', grafico) && isfile(grafico)
            ext = lowercase(lstrip(splitext(grafico)[2], '.'))
            mimes = Dict("png" => "image/png", "jpg" => "image/jpeg", "jpeg" => "image/jpeg",
                         "gif" => "image/gif", "svg" => "image/svg+xml")
            raw = read(grafico)
            haskey(mimes, ext) && return ("image", _nv_data_uri(raw, mimes[ext]))
            ext in ("html", "htm") && return ("html", String(raw))
        end
        error("tipo de grafico no soportado: texto que no es HTML ni ruta .png/.jpg/.svg/.html")
    end
    error("tipo de grafico no soportado: " * string(typeof(grafico)))
end

function _nv_hash_publicado(ruta::AbstractString)
    isfile(ruta) || return nothing
    cab = open(ruta, "r") do io
        String(read(io, 800))
    end
    m = match(r"\"hash\":\s*\"([0-9a-f]{32})\"", cab)
    return m === nothing ? nothing : String(m.captures[1])
end

function _nv_limpiar(dir::AbstractString, propia::AbstractString)
    fs = [joinpath(dir, n) for n in readdir(dir) if endswith(n, ".json") && n != propia]
    isempty(fs) && return
    ahora = time()
    viejos = [f for f in fs if ahora - mtime(f) > _NV_MAX_DIAS * 86400]
    resto = sort([f for f in fs if !(f in viejos)], by = mtime)
    exceso = length(resto) + 1 - _NV_MAX_CLAVES
    exceso > 0 && append!(viejos, resto[1:exceso])
    for f in viejos
        try
            rm(f; force = true)
        catch
        end
    end
end

function _neven_visor(grafico; nombre, titulo = nothing, huella = nothing, celda = nothing)
    (nombre isa AbstractString && !isempty(strip(nombre))) || error("nombre de grafico vacio")
    nom = _nv_nombre(nombre)
    isempty(replace(nom, r"[_.-]" => "")) && error("nombre de grafico vacio")
    tit = titulo === nothing ? "" : first(strip(string(titulo)), 120)
    isempty(tit) && (tit = nom)
    clave = "J." * nom
    if huella !== nothing && !isempty(huella)
        clave *= "." * _nv_hash(join(string.(huella), "\x01"))[1:8]
    end
    clave = first(clave, 120)
    tipo, valor = _nv_clasificar(grafico)
    nbytes = sizeof(valor)
    nbytes > _NV_LIMITE_BYTES &&
        error("grafico de " * string(round(nbytes / 1024 / 1024; digits = 1)) * " MB supera el limite de 5 MB")
    texto = "Grafico en el visor: " * tit
    h = _nv_hash(join([tipo, tit, valor], "\x01"))
    dir = _neven_visor_dir()
    ruta = joinpath(dir, clave * ".json")
    _nv_hash_publicado(ruta) == h && return texto
    env = Dict("v" => 1, "clave" => clave, "titulo" => tit, "motor" => "J",
               "proc" => String(split(nom, ".")[1]), "tipo" => tipo, "hash" => h,
               "actualizado" => Dates.format(Dates.now(Dates.UTC), "yyyy-mm-ddTHH:MM:SS") * "Z",
               "valor" => valor)
    tmp = ruta * ".tmp"
    try
        mkpath(dir)
        open(tmp, "w") do io
            write(io, _nv_json_write(env))
        end
        mv(tmp, ruta; force = true)
    catch e
        try
            rm(tmp; force = true)
        catch
        end
        error("no se pudo escribir " * ruta * ": " * sprint(showerror, e))
    end
    try
        _nv_limpiar(dir, basename(ruta))
    catch
    end
    return texto
end

# Constructores Plotly compartidos con R (.neven_visor_biplot / .neven_visor_heatmap): mismas trazas,
# mismos titulos y las mismas marcas de color para la paleta (categorical / sequential).
_nv_meta_color(tipo, indice = nothing) =
    Dict("neven" => (indice === nothing ? Dict("color" => tipo) : Dict("color" => tipo, "index" => indice)))

# Numero como texto sin el ".0" sobrante (73.0 -> 73), igual que R y Python.
_nv_num(v) = (f = Float64(v); f == trunc(f) ? string(Int(f)) : string(f))

# `coord` (n x 2) y `cargas` (p x 2, ya escaladas al rango de las coordenadas), `var_pct` porcentajes de PC1 y PC2.
function _nv_biplot(coord, cargas, var_pct, nombres, titulo = "Biplot ACP")
    (size(coord, 2) >= 2 && size(cargas, 2) >= 2) || error("el biplot necesita al menos 2 componentes")
    n = size(coord, 1)
    grande = n > 2000
    pts = Dict{String,Any}("type" => grande ? "scattergl" : "scatter",
                           "mode" => grande ? "markers" : "markers+text",
                           "x" => round.(coord[:, 1]; digits = 4), "y" => round.(coord[:, 2]; digits = 4),
                           "name" => "Individuos",
                           "marker" => Dict("color" => "#3498db", "size" => 7, "opacity" => 0.7),
                           "meta" => _nv_meta_color("categorical", 0))
    if !grande
        pts["text"] = String[string(i) for i in 1:n]
        pts["textposition"] = "top center"
        pts["textfont"] = Dict("size" => 9, "color" => "#7f8c8d")
    end
    flechas = [Dict("x" => round(cargas[i, 1]; digits = 4), "y" => round(cargas[i, 2]; digits = 4),
                    "ax" => 0, "ay" => 0, "xref" => "x", "yref" => "y", "axref" => "x", "ayref" => "y",
                    "showarrow" => true, "arrowhead" => 2, "arrowsize" => 1, "arrowwidth" => 1.6,
                    "arrowcolor" => "#e74c3c", "text" => "<b>" * string(nombres[i]) * "</b>",
                    "font" => Dict("color" => "#e74c3c", "size" => 12), "yshift" => 6) for i in 1:size(cargas, 1)]
    eje(k) = "PC" * string(k) * " (" * _nv_num(var_pct[k]) * "%)"
    linea = Dict("dash" => "dash", "color" => "#95a5a6", "width" => 1)
    layout = Dict("title" => Dict("text" => titulo), "showlegend" => false,
                  "meta" => Dict("neven" => Dict("annotations" => Dict("color" => "categorical", "index" => 1))),
                  "xaxis" => Dict("title" => Dict("text" => eje(1)), "zeroline" => false),
                  "yaxis" => Dict("title" => Dict("text" => eje(2)), "zeroline" => false),
                  "annotations" => flechas,
                  "shapes" => [Dict("type" => "line", "xref" => "paper", "yref" => "y", "x0" => 0, "x1" => 1, "y0" => 0, "y1" => 0, "line" => linea),
                               Dict("type" => "line", "xref" => "x", "yref" => "paper", "x0" => 0, "x1" => 0, "y0" => 0, "y1" => 1, "line" => linea)])
    return Dict("data" => Any[pts], "layout" => layout)
end

# Mapa de calor con los valores en las celdas.
function _nv_heatmap(z, x, y; titulo = "", zmin = nothing, zmax = nothing, colorscale = "RdBu")
    tr = Dict{String,Any}("type" => "heatmap", "z" => round.(Float64.(z); digits = 4),
                          "x" => String[string(v) for v in x], "y" => String[string(v) for v in y],
                          "colorscale" => colorscale, "hoverongaps" => false,
                          "meta" => _nv_meta_color("sequential"))
    zmin === nothing || (tr["zmin"] = zmin)
    zmax === nothing || (tr["zmax"] = zmax)
    length(z) <= 400 && (tr["texttemplate"] = "%{z:.2f}")
    return Dict("data" => Any[tr],
                "layout" => Dict("title" => Dict("text" => titulo),
                                 "xaxis" => Dict("type" => "category"),
                                 "yaxis" => Dict("type" => "category", "autorange" => "reversed")))
end

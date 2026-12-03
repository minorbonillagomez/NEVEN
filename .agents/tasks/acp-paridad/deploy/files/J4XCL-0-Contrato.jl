# J4XCL - AYUDANTES DEL CONTRATO DE FUNCIONES (D4, D5)
# Capa comun para las funciones de Julia: lectura de rangos con encabezado, argumentos omitidos,
# mascara del Filtro y formato de error "#NEVEN! J.<Proc>: <mensaje>". Solo biblioteca estandar.
# Los nombres empiezan por "_": no se publican como funciones de Excel.
struct _NevenError <: Exception
    msg::String
end
# Argumento omitido (hueco intermedio o celda vacia) -> valor por defecto
_def(x, d) = (x === nothing || x === missing) ? d : x
# Texto de error de entrada (D5): una linea, maximo 300 caracteres
function _err(motor, proc, mensaje)
    s = replace(string("#NEVEN! ", motor, ".", proc, ": ", mensaje), r"[\r\n]+" => " ")
    return length(s) > 300 ? string(first(s, 297), "...") : s
end
# Ejecuta f(): un error de entrada vuelve como texto; cualquier otro fallo vuelve como "error interno"
# y se escribe completo en stderr.
function _ejecutar(motor, proc, f)
    try
        return f()
    catch e
        if e isa _NevenError
            return _err(motor, proc, e.msg)
        end
        io = IOBuffer()
        showerror(io, e, catch_backtrace())
        println(stderr, "NEVEN ", motor, ".", proc, ": ", String(take!(io)))
        return _err(motor, proc, string("error interno: ", first(split(sprint(showerror, e), '\n'))))
    end
end
function _entero(x, d, nombre; minimo=typemin(Int), maximo=typemax(Int))
    x = _def(x, d)
    if x isa Bool || !(x isa Real) || !isfinite(x) || x != round(x)
        throw(_NevenError(string(nombre, " debe ser un numero entero")))
    end
    v = Int(round(x))
    if v < minimo || v > maximo
        throw(_NevenError(maximo - minimo == 1 ? string(nombre, " debe ser ", minimo, " o ", maximo) :
                          string(nombre, " debe estar entre ", minimo, " y ", maximo)))
    end
    return v
end
_es_numero(c) = c isa Real && !(c isa Bool)
# Rango de Excel con el encabezado en la fila 1 (D4). Devuelve (nombres, datos::Matrix{Float64}).
# Una sola vez se descarta el encabezado; las funciones de calculo reciben matrices ya numericas.
function _matriz_con_encabezado(rango, nombre_arg; msg_texto=nothing)
    if rango === nothing || rango === missing
        throw(_NevenError(string(nombre_arg, " es obligatorio")))
    end
    if rango isa AbstractVector
        rango = reshape(collect(rango), :, 1)
    end
    if !(rango isa AbstractMatrix)
        throw(_NevenError(string(nombre_arg, " debe ser un rango de celdas con el encabezado en la primera fila (D4)")))
    end
    nf, nc = size(rango)
    if nf < 2
        throw(_NevenError(string(nombre_arg, " debe incluir el encabezado en la primera fila (D4) y al menos una fila de datos")))
    end
    if all(_es_numero, rango[1, :])
        throw(_NevenError(string(nombre_arg, " debe incluir el encabezado en la primera fila (D4)")))
    end
    nombres = String[(c === nothing || c === missing || (c isa AbstractString && isempty(strip(c)))) ?
                     string("V", j) : string(c) for (j, c) in enumerate(rango[1, :])]
    datos = Matrix{Float64}(undef, nf - 1, nc)
    for j in 1:nc, i in 2:nf
        c = rango[i, j]
        if _es_numero(c) && isfinite(c)
            datos[i - 1, j] = Float64(c)
        elseif msg_texto !== nothing && c isa AbstractString && !isempty(strip(c))
            throw(_NevenError(msg_texto))
        else
            throw(_NevenError(string(nombre_arg, " fila ", i, ", variable '", nombres[j], "': valor no numerico")))
        end
    end
    return nombres, datos
end
# Filtro: una columna con encabezado (n+1 celdas). 0, vacio, texto o NaN incluye la fila; otro numero la excluye.
function _mascara_filtro(filtro, n)
    if filtro === nothing || filtro === missing
        return trues(n)
    end
    f = filtro isa AbstractVector ? collect(filtro) : (filtro isa AbstractMatrix ? filtro : nothing)
    if f === nothing
        throw(_NevenError("Filtro debe ser una columna de celdas con encabezado"))
    end
    if f isa AbstractMatrix
        size(f, 2) == 1 || throw(_NevenError("Filtro debe ser una sola columna"))
        f = vec(f)
    end
    if length(f) != n + 1
        throw(_NevenError("Filtro debe tener la misma cantidad de filas que SetDatosX (con encabezado)"))
    end
    keep = trues(n)
    for i in 1:n
        c = f[i + 1]
        v = c isa AbstractString ? tryparse(Float64, strip(c)) : (_es_numero(c) ? Float64(c) : nothing)
        if v !== nothing && !isnan(v) && v != 0
            keep[i] = false
        end
    end
    return keep
end
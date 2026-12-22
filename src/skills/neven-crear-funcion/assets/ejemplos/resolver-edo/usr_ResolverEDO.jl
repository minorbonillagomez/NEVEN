#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# J.ResolverEDO: sistema de ecuaciones diferenciales ordinarias con valores iniciales
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# Funcion de usuario creada con el SKILL neven-crear-funcion. Guardar como
# C:\NEVEN\functions\usr_ResolverEDO.jl (junto con UC_ResolverEDO_Julia.json) y reiniciar Excel.
#   =J.ResolverEDO(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir,
#                  Ecuaciones, TInicial, TFinal, NPuntos, Tolerancia)
# Librerias: ninguna. DifferentialEquations.jl no esta instalado en el Julia de la maquina de desarrollo y
# el SKILL no instala paquetes de Julia, asi que el integrador es propio: Dormand-Prince 5(4) con paso
# adaptativo, escrito solo con la biblioteca base de Julia.
# Seguridad: el texto de las ecuaciones NO se ejecuta. Se analiza con Meta.parse, se valida contra una
# lista blanca (numeros, t, pi, variables, parametros, + - * / ^ y sin cos tan exp log sqrt abs tanh)
# y se evalua con un interprete propio sobre el arbol validado. No hay eval.
# Nombres auxiliares: prefijo "_resolveredo_" (todos los .jl comparten el espacio Main).

# Categoria del cuadro fx. Solo escribe en la tabla en memoria de la sesion; no modifica ningun
# archivo de NEVEN. Si la tabla aun no existe, la funcion queda en la categoria "Julia".
isdefined(Main, :_neven_categorias) && (Main._neven_categorias["ResolverEDO"] = "Ecuaciones diferenciales")

function _resolveredo_error(msg)
    s = replace(string("#NEVEN! J.ResolverEDO: ", msg), r"[\r\n]+" => " ")
    return length(s) > 300 ? string(first(s, 297), "...") : s
end

_resolveredo_vacio(x) = x === nothing || x === missing || (x isa AbstractString && isempty(strip(x)))

# Numero finito desde una celda de Excel (Real, no Bool); `nombre` solo sirve para el mensaje.
function _resolveredo_numero(x, nombre)
    if _resolveredo_vacio(x)
        error("$nombre esta vacio")
    end
    if x isa Bool || !(x isa Real) || !isfinite(x)
        error("$nombre debe ser un numero finito")
    end
    return Float64(x)
end

# Rango con encabezado en la fila 1 y una sola fila de valores -> (nombres, valores)
function _resolveredo_rango(M, arg, requerido)
    if _resolveredo_vacio(M)
        requerido && error("$arg es obligatorio")
        return Symbol[], Float64[]
    end
    if M isa AbstractVector
        M = reshape(collect(M), :, 1)
    end
    if !(M isa AbstractMatrix) || size(M, 1) != 2
        error("$arg debe ser un rango de 2 filas: nombres en la fila 1 y valores en la fila 2")
    end
    nombres = Symbol[]
    for c in M[1, :]
        if _resolveredo_vacio(c) || !(c isa AbstractString)
            error("$arg: los nombres de la fila 1 deben ser texto")
        end
        s = strip(String(c))
        if !occursin(r"^[A-Za-z][A-Za-z0-9]*$", s)
            error("$arg: el nombre '$s' no es valido (use letras y digitos, empezando por una letra)")
        end
        if s in ("t", "pi", "sin", "cos", "tan", "exp", "log", "sqrt", "abs", "tanh")
            error("$arg: el nombre '$s' esta reservado")
        end
        push!(nombres, Symbol(s))
    end
    if length(unique(nombres)) != length(nombres)
        error("$arg: hay nombres repetidos")
    end
    valores = Float64[_resolveredo_numero(M[2, j], "$arg, valor de '$(nombres[j])'") for j in 1:size(M, 2)]
    return nombres, valores
end

# Valida el arbol contra la lista blanca y lo convierte en una funcion (t, y, p) -> Float64.
function _resolveredo_compilar(ex, est::Dict{Symbol,Int}, par::Dict{Symbol,Int})
    if ex isa Bool
        error("la ecuacion contiene un valor logico no permitido")
    elseif ex isa Real
        v = Float64(ex)
        return (t, y, p) -> v
    elseif ex isa Symbol
        if ex === :t
            return (t, y, p) -> t
        elseif ex === :pi || ex === :π
            v = Float64(pi)
            return (t, y, p) -> v
        elseif haskey(est, ex)
            i = est[ex]
            return (t, y, p) -> y[i]
        elseif haskey(par, ex)
            i = par[ex]
            return (t, y, p) -> p[i]
        end
        error("'$(ex)' no es una variable, un parametro ni t")
    elseif ex isa Expr && ex.head === :call && length(ex.args) >= 2 && ex.args[1] isa Symbol
        op = ex.args[1]
        hijos = [_resolveredo_compilar(a, est, par) for a in ex.args[2:end]]
        n = length(hijos)
        if op === :+ && n >= 1
            return (t, y, p) -> sum(h(t, y, p) for h in hijos)
        elseif op === :- && n == 1
            a = hijos[1]
            return (t, y, p) -> -a(t, y, p)
        elseif op === :- && n == 2
            a, b = hijos
            return (t, y, p) -> a(t, y, p) - b(t, y, p)
        elseif op === :* && n >= 2
            return (t, y, p) -> prod(h(t, y, p) for h in hijos)
        elseif op === :/ && n == 2
            a, b = hijos
            return (t, y, p) -> a(t, y, p) / b(t, y, p)
        elseif op === :^ && n == 2
            a, b = hijos
            return (t, y, p) -> a(t, y, p) ^ b(t, y, p)
        elseif n == 1
            f = op === :sin ? sin : op === :cos ? cos : op === :tan ? tan : op === :exp ? exp :
                op === :log ? log : op === :sqrt ? sqrt : op === :abs ? abs : op === :tanh ? tanh : nothing
            if f !== nothing
                a = hijos[1]
                return (t, y, p) -> f(a(t, y, p))
            end
        end
        error("la operacion '$(op)' con $n argumento(s) no esta permitida; use + - * / ^ sin cos tan exp log sqrt abs tanh")
    end
    error("la ecuacion contiene una construccion no permitida")
end

function _resolveredo_ecuaciones(texto, est, par)
    if _resolveredo_vacio(texto) || !(texto isa AbstractString)
        error("Ecuaciones (posicion 8) es obligatorio: una derivada por variable separadas por ;")
    end
    if length(texto) > 2000
        error("Ecuaciones es demasiado largo (maximo 2000 caracteres)")
    end
    piezas = [strip(s) for s in split(String(texto), ';')]
    ide = Dict(n => i for (i, n) in enumerate(est))
    idp = Dict(n => i for (i, n) in enumerate(par))
    fs = Function[]
    for (k, s) in enumerate(piezas)
        isempty(s) && error("la ecuacion $k esta vacia")
        ex = try
            Meta.parse(s)
        catch
            error("no se pudo leer la ecuacion $k ('$(first(s, 40))')")
        end
        if ex isa Expr && ex.head in (:error, :incomplete)
            error("no se pudo leer la ecuacion $k ('$(first(s, 40))')")
        end
        push!(fs, try
            _resolveredo_compilar(ex, ide, idp)
        catch e
            error("ecuacion $k: " * (e isa ErrorException ? e.msg : "no permitida"))
        end)
    end
    if length(fs) != length(est)
        error("hay $(length(fs)) ecuaciones y $(length(est)) variables en SetDatosX; deben coincidir")
    end
    return fs
end

# Dormand-Prince 5(4) con paso adaptativo. Los instantes de salida son igualmente espaciados y el paso
# se recorta para caer exactamente en cada uno (sin interpolacion). Devuelve (T, Y, pasos, rechazos, razon, nfev).
function _resolveredo_integrar(fs, y0, p, t0, tf, npts, tol)
    n = length(y0)
    f!(dy, t, y) = (for i in 1:n; dy[i] = fs[i](t, y, p); end; dy)
    c = (0.2, 0.3, 0.8, 8 / 9, 1.0, 1.0)
    a = ((1 / 5,),
         (3 / 40, 9 / 40),
         (44 / 45, -56 / 15, 32 / 9),
         (19372 / 6561, -25360 / 2187, 64448 / 6561, -212 / 729),
         (9017 / 3168, -355 / 33, 46732 / 5247, 49 / 176, -5103 / 18656),
         (35 / 384, 0.0, 500 / 1113, 125 / 192, -2187 / 6784, 11 / 84))
    e = (71 / 57600, 0.0, -71 / 16695, 71 / 1920, -17253 / 339200, 22 / 525, -1 / 40)
    T = [t0 + (tf - t0) * (k - 1) / (npts - 1) for k in 1:npts]
    T[end] = tf
    Y = zeros(npts, n)
    Y[1, :] = y0
    y = copy(y0)
    t = t0
    K = [zeros(n) for _ in 1:7]
    ytmp = zeros(n)
    f!(K[1], t, y)
    nfev = 1
    h = (tf - t0) / (npts - 1)
    aceptados = 0
    rechazados = 0
    razon = 0.0
    for j in 2:npts
        tend = T[j]
        while t < tend
            if aceptados + rechazados > 2_000_000
                error("se supero el maximo de 2 000 000 de pasos; el problema puede ser rigido")
            end
            ultimo = (tend - t) <= h
            hh = ultimo ? tend - t : h
            if hh < 1e-14 * max(1.0, abs(t))
                error("el paso se hizo demasiado pequenho en t = $t; la solucion diverge o el problema es rigido")
            end
            for s in 1:6
                for i in 1:n
                    acc = 0.0
                    for m in 1:s
                        acc += a[s][m] * K[m][i]
                    end
                    ytmp[i] = y[i] + hh * acc
                end
                f!(K[s + 1], t + (s <= 5 ? c[s] : 1.0) * hh, ytmp)
            end
            nfev += 6
            # ytmp es y_{n+1} (la fila a[6] coincide con los pesos de orden 5)
            err2 = 0.0
            finito = true
            for i in 1:n
                ei = 0.0
                for m in 1:7
                    ei += e[m] * K[m][i]
                end
                ei *= hh
                sc = tol + tol * max(abs(y[i]), abs(ytmp[i]))
                err2 += (ei / sc)^2
                finito &= isfinite(ytmp[i])
            end
            err = finito ? sqrt(err2 / n) : Inf
            fac = (isfinite(err) && err > 0) ? min(5.0, max(0.2, 0.9 * err^(-0.2))) : (err == 0 ? 5.0 : 0.2)
            if err <= 1.0
                aceptados += 1
                razon = max(razon, err)
                t = ultimo ? tend : t + hh
                copyto!(y, ytmp)
                copyto!(K[1], K[7])
                h = ultimo ? max(h, hh * fac) : hh * fac
            else
                rechazados += 1
                h = hh * fac
            end
        end
        Y[j, :] = y
    end
    return T, Y, aceptados, rechazados, razon, nfev
end

"""
Resuelve un sistema de ecuaciones diferenciales ordinarias con condiciones iniciales (Dormand-Prince 5(4) adaptativo) y devuelve la trayectoria en NPuntos instantes.

# Arguments
- `SetDatosX`: Condiciones iniciales: en la fila 1 los nombres de las variables y en la fila 2 sus valores en TInicial
- `SetDatosY`: Parametros (opcional): en la fila 1 los nombres y en la fila 2 sus valores, por ejemplo k y w
- `Escala`: No se usa en esta funcion (reservado)
- `Categorica`: No se usa en esta funcion (reservado)
- `Filtro`: No se usa en esta funcion (reservado)
- `TipoOutput`: 0:Ayuda, 1:Trayectoria, 2:Estado final, 3:Diagnostico del integrador
- `SetDatosPredecir`: No se usa en esta funcion (reservado)
- `Ecuaciones`: Una derivada por variable, separadas por ; y en el orden de SetDatosX. Pueden usar t, variables y parametros. Ejemplo: v; -w^2*x
- `TInicial`: Instante inicial (0:Default)
- `TFinal`: Instante final; debe ser mayor que TInicial
- `NPuntos`: Cantidad de instantes de salida, igualmente espaciados, entre 2 y 100000 (101:Default)
- `Tolerancia`: Tolerancia absoluta y relativa del integrador, entre 1E-12 y 1E-2 (1E-8:Default)
"""
function ResolverEDO(SetDatosX, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing,
                     TipoOutput=0, SetDatosPredecir=nothing, Ecuaciones=nothing, TInicial=nothing,
                     TFinal=nothing, NPuntos=nothing, Tolerancia=nothing)
    try
        tipo = _resolveredo_vacio(TipoOutput) ? 0 : Int(_resolveredo_numero(TipoOutput, "TipoOutput"))
        if tipo <= 0
            return [["TipoOutput" "Salida"]; [0 "Esta ayuda"]; [1 "Trayectoria (t y cada variable)"];
                    [2 "Estado final"]; [3 "Diagnostico del integrador"]]
        end
        if !(tipo in (1, 2, 3))
            error("TipoOutput $tipo no existe; use 0 para ver las salidas")
        end
        est, y0 = _resolveredo_rango(SetDatosX, "SetDatosX (posicion 1)", true)
        par, p = _resolveredo_rango(SetDatosY, "SetDatosY (posicion 2)", false)
        if !isempty(intersect(est, par))
            error("un nombre no puede ser variable y parametro a la vez: $(first(intersect(est, par)))")
        end
        fs = _resolveredo_ecuaciones(Ecuaciones, est, par)
        t0 = _resolveredo_vacio(TInicial) ? 0.0 : _resolveredo_numero(TInicial, "TInicial (posicion 9)")
        tf = _resolveredo_numero(TFinal, "TFinal (posicion 10)")
        if tf <= t0
            error("TFinal debe ser mayor que TInicial")
        end
        npts = _resolveredo_vacio(NPuntos) ? 101 : _resolveredo_numero(NPuntos, "NPuntos (posicion 11)")
        if npts != round(npts) || npts < 2 || npts > 100000
            error("NPuntos debe ser un entero entre 2 y 100000")
        end
        tol = _resolveredo_vacio(Tolerancia) ? 1e-8 : _resolveredo_numero(Tolerancia, "Tolerancia (posicion 12)")
        if tol < 1e-12 || tol > 1e-2
            error("Tolerancia debe estar entre 1E-12 y 1E-2")
        end
        T, Y, ac, re, razon, nfev = _resolveredo_integrar(fs, y0, p, t0, tf, Int(npts), tol)
        if tipo == 1
            enc = reshape(Any["t"; String.(est)], 1, :)
            return vcat(enc, Any[T Y])
        elseif tipo == 2
            return Any[["Variable" "Valor"]; hcat(String.(est), Y[end, :])]
        end
        return Any[["Indicador" "Valor"]; ["Pasos aceptados" ac]; ["Pasos rechazados" re];
                   ["Maxima razon error/tolerancia" razon]; ["Evaluaciones de la funcion" nfev]]
    catch e
        msg = e isa ErrorException ? e.msg : first(split(sprint(showerror, e), '\n'))
        return _resolveredo_error(msg)
    end
end

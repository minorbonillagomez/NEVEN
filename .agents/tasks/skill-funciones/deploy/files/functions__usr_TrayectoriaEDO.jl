#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# TrayectoriaEDO: trayectoria de un sistema de ecuaciones diferenciales definido por el usuario
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# En Excel:
#   =J.TrayectoriaEDO(Ecuaciones, Parametros, , , , 1, , TInicial, TFinal, Puntos, Tolerancia)
# - Ecuaciones: rango con encabezado y una fila por variable: Variable | Ecuacion | Inicial.
# - Parametros: rango con encabezado y una fila por parametro: Parametro | Valor (opcional).
# - Las ecuaciones son texto. No se ejecutan: un analizador propio las valida contra una lista
#   blanca (numeros, variables, parametros, t, pi, + - * / ^ y funciones matematicas basicas).
# - Integrador propio Dormand-Prince 5(4) con paso adaptativo (DifferentialEquations no esta
#   disponible en el entorno de NEVEN, CF-15).
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
isdefined(Main, :_neven_categorias) && (Main._neven_categorias["TrayectoriaEDO"] = "Ecuaciones diferenciales")

const _trayectoriaedo_f1 = Dict{String,Function}(
    "sin" => sin, "cos" => cos, "tan" => tan, "asin" => asin, "acos" => acos, "atan" => atan,
    "sinh" => sinh, "cosh" => cosh, "tanh" => tanh, "exp" => exp, "log" => log, "sqrt" => sqrt,
    "abs" => abs)
const _trayectoriaedo_f2 = Dict{String,Function}("min" => min, "max" => max, "atan2" => atan)

# ---- Analizador: texto -> funcion (t, y) -> Float64 -------------------------------------------
function _trayectoriaedo_tokens(s::AbstractString)
    tk = Tuple{Symbol,Any}[]
    i = firstindex(s)
    n = lastindex(s)
    while i <= n
        c = s[i]
        if isspace(c)
            i = nextind(s, i)
        elseif isdigit(c) || c == '.'
            j = i
            while j <= n && (isdigit(s[j]) || s[j] == '.')
                j = nextind(s, j)
            end
            if j <= n && (s[j] == 'e' || s[j] == 'E')
                k = nextind(s, j)
                if k <= n && (s[k] == '+' || s[k] == '-')
                    k = nextind(s, k)
                end
                if k <= n && isdigit(s[k])
                    while k <= n && isdigit(s[k])
                        k = nextind(s, k)
                    end
                    j = k
                end
            end
            txt = s[i:prevind(s, j)]
            v = tryparse(Float64, txt)
            v === nothing && error("número mal escrito '$txt' en la ecuación '$s'")
            push!(tk, (:num, v))
            i = j
        elseif isletter(c) || c == '_'
            j = i
            while j <= n && (isletter(s[j]) || isdigit(s[j]) || s[j] == '_')
                j = nextind(s, j)
            end
            push!(tk, (:id, s[i:prevind(s, j)]))
            i = j
        elseif c in "+-*/^(),"
            push!(tk, (:op, c))
            i = nextind(s, i)
        else
            error("carácter no permitido '$c' en la ecuación '$s'")
        end
    end
    return tk
end

function _trayectoriaedo_compilar(s::AbstractString, vars::Dict{String,Int}, pars::Dict{String,Float64})
    tk = _trayectoriaedo_tokens(s)
    isempty(tk) && error("hay una ecuación vacía")
    pos = Ref(1)
    peek() = pos[] <= length(tk) ? tk[pos[]] : (:fin, nothing)
    function next!()
        t = peek()
        pos[] += 1
        return t
    end
    isop(t, ch) = t[1] == :op && t[2] == ch
    function expr()
        f = term()
        while isop(peek(), '+') || isop(peek(), '-')
            op = next!()[2]
            g = term()
            f = let a = f, b = g
                op == '+' ? (t, y) -> a(t, y) + b(t, y) : (t, y) -> a(t, y) - b(t, y)
            end
        end
        return f
    end
    function term()
        f = unario()
        while isop(peek(), '*') || isop(peek(), '/')
            op = next!()[2]
            g = unario()
            f = let a = f, b = g
                op == '*' ? (t, y) -> a(t, y) * b(t, y) : (t, y) -> a(t, y) / b(t, y)
            end
        end
        return f
    end
    function unario()
        if isop(peek(), '-')
            next!()
            a = unario()
            return (t, y) -> -a(t, y)
        elseif isop(peek(), '+')
            next!()
            return unario()
        end
        return potencia()
    end
    function potencia()
        b = atomo()
        if isop(peek(), '^')
            next!()
            e = unario()
            return (t, y) -> b(t, y)^e(t, y)
        end
        return b
    end
    function atomo()
        tok = next!()
        if tok[1] == :num
            v = tok[2]::Float64
            return (t, y) -> v
        elseif tok[1] == :id
            nom = tok[2]::String
            if isop(peek(), '(')
                next!()
                args = Function[expr()]
                while isop(peek(), ',')
                    next!()
                    push!(args, expr())
                end
                isop(peek(), ')') || error("falta cerrar un paréntesis en la ecuación '$s'")
                next!()
                if haskey(_trayectoriaedo_f1, nom) && length(args) == 1
                    f = _trayectoriaedo_f1[nom]
                    a = args[1]
                    return (t, y) -> f(a(t, y))
                elseif haskey(_trayectoriaedo_f2, nom) && length(args) == 2
                    f = _trayectoriaedo_f2[nom]
                    a, b = args
                    return (t, y) -> f(a(t, y), b(t, y))
                end
                error("la función '$nom' no está permitida o recibe un número incorrecto de argumentos en '$s'")
            end
            if nom == "t"
                return (t, y) -> t
            elseif haskey(vars, nom)
                k = vars[nom]
                return (t, y) -> y[k]
            elseif haskey(pars, nom)
                v = pars[nom]
                return (t, y) -> v
            elseif nom == "pi"
                return (t, y) -> pi
            end
            error("el nombre '$nom' de la ecuación '$s' no es una variable, un parámetro ni t")
        elseif isop(tok, '(')
            f = expr()
            isop(peek(), ')') || error("falta cerrar un paréntesis en la ecuación '$s'")
            next!()
            return f
        end
        error("la ecuación '$s' está incompleta o mal escrita")
    end
    raiz = expr()
    pos[] <= length(tk) && error("sobra texto al final de la ecuación '$s'")
    return raiz
end

# ---- Lectura de los rangos (encabezado en la fila 1) -----------------------------------------
_trayectoriaedo_vacio(x) = x === nothing || x === missing || (x isa AbstractString && isempty(strip(x)))

function _trayectoriaedo_numero(x, que)
    x isa Real && return Float64(x)
    if x isa AbstractString
        v = tryparse(Float64, strip(x))
        v === nothing || return v
    end
    error("$que debe ser un número")
end

function _trayectoriaedo_nombre(x, que)
    (x isa AbstractString && occursin(r"^[A-Za-z_][A-Za-z0-9_]*$", strip(x))) ||
        error("$que debe ser un nombre de letras, dígitos y _ que no empiece por dígito")
    return String(strip(x))
end

function _trayectoriaedo_leer(SetDatosX, SetDatosY)
    M = SetDatosX
    if M === nothing || !(M isa AbstractMatrix) || size(M, 1) < 2 || size(M, 2) < 3
        error("SetDatosX (posición 1) debe tener encabezado y una fila por variable con tres columnas: Variable, Ecuación, Inicial")
    end
    nombres = String[]
    eqs = String[]
    y0 = Float64[]
    for i in 2:size(M, 1)
        _trayectoriaedo_vacio(M[i, 1]) && _trayectoriaedo_vacio(M[i, 2]) && continue
        push!(nombres, _trayectoriaedo_nombre(M[i, 1], "El nombre de la variable de la fila $i"))
        _trayectoriaedo_vacio(M[i, 2]) && error("falta la ecuación de la variable '$(nombres[end])'")
        M[i, 2] isa AbstractString || error("la ecuación de '$(nombres[end])' debe ser texto, por ejemplo -k*x")
        push!(eqs, String(M[i, 2]))
        push!(y0, _trayectoriaedo_numero(M[i, 3], "La condición inicial de '$(nombres[end])'"))
    end
    isempty(nombres) && error("SetDatosX (posición 1) no tiene ninguna variable")
    length(unique(nombres)) == length(nombres) || error("hay nombres de variable repetidos en SetDatosX")
    pars = Dict{String,Float64}()
    if !(SetDatosY === nothing)
        P = SetDatosY
        if !(P isa AbstractMatrix) || size(P, 2) < 2
            error("SetDatosY (posición 2) debe tener encabezado y una fila por parámetro con dos columnas: Parámetro, Valor")
        end
        for i in 2:size(P, 1)
            _trayectoriaedo_vacio(P[i, 1]) && continue
            nom = _trayectoriaedo_nombre(P[i, 1], "El nombre del parámetro de la fila $i")
            haskey(pars, nom) && error("el parámetro '$nom' está repetido")
            pars[nom] = _trayectoriaedo_numero(P[i, 2], "El valor del parámetro '$nom'")
        end
    end
    for nom in nombres
        (nom == "t" || nom == "pi" || haskey(pars, nom)) &&
            error("el nombre '$nom' ya está en uso (t y pi están reservados; una variable no puede ser parámetro)")
    end
    for nom in keys(pars)
        (nom == "t" || nom == "pi") && error("el nombre '$nom' está reservado")
    end
    return nombres, eqs, y0, pars
end

# ---- Integrador Dormand-Prince 5(4) con paso adaptativo ---------------------------------------
function _trayectoriaedo_integrar(fs, y0::Vector{Float64}, t0::Float64, tf::Float64, puntos::Int, tol::Float64)
    n = length(y0)
    F(t, y) = Float64[f(t, y) for f in fs]
    ts = collect(range(t0, tf; length=puntos))
    Y = zeros(puntos, n)
    Y[1, :] = y0
    y = copy(y0)
    t = t0
    h = (tf - t0) / (puntos - 1) / 10
    maxpasos = 1_000_000
    pasos = 0
    c2, c3, c4, c5 = 1 / 5, 3 / 10, 4 / 5, 8 / 9
    a21 = 1 / 5
    a31, a32 = 3 / 40, 9 / 40
    a41, a42, a43 = 44 / 45, -56 / 15, 32 / 9
    a51, a52, a53, a54 = 19372 / 6561, -25360 / 2187, 64448 / 6561, -212 / 729
    a61, a62, a63, a64, a65 = 9017 / 3168, -355 / 33, 46732 / 5247, 49 / 176, -5103 / 18656
    b1, b3, b4, b5, b6 = 35 / 384, 500 / 1113, 125 / 192, -2187 / 6784, 11 / 84
    e1, e3, e4, e5, e6, e7 = 71 / 57600, -71 / 16695, 71 / 1920, -17253 / 339200, 22 / 525, -1 / 40
    for j in 2:puntos
        tobj = ts[j]
        while t < tobj
            hh = min(h, tobj - t)
            k1 = F(t, y)
            k2 = F(t + c2 * hh, y .+ hh .* (a21 .* k1))
            k3 = F(t + c3 * hh, y .+ hh .* (a31 .* k1 .+ a32 .* k2))
            k4 = F(t + c4 * hh, y .+ hh .* (a41 .* k1 .+ a42 .* k2 .+ a43 .* k3))
            k5 = F(t + c5 * hh, y .+ hh .* (a51 .* k1 .+ a52 .* k2 .+ a53 .* k3 .+ a54 .* k4))
            k6 = F(t + hh, y .+ hh .* (a61 .* k1 .+ a62 .* k2 .+ a63 .* k3 .+ a64 .* k4 .+ a65 .* k5))
            yn = y .+ hh .* (b1 .* k1 .+ b3 .* k3 .+ b4 .* k4 .+ b5 .* k5 .+ b6 .* k6)
            k7 = F(t + hh, yn)
            err = 0.0
            for i in 1:n
                ei = hh * (e1 * k1[i] + e3 * k3[i] + e4 * k4[i] + e5 * k5[i] + e6 * k6[i] + e7 * k7[i])
                esc = tol + tol * max(abs(y[i]), abs(yn[i]))
                err = max(err, abs(ei) / esc)
            end
            if !isfinite(err) || any(!isfinite, yn)
                error("la solución dejó de ser finita cerca de t = $(round(t; sigdigits=6)); revise las ecuaciones, los parámetros o el intervalo")
            end
            pasos += 1
            pasos > maxpasos && error("se superó el máximo de $maxpasos pasos; el sistema es muy rígido o el intervalo muy largo (pruebe una tolerancia mayor)")
            if err <= 1.0
                t = (hh == tobj - t) ? tobj : t + hh
                y = yn
            end
            fac = err == 0.0 ? 5.0 : clamp(0.9 * err^(-1 / 5), 0.2, 5.0)
            h = hh * fac
            if h < 1e-14 * max(1.0, abs(t))
                error("el paso se hizo demasiado pequeño cerca de t = $(round(t; sigdigits=6)); el sistema es singular o muy rígido")
            end
        end
        Y[j, :] = y
    end
    return ts, Y
end

"""
Calcula la trayectoria de un sistema de ecuaciones diferenciales que usted escribe, con condiciones iniciales, parámetros e intervalo de tiempo, y devuelve el tiempo y cada variable.
# Arguments
- `SetDatosX`: Ecuaciones (rango con encabezado en la fila 1): una fila por variable con Variable, Ecuación (texto, por ejemplo -k*x) y Inicial (valor en t inicial)
- `SetDatosY`: Parámetros (rango con encabezado en la fila 1): una fila por parámetro con Parámetro y Valor. Puede omitirse si no hay parámetros
- `Escala`: No se usa en esta función (reservado)
- `Categorica`: No se usa en esta función (reservado)
- `Filtro`: No se usa en esta función (reservado)
- `TipoOutput`: 0:Ayuda, 1:Trayectoria (tiempo y cada variable). Use TipoOutput = 0 para ver el detalle
- `SetDatosPredecir`: No se usa en esta función (reservado)
- `TInicial`: Tiempo inicial de la trayectoria (0:Default)
- `TFinal`: Tiempo final de la trayectoria, mayor que TInicial (obligatorio)
- `Puntos`: Cantidad de filas de la trayectoria, entre 2 y 100000 (101:Default)
- `Tolerancia`: Tolerancia del integrador, relativa y absoluta (1e-8:Default)
"""
function TrayectoriaEDO(SetDatosX, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing,
                        TipoOutput=0, SetDatosPredecir=nothing, TInicial=nothing, TFinal=nothing,
                        Puntos=nothing, Tolerancia=nothing)
    try
        tipo = isnothing(TipoOutput) ? 0 : Int(TipoOutput)
        if tipo <= 0
            return [["TipoOutput" "Salida"]; [0 "Esta ayuda"]; [1 "Trayectoria: tiempo y valor de cada variable"]]
        end
        tipo == 1 || error("TipoOutput $tipo no existe; use 0 para ver las salidas")
        t0 = isnothing(TInicial) ? 0.0 : _trayectoriaedo_numero(TInicial, "TInicial (posición 8)")
        isnothing(TFinal) && error("TFinal (posición 9) es obligatorio: escriba el tiempo final")
        tf = _trayectoriaedo_numero(TFinal, "TFinal (posición 9)")
        (isfinite(t0) && isfinite(tf) && tf > t0) || error("TFinal (posición 9) debe ser mayor que TInicial (posición 8)")
        np = isnothing(Puntos) ? 101 : Int(round(_trayectoriaedo_numero(Puntos, "Puntos (posición 10)")))
        (2 <= np <= 100000) || error("Puntos (posición 10) debe estar entre 2 y 100000")
        tol = isnothing(Tolerancia) ? 1e-8 : _trayectoriaedo_numero(Tolerancia, "Tolerancia (posición 11)")
        (isfinite(tol) && 1e-14 <= tol <= 1e-2) || error("Tolerancia (posición 11) debe estar entre 1e-14 y 1e-2")
        nombres, eqs, y0, pars = _trayectoriaedo_leer(SetDatosX, SetDatosY)
        vars = Dict(nombres[i] => i for i in eachindex(nombres))
        fs = Function[_trayectoriaedo_compilar(e, vars, pars) for e in eqs]
        ts, Y = _trayectoriaedo_integrar(fs, y0, t0, tf, np, tol)
        out = Matrix{Any}(undef, np + 1, length(nombres) + 1)
        out[1, 1] = "Tiempo"
        for j in eachindex(nombres)
            out[1, j+1] = nombres[j]
        end
        for i in 1:np
            out[i+1, 1] = ts[i]
            for j in eachindex(nombres)
                out[i+1, j+1] = Y[i, j]
            end
        end
        return out
    catch e
        msg = e isa ErrorException ? e.msg : first(split(sprint(showerror, e), '\n'))
        msg = replace(msg, r"\s+" => " ")
        return first("#NEVEN! J.TrayectoriaEDO: " * msg, 300)
    end
end

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# J4XCL - MATEMÁTICAS Y CÁLCULO CIENTÍFICO             +
# Álgebra lineal avanzada, EDOs, cálculo numérico      +
# Paquetes: LinearAlgebra (stdlib), DifferentialEqs     +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

using LinearAlgebra

# =====================================================
# PROCEDIMIENTOS DISPONIBLES
# =====================================================

const PROC_MATEMATICAS = [
    "[01] Factorización LU",
    "[02] Factorización QR",
    "[03] Descomposición SVD",
    "[04] Valores Propios",
    "[05] Vectores Propios",
    "[06] Determinante",
    "[07] Rango de la Matriz",
    "[08] Norma de la Matriz",
    "[09] Número de Condición",
    "[10] Matriz Pseudoinversa (Moore-Penrose)",
    "[11] Traza de la Matriz",
    "[12] Resolver Sistema Lineal Ax=b"
]

const PROC_CALCULO = [
    "[01] Derivada Numérica (diferencias finitas)",
    "[02] Integral Numérica (trapecio)",
    "[03] Integral Numérica (Simpson)",
    "[04] Raíz de Función (bisección)",
    "[05] Raíz de Función (Newton-Raphson)",
    "[06] Interpolación Lineal",
    "[07] Interpolación de Lagrange",
    "[08] Serie de Taylor (aproximación)"
]

const PROC_EDO = [
    "[01] Euler Explícito",
    "[02] Runge-Kutta 4 (RK4)",
    "[03] Sistema de EDOs (RK4)",
    "[04] EDO de Segundo Orden (RK4)"
]

# =====================================================
# ALGEBRA LINEAL AVANZADA
# =====================================================


# =====================================================
# FACTORIZACION DE CHOLESKY
# =====================================================
# Main ya recibe LinearAlgebra.Cholesky (tipo) por using; se declara la funcion propia de NEVEN.
function Cholesky end
"""
Factorizacion de Cholesky de una matriz simetrica definida positiva: A = L por L transpuesta.

# Arguments
- `Matriz`: Matriz simetrica definida positiva, sin encabezado.
- `TipoOutput`: 0 lista las salidas. 1 L (triangular inferior, Default), 2 U = L transpuesta, 3 producto de L por U, 4 error maximo de la reconstruccion.
"""
function Cholesky(Matriz, TipoOutput=1)
    TipoOutput = Int(TipoOutput)
    if TipoOutput == 0
        return [
            "[1] L (triangular inferior)",
            "[2] U = L'",
            "[3] L*L'",
            "[4] Error maximo |A - L*L'|"
        ]
    end
    local A
    try
        A = Float64.(Matriz)
    catch
        return "Error: la matriz contiene valores no numericos"
    end
    if ndims(A) == 1
        n = isqrt(length(A))
        if n * n != length(A)
            return "Error: la matriz debe ser cuadrada"
        end
        A = reshape(A, n, n)
    end
    if size(A, 1) != size(A, 2)
        return "Error: la matriz debe ser cuadrada"
    end
    if any(isnan, A)
        return "Error: la matriz contiene valores vacios o NaN"
    end
    if maximum(abs.(A - A')) > 1e-8 * max(1.0, maximum(abs.(A)))
        return "Error: la matriz no es simetrica"
    end
    F = try
        cholesky(Symmetric(A))
    catch e
        if e isa PosDefException
            return "Error: la matriz no es definida positiva"
        end
        rethrow(e)
    end
    L = Matrix(F.L)
    if TipoOutput == 1
        return L
    elseif TipoOutput == 2
        return Matrix(F.U)
    elseif TipoOutput == 3
        return L * L'
    elseif TipoOutput == 4
        return maximum(abs.(A - L * L'))
    else
        return "TipoOutput no valido. Use 0 para ver las salidas disponibles."
    end
end
# =====================================================
# CÁLCULO NUMÉRICO
# =====================================================

# Nucleos de calculo numerico (movidos sin cambios desde JM_Calculo; x ya es Vector{Float64}).
function _calc_derivada(x, VectorY, Parametro)
    # Derivada numérica por diferencias finitas centrales
    if isnothing(VectorY)
        return "Error: VectorY (valores f(x)) es requerido"
    end
    y = Float64.(vec(VectorY))
    n = length(x)
    dy = zeros(n)
    dy[1] = (y[2] - y[1]) / (x[2] - x[1])
    dy[n] = (y[n] - y[n-1]) / (x[n] - x[n-1])
    for i in 2:n-1
        dy[i] = (y[i+1] - y[i-1]) / (x[i+1] - x[i-1])
    end
    return dy

end
function _calc_trapecio(x, VectorY, Parametro)
    # Integral numérica — Regla del Trapecio
    if isnothing(VectorY)
        return "Error: VectorY (valores f(x)) es requerido"
    end
    y = Float64.(vec(VectorY))
    n = length(x)
    integral = 0.0
    for i in 1:n-1
        integral += (x[i+1] - x[i]) * (y[i] + y[i+1]) / 2.0
    end
    return integral

end
function _calc_simpson(x, VectorY, Parametro)
    # Integral numérica — Regla de Simpson 1/3
    if isnothing(VectorY)
        return "Error: VectorY (valores f(x)) es requerido"
    end
    y = Float64.(vec(VectorY))
    n = length(x)
    if n < 3 || (n - 1) % 2 != 0
        return "Error: Simpson requiere número impar de puntos (n >= 3)"
    end
    h = (x[end] - x[1]) / (n - 1)
    integral = y[1] + y[n]
    for i in 2:2:n-1
        integral += 4.0 * y[i]
    end
    for i in 3:2:n-2
        integral += 2.0 * y[i]
    end
    integral *= h / 3.0
    return integral

end
function _calc_biseccion(x, VectorY, Parametro)
    # Raíz por bisección: x=[a,b], Parametro=tolerancia
    if length(x) < 2
        return "Error: VectorX debe contener [a, b] (intervalo)"
    end
    if isnothing(VectorY)
        return "Error: VectorY debe contener los valores f(a) y f(b)"
    end
    y = Float64.(vec(VectorY))
    tol = Parametro > 0 ? Parametro : 1e-8
    a, b = x[1], x[2]
    fa, fb = y[1], y[2]
    if fa * fb > 0
        return "Error: f(a) y f(b) deben tener signos opuestos"
    end
    resultado = ["Iteración\ta\t\tb\t\tf(mid)"]
    for iter in 1:100
        mid = (a + b) / 2.0
        # Interpolación lineal para f(mid)
        fmid = fa + (fb - fa) * (mid - a) / (b - a)
        push!(resultado, string(iter, "\t", round(a, digits=8), "\t", round(b, digits=8), "\t", round(fmid, digits=10)))
        if abs(b - a) < tol
            push!(resultado, "Raíz encontrada: " * string(round(mid, digits=10)))
            return resultado
        end
        if fa * fmid < 0
            b = mid; fb = fmid
        else
            a = mid; fa = fmid
        end
    end
    push!(resultado, "No convergió en 100 iteraciones")
    return resultado

end
function _calc_newton(x, VectorY, Parametro)
    # Newton-Raphson: x=[x0], VectorY=[f(x0), f'(x0)]
    if isnothing(VectorY)
        return "Error: VectorY debe contener [f(x0), f'(x0)]"
    end
    y = Float64.(vec(VectorY))
    tol = Parametro > 0 ? Parametro : 1e-8
    x0 = x[1]
    resultado = ["Iteración\tx\t\tf(x)"]
    for iter in 1:100
        fx = y[1]
        fpx = y[2]
        if abs(fpx) < 1e-15
            push!(resultado, "Error: derivada cercana a cero")
            return resultado
        end
        x1 = x0 - fx / fpx
        push!(resultado, string(iter, "\t", round(x0, digits=8), "\t", round(fx, digits=10)))
        if abs(x1 - x0) < tol
            push!(resultado, "Raíz encontrada: " * string(round(x1, digits=10)))
            return resultado
        end
        x0 = x1
    end
    push!(resultado, "No convergió en 100 iteraciones")
    return resultado

end
function _calc_interp_lineal(x, VectorY, Parametro)
    # Interpolación lineal en punto Parametro
    if isnothing(VectorY)
        return "Error: VectorY es requerido"
    end
    y = Float64.(vec(VectorY))
    xp = Parametro
    # Encontrar intervalo
    n = length(x)
    for i in 1:n-1
        if x[i] <= xp <= x[i+1]
            t = (xp - x[i]) / (x[i+1] - x[i])
            return y[i] + t * (y[i+1] - y[i])
        end
    end
    return "Error: punto fuera del rango de interpolación"

end
function _calc_lagrange(x, VectorY, Parametro)
    # Interpolación de Lagrange en punto Parametro
    if isnothing(VectorY)
        return "Error: VectorY es requerido"
    end
    y = Float64.(vec(VectorY))
    xp = Parametro
    n = length(x)
    result = 0.0
    for i in 1:n
        Li = 1.0
        for j in 1:n
            if i != j
                Li *= (xp - x[j]) / (x[i] - x[j])
            end
        end
        result += y[i] * Li
    end
    return result

end
function _calc_taylor(x, VectorY, Parametro)
    # Aproximación de Taylor: coeficientes en VectorY, punto en Parametro
    if isnothing(VectorY)
        return "Error: VectorY debe contener coeficientes [f(a), f'(a), f''(a)/2!, ...]"
    end
    coefs = Float64.(vec(VectorY))
    a = x[1]  # punto de expansión
    xp = Parametro  # punto a evaluar
    result = 0.0
    for (k, c) in enumerate(coefs)
        result += c * (xp - a)^(k-1)
    end
    return result

end

# Funciones visibles de calculo numerico (division de JM_Calculo, como JM_Algebra en J4XCL-MT-AlgebraLineal.jl).
# Contrato de 7 posiciones (rangos con encabezado en la fila 1, ayudantes de J4XCL-0-Contrato.jl); los extras van desde la 8.
# JM_Calculo conserva su firma (vectores sin encabezado) y delega en los mismos nucleos; Calculo sigue como alias.
const _CALC_AYUDA_DERIVADA = String["[01] Derivada numerica (diferencias finitas centrales)"]
const _CALC_AYUDA_INTEGRAL = String["[01] Integral numerica (regla del trapecio)", "[02] Integral numerica (regla de Simpson 1/3)"]
const _CALC_AYUDA_RAICES = String["[01] Raiz por biseccion (SetDatosX = [a, b], SetDatosY = [f(a), f(b)])",
                                  "[02] Raiz por Newton-Raphson (SetDatosX = [x0], SetDatosY = [f(x0), f'(x0)])"]
const _CALC_AYUDA_INTERPOLACION = String["[01] Interpolacion lineal en Punto", "[02] Interpolacion de Lagrange en Punto"]
const _CALC_AYUDA_TAYLOR = String["[01] Polinomio de Taylor evaluado en Punto (SetDatosX = [a], SetDatosY = coeficientes)"]
function _calc_columna(rango, nombre)
    _, M = _matriz_con_encabezado(rango, nombre)
    return vec(M)
end
function _calc_numero(x, d, nombre)
    x = _def(x, d)
    if x isa Bool || !(x isa Real) || !isfinite(x)
        throw(_NevenError(string(nombre, " debe ser un numero")))
    end
    return Float64(x)
end
function _calc_ejecutar(proc, ayuda, TipoOutput, f)
    return _ejecutar("J", proc, function ()
        to = _entero(TipoOutput, 0, "TipoOutput"; minimo=0, maximo=length(ayuda))
        return to == 0 ? copy(ayuda) : f(to)
    end)
end

"""
Derivada numerica por diferencias finitas centrales de la funcion dada por los puntos (SetDatosX, SetDatosY).

# Arguments
- `SetDatosX`: Valores de x: una columna con encabezado en la primera fila.
- `SetDatosY`: Valores de f(x): una columna con encabezado y la misma cantidad de filas que SetDatosX.
- `Escala`: No se usa.
- `Categorica`: No se usa.
- `Filtro`: No se usa.
- `TipoOutput`: 0 lista las salidas. 1 derivada por diferencias finitas centrales.
- `SetDatosPredecir`: No se usa.
"""
function Derivada(SetDatosX=nothing, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing, TipoOutput=0, SetDatosPredecir=nothing)
    return _calc_ejecutar("Derivada", _CALC_AYUDA_DERIVADA, TipoOutput, to ->
        _calc_derivada(_calc_columna(SetDatosX, "SetDatosX"), _calc_columna(SetDatosY, "SetDatosY"), 0.0))
end

"""
Integral numerica de la funcion dada por los puntos (SetDatosX, SetDatosY) por trapecio o Simpson 1/3.

# Arguments
- `SetDatosX`: Valores de x: una columna con encabezado en la primera fila.
- `SetDatosY`: Valores de f(x): una columna con encabezado y la misma cantidad de filas que SetDatosX.
- `Escala`: No se usa.
- `Categorica`: No se usa.
- `Filtro`: No se usa.
- `TipoOutput`: 0 lista las salidas. 1 regla del trapecio, 2 regla de Simpson 1/3.
- `SetDatosPredecir`: No se usa.
"""
function Integral(SetDatosX=nothing, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing, TipoOutput=0, SetDatosPredecir=nothing)
    return _calc_ejecutar("Integral", _CALC_AYUDA_INTEGRAL, TipoOutput, function (to)
        x = _calc_columna(SetDatosX, "SetDatosX"); y = _calc_columna(SetDatosY, "SetDatosY")
        return to == 1 ? _calc_trapecio(x, y, 0.0) : _calc_simpson(x, y, 0.0)
    end)
end

"""
Raiz de una funcion por biseccion o Newton-Raphson a partir de valores de la funcion en SetDatosY.

# Arguments
- `SetDatosX`: Biseccion: extremos [a, b] del intervalo. Newton: punto inicial x0. Una columna con encabezado.
- `SetDatosY`: Biseccion: [f(a), f(b)]. Newton: [f(x0), f'(x0)]. Una columna con encabezado.
- `Escala`: No se usa.
- `Categorica`: No se usa.
- `Filtro`: No se usa.
- `TipoOutput`: 0 lista las salidas. 1 biseccion, 2 Newton-Raphson.
- `SetDatosPredecir`: No se usa.
- `Tolerancia`: Tolerancia de convergencia. 0 usa 1e-8 (Default 0).
"""
function Raices(SetDatosX=nothing, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing, TipoOutput=0, SetDatosPredecir=nothing, Tolerancia=0.0)
    return _calc_ejecutar("Raices", _CALC_AYUDA_RAICES, TipoOutput, function (to)
        x = _calc_columna(SetDatosX, "SetDatosX"); y = _calc_columna(SetDatosY, "SetDatosY")
        tol = _calc_numero(Tolerancia, 0.0, "Tolerancia")
        return to == 1 ? _calc_biseccion(x, y, tol) : _calc_newton(x, y, tol)
    end)
end

"""
Interpolacion lineal o de Lagrange de la funcion dada por los puntos (SetDatosX, SetDatosY) en el valor Punto.

# Arguments
- `SetDatosX`: Nodos x: una columna con encabezado en la primera fila.
- `SetDatosY`: Valores y en los nodos: una columna con encabezado y la misma cantidad de filas que SetDatosX.
- `Escala`: No se usa.
- `Categorica`: No se usa.
- `Filtro`: No se usa.
- `TipoOutput`: 0 lista las salidas. 1 interpolacion lineal, 2 interpolacion de Lagrange.
- `SetDatosPredecir`: No se usa.
- `Punto`: Valor de x donde se interpola (Default 0).
"""
function Interpolacion(SetDatosX=nothing, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing, TipoOutput=0, SetDatosPredecir=nothing, Punto=0.0)
    return _calc_ejecutar("Interpolacion", _CALC_AYUDA_INTERPOLACION, TipoOutput, function (to)
        x = _calc_columna(SetDatosX, "SetDatosX"); y = _calc_columna(SetDatosY, "SetDatosY")
        p = _calc_numero(Punto, 0.0, "Punto")
        return to == 1 ? _calc_interp_lineal(x, y, p) : _calc_lagrange(x, y, p)
    end)
end

"""
Evalua en Punto el polinomio de Taylor alrededor de a = SetDatosX con coeficientes SetDatosY.

# Arguments
- `SetDatosX`: Punto de expansion a: una celda de datos con encabezado.
- `SetDatosY`: Coeficientes [f(a), f'(a), f''(a)/2, ...]: una columna con encabezado.
- `Escala`: No se usa.
- `Categorica`: No se usa.
- `Filtro`: No se usa.
- `TipoOutput`: 0 lista las salidas. 1 polinomio de Taylor evaluado en Punto.
- `SetDatosPredecir`: No se usa.
- `Punto`: Valor de x donde se evalua el polinomio (Default 0).
"""
function Taylor(SetDatosX=nothing, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing, TipoOutput=0, SetDatosPredecir=nothing, Punto=0.0)
    return _calc_ejecutar("Taylor", _CALC_AYUDA_TAYLOR, TipoOutput, to ->
        _calc_taylor(_calc_columna(SetDatosX, "SetDatosX"), _calc_columna(SetDatosY, "SetDatosY"), _calc_numero(Punto, 0.0, "Punto")))
end

"""
Calculo numerico con vectores sin encabezado: derivada, integral, raices, interpolacion y Taylor. Se conserva por compatibilidad; prefiera Derivada, Integral, Raices, Interpolacion o Taylor.

# Arguments
- `VectorX`: Vector de valores x, sin encabezado.
- `VectorY`: Vector de valores f(x) o de coeficientes, sin encabezado.
- `Valor`: Tolerancia (TipoOutput 4 y 5) o punto de evaluacion (6 a 8); no se usa en 1 a 3. Default 0.
- `TipoOutput`: 0 lista los procedimientos. 1 derivada, 2 trapecio, 3 Simpson, 4 biseccion, 5 Newton, 6 interpolacion lineal, 7 Lagrange, 8 Taylor.
"""
function JM_Calculo(VectorX, VectorY=nothing, Valor=0.0, TipoOutput=0)

    TipoOutput = Int(TipoOutput)

    if TipoOutput == 0
        return PROC_CALCULO
    end

    x = Float64.(vec(VectorX))

    TipoOutput == 1 && return _calc_derivada(x, VectorY, Valor)
    TipoOutput == 2 && return _calc_trapecio(x, VectorY, Valor)
    TipoOutput == 3 && return _calc_simpson(x, VectorY, Valor)
    TipoOutput == 4 && return _calc_biseccion(x, VectorY, Valor)
    TipoOutput == 5 && return _calc_newton(x, VectorY, Valor)
    TipoOutput == 6 && return _calc_interp_lineal(x, VectorY, Valor)
    TipoOutput == 7 && return _calc_lagrange(x, VectorY, Valor)
    TipoOutput == 8 && return _calc_taylor(x, VectorY, Valor)
    return "TipoOutput no válido. Use 0 para ver procedimientos disponibles."
end

# =====================================================
# ECUACIONES DIFERENCIALES ORDINARIAS
# =====================================================

"""
Resuelve ecuaciones diferenciales de demostracion con Euler o Runge-Kutta 4: dy/dt = -y, oscilador armonico y y'' = -y.

# Arguments
- `VectorX`: Intervalo de tiempo [t0, tf], sin encabezado.
- `VectorY`: Condicion inicial [y0]; para el sistema y el segundo orden, [y(0), y'(0)].
- `Paso`: Paso de integracion h. Si es 0 o negativo se usa 0.01 (Default 0.01).
- `TipoOutput`: 0 lista los procedimientos. 1 Euler explicito, 2 Runge-Kutta 4, 3 sistema de EDOs (RK4), 4 EDO de segundo orden (RK4).
"""
function EDO(VectorX, VectorY, Paso=0.01, TipoOutput=0)

    TipoOutput = Int(TipoOutput)

    if TipoOutput == 0
        return PROC_EDO
    end

    if TipoOutput == 1
        # Euler explícito para dy/dt = f(t,y)
        # VectorX = [t0, tf], VectorY = [y0], Paso = h
        t0, tf = Float64(VectorX[1]), Float64(VectorX[2])
        y0 = Float64(VectorY[1])
        h = Float64(Paso)
        if h <= 0; h = 0.01; end

        n = Int(ceil((tf - t0) / h))
        t = zeros(n + 1)
        y = zeros(n + 1)
        t[1] = t0
        y[1] = y0

        # Usar la segunda columna de VectorY como f(t,y) evaluada
        # O si solo hay un valor, usar dy/dt = -y (exponencial decreciente) como demo
        for i in 1:n
            t[i+1] = t[i] + h
            # f(t,y) = slope from data or default
            y[i+1] = y[i] + h * (-y[i])  # default: dy/dt = -y
        end

        resultado = [string("t = ", round(t[i], digits=4), "\ty = ", round(y[i], digits=8)) for i in 1:n+1]
        return resultado

    elseif TipoOutput == 2
        # Runge-Kutta 4 para dy/dt = -y (demo)
        t0, tf = Float64(VectorX[1]), Float64(VectorX[2])
        y0 = Float64(VectorY[1])
        h = Float64(Paso)
        if h <= 0; h = 0.01; end

        n = Int(ceil((tf - t0) / h))
        t = zeros(n + 1)
        y = zeros(n + 1)
        t[1] = t0
        y[1] = y0

        f(t, y) = -y  # default ODE

        for i in 1:n
            k1 = h * f(t[i], y[i])
            k2 = h * f(t[i] + h/2, y[i] + k1/2)
            k3 = h * f(t[i] + h/2, y[i] + k2/2)
            k4 = h * f(t[i] + h, y[i] + k3)
            y[i+1] = y[i] + (k1 + 2k2 + 2k3 + k4) / 6
            t[i+1] = t[i] + h
        end

        resultado = [string("t = ", round(t[i], digits=4), "\ty = ", round(y[i], digits=8)) for i in 1:n+1]
        return resultado

    elseif TipoOutput == 3
        # Sistema de EDOs con RK4: dy1/dt = -y2, dy2/dt = y1 (oscilador)
        t0, tf = Float64(VectorX[1]), Float64(VectorX[2])
        y0 = Float64.(vec(VectorY))
        h = Float64(Paso)
        if h <= 0; h = 0.01; end

        dim = length(y0)
        n = Int(ceil((tf - t0) / h))

        f(t, y) = [-y[2], y[1]]  # oscilador armónico

        t_arr = zeros(n + 1)
        y_arr = zeros(n + 1, dim)
        t_arr[1] = t0
        y_arr[1, :] = y0

        for i in 1:n
            yi = y_arr[i, :]
            ti = t_arr[i]
            k1 = h .* f(ti, yi)
            k2 = h .* f(ti + h/2, yi .+ k1./2)
            k3 = h .* f(ti + h/2, yi .+ k2./2)
            k4 = h .* f(ti + h, yi .+ k3)
            y_arr[i+1, :] = yi .+ (k1 .+ 2 .* k2 .+ 2 .* k3 .+ k4) ./ 6
            t_arr[i+1] = ti + h
        end

        resultado = [string("t = ", round(t_arr[i], digits=4),
                     "\ty1 = ", round(y_arr[i,1], digits=6),
                     "\ty2 = ", round(y_arr[i,2], digits=6))
                     for i in 1:n+1]
        return resultado

    elseif TipoOutput == 4
        # EDO de segundo orden: y'' + y = 0 → sistema [y, y']
        t0, tf = Float64(VectorX[1]), Float64(VectorX[2])
        y0 = Float64.(vec(VectorY))  # [y(0), y'(0)]
        h = Float64(Paso)
        if h <= 0; h = 0.01; end

        n = Int(ceil((tf - t0) / h))
        f(t, y) = [y[2], -y[1]]  # y'' = -y

        t_arr = zeros(n + 1)
        y_arr = zeros(n + 1, 2)
        t_arr[1] = t0
        y_arr[1, :] = y0

        for i in 1:n
            yi = y_arr[i, :]
            ti = t_arr[i]
            k1 = h .* f(ti, yi)
            k2 = h .* f(ti + h/2, yi .+ k1./2)
            k3 = h .* f(ti + h/2, yi .+ k2./2)
            k4 = h .* f(ti + h, yi .+ k3)
            y_arr[i+1, :] = yi .+ (k1 .+ 2 .* k2 .+ 2 .* k3 .+ k4) ./ 6
            t_arr[i+1] = ti + h
        end

        resultado = [string("t = ", round(t_arr[i], digits=4),
                     "\ty = ", round(y_arr[i,1], digits=6),
                     "\ty' = ", round(y_arr[i,2], digits=6))
                     for i in 1:n+1]
        return resultado

    else
        return "TipoOutput no válido. Use 0 para ver procedimientos disponibles."
    end
end

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# FIN DE J4XCL-MT-Matematicas.jl                       +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

# Nombres anteriores (alias)
JM_Cholesky(a...) = Cholesky(a...)
JM_EDO(a...) = EDO(a...)

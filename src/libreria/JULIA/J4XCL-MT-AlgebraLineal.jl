# J4XCL - ALGEBRA LINEAL (Descomposicion, PropiedadesMatriz, ResolverSistema)
# Contrato unico: 7 posiciones, doble precision completa, salida numerica sin encabezado ni redondeo.
# Paquetes: solo LinearAlgebra (stdlib). Ayudantes en J4XCL-0-Contrato.jl.
# JM_Algebra queda como alias numerico (mismos nucleos _alg_*); es la unica definicion.
using LinearAlgebra
const _ALG_AYUDA_DESC = String[
    "[01] L (triangular inferior, LU con pivoteo parcial)",
    "[02] U (triangular superior, LU)",
    "[03] P (matriz de permutacion, P*A = L*U)",
    "[04] Q (QR, con diagonal de R no negativa)",
    "[05] R (triangular superior, QR)",
    "[06] U de la SVD",
    "[07] Valores singulares (columna)",
    "[08] Vt de la SVD",
    "[09] Valores propios (descendentes; [Re Im] si hay complejos)",
    "[10] Vectores propios (columnas; bloques [Re Im] si hay complejos)",
    "[11] Pseudoinversa de Moore-Penrose"]
const _ALG_AYUDA_PROP = String[
    "[01] Determinante",
    "[02] Rango",
    "[03] Traza",
    "[04] Numero de condicion (sigma max / sigma min)",
    "[05] Norma de Frobenius",
    "[06] Norma 1",
    "[07] Norma 2",
    "[08] Norma infinito"]
const _ALG_AYUDA_RESOL = String[
    "[01] Solucion x de A*x = b (SetDatosY = b, una columna con encabezado)",
    "[02] Inversa de A"]
const _ALG_AYUDA_VIEJA = String[
    "[01] Factorizacion LU", "[02] Factorizacion QR", "[03] Descomposicion SVD", "[04] Valores Propios",
    "[05] Vectores Propios", "[06] Determinante", "[07] Rango de la Matriz", "[08] Norma de la Matriz",
    "[09] Numero de Condicion", "[10] Matriz Pseudoinversa (Moore-Penrose)", "[11] Traza de la Matriz",
    "[12] Resolver Sistema Lineal Ax=b"]
# ---------- nucleos sobre matrices Float64 limpias ----------
function _alg_cuadrada(A, que)
    if size(A, 1) != size(A, 2)
        throw(_NevenError(string(que, " exige una matriz cuadrada (la entrada es ", size(A, 1), "x", size(A, 2), ")")))
    end
end
# Cada vector con su primer componente no nulo >= 0
function _alg_signo!(v)
    i = findfirst(x -> abs(x) > 1e-10, v)
    if i !== nothing && real(v[i]) < 0
        v .*= -1
        return true
    end
    return false
end
function _alg_lu(A)
    F = lu(A; check=false)
    m = size(A, 1)
    P = Matrix{Float64}(I, m, m)[F.p, :]
    return Matrix{Float64}(F.L), Matrix{Float64}(F.U), P
end
function _alg_qr(A)
    F = qr(A)
    Q = Matrix{Float64}(F.Q)
    R = Matrix{Float64}(F.R)
    for i in 1:min(size(R, 1), size(Q, 2))
        if R[i, i] < 0
            Q[:, i] .*= -1
            R[i, :] .*= -1
        end
    end
    return Q, R
end
function _alg_svd(A)
    F = svd(A)
    U = Matrix{Float64}(F.U)
    V = Matrix{Float64}(F.V)
    for j in 1:size(U, 2)
        if _alg_signo!(view(U, :, j))
            V[:, j] .*= -1
        end
    end
    return U, Vector{Float64}(F.S), Matrix{Float64}(V')
end
function _alg_simetrica(A)
    return size(A, 1) == size(A, 2) && maximum(abs.(A - A')) <= 1e-8 * max(1.0, maximum(abs.(A)))
end
# Devuelve (valores, vectores) ordenados por valor propio descendente; complejos si los hay
function _alg_eigen(A)
    _alg_cuadrada(A, "Los valores y vectores propios")
    if _alg_simetrica(A)
        E = eigen(Symmetric(A))
        o = sortperm(E.values, rev=true)
        vals = Vector{Float64}(E.values[o])
        V = Matrix{Float64}(E.vectors[:, o])
        for j in 1:size(V, 2)
            _alg_signo!(view(V, :, j))
        end
        return vals, V
    end
    E = eigen(A)
    if all(isreal, E.values)
        vals = real.(E.values)
        o = sortperm(vals, rev=true)
        V = Matrix{Float64}(real.(E.vectors[:, o]))
        for j in 1:size(V, 2)
            _alg_signo!(view(V, :, j))
        end
        return vals[o], V
    end
    o = sortperm(collect(zip(real.(E.values), imag.(E.values))), rev=true)
    return E.values[o], E.vectors[:, o]
end
function _alg_vals_salida(vals)
    return eltype(vals) <: Complex ? hcat(Float64.(real.(vals)), Float64.(imag.(vals))) : reshape(Vector{Float64}(vals), :, 1)
end
function _alg_vecs_salida(V)
    return eltype(V) <: Complex ? hcat(Matrix{Float64}(real.(V)), Matrix{Float64}(imag.(V))) : Matrix{Float64}(V)
end
function _alg_rango(s, A)
    return isempty(s) ? 0 : sum(s .> maximum(size(A)) * eps() * s[1])
end
function _alg_pinv(A)
    U, s, Vt = _alg_svd(A)
    tol = isempty(s) ? 0.0 : maximum(size(A)) * eps() * s[1]
    k = count(x -> x > tol, s)
    return Matrix{Float64}(Vt[1:k, :]' * ((1 ./ s[1:k]) .* U[:, 1:k]'))
end
function _alg_cond(s)
    return s[end] == 0 ? Inf : s[1] / s[end]
end
function _alg_comprobar_regular(A)
    s = svdvals(A)
    if s[end] <= size(A, 1) * eps() * s[1]
        throw(_NevenError("la matriz es singular (o numericamente singular)"))
    end
end
# Apila bloques en vertical; si los anchos difieren rellena con "" a la derecha (nunca falla por forma)
function _alg_apilar(bloques...)
    bs = [b isa AbstractVector ? reshape(b, :, 1) : b for b in bloques]
    w = maximum(size(b, 2) for b in bs)
    if all(size(b, 2) == w for b in bs)
        return reduce(vcat, bs)
    end
    out = Any[]
    for b in bs
        M = Matrix{Any}(fill("", size(b, 1), w))
        M[:, 1:size(b, 2)] = b
        push!(out, M)
    end
    return reduce(vcat, out)
end
function _alg_desc(A, to)
    if to == 1 || to == 2 || to == 3
        L, U, P = _alg_lu(A)
        return to == 1 ? L : (to == 2 ? U : P)
    elseif to == 4 || to == 5
        Q, R = _alg_qr(A)
        return to == 4 ? Q : R
    elseif to == 6 || to == 7 || to == 8
        U, s, Vt = _alg_svd(A)
        return to == 6 ? U : (to == 7 ? reshape(s, :, 1) : Vt)
    elseif to == 9
        return _alg_vals_salida(_alg_eigen(A)[1])
    elseif to == 10
        return _alg_vecs_salida(_alg_eigen(A)[2])
    else
        return _alg_pinv(A)
    end
end
function _alg_prop(A, to)
    if to == 1
        _alg_cuadrada(A, "El determinante")
        return Float64(det(A))
    elseif to == 2
        return Float64(_alg_rango(svdvals(A), A))
    elseif to == 3
        _alg_cuadrada(A, "La traza")
        return Float64(tr(A))
    elseif to == 4
        return Float64(_alg_cond(svdvals(A)))
    elseif to == 5
        return Float64(norm(A))
    elseif to == 6
        return Float64(opnorm(A, 1))
    elseif to == 7
        return Float64(svdvals(A)[1])
    else
        return Float64(opnorm(A, Inf))
    end
end
function _alg_resolver(A, b, to)
    _alg_cuadrada(A, to == 1 ? "Resolver A*x = b" : "La inversa")
    _alg_comprobar_regular(A)
    if to == 2
        return Matrix{Float64}(inv(A))
    end
    if b === nothing
        throw(_NevenError("SetDatosY (b) es obligatorio para la salida 1"))
    end
    if length(b) != size(A, 1)
        throw(_NevenError(string("b tiene ", length(b), " filas y A tiene ", size(A, 1))))
    end
    return reshape(Vector{Float64}(lu(A) \ b), :, 1)
end
# ---------- funciones del contrato ----------
function _alg_entrada(SetDatosX, SetDatosY, TipoOutput, ayuda, usa_b)
    to = _entero(TipoOutput, 0, "TipoOutput"; minimo=0, maximo=length(ayuda))
    if to == 0
        return to, nothing, nothing
    end
    _, A = _matriz_con_encabezado(SetDatosX, "SetDatosX")
    b = nothing
    if usa_b && to == 1
        _, B = _matriz_con_encabezado(SetDatosY, "SetDatosY")
        if size(B, 2) != 1
            throw(_NevenError("SetDatosY debe ser una sola columna con encabezado"))
        end
        b = vec(B)
    end
    return to, A, b
end
"""
Factorizaciones de una matriz: LU, QR, SVD, valores y vectores propios, y pseudoinversa.

# Arguments
- `SetDatosX`: Matriz numérica con encabezado en la primera fila.
- `SetDatosY`: No se usa.
- `Escala`: No se usa.
- `Categorica`: No se usa.
- `Filtro`: No se usa.
- `TipoOutput`: 0 lista las salidas. 1 L, 2 U, 3 P (LU); 4 Q, 5 R (QR); 6 U, 7 valores singulares, 8 Vt (SVD); 9 valores propios, 10 vectores propios; 11 pseudoinversa.
- `SetDatosPredecir`: No se usa.
"""
function Descomposicion(SetDatosX=nothing, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing, TipoOutput=0, SetDatosPredecir=nothing)
    return _ejecutar("J", "Descomposicion", function ()
        to, A, _ = _alg_entrada(SetDatosX, SetDatosY, TipoOutput, _ALG_AYUDA_DESC, false)
        return to == 0 ? copy(_ALG_AYUDA_DESC) : _alg_desc(A, to)
    end)
end
"""
Propiedades de una matriz: determinante, rango, traza, número de condición y normas.

# Arguments
- `SetDatosX`: Matriz numérica con encabezado en la primera fila.
- `SetDatosY`: No se usa.
- `Escala`: No se usa.
- `Categorica`: No se usa.
- `Filtro`: No se usa.
- `TipoOutput`: 0 lista las salidas. 1 determinante, 2 rango, 3 traza, 4 número de condición, 5 norma de Frobenius, 6 norma 1, 7 norma 2, 8 norma infinito.
- `SetDatosPredecir`: No se usa.
"""
function PropiedadesMatriz(SetDatosX=nothing, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing, TipoOutput=0, SetDatosPredecir=nothing)
    return _ejecutar("J", "PropiedadesMatriz", function ()
        to, A, _ = _alg_entrada(SetDatosX, SetDatosY, TipoOutput, _ALG_AYUDA_PROP, false)
        return to == 0 ? copy(_ALG_AYUDA_PROP) : _alg_prop(A, to)
    end)
end
"""
Resuelve el sistema lineal A x = b o calcula la inversa de A.

# Arguments
- `SetDatosX`: Matriz cuadrada A con encabezado en la primera fila.
- `SetDatosY`: Vector b: una sola columna con encabezado. Solo se usa con TipoOutput 1.
- `Escala`: No se usa.
- `Categorica`: No se usa.
- `Filtro`: No se usa.
- `TipoOutput`: 0 lista las salidas. 1 solución x de A x = b, 2 inversa de A.
- `SetDatosPredecir`: No se usa.
"""
function ResolverSistema(SetDatosX=nothing, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing, TipoOutput=0, SetDatosPredecir=nothing)
    return _ejecutar("J", "ResolverSistema", function ()
        to, A, b = _alg_entrada(SetDatosX, SetDatosY, TipoOutput, _ALG_AYUDA_RESOL, true)
        return to == 0 ? copy(_ALG_AYUDA_RESOL) : _alg_resolver(A, b, to)
    end)
end
# ---------- alias antiguo JM_Algebra (entrada sin encabezado, salida numerica) ----------
function _alg_vieja_a_matriz(M)
    A = try
        Float64.(M)
    catch
        throw(_NevenError("la matriz contiene valores no numericos"))
    end
    if ndims(A) == 0
        A = reshape([A], 1, 1)
    elseif ndims(A) == 1
        n = isqrt(length(A))
        n * n == length(A) || throw(_NevenError("la matriz debe ser cuadrada"))
        A = reshape(A, n, n)
    end
    all(isfinite, A) || throw(_NevenError("la matriz contiene valores vacios, NaN o infinitos"))
    return A
end
function _alg_vieja(Matriz, VectorB, TipoOutput)
    to = _entero(TipoOutput, 0, "TipoOutput"; minimo=0, maximo=12)
    if to == 0
        return copy(_ALG_AYUDA_VIEJA)
    end
    A = _alg_vieja_a_matriz(Matriz)
    if to == 1
        return _alg_apilar(_alg_desc(A, 1), _alg_desc(A, 2))
    elseif to == 2
        return _alg_apilar(_alg_desc(A, 4), _alg_desc(A, 5))
    elseif to == 3
        return _alg_apilar(_alg_desc(A, 6), permutedims(_alg_desc(A, 7)), _alg_desc(A, 8))
    elseif to == 4
        return _alg_desc(A, 9)
    elseif to == 5
        return _alg_apilar(permutedims(_alg_desc(A, 9)), _alg_desc(A, 10))
    elseif to == 6
        return _alg_prop(A, 1)
    elseif to == 7
        return _alg_prop(A, 2)
    elseif to == 8
        return reshape([_alg_prop(A, k) for k in 5:8], :, 1)
    elseif to == 9
        return _alg_prop(A, 4)
    elseif to == 10
        return _alg_desc(A, 11)
    elseif to == 11
        return _alg_prop(A, 3)
    end
    if VectorB === nothing || VectorB === missing || (VectorB isa Real && VectorB == 0)
        throw(_NevenError("VectorB es requerido para resolver Ax=b"))
    end
    b = try
        Float64.(vec(VectorB))
    catch
        throw(_NevenError("VectorB contiene valores no numericos"))
    end
    return _alg_resolver(A, b, 1)
end
"""
Álgebra lineal con matriz sin encabezado: factorizaciones, propiedades y sistemas lineales. Se conserva por compatibilidad; prefiera Descomposición, PropiedadesMatriz o ResolverSistema.

# Arguments
- `Matriz`: Matriz numérica sin encabezado.
- `VectorB`: Vector b del sistema A x = b; solo se usa con TipoOutput 12.
- `TipoOutput`: 0 lista las 12 salidas. 1 LU, 2 QR, 3 SVD, 4 valores propios, 5 vectores propios, 6 determinante, 7 rango, 8 norma, 9 condición, 10 pseudoinversa, 11 traza, 12 resolver A x = b.
"""
function JM_Algebra(Matriz, VectorB=nothing, TipoOutput=0)
    try
        return _alg_vieja(Matriz, VectorB, TipoOutput)
    catch e
        if e isa _NevenError
            return string("#NEVEN! JM_Algebra: ", e.msg)
        end
        io = IOBuffer()
        showerror(io, e, catch_backtrace())
        println(stderr, "NEVEN JM_Algebra: ", String(take!(io)))
        return string("#NEVEN! JM_Algebra: error interno: ", first(split(sprint(showerror, e), '\n')))
    end
end

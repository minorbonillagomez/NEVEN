# J4XCL - ANALISIS DE COMPONENTES PRINCIPALES (ACP)
# Misma firma, mismas salidas y mismos numeros que R.ACP (princomp con cor=TRUE). Paridad D10.
# Paquetes: LinearAlgebra y Statistics (stdlib, ya en la sysimage). Ayudantes en J4XCL-0-Contrato.jl.
using LinearAlgebra, Statistics
const _ACP_AYUDA = String[
    "[01] Matriz de Correlaciones",
    "[02] Matriz de Covarianza",
    "[03] Gráfico de Correlaciones",
    "[04] Componentes Principales",
    "[05] Coordenadas de Individuos",
    "[06] COS^2 de Individuos",
    "[07] Contribución de individuos",
    "[08] Aporte a la Varianza del CP(i)",
    "[09] COS^2 de variables",
    "[10] Contribución de variables",
    "[11] Predicción fuera de muestra",
    "[12] Gráfico Biplot",
    "[13] Tabla_Completa_Outputs",
    "[14] Informe visual en el Viewer"]
# Ajuste unico: todas las salidas leen de aqui. Coordenadas con divisor n (como princomp),
# covarianza con n-1, signo de cada vector propio con el primer elemento no negativo (fix_sign).
function _acp_ajustar(X::Matrix{Float64}, nombres)
    n, p = size(X)
    m = vec(mean(X, dims=1))
    sn = vec(std(X, dims=1, corrected=false))
    for j in 1:p
        if !(sn[j] > 0)
            throw(_NevenError(string("la variable '", nombres[j], "' es constante")))
        end
    end
    R = cor(X)
    local E
    try
        E = eigen(Symmetric(R))
    catch e
        println(stderr, "NEVEN J.ACP: ", sprint(showerror, e))
        throw(_NevenError("fallo numerico en la descomposicion propia"))
    end
    o = sortperm(E.values, rev=true)
    lambda = max.(E.values[o], 0.0)
    V = E.vectors[:, o]
    for j in 1:p
        if V[1, j] < 0
            V[:, j] .*= -1
        end
    end
    Z = (X .- m') ./ sn'
    S = Z * V
    return (n=n, p=p, nombres=nombres, X=X, m=m, sn=sn, R=R, lambda=lambda, V=V, Z=Z, S=S,
            comps=String["Comp." * string(k) for k in 1:p])
end
# Disposicion con rotulos: fila de encabezado y, si hay nombres de fila, columna de nombres con esquina ""
function _acp_tabla(M, columnas; filas=nothing)
    n, p = size(M)
    if filas === nothing
        T = Matrix{Any}(undef, n + 1, p)
        T[1, :] = columnas
        T[2:end, :] = M
    else
        T = Matrix{Any}(undef, n + 1, p + 1)
        T[1, 1] = ""
        T[1, 2:end] = columnas
        T[2:end, 1] = filas
        T[2:end, 2:end] = M
    end
    return T
end
# Salida 13: tabla larga Seccion, Parametro, Metrica, Valor
function _acp_tabla_completa(a)
    filas = Any[Any["Seccion", "Parametro", "Metrica", "Valor"],
                Any["Resumen", "Observaciones", "n", Float64(a.n)],
                Any["Resumen", "Variables", "p", Float64(a.p)]]
    prop = a.lambda ./ sum(a.lambda)
    acum = cumsum(prop)
    for k in 1:a.p
        push!(filas, Any["ValoresPropios", a.comps[k], "ValorPropio", a.lambda[k]])
        push!(filas, Any["ValoresPropios", a.comps[k], "Varianza", prop[k]])
        push!(filas, Any["ValoresPropios", a.comps[k], "Acumulado", acum[k]])
    end
    for k in 1:a.p, j in 1:a.p
        push!(filas, Any["Cargas", a.nombres[j], a.comps[k], a.V[j, k]])
    end
    for j in 1:a.p
        push!(filas, Any["Centro", a.nombres[j], "Media", a.m[j]])
    end
    for j in 1:a.p
        push!(filas, Any["Escala", a.nombres[j], "DesvEstandar_n", a.sn[j]])
    end
    return permutedims(reduce(hcat, filas))
end
# Datos de los graficos 3 y 12 (el cableado al visor queda pendiente)
_acp_datos_correlaciones(a) = a.R
function _acp_datos_biplot(a)
    k = min(2, a.p)
    coord = a.S[:, 1:k]
    cargas = a.V[:, 1:k]
    factor = maximum(abs.(coord)) / maximum(abs.(cargas)) * 0.8
    return (coordenadas=coord, cargas=cargas .* factor, varianza_pct=round.(a.lambda[1:k] ./ sum(a.lambda) .* 100, digits=1))
end
function _acp_informe(a)
    var_exp = a.lambda ./ sum(a.lambda)
    metrics = [("Componentes", a.p), ("VarPC1", round(var_exp[1] * 100, digits=2)), ("N", a.n), ("Variables", a.p)]
    importances = [("PC" * string(k), round(var_exp[k], digits=4)) for k in 1:a.p]
    params = [("Algoritmo", "ACP / PCA"), ("Componentes", string(a.p)), ("Plataforma", "Julia / LinearAlgebra")]
    try
        return _ml_html_report("ACP (PCA)", metrics, importances, nothing, nothing, params)
    catch e
        println(stderr, "NEVEN J.ACP: ", sprint(showerror, e))
        throw(_NevenError("no se pudo escribir el informe en C:/NEVEN/workspace/ml-report.html"))
    end
end
function _acp_principal(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir)
    to = _entero(TipoOutput, 0, "TipoOutput")
    if to == 0
        return copy(_ACP_AYUDA)
    end
    if to < 0 || to > 14
        throw(_NevenError(string("TipoOutput ", to, " no existe; use 0 para ver las salidas")))
    end
    esc = _entero(Escala, 0, "Escala"; minimo=0, maximo=1)
    _entero(Categorica, 0, "Categorica"; minimo=0, maximo=2)
    if to == 3 || to == 12
        throw(_NevenError(string("la salida ", to, to == 3 ? " (grafico de correlaciones)" : " (biplot)",
                                 " requiere el visor de NEVEN, aun no disponible")))
    end
    nombres, X0 = _matriz_con_encabezado(SetDatosX, "SetDatosX";
        msg_texto="Categorica aun no esta disponible en J.ACP; use solo columnas numericas")
    keep = _mascara_filtro(Filtro, size(X0, 1))
    X0 = X0[keep, :]
    n, p = size(X0)
    if n < 2 || n < p
        throw(_NevenError(string("quedan ", n, " filas y ", p, " variables: se necesitan al menos tantas filas como variables")))
    end
    X = X0
    if esc == 1
        for j in 1:p
            if !(std(X0[:, j]) > 0)
                throw(_NevenError(string("la variable '", nombres[j], "' es constante")))
            end
        end
        X = (X0 .- mean(X0, dims=1)) ./ std(X0, dims=1)
    end
    a = _acp_ajustar(X, nombres)
    if to == 1
        return _acp_tabla(a.R, nombres; filas=nombres)
    elseif to == 2
        return _acp_tabla(cov(X), nombres; filas=nombres)
    elseif to == 4
        return _acp_tabla(vcat(a.V, a.lambda'), a.comps; filas=vcat(nombres, "SIGMA_2"))
    elseif to == 5
        return _acp_tabla(a.S, a.comps)
    elseif to == 6
        d2 = vec(sum(a.Z .^ 2, dims=2))
        return _acp_tabla(a.S .^ 2 ./ d2, a.comps)
    elseif to == 7
        return _acp_tabla(100 .* a.S .^ 2 ./ (a.n .* a.lambda'), a.comps)
    elseif to == 8
        prop = a.lambda ./ sum(a.lambda)
        return _acp_tabla(hcat(a.lambda, prop, cumsum(prop)),
                          ["Valores Propios", "Aporte a la Varianza", "Aporte Acumulado"]; filas=a.comps)
    elseif to == 9
        return _acp_tabla((a.V .* sqrt.(a.lambda)') .^ 2, a.comps; filas=nombres)
    elseif to == 10
        cs = (a.V .* sqrt.(a.lambda)') .^ 2
        return _acp_tabla(cs .* 100 ./ sum(cs, dims=1), a.comps; filas=nombres)
    elseif to == 11
        nuevo = SetDatosPredecir
        sin_datos = nuevo === nothing || nuevo === missing || (nuevo isa AbstractArray && size(nuevo, 1) < 2)
        if sin_datos
            return _acp_tabla(a.S, a.comps)
        end
        _, N = _matriz_con_encabezado(nuevo, "SetDatosPredecir")
        if size(N, 2) != p
            throw(_NevenError("SetDatosPredecir debe tener las mismas columnas que SetDatosX"))
        end
        a0 = esc == 1 ? _acp_ajustar(X0, nombres) : a
        P = ((N .- a0.m') ./ a0.sn') * a0.V
        return _acp_tabla(P, ["R4XCL_PrediccionFueraDeMuestra." * c for c in a0.comps])
    elseif to == 13
        return _acp_tabla_completa(a)
    else
        return _acp_informe(a)
    end
end
# Forma antigua (transitoria): ACP(datos, n_componentes, TipoOutput) sin encabezado, salidas 0 a 5.
# Se retira cuando ML.xlsx use la firma nueva.
function _acp_legado(SetDatosX, n_componentes, TipoOutput)
    X = Float64.(SetDatosX); n, p = size(X)
    nc = min(Int(n_componentes), p, n)
    to = Int(TipoOutput)
    if to == 0
        return String["=== PCA (n=" * string(nc) * ") -- Outputs Disponibles ===",
            "[0] Esta lista",
            "[1] Varianza explicada por componente",
            "[2] Loadings (pesos)",
            "[3] Coordenadas (scores)",
            "[4] Eigenvalues",
            "[5] Resumen completo"]
    end
    mu = mean(X, dims=1); sigma = std(X, dims=1)
    sigma[sigma .== 0] .= 1.0
    Z = (X .- mu) ./ sigma
    C = (Z' * Z) / (n - 1)
    ev, evec = eigen(Symmetric(C))
    idx = sortperm(ev, rev=true)
    ev = ev[idx]; evec = evec[:, idx]
    ve = ev[1:nc] ./ sum(ev)
    coords = Z * evec[:, 1:nc]
    if to == 1
        r = String["=== PCA (n=" * string(nc) * ") -- Varianza Explicada ==="]
        acum = 0.0
        for i in 1:nc; acum += ve[i]
            push!(r, "  PC" * string(i) * ": " * string(round(ve[i]*100, digits=2)) * "% (acum: " * string(round(acum*100, digits=2)) * "%)")
        end
        push!(r, ""); push!(r, "Total: " * string(round(acum*100, digits=2)) * "%")
        return r
    elseif to == 2
        r = String["=== PCA -- Loadings ==="]
        for i in 1:nc
            push!(r, "  PC" * string(i) * ": " * join([string(round(evec[j,i], digits=4)) for j in 1:p], ", "))
        end
        return r
    elseif to == 3
        return coords
    elseif to == 4
        r = String["=== PCA -- Eigenvalues ==="]
        for i in 1:min(p, 10)
            push!(r, "  L" * string(i) * ": " * string(round(ev[i], digits=4)))
        end
        return r
    elseif to == 5
        importances = [("PC" * string(i), round(ve[i], digits=4)) for i in 1:nc]
        metrics = [("Componentes", nc), ("VarTotal", round(sum(ve)*100, digits=2)), ("N", n), ("Variables", p)]
        params = [("Algoritmo", "ACP / PCA"), ("Componentes", string(nc)), ("Plataforma", "Julia puro")]
        return _ml_html_report("ACP (PCA)", metrics, importances, nothing, nothing, params)
    end
    return String["TipoOutput no valido"]
end
"""
    ACP(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir)
Analisis de Componentes Principales. TipoOutput 0 lista las salidas (0 a 14). SetDatosY no se usa.
"""
function ACP(SetDatosX=nothing, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing, TipoOutput=0, SetDatosPredecir=nothing)
    if SetDatosY isa Real && !(SetDatosY isa Bool)
        return _ejecutar("J", "ACP", () -> _acp_legado(SetDatosX, SetDatosY, Escala))
    end
    return _ejecutar("J", "ACP", () -> _acp_principal(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir))
end
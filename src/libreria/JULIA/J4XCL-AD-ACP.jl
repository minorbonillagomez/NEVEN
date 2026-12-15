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
# Datos de los graficos 3 y 12 (se publican en el visor, mismo grafico que R.ACP)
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
    elseif to == 3
        return _neven_visor(_nv_heatmap(_acp_datos_correlaciones(a), nombres, nombres;
                                        titulo="Grafico de correlaciones", zmin=-1, zmax=1);
                            nombre="ACP.3", titulo="Grafico de correlaciones", huella=nombres)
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
    elseif to == 12
        p < 2 && throw(_NevenError("el biplot necesita al menos 2 variables"))
        b = _acp_datos_biplot(a)
        return _neven_visor(_nv_biplot(b.coordenadas, b.cargas, b.varianza_pct, nombres, "Biplot ACP");
                            nombre="ACP.12", titulo="Biplot ACP", huella=nombres)
    elseif to == 13
        return _acp_tabla_completa(a)
    else
        return _acp_informe(a)
    end
end
"""
Analisis de Componentes Principales sobre las columnas numericas de SetDatosX, con las mismas salidas que R.ACP.

# Arguments
- `SetDatosX`: Datos numericos con encabezado en la primera fila; una variable por columna.
- `SetDatosY`: No se usa. Dejar vacio.
- `Escala`: 0 = variables sin estandarizar (Default), 1 = variables estandarizadas.
- `Categorica`: 0 (Default). Las variables categoricas aun no estan disponibles en J.ACP.
- `Filtro`: Opcional. Columna con encabezado y una celda por fila de datos: 0, vacio o texto incluye la fila; otro numero la excluye.
- `TipoOutput`: 0 lista las salidas. 1 correlaciones, 2 covarianza, 3 grafico, 4 componentes, 5 coordenadas, 8 varianza, 11 prediccion, 12 biplot, 13 tabla completa, 14 informe. Default 0.
- `SetDatosPredecir`: Opcional. Datos nuevos con encabezado y las mismas columnas que SetDatosX; solo con TipoOutput 11.
"""
function ACP(SetDatosX=nothing, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing, TipoOutput=0, SetDatosPredecir=nothing)
    if SetDatosY isa Real && !(SetDatosY isa Bool)
        return _err("J", "ACP", "la posicion 2 es SetDatosY (rango); use =J.ACP(Datos,,Escala,,,TipoOutput)")
    end
    return _ejecutar("J", "ACP", () -> _acp_principal(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir))
end
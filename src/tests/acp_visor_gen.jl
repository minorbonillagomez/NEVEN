# Genera los graficos de ACP (TipoOutput 3 y 12) de J.ACP en NEVEN_HOME\bridge\visor para la prueba de paridad
# tests/test_acp_visor_paridad.py. Ejecutar desde src: julia tests/acp_visor_gen.jl
const _LIB = joinpath(@__DIR__, "..", "libreria", "JULIA")
_ml_html_report(args...) = "ruta-informe"
include(joinpath(_LIB, "J4XCL-0-Contrato.jl"))
include(joinpath(_LIB, "J4XCL-Visor.jl"))
include(joinpath(_LIB, "J4XCL-AD-ACP.jl"))
function _csv(f)
    filas = [split(l, ",") for l in readlines(joinpath(@__DIR__, "data", "acp", f)) if !isempty(l)]
    X = Matrix{Any}(undef, length(filas), length(filas[1]))
    for (i, fila) in enumerate(filas), (j, c) in enumerate(fila)
        c = strip(c, '"')
        X[i, j] = i == 1 ? c : parse(Float64, c)
    end
    return X
end
for d in ("iris", "sint"), t in (3.0, 12.0)
    println(d, "|", Int(t), "|", ACP(_csv(d * ".csv"), nothing, 0.0, 0.0, nothing, t))
end
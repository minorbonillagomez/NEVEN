# Prueba de J.ResolverEDO contra soluciones analiticas. No usa Excel ni escribe archivos.
# Uso: julia probar_ResolverEDO.jl   (con -J C:\NEVEN\neven_julia.dll solo si ese archivo existe)
# Sale con codigo 0 solo si todos los errores maximos son <= 1e-6 y todos los casos de error devuelven
# el texto "#NEVEN! J.ResolverEDO: ...".
# Los rangos se construyen como los entrega Excel: Matrix{Any} con el encabezado en la fila 1.
include(joinpath(@__DIR__, "usr_ResolverEDO.jl"))

ok = true
function verificar(nombre, cond, detalle="")
    global ok
    println(rpad(nombre, 62), cond ? "OK   " : "FALLA", " ", detalle)
    cond || (ok = false)
end

# 1. Decaimiento exponencial y' = -k y, y(0) = 1, k = 0.5, t en [0, 10]. Solucion: exp(-k t)
X = Any["y"; 1.0;;]
P = Any["k"; 0.5;;]
r = ResolverEDO(X, P, 0, 0, nothing, 1, nothing, "-k*y", 0, 10, 101)
verificar("decaimiento: devuelve matriz con encabezado t, y", r isa AbstractMatrix && r[1, 1] == "t" && r[1, 2] == "y" && size(r) == (102, 2))
t = Float64.(r[2:end, 1]); y = Float64.(r[2:end, 2])
e1 = maximum(abs.(y .- exp.(-0.5 .* t)))
println("   error maximo del decaimiento = ", e1)
verificar("decaimiento: error maximo <= 1e-6", e1 <= 1e-6, string(e1))
verificar("decaimiento: t va de 0 a 10 en 101 instantes", t[1] == 0.0 && t[end] == 10.0 && length(t) == 101)

# 2. Oscilador armonico x' = v, v' = -w^2 x, x(0) = 1, v(0) = 0, w = 2. Solucion: x = cos(w t), v = -w sin(w t)
X = Any["x" "v"; 1.0 0.0]
P = Any["w"; 2.0;;]
r = ResolverEDO(X, P, 0, 0, nothing, 1, nothing, "v; -w^2*x", 0, 10, 1001)
t = Float64.(r[2:end, 1]); x = Float64.(r[2:end, 2]); v = Float64.(r[2:end, 3])
ex = maximum(abs.(x .- cos.(2 .* t)))
ev = maximum(abs.(v .+ 2 .* sin.(2 .* t)))
println("   error maximo de x = ", ex, "; error maximo de v = ", ev)
verificar("oscilador: error maximo de x <= 1e-6", ex <= 1e-6, string(ex))
verificar("oscilador: error maximo de v <= 1e-6", ev <= 1e-6, string(ev))

# 3. Ecuacion no autonoma con t y pi: y' = cos(t) * y, y(0) = 1. Solucion: exp(sin(t))
r = ResolverEDO(Any["y"; 1.0;;], nothing, 0, 0, nothing, 1, nothing, "cos(t)*y", 0, 2 * pi, 201)
t = Float64.(r[2:end, 1]); y = Float64.(r[2:end, 2])
e3 = maximum(abs.(y .- exp.(sin.(t))))
println("   error maximo de la ecuacion con t = ", e3)
verificar("y' = cos(t) y: error maximo <= 1e-6", e3 <= 1e-6, string(e3))

# 4. Salidas 0, 2 y 3
r0 = ResolverEDO(X, P, 0, 0, nothing, 0)
verificar("TipoOutput 0: ayuda sin datos", r0 isa AbstractMatrix && r0[1, 1] == "TipoOutput" && size(r0, 1) == 5)
r2 = ResolverEDO(X, P, 0, 0, nothing, 2, nothing, "v; -w^2*x", 0, 10, 101)
verificar("TipoOutput 2: estado final = cos(20), -2 sin(20)",
          abs(r2[2, 2] - cos(20)) <= 1e-6 && abs(r2[3, 2] + 2 * sin(20)) <= 1e-6, string(r2[2:3, 2]))
r3 = ResolverEDO(X, P, 0, 0, nothing, 3, nothing, "v; -w^2*x", 0, 10, 101)
verificar("TipoOutput 3: diagnostico con razon error/tolerancia <= 1", r3 isa AbstractMatrix && r3[4, 2] <= 1.0, string(r3[2:end, 2]))

# 5. Errores: todos deben volver como texto "#NEVEN! J.ResolverEDO: ..." en una linea de 300 caracteres como maximo
casos = [
    ("funcion no permitida (foo)",           () -> ResolverEDO(X, P, 0, 0, nothing, 1, nothing, "v; -foo(x)", 0, 10, 11)),
    ("ejecucion de codigo (run)",            () -> ResolverEDO(X, P, 0, 0, nothing, 1, nothing, "v; run(`dir`)", 0, 10, 11)),
    ("asignacion en la ecuacion",            () -> ResolverEDO(X, P, 0, 0, nothing, 1, nothing, "v; x = 1", 0, 10, 11)),
    ("simbolo desconocido (z)",              () -> ResolverEDO(X, P, 0, 0, nothing, 1, nothing, "v; -z*x", 0, 10, 11)),
    ("ecuaciones de menos",                  () -> ResolverEDO(X, P, 0, 0, nothing, 1, nothing, "v", 0, 10, 11)),
    ("ecuaciones de mas",                    () -> ResolverEDO(X, P, 0, 0, nothing, 1, nothing, "v; -x; x", 0, 10, 11)),
    ("sin ecuaciones",                       () -> ResolverEDO(X, P, 0, 0, nothing, 1, nothing, nothing, 0, 10, 11)),
    ("TFinal <= TInicial",                   () -> ResolverEDO(X, P, 0, 0, nothing, 1, nothing, "v; -w^2*x", 5, 5, 11)),
    ("TFinal vacio",                         () -> ResolverEDO(X, P, 0, 0, nothing, 1, nothing, "v; -w^2*x", 0, nothing, 11)),
    ("celda vacia en SetDatosX",             () -> ResolverEDO(Any["x" "v"; 1.0 nothing], P, 0, 0, nothing, 1, nothing, "v; -w^2*x", 0, 10, 11)),
    ("NaN en los parametros",                () -> ResolverEDO(X, Any["w"; NaN;;], 0, 0, nothing, 1, nothing, "v; -w^2*x", 0, 10, 11)),
    ("Inf en SetDatosX",                     () -> ResolverEDO(Any["x" "v"; Inf 0.0], P, 0, 0, nothing, 1, nothing, "v; -w^2*x", 0, 10, 11)),
    ("texto en un valor",                    () -> ResolverEDO(Any["x" "v"; "a" 0.0], P, 0, 0, nothing, 1, nothing, "v; -w^2*x", 0, 10, 11)),
    ("TipoOutput inexistente",               () -> ResolverEDO(X, P, 0, 0, nothing, 9, nothing, "v; -w^2*x", 0, 10, 11)),
    ("NPuntos no entero",                    () -> ResolverEDO(X, P, 0, 0, nothing, 1, nothing, "v; -w^2*x", 0, 10, 10.5)),
    ("Tolerancia fuera de rango",            () -> ResolverEDO(X, P, 0, 0, nothing, 1, nothing, "v; -w^2*x", 0, 10, 11, 0.5)),
    ("nombre reservado como variable",       () -> ResolverEDO(Any["sin"; 1.0;;], nothing, 0, 0, nothing, 1, nothing, "-sin", 0, 10, 11)),
    ("solucion que explota (y' = y^2, y(0)=1 en [0, 2])", () -> ResolverEDO(Any["y"; 1.0;;], nothing, 0, 0, nothing, 1, nothing, "y^2", 0, 2, 11)),
    ("SetDatosX sin encabezado y 2 filas",   () -> ResolverEDO(Any[1.0 0.0; 2.0 0.0], P, 0, 0, nothing, 1, nothing, "v; -w^2*x", 0, 10, 11)),
]
for (nombre, f) in casos
    local res = f()
    verificar("error: " * nombre, res isa String && startswith(res, "#NEVEN! J.ResolverEDO: ") && !occursin('\n', res) && length(res) <= 300, res isa String ? res : "no es texto")
end

println(ok ? "RESULTADO: todas las comprobaciones pasaron" : "RESULTADO: hay comprobaciones que fallaron")
exit(ok ? 0 : 1)

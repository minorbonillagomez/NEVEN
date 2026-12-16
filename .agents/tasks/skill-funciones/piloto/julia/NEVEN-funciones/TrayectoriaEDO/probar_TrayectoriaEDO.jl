# Prueba de TrayectoriaEDO contra soluciones analiticas. Salida 0 solo si todo pasa.
# Ejecutar: julia -J C:\NEVEN\neven_julia.dll probar_TrayectoriaEDO.jl
include(joinpath(@__DIR__, "usr_TrayectoriaEDO.jl"))

fallas = String[]
function _chk(nombre, cond, detalle="")
    println((cond ? "OK   " : "FALLA"), " ", nombre, " ", detalle)
    cond || push!(fallas, nombre)
end

# Rangos como los entrega Excel: matriz con el encabezado en la fila 1
function rango(enc, filas)
    M = Matrix{Any}(undef, length(filas) + 1, length(enc))
    for (j, h) in enumerate(enc); M[1, j] = h; end
    for (i, f) in enumerate(filas), (j, v) in enumerate(f); M[i+1, j] = v; end
    return M
end
EX(filas) = rango(["Variable", "Ecuación", "Inicial"], filas)
PA(filas) = rango(["Parámetro", "Valor"], filas)

# 1. Decaimiento exponencial x' = -k x, x(0)=1, k=0.5: x(t) = exp(-k t)
k = 0.5
S = TrayectoriaEDO(EX([("x", "-k*x", 1.0)]), PA([("k", k)]), 0, 0, nothing, 1, nothing, 0, 10, 201)
_chk("decaimiento: devuelve matriz", S isa Matrix, string(typeof(S)))
if S isa Matrix
    t = Float64.(S[2:end, 1]); x = Float64.(S[2:end, 2])
    d = maximum(abs.(x .- exp.(-k .* t)))
    _chk("decaimiento: encabezado", S[1, 1] == "Tiempo" && S[1, 2] == "x")
    _chk("decaimiento: 201 filas y t de 0 a 10", size(S, 1) == 202 && t[1] == 0.0 && t[end] == 10.0)
    _chk("decaimiento: dif max < 1e-6", d < 1e-6, "dif max = $d")
    println("DIF_DECAIMIENTO = ", d)
end

# 2. Oscilador armonico x' = v, v' = -w^2 x, x(0)=1, v(0)=0, w=2: x = cos(wt), v = -w sin(wt)
w = 2.0
S = TrayectoriaEDO(EX([("x", "v", 1.0), ("v", "-w^2*x", 0.0)]), PA([("w", w)]), 0, 0, nothing, 1, nothing, 0, 20, 401)
_chk("oscilador: devuelve matriz", S isa Matrix, string(typeof(S)))
if S isa Matrix
    t = Float64.(S[2:end, 1]); x = Float64.(S[2:end, 2]); v = Float64.(S[2:end, 3])
    dx = maximum(abs.(x .- cos.(w .* t))); dv = maximum(abs.(v .+ w .* sin.(w .* t)))
    _chk("oscilador: dif max x < 1e-6", dx < 1e-6, "dif max = $dx")
    _chk("oscilador: dif max v < 1e-6", dv < 1e-6, "dif max = $dv")
    println("DIF_OSCILADOR_X = ", dx)
    println("DIF_OSCILADOR_V = ", dv)
end

# 3. Dependencia explicita de t y TInicial distinto de 0: x' = cos(t), x(1)=sin(1) -> x = sin(t)
S = TrayectoriaEDO(EX([("x", "cos(t)", sin(1.0))]), nothing, 0, 0, nothing, 1, nothing, 1, 8, 101)
if S isa Matrix
    t = Float64.(S[2:end, 1]); x = Float64.(S[2:end, 2])
    d = maximum(abs.(x .- sin.(t)))
    _chk("forzado en t: dif max < 1e-6", d < 1e-6, "dif max = $d")
    println("DIF_FORZADO = ", d)
else
    _chk("forzado en t: devuelve matriz", false, string(S))
end

# 4. Omitidos: parametros y puntos por defecto (nothing)
S = TrayectoriaEDO(EX([("x", "-x", 1.0)]), nothing, nothing, nothing, nothing, 1, nothing, nothing, 1.0)
_chk("omitidos: 101 puntos por defecto", S isa Matrix && size(S, 1) == 102, S isa Matrix ? "" : string(S))

# 5. TipoOutput 0 sin datos
A = TrayectoriaEDO(nothing, nothing, 0, 0, nothing, 0)
_chk("TipoOutput 0 sin datos", A isa Matrix && A[1, 1] == "TipoOutput" && size(A, 1) == 3)

# 6. Errores: todos devuelven '#NEVEN! J.TrayectoriaEDO: ...' en una linea de <= 300 caracteres
function _err(nombre, r)
    ok = r isa String && startswith(r, "#NEVEN! J.TrayectoriaEDO: ") && length(r) <= 300 && !occursin('\n', r)
    _chk("error: " * nombre, ok, string(r))
end
okX = EX([("x", "-x", 1.0)])
_err("datos vacios", TrayectoriaEDO(nothing, nothing, 0, 0, nothing, 1, nothing, 0, 1))
_err("solo encabezado", TrayectoriaEDO(rango(["Variable", "Ecuación", "Inicial"], []), nothing, 0, 0, nothing, 1, nothing, 0, 1))
_err("nombre no permitido", TrayectoriaEDO(EX([("x", "-run(x)", 1.0)]), nothing, 0, 0, nothing, 1, nothing, 0, 1))
_err("comando del sistema", TrayectoriaEDO(EX([("x", "read(x)", 1.0)]), nothing, 0, 0, nothing, 1, nothing, 0, 1))
_err("simbolo extraño", TrayectoriaEDO(EX([("x", "x; 1", 1.0)]), nothing, 0, 0, nothing, 1, nothing, 0, 1))
_err("nombre sin definir", TrayectoriaEDO(EX([("x", "-k*x", 1.0)]), nothing, 0, 0, nothing, 1, nothing, 0, 1))
_err("parentesis", TrayectoriaEDO(EX([("x", "-(x", 1.0)]), nothing, 0, 0, nothing, 1, nothing, 0, 1))
_err("condicion inicial texto", TrayectoriaEDO(EX([("x", "-x", "abc")]), nothing, 0, 0, nothing, 1, nothing, 0, 1))
_err("falta TFinal", TrayectoriaEDO(okX, nothing, 0, 0, nothing, 1))
_err("TFinal <= TInicial", TrayectoriaEDO(okX, nothing, 0, 0, nothing, 1, nothing, 5, 5))
_err("Puntos fuera de rango", TrayectoriaEDO(okX, nothing, 0, 0, nothing, 1, nothing, 0, 1, 1))
_err("Tolerancia fuera de rango", TrayectoriaEDO(okX, nothing, 0, 0, nothing, 1, nothing, 0, 1, 10, 0.5))
_err("TipoOutput inexistente", TrayectoriaEDO(okX, nothing, 0, 0, nothing, 9, nothing, 0, 1))
_err("variable repetida", TrayectoriaEDO(EX([("x", "-x", 1.0), ("x", "x", 1.0)]), nothing, 0, 0, nothing, 1, nothing, 0, 1))
_err("explosion en tiempo finito", TrayectoriaEDO(EX([("x", "x^2", 1.0)]), nothing, 0, 0, nothing, 1, nothing, 0, 5))

if isempty(fallas)
    println("RESULTADO: todas las pruebas pasan")
    exit(0)
else
    println("RESULTADO: FALLAN ", length(fallas), ": ", join(fallas, "; "))
    exit(1)
end

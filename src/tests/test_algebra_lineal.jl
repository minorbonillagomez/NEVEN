# Pruebas de J.Descomposicion, J.PropiedadesMatriz, J.ResolverSistema y el alias JM_Algebra.
# Sin Excel ni sysimage. Ejecutar:  julia src/tests/test_algebra_lineal.jl
using Test, LinearAlgebra
const _LIB = joinpath(@__DIR__, "..", "libreria", "JULIA")
const _DAT = joinpath(@__DIR__, "data", "algebra")
include(joinpath(_LIB, "J4XCL-0-Contrato.jl"))
include(joinpath(_LIB, "J4XCL-MT-AlgebraLineal.jl"))
# Rango de Excel con encabezado en la fila 1
conh(M) = vcat(permutedims(String["C$j" for j in 1:size(M, 2)]), Matrix{Any}(M))
colh(v) = vcat(Any["b"], Any[x for x in v])
const A1 = [4.0 3 2 1; 3 5 1 2; 2 1 6 3; 1 2 3 7] + [0.0 1 0 0; 0 0 2 0; 0 0 0 3; 1 0 0 0]
const A2 = [4.0 1 0.5; 1 3 0.2; 0.5 0.2 2]
const H6 = [1 / (i + j - 1) for i in 1:6, j in 1:6]
const R1 = [1.0 2 3; 4 5 6; 7 8 10; 2 1 0]
const ROT = [0.0 -1; 1 0]
const b6 = Float64.(1:6)
D(A, to) = Descomposicion(conh(A), nothing, 0, 0, nothing, to)
P(A, to) = PropiedadesMatriz(conh(A), nothing, 0, 0, nothing, to)
@testset "Descomposicion contra LinearAlgebra" begin
    for A in (A1, A2, H6)
        F = lu(A)
        @test D(A, 1) ≈ Matrix(F.L) rtol=1e-12
        @test D(A, 2) ≈ Matrix(F.U) rtol=1e-12
        @test D(A, 3) * A ≈ D(A, 1) * D(A, 2) atol=1e-13
        @test D(A, 4) * D(A, 5) ≈ A rtol=1e-12
        @test all(>=(0), diag(D(A, 5)))
        @test D(A, 4)' * D(A, 4) ≈ I atol=1e-12
        S = svd(A)
        @test vec(D(A, 7)) ≈ S.S rtol=1e-12
        @test D(A, 6) * Diagonal(vec(D(A, 7))) * D(A, 8) ≈ A rtol=1e-11
        @test A * D(A, 11) * A ≈ A rtol=1e-8
    end
    @test D(A2, 11) ≈ pinv(A2) rtol=1e-12
    @test vec(D(A2, 9)) ≈ sort(eigvals(Symmetric(A2)), rev=true) rtol=1e-12
    V = D(A2, 10)
    @test A2 * V ≈ V * Diagonal(vec(D(A2, 9))) rtol=1e-11
    @test all(V[findfirst(x -> abs(x) > 1e-10, V[:, j]), j] > 0 for j in 1:3)
    @test vec(D(A1, 9)) ≈ sort(real.(eigvals(A1)), rev=true) rtol=1e-10
    # Rectangular
    @test size(D(R1, 4)) == (4, 3)
    @test D(R1, 4) * D(R1, 5) ≈ R1 rtol=1e-12
    @test D(R1, 3) * R1 ≈ D(R1, 1) * D(R1, 2) atol=1e-13
    @test D(R1, 11) ≈ pinv(R1) rtol=1e-10
    # Valores propios complejos: salida [Re Im], vectores en bloques [Re Im]
    @test D(ROT, 9) ≈ [0.0 1; 0 -1] atol=1e-14
    W = D(ROT, 10)
    @test size(W) == (2, 4)
    @test eltype(W) == Float64
end
@testset "PropiedadesMatriz contra LinearAlgebra" begin
    for A in (A1, A2, H6)
        s = svdvals(A)
        @test P(A, 1) ≈ det(A) rtol=1e-12
        @test P(A, 2) == rank(A)
        @test P(A, 3) ≈ tr(A) rtol=1e-14
        @test P(A, 4) ≈ s[1] / s[end] rtol=1e-12
        @test P(A, 5) ≈ norm(A) rtol=1e-14
        @test P(A, 6) ≈ opnorm(A, 1) rtol=1e-14
        @test P(A, 7) ≈ s[1] rtol=1e-12
        @test P(A, 8) ≈ opnorm(A, Inf) rtol=1e-14
    end
    @test P(R1, 2) == 3
    @test P([1.0 2; 2 4], 2) == 1
    @test P(A1, 1) isa Float64
end
@testset "ResolverSistema" begin
    b = [1.0, 2, 3, 4]
    x = ResolverSistema(conh(A1), colh(b), 0, 0, nothing, 1)
    @test size(x) == (4, 1)
    @test x isa Matrix{Float64}
    @test vec(x) ≈ A1 \ b rtol=1e-12
    @test ResolverSistema(conh(A1), nothing, 0, 0, nothing, 2) ≈ inv(A1) rtol=1e-12
    xh = vec(ResolverSistema(conh(H6), colh(b6), 0, 0, nothing, 1))
    ref = H6 \ b6
    @test norm(xh - ref) / norm(ref) < 1e-12
    @test ResolverSistema(conh(H6), nothing, 0, 0, nothing, 2) ≈ inv(H6) rtol=1e-12
end
@testset "Precision completa (sin redondeo)" begin
    for esc in (1e-9, 1e9)
        A = esc .* [2.0 1 0; 1 3 1; 0 1 4] + esc .* 1e-3 .* [0.123456789 0 0; 0 0.987654321 0; 0 0 0.5555555555]
        @test P(A, 1) ≈ det(A) rtol=1e-12
        @test P(A, 5) ≈ norm(A) rtol=1e-14
        @test D(A, 2) ≈ Matrix(lu(A).U) rtol=1e-12
        @test D(A, 11) ≈ pinv(A) rtol=1e-9
    end
    v = P([1.0 2; 3 4.123456789012345], 5)
    @test v == norm([1.0 2; 3 4.123456789012345])
end
@testset "Errores y ayuda" begin
    esttexto(x) = x isa String && startswith(x, "#NEVEN! ") && !occursin('\n', x) && length(x) <= 300
    @test esttexto(Descomposicion([1.0 2; 3 4], nothing, 0, 0, nothing, 1))                  # sin encabezado
    @test occursin("encabezado", Descomposicion([1.0 2; 3 4], nothing, 0, 0, nothing, 1))
    @test occursin("cuadrada", P([1.0 2 3; 4 5 6], 1))
    @test occursin("cuadrada", P([1.0 2 3; 4 5 6], 3))
    @test occursin("cuadrada", ResolverSistema(conh([1.0 2 3; 4 5 6]), nothing, 0, 0, nothing, 2))
    @test occursin("cuadrada", D([1.0 2 3; 4 5 6], 9))
    @test occursin("singular", ResolverSistema(conh([1.0 2; 2 4]), colh([1.0, 2]), 0, 0, nothing, 1))
    @test occursin("singular", ResolverSistema(conh([1.0 2; 2 4]), nothing, 0, 0, nothing, 2))
    @test occursin("singular", ResolverSistema(conh([1.0 2; 2 4.0000000000000001]), colh([1.0, 2]), 0, 0, nothing, 1))
    @test occursin("SetDatosY", ResolverSistema(conh(A2), nothing, 0, 0, nothing, 1))
    @test occursin("b tiene", ResolverSistema(conh(A2), colh([1.0, 2]), 0, 0, nothing, 1))
    @test esttexto(P(Any[1.0 2; NaN 4], 1))
    @test esttexto(P(Any[1.0 2; "x" 4], 1))
    @test esttexto(Descomposicion(nothing, nothing, 0, 0, nothing, 1))
    @test esttexto(P(conh(A2), 99))
    @test esttexto(P(conh(A2), 2.5))
    @test esttexto(P(conh(A2), -1))
    # TipoOutput 1.0 y hueco nothing
    @test P(A2, 1.0) ≈ det(A2) rtol=1e-12
    @test PropiedadesMatriz(conh(A2), nothing, nothing, nothing, nothing, 3.0, nothing) ≈ tr(A2)
    @test PropiedadesMatriz(nothing, nothing, 0, 0, nothing, nothing, nothing) == _ALG_AYUDA_PROP
    # Argumentos ignorados
    @test Descomposicion(conh(A2), nothing, 1, 2, [0.0], 11, nothing) ≈ pinv(A2) rtol=1e-12
    # TipoOutput 0 sin datos
    @test Descomposicion() == _ALG_AYUDA_DESC && length(_ALG_AYUDA_DESC) == 11
    @test PropiedadesMatriz() == _ALG_AYUDA_PROP && length(_ALG_AYUDA_PROP) == 8
    @test ResolverSistema() == _ALG_AYUDA_RESOL && length(_ALG_AYUDA_RESOL) == 2
    @test Descomposicion(nothing, nothing, 0, 0, nothing, 0) isa Vector{String}
end
@testset "JM_Algebra == funciones nuevas (12 codigos)" begin
    A = A1
    b = [1.0, 2, 3, 4]
    nuevo = Dict(
        1 => vcat(D(A, 1), D(A, 2)),
        2 => vcat(D(A, 4), D(A, 5)),
        3 => vcat(D(A, 6), permutedims(D(A, 7)), D(A, 8)),
        4 => D(A, 9),
        5 => vcat(permutedims(D(A, 9)), D(A, 10)),
        6 => P(A, 1), 7 => P(A, 2), 8 => reshape([P(A, k) for k in 5:8], :, 1),
        9 => P(A, 4), 10 => D(A, 11), 11 => P(A, 3),
        12 => ResolverSistema(conh(A), colh(b), 0, 0, nothing, 1))
    for to in 1:12
        r = JM_Algebra(A, to == 12 ? b : nothing, to)
        @test r == nuevo[to]
        @test !(r isa String)
    end
    @test JM_Algebra(A) == _ALG_AYUDA_VIEJA && length(_ALG_AYUDA_VIEJA) == 12
    @test JM_Algebra(A, 0, 6.0) ≈ det(A) rtol=1e-12
    # Apilado con anchos distintos: rellena con "" y no falla
    r = JM_Algebra(ROT, nothing, 5)
    @test size(r) == (4, 4)
    @test r[1, 3] == "" && r[3, 1] isa Float64
    # Errores del alias: texto
    @test startswith(JM_Algebra(A, nothing, 12), "#NEVEN! JM_Algebra: ")
    @test startswith(JM_Algebra(A, 0, 12), "#NEVEN! JM_Algebra: ")
    @test startswith(JM_Algebra(A, nothing, 13), "#NEVEN! JM_Algebra: ")
    @test startswith(JM_Algebra([1.0 2 3; 4 5 6], nothing, 6), "#NEVEN! JM_Algebra: ")
    @test startswith(JM_Algebra(Any[1.0 "x"; 2 3], nothing, 6), "#NEVEN! JM_Algebra: ")
    @test startswith(JM_Algebra(A, nothing, 1.5), "#NEVEN! JM_Algebra: ")
end
@testset "Definicion unica de JM_Algebra y sin paquetes externos" begin
    cuenta = 0
    for f in readdir(_LIB; join=true)
        endswith(f, ".jl") || continue
        txt = read(f, String)
        cuenta += count(r"(?m)^\s*function\s+JM_Algebra\s*\(", txt)
        cuenta += count(r"(?m)^\s*JM_Algebra\s*\([^)]*\)\s*=", txt)
    end
    @test cuenta == 1
    nuevo = read(joinpath(_LIB, "J4XCL-MT-AlgebraLineal.jl"), String)
    @test count(r"function\s+JM_Algebra\s*\(", nuevo) == 1
    @test [m.captures[1] for m in eachmatch(r"(?m)^using\s+(\S+)", nuevo)] == ["LinearAlgebra"]
    @test !occursin(r"\bround\s*\(", nuevo)
    @test isvalid(nuevo) && !startswith(nuevo, "\ufeff")   # UTF-8 sin BOM (la ayuda de Excel lleva tildes)
    # @neven_alias Algebra JM_Algebra (antes Algebra(a...) = JM_Algebra(a...)) sigue en functions.jl
    fj = read(joinpath(_LIB, "functions.jl"), String)
    @test occursin("@neven_alias Algebra JM_Algebra", fj)
end
# Lee un CSV de tests/data/algebra (todas las celdas entre comillas) como Matrix{String}
function _csv_alg(f)
    filas = [[m.captures[1] for m in eachmatch(r"\"((?:[^\"]|\"\")*)\"", l)] for l in eachline(joinpath(_DAT, f)) if !isempty(l)]
    return permutedims(reduce(hcat, filas))
end
function _rango_csv(f)
    S = _csv_alg(f)
    return vcat(permutedims(Any[S[1, j] for j in 1:size(S, 2)]), Matrix{Any}(parse.(Float64, S[2:end, :])))
end
@testset "Paridad con R (CSV de tests/data/algebra)" begin
    @test isfile(joinpath(_DAT, "casos.csv"))
    man = _csv_alg("casos.csv")
    @test size(man, 1) > 70
    n_comparados = 0
    for i in 2:size(man, 1)
        mat, fn, k, arch = man[i, 1], man[i, 2], parse(Int, man[i, 3]), man[i, 4]
        X = _rango_csv(mat * ".csv")
        ref = parse.(Float64, _csv_alg(arch))
        r = if fn == "desc"
            Descomposicion(X, nothing, 0, 0, nothing, k)
        elseif fn == "prop"
            PropiedadesMatriz(X, nothing, 0, 0, nothing, k)
        else
            ResolverSistema(X, k == 1 ? _rango_csv(mat * "_b.csv") : nothing, 0, 0, nothing, k)
        end
        r isa AbstractString && error("$arch: $r")
        got = r isa Number ? fill(Float64(r), 1, 1) : (r isa AbstractVector ? reshape(Float64.(r), :, 1) : Matrix{Float64}(r))
        tol = mat == "H6" ? 1e-8 : 1e-9
        @test size(got) == size(ref)
        size(got) == size(ref) && @test maximum(abs.(got .- ref)) <= tol * max(1.0, maximum(abs.(ref)))
        n_comparados += 1
    end
    @test n_comparados == size(man, 1) - 1
end
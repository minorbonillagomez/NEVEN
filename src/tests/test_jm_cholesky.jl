# Test de JM_Cholesky. Ejecutar: julia tests/test_jm_cholesky.jl
using Test
using LinearAlgebra
# Se extrae solo JM_Cholesky del archivo (el resto del archivo no se carga).
src = read(joinpath(@__DIR__, "..", "libreria", "JULIA", "J4XCL-MT-Matematicas.jl"), String)
m = match(r"function Cholesky\(.*?\r?\n\s*end\r?\nend\r?\n"s, src)
@assert m !== nothing "Cholesky no encontrada"
Base.include_string(Main, "function Cholesky end\n" * m.match)
JM_Cholesky(a...) = Cholesky(a...)   # alias, igual que en J4XCL-MT-Matematicas.jl

A = [4.0 12 -16; 12 37 -43; -16 -43 98]
L0 = [2.0 0 0; 6 1 0; -8 5 3]

@testset "JM_Cholesky" begin
    L = JM_Cholesky(A, 1)
    @test L ≈ L0 atol=1e-12
    @test L ≈ Matrix(cholesky(Symmetric(A)).L)
    @test JM_Cholesky(A, 2) ≈ L0' atol=1e-12
    @test JM_Cholesky(A, 3) ≈ A atol=1e-12
    @test JM_Cholesky(A, 4) < 1e-12
    @test JM_Cholesky(A, 1.0) ≈ L0 atol=1e-12
    @test JM_Cholesky([1 2; 3 4], 1) isa String
    @test startswith(JM_Cholesky([1 2; 3 4], 1), "Error")
    @test startswith(JM_Cholesky([1 2; 2 1], 1), "Error")
    @test startswith(JM_Cholesky([1 2 3; 4 5 6], 1), "Error")
    @test JM_Cholesky(A, 0) isa Vector{String}
    @test length(JM_Cholesky(A, 0)) == 4
end
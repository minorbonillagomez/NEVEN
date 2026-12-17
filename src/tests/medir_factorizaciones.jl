# Mide el error de las factorizaciones de J.Descomposicion (LU, QR, SVD, valores y vectores propios simetrica y general,
# pseudoinversa) sobre matrices de 100 x 100 con semilla 42; los errores citados en la tabla del paper salen de aqui.
# La salida de Cholesky (J.Cholesky) y de ResolverSistema se conserva como material no citado.
# Sin Excel. Ejecutar con la sysimage de NEVEN (el resultado numerico es el mismo sin ella, solo tarda mas el arranque):
#   & "C:\Users\Minor Bonilla G\.julia\juliaup\julia-1.12.6+0.x64.w64.mingw32\bin\julia.exe" -J C:\NEVEN\neven_julia.dll src\tests\medir_factorizaciones.jl
# Salida de referencia: src/tests/data/algebra/medir_factorizaciones.salida.txt (solo stdout; en stderr salen los avisos
# "Method definition ... overwritten" de J4XCL-MT-Matematicas.jl). Termina con codigo 1 si algun error citado supera 1e-14.
using LinearAlgebra, Random
const _LIB = joinpath(@__DIR__, "..", "libreria", "JULIA")
include(joinpath(_LIB, "J4XCL-0-Contrato.jl"))
include(joinpath(_LIB, "J4XCL-MT-AlgebraLineal.jl"))
include(joinpath(_LIB, "J4XCL-MT-Matematicas.jl"))
conh(M) = vcat(permutedims(String["C$j" for j in 1:size(M,2)]), Matrix{Any}(M))
Random.seed!(42)
A = randn(100,100); S = A'A + 100I
rel(X,Y) = norm(X-Y)/norm(Y)
D(M,to) = Descomposicion(conh(M), nothing, 0, 0, nothing, to)
citados = Float64[]
println("Julia ", VERSION)
e = rel(D(A,3)*A, D(A,1)*D(A,2)); push!(citados, e)
println("LU  PA-LU  : ", e, "  (relativo a ||PA||)")
e = rel(D(A,4)*D(A,5), A); push!(citados, e)
println("QR  QR-A   : ", e)
e = rel(D(A,6)*Diagonal(vec(D(A,7)))*D(A,8), A); push!(citados, e)
println("SVD USV-A  : ", e)
V=D(A,10); W=D(A,9)
println("eig size vals ", size(W), " vecs ", size(V), " eltype ", eltype(V))
# autovalores/vectores simetricos: S V = V diag
Vs=D(S,10); Ws=D(S,9)
e = rel(S*Vs, Vs*Diagonal(vec(Ws))); push!(citados, e)
println("EIG simetrica SV-VL: ", e)
# general real con valores reales o complejos: reconstruir con complejos
if size(V,2)==2*size(A,2)
  n=size(A,1); Vc=complex.(V[:,1:n],V[:,n+1:end]); Wc=complex.(W[:,1],W[:,2])
  e = norm(A*Vc - Vc*Diagonal(Wc))/norm(A*Vc); push!(citados, e)
  println("EIG general A V - V L: ", e)
end
e = rel(A*D(A,11)*A, A); push!(citados, e)
println("PINV A*pinv*A-A: ", e)
println("CHOL J.Cholesky(S,1): ", rel(Cholesky(S,1)*Cholesky(S,1)', S), "  max abs err TipoOutput4: ", Cholesky(S,4))
b = randn(100)
x = ResolverSistema(conh(S), vcat(Any["b"], Any[v for v in b]), 0,0,nothing,1)
println("RESOLVER S x=b residuo rel: ", norm(S*vec(x)-b)/norm(b))
ok = length(citados) == 6 && all(<(1e-14), citados)
println("errores citados: ", length(citados), " mediciones; maximo ", maximum(citados), "; todos < 1e-14: ", ok)
exit(ok ? 0 : 1)
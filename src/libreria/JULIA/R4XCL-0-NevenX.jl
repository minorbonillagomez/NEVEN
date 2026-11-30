# R4XCL-0-NevenX.jl -- dispatcher NevenX para Julia
# El XLL llama NEVEN.nevenx_dispatch via ResolveFunction("NEVEN.nevenx_dispatch")
# Esta funcion ya esta definida en startup.jl dentro del modulo NEVEN y exportada.
# Este archivo solo confirma que el dispatcher esta disponible.
println("[NevenX.J] NEVEN.nevenx_dispatch disponible: ", isdefined(NEVEN, :nevenx_dispatch))

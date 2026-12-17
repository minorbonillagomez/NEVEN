# NEVEN no ejecuta este script ni instala paquetes de Julia: lo ejecuta el usuario, con Excel cerrado.
# Instala Pluto en el entorno con nombre @pluto, el que usa PlutoManager (--project=@pluto).
# Equivale a: julia --project=@pluto -e "import Pkg; Pkg.add(\"Pluto\"); Pkg.precompile()"
# Con la cache de compilacion fria tarda unos 150 s mas la descarga.
import Pkg
Pkg.activate("pluto"; shared=true)
Pkg.add("Pluto")
Pkg.precompile()
import Pluto
println("Pluto installed: v", Pluto.PLUTO_VERSION)

# NEVEN: Gestor de Paquetes Julia

import Pkg

"""
Instala uno o varios paquetes de Julia indicados por nombre y separados por espacios.

# Arguments
- `paquetes`: Nombres de los paquetes separados por espacios, por ejemplo MultivariateStats Clustering.
"""
function Instalar(paquetes)
    nombre = strip(String(paquetes))
    lista = split(nombre)
    resultados = String[]

    for paquete in lista
        nom = String(paquete)
        try
            Pkg.add(nom)
            push!(resultados, "[OK] $nom instalado")
        catch e
            push!(resultados, "[ERROR] $nom: $(sprint(showerror, e))")
        end
    end
    return join(resultados, "; ")
end

"""
Verifica si un paquete de Julia esta instalado y muestra su version.

# Arguments
- `paquete`: Nombre del paquete, por ejemplo LinearAlgebra.
"""
function Verificar(paquete)
    nombre = strip(String(paquete))
    try
        pkgs = Pkg.installed()
        if haskey(pkgs, nombre)
            v = pkgs[nombre]
            return nombre * " v" * (isnothing(v) ? "stdlib" : string(v)) * " [instalado]"
        end
        return nombre * " [NO instalado]"
    catch e
        return "Error: " * sprint(showerror, e)
    end
end

"""
Lista los paquetes de Julia instalados con su version.
"""
function Paquetes()
    try
        pkgs = Pkg.installed()
        resultado = String["Paquete | Version"]
        for (name, ver) in sort(collect(pkgs), by=first)
            v_str = isnothing(ver) ? "stdlib" : string(ver)
            push!(resultado, name * " | " * v_str)
        end
        return resultado
    catch e
        return "Error: " * sprint(showerror, e)
    end
end

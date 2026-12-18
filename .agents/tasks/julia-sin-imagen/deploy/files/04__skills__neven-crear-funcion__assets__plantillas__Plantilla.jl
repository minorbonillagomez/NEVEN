#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# PLANTILLA JULIA: funcion de usuario para Excel conforme al contrato de NEVEN
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# Guardar como C:\NEVEN\functions\usr_<Procedimiento>.jl y cambiar "Plantilla" por el nombre
# del procedimiento (inicial mayuscula, solo letras y digitos, sin guion bajo). En Excel:
#   =J.Plantilla(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir, Decimales)
# - Las 7 posiciones estandar van siempre, en ese orden. Los parametros propios, desde la 8.
# - Una celda omitida llega como `nothing`: cada parametro opcional lo trata de forma explicita.
# - TipoOutput = 0 devuelve la ayuda con las salidas, sin leer datos.
# - El rango llega con encabezado en la primera fila; la funcion lo descarta internamente.
# - Error: la funcion captura la excepcion y devuelve el texto "#NEVEN! J.Plantilla: mensaje".
# - `using` en el nivel superior solo de la libreria estandar de Julia
#   (evaluar_entorno.py informa el estado de cada paquete: stdlib, instalado o ausente; "imagen" solo si existe
#   neven_julia.dll, que NEVEN no requiere). Todo paquete fuera de la stdlib se carga dentro de la
#   funcion con _plantilla_paquete (mas abajo) y se llama con Base.invokelatest: un `using` de un paquete ausente hace fallar la carga de todo el archivo, y uno de un
#   paquete pesado suma segundos a cada arranque de Excel. NEVEN y el SKILL no instalan paquetes de Julia:
#   si falta, la funcion devuelve un mensaje que pide al usuario instalarlo en su Julia.
# - Todos los .jl comparten el espacio Main: los auxiliares llevan el prefijo "_plantilla_"
#   (el "_" inicial los oculta de Excel y el resto evita chocar con otros archivos).
# - La ayuda del cuadro fx sale del docstring: primero una frase y luego un bloque
#   "# Arguments" con una vineta por parametro. Cada texto, 255 caracteres como maximo.
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
using Statistics

# Categoria del cuadro fx (una de las 14 del contrato). Solo escribe en la tabla en memoria de la
# sesion; no modifica ningun archivo de NEVEN. Si la tabla aun no existe, la funcion queda en "Julia".
isdefined(Main, :_neven_categorias) && (Main._neven_categorias["Plantilla"] = "Análisis de datos")

# Carga perezosa de cualquier paquete fuera de la stdlib (esta plantilla no usa ninguno; es el patron para
# cuando la funcion lo necesite). Se llama dentro de la funcion, y las llamadas al paquete van con invokelatest
# porque el modulo se carga despues de compilar la funcion:
#   OD = _plantilla_paquete("OrdinaryDiffEq")
#   prob = Base.invokelatest(OD.ODEProblem, (u, p, t) -> -p * u, 1.0, (0.0, 2.0), 1.5)
#   sol = Base.invokelatest(OD.solve, prob, Base.invokelatest(OD.Tsit5); reltol=1e-10)
# Si el paquete no esta instalado, error() deja el mensaje de una linea que el catch de la funcion devuelve como
# "#NEVEN! J.Plantilla: Falta el paquete ...". Instalarlo es responsabilidad del usuario.
function _plantilla_paquete(nombre)
    id = Base.identify_package(nombre)
    id === nothing && error("Falta el paquete $nombre. Instálelo en su Julia (consola con Excel cerrado: julia -e \"using Pkg; Pkg.add(\\\"$nombre\\\")\") y reinicie Excel.")
    return Base.require(id)
end
function _plantilla_datos(SetDatosX)
    M = SetDatosX
    if M === nothing || ndims(M) != 2 || size(M, 1) < 2
        error("SetDatosX (posición 1) debe ser un rango con encabezado y al menos una fila de datos")
    end
    nombres = string.(M[1, :])
    datos = Float64.(M[2:end, :])
    return nombres, datos
end

"""
Calcula las medias o las desviaciones estándar de cada columna de un rango numérico.

# Arguments
- `SetDatosX`: Variables numéricas (rango con encabezado en la fila 1)
- `SetDatosY`: No se usa en esta función (reservado)
- `Escala`: ¿Escalar los datos? 1:Sí, 0:No (0:Default)
- `Categorica`: Reservado, no se usa (0:Default)
- `Filtro`: Reservado, no se usa
- `TipoOutput`: 0:Ayuda, 1:Medias por columna, 2:Desviaciones estándar por columna
- `SetDatosPredecir`: No se usa en esta función (reservado)
- `Decimales`: Cantidad de decimales del resultado (4:Default)
"""
function Plantilla(SetDatosX, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing,
                   TipoOutput=0, SetDatosPredecir=nothing, Decimales=nothing)
    try
        tipo = isnothing(TipoOutput) ? 0 : Int(TipoOutput)
        dec = isnothing(Decimales) ? 4 : Int(Decimales)
        if tipo <= 0
            return [["TipoOutput" "Salida"]; [0 "Esta ayuda"]; [1 "Medias por columna"]; [2 "Desviaciones estándar por columna"]]
        end
        if !(tipo in (1, 2))
            error("TipoOutput $tipo no existe; use 0 para ver las salidas")
        end
        nombres, datos = _plantilla_datos(SetDatosX)
        valores = [tipo == 1 ? mean(datos[:, j]) : std(datos[:, j]) for j in 1:size(datos, 2)]
        return [["Variable" "Valor"]; hcat(nombres, round.(valores; digits=dec))]
    catch e
        return "#NEVEN! J.Plantilla: " * first(split(sprint(showerror, e), '\n'))
    end
end
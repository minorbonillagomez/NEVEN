#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# PLANTILLA JULIA: funcion de Excel conforme al CONTRATO_FUNCIONES.md
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# Copiar a src/libreria/JULIA/J4XCL-<FAM>-<Tema>.jl y cambiar el nombre "Plantilla".
# Forma oficial: =J.Plantilla(SetDatosX, SetDatosY, Escala, Categorica, Filtro,
#                             TipoOutput, SetDatosPredecir, [extras desde la posicion 8])
# - Las 7 posiciones estandar van siempre, en ese orden (D1-D3). Una celda omitida
#   llega como `nothing`: cada parametro opcional lo trata de forma explicita.
# - TipoOutput = 0 devuelve la ayuda con las salidas, sin leer datos.
# - El rango llega con encabezado en la primera fila; _plantilla_datos lo descarta
#   internamente (D4), el usuario no tiene que recordarlo.
# - Error (D5): hasta la Fase 2 la funcion captura la excepcion y devuelve el texto
#   "#NEVEN! J.Plantilla: mensaje".
# - Las funciones auxiliares empiezan por "_" y no se publican como funciones de Excel.
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
using Statistics
function _plantilla_datos(SetDatosX)
    M = SetDatosX
    if M === nothing || ndims(M) != 2 || size(M, 1) < 2
        error("SetDatosX (posicion 1) debe ser un rango con encabezado y al menos una fila de datos")
    end
    nombres = string.(M[1, :])
    datos = Float64.(M[2:end, :])
    return nombres, datos
end
"""
    Plantilla(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir, Decimales)
Medias o desviaciones estandar por columna de un rango.
# Arguments
- `SetDatosX`: Variables numericas, encabezado en la fila 1
- `SetDatosY`: No se usa en esta funcion (reservado)
- `Escala`: Escalar datos? 1:SI, 0:NO (0:Default)
- `Categorica`: Texto en los datos: 0:Auto, 1:Elegir variables (0:Default)
- `Filtro`: 0:Incluir registro, 1:Excluir registro (0:Default)
- `TipoOutput`: 0:Ayuda, 1:Medias por columna, 2:Desviaciones estandar por columna
- `SetDatosPredecir`: No se usa en esta funcion (reservado)
- `Decimales`: Cantidad de decimales del resultado (4:Default)
"""
function Plantilla(SetDatosX, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing,
                   TipoOutput=0, SetDatosPredecir=nothing, Decimales=nothing)
    try
        tipo = isnothing(TipoOutput) ? 0 : Int(TipoOutput)
        dec = isnothing(Decimales) ? 4 : Int(Decimales)
        if tipo <= 0
            return [["TipoOutput" "Salida"]; [0 "Esta ayuda"]; [1 "Medias por columna"]; [2 "Desviaciones estandar por columna"]]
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
"""PLANTILLA PYTHON: funcion de Excel conforme al CONTRATO_FUNCIONES.md

Copiar a src/libreria/PYTHON/<tema>.py y cambiar el nombre "Plantilla".
Forma oficial: =P.Plantilla(SetDatosX, SetDatosY, Escala, Categorica, Filtro,
                            TipoOutput, SetDatosPredecir, [extras desde la posicion 8])
- Las 7 posiciones estandar van siempre, en ese orden (D1-D3). Una celda omitida
  llega como None: cada parametro opcional lo trata de forma explicita.
- TipoOutput = 0 devuelve la ayuda con las salidas, sin leer datos.
- El rango llega con encabezado en la primera fila; _plantilla_datos lo descarta
  internamente (D4), el usuario no tiene que recordarlo.
- Error (D5): hasta la Fase 2 la funcion captura la excepcion y devuelve el texto
  "#NEVEN! P.Plantilla: mensaje".
- Las funciones auxiliares empiezan por "_" y no se registran.
"""
import statistics


def _plantilla_datos(SetDatosX):
    if not SetDatosX or len(SetDatosX) < 2:
        raise ValueError("SetDatosX (posicion 1) debe ser un rango con encabezado y al menos una fila de datos")
    nombres = [str(c) for c in SetDatosX[0]]
    filas = [[float(c) for c in fila] for fila in SetDatosX[1:]]
    return nombres, filas


def Plantilla(SetDatosX, SetDatosY=None, Escala=0, Categorica=0, Filtro=None,
              TipoOutput=0, SetDatosPredecir=None, Decimales=None):
    try:
        tipo = 0 if TipoOutput is None else int(TipoOutput)
        dec = 4 if Decimales is None else int(Decimales)
        if tipo <= 0:
            return [["TipoOutput", "Salida"], [0, "Esta ayuda"], [1, "Medias por columna"],
                    [2, "Desviaciones estandar por columna"]]
        if tipo not in (1, 2):
            raise ValueError("TipoOutput %s no existe; use 0 para ver las salidas" % tipo)
        nombres, filas = _plantilla_datos(SetDatosX)
        resultado = [["Variable", "Valor"]]
        for j, nombre in enumerate(nombres):
            col = [fila[j] for fila in filas]
            valor = statistics.fmean(col) if tipo == 1 else statistics.stdev(col)
            resultado.append([nombre, round(valor, dec)])
        return resultado
    except Exception as e:
        return "#NEVEN! P.Plantilla: " + str(e).splitlines()[0]


try:
    register_function(
        "Plantilla",
        "Medias o desviaciones estandar por columna. TipoOutput: 0=ayuda, 1=medias, 2=desviaciones",
        "Plantillas",
        [{"name": "SetDatosX", "description": "Variables (rango con encabezado)"},
         {"name": "SetDatosY", "description": "Variable dependiente (reservada, no se usa)"},
         {"name": "Escala", "description": "Reservada, no se usa"},
         {"name": "Categorica", "description": "Reservada, no se usa"},
         {"name": "Filtro", "description": "Reservada, no se usa"},
         {"name": "TipoOutput", "description": "0=ayuda, 1=medias, 2=desviaciones"},
         {"name": "SetDatosPredecir", "description": "Reservada, no se usa"},
         {"name": "Decimales", "description": "Decimales del resultado (por defecto 4)"}])
except NameError:
    pass  # fuera de ControlPython, register_function no existe
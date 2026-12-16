r"""PLANTILLA PYTHON: función de usuario para Excel conforme al contrato de NEVEN.

Guardar como C:\NEVEN\functions\usr_<Procedimiento>.py y cambiar "Plantilla" por el nombre del
procedimiento (inicial mayúscula, solo letras y dígitos, sin guion bajo). En Excel:
  =P.Plantilla(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir, Decimales)
- Las 7 posiciones estándar van siempre, en ese orden. Los parámetros propios, desde la 8.
- Una celda omitida llega como None: cada parámetro opcional lo trata de forma explícita.
- TipoOutput = 0 devuelve la ayuda con las salidas, sin leer datos.
- El rango llega con encabezado en la primera fila; la función lo descarta internamente.
- Error: la función captura la excepción y devuelve el texto "#NEVEN! P.Plantilla: mensaje".
- Los paquetes de terceros se importan dentro de la función (si falta uno, un mensaje claro con
  =P.Instalar("paquete")); un import fallido en el nivel superior hace fallar todo el archivo.
- Todos los .py comparten un espacio de nombres: los auxiliares llevan el prefijo "_plantilla_".
- register_function va al final; sin ella la función no aparece en Excel.
"""
import statistics


def _plantilla_datos(SetDatosX):
    if not SetDatosX or len(SetDatosX) < 2:
        raise ValueError("SetDatosX (posición 1) debe ser un rango con encabezado y al menos una fila de datos")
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
                    [2, "Desviaciones estándar por columna"]]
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
        "Calcula las medias o las desviaciones estándar de cada columna de un rango numérico.",
        "Análisis de datos",
        [{"name": "SetDatosX", "description": "Variables numéricas (rango con encabezado en la fila 1)"},
         {"name": "SetDatosY", "description": "No se usa en esta función (reservado)"},
         {"name": "Escala", "description": "Reservado, no se usa (0:Default)"},
         {"name": "Categorica", "description": "Reservado, no se usa (0:Default)"},
         {"name": "Filtro", "description": "Reservado, no se usa"},
         {"name": "TipoOutput", "description": "0:Ayuda, 1:Medias por columna, 2:Desviaciones estándar por columna"},
         {"name": "SetDatosPredecir", "description": "No se usa en esta función (reservado)"},
         {"name": "Decimales", "description": "Cantidad de decimales del resultado (4:Default)"}])
except NameError:
    pass  # fuera de ControlPython, register_function no existe
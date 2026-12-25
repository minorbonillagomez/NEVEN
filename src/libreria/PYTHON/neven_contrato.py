# NEVEN: ayudantes del contrato de funciones (D4, D5) para Python.
# Capa comun: lectura de rangos con encabezado, argumentos omitidos, mascara del Filtro y formato de
# error "#NEVEN! P.<Proc>: <mensaje>". Los nombres empiezan por "_": no se publican como funciones de Excel.
# Los mismos nombres existen en J4XCL-0-Contrato.jl.
import math
import numbers
import sys
import traceback
import numpy as np
class NevenError(Exception):
    """Error de entrada: se devuelve como texto en la celda, sin traza."""
def _def(x, d):
    """Argumento omitido (hueco intermedio o celda vacia) -> valor por defecto."""
    return d if x is None else x
def _err(motor, proc, mensaje):
    """Texto de error de entrada (D5): una linea, maximo 300 caracteres."""
    s = " ".join("#NEVEN! {}.{}: {}".format(motor, proc, mensaje).split())
    return s if len(s) <= 300 else s[:297] + "..."
_PIP_NOMBRES = {"sklearn": "scikit-learn", "PIL": "Pillow", "fitz": "pymupdf", "docx": "python-docx", "yaml": "pyyaml", "PyPDF2": "PyPDF2"}
def _falta_paquete(motor, proc, e):
    """Modulo ausente: el mensaje nombra el paquete y el comando (NEVEN no instala paquetes)."""
    modulo = (getattr(e, "name", None) or str(e)).split(".")[0]
    pip = _PIP_NOMBRES.get(modulo, modulo)
    return _err(motor, proc, "falta el paquete '{}'. Ejecute en una celda: =P.Instalar(\"{}\")".format(pip, pip))
def _ejecutar(motor, proc, f):
    """Ejecuta f(): un error de entrada vuelve como texto; otro fallo vuelve como 'error interno' y va completo a stderr."""
    try:
        return f()
    except NevenError as e:
        return _err(motor, proc, str(e))
    except ModuleNotFoundError as e:
        print("NEVEN {}.{}: {}".format(motor, proc, traceback.format_exc()), file=sys.stderr)
        return _falta_paquete(motor, proc, e)
    except Exception as e:
        print("NEVEN {}.{}: {}".format(motor, proc, traceback.format_exc()), file=sys.stderr)
        primera = (str(e).splitlines() or [type(e).__name__])[0]
        return _err(motor, proc, "error interno: " + primera)
def _es_numero(c):
    return isinstance(c, numbers.Real) and not isinstance(c, bool)
def _entero(x, d, nombre, minimo=None, maximo=None):
    x = _def(x, d)
    if not _es_numero(x) or not math.isfinite(x) or x != round(x):
        raise NevenError("{} debe ser un numero entero".format(nombre))
    v = int(round(x))
    if (minimo is not None and v < minimo) or (maximo is not None and v > maximo):
        if minimo is not None and maximo is not None and maximo - minimo == 1:
            raise NevenError("{} debe ser {} o {}".format(nombre, minimo, maximo))
        raise NevenError("{} debe estar entre {} y {}".format(nombre, minimo, maximo))
    return v
def _filas(rango):
    """Rango de Excel (lista de listas, vector o arreglo) -> lista de filas, o None si no es un rango."""
    if isinstance(rango, np.ndarray):
        rango = rango.tolist()
    if not isinstance(rango, (list, tuple)):
        return None
    if len(rango) > 0 and not any(isinstance(f, (list, tuple, np.ndarray)) for f in rango):
        return [[c] for c in rango]
    return [list(f) for f in rango]
def _matriz_con_encabezado(rango, nombre_arg, msg_texto=None):
    """Rango con el encabezado en la fila 1 (D4). Devuelve (nombres, datos como ndarray float).
    El encabezado se descarta una sola vez aqui; el calculo recibe matrices ya numericas."""
    if rango is None:
        raise NevenError("{} es obligatorio".format(nombre_arg))
    filas = _filas(rango)
    if filas is None:
        raise NevenError("{} debe ser un rango de celdas con el encabezado en la primera fila (D4)".format(nombre_arg))
    if len(filas) < 2:
        raise NevenError("{} debe incluir el encabezado en la primera fila (D4) y al menos una fila de datos".format(nombre_arg))
    nc = len(filas[0])
    if nc == 0 or any(len(f) != nc for f in filas):
        raise NevenError("{} debe ser un rango rectangular".format(nombre_arg))
    if all(_es_numero(c) for c in filas[0]):
        raise NevenError("{} debe incluir el encabezado en la primera fila (D4)".format(nombre_arg))
    nombres = ["V{}".format(j + 1) if (c is None or (isinstance(c, str) and not c.strip())) else str(c)
               for j, c in enumerate(filas[0])]
    datos = np.empty((len(filas) - 1, nc), dtype=float)
    for i in range(1, len(filas)):
        for j in range(nc):
            c = filas[i][j]
            if _es_numero(c) and math.isfinite(c):
                datos[i - 1, j] = c
            elif msg_texto is not None and isinstance(c, str) and c.strip():
                raise NevenError(msg_texto)
            else:
                raise NevenError("{} fila {}, variable '{}': valor no numerico".format(nombre_arg, i + 1, nombres[j]))
    return nombres, datos
def _mascara_filtro(filtro, n):
    """Filtro: una columna con encabezado (n+1 celdas). 0, vacio, texto o NaN incluye la fila; otro numero la excluye."""
    if filtro is None:
        return np.ones(n, dtype=bool)
    filas = _filas(filtro)
    if filas is None:
        raise NevenError("Filtro debe ser una columna de celdas con encabezado")
    if any(len(f) != 1 for f in filas):
        raise NevenError("Filtro debe ser una sola columna")
    if len(filas) != n + 1:
        raise NevenError("Filtro debe tener la misma cantidad de filas que SetDatosX (con encabezado)")
    keep = np.ones(n, dtype=bool)
    for i in range(n):
        c = filas[i + 1][0]
        if isinstance(c, str):
            try:
                c = float(c.strip())
            except ValueError:
                c = None
        if _es_numero(c) and not math.isnan(c) and c != 0:
            keep[i] = False
    return keep
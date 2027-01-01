# ============================================================================
# NEVEN: Bridge Send — =P.Send(datos, encabezados, clave)
# ============================================================================
# Envia un rango de Excel al TaskPane via el bridge de archivos.
#
# datos: Rango rectangular NxM (filas de datos)
# encabezados: Fila 1xM con nombres de columnas (o "" para auto)
# clave: Nombre del buffer (default: "default")
#
# Uso:
#   =P.Send(A2:D100, A1:D1)
#   =P.Send(A2:D100, A1:D1, "ventas")
#
# El TaskPane lee los datos automaticamente via polling o boton "Leer de Excel"
# ============================================================================

import json
import os
import time
import numpy as np

_BRIDGE_DIR = r"C:\NEVEN\bridge"


def _get_headers(enc, ncols):
    """Extrae nombres de columnas del rango de encabezados."""
    if enc is None or isinstance(enc, bool) or (isinstance(enc, str) and enc.strip() == ""):
        return [f"Col{i+1}" for i in range(ncols)]
    if isinstance(enc, (list, np.ndarray)):
        arr = np.array(enc).flatten()
        return [str(x) for x in arr[:ncols]]
    return [f"Col{i+1}" for i in range(ncols)]


def _to_rows(data):
    """Convierte rango Excel a lista de listas."""
    if data is None or isinstance(data, bool):
        return []
    if isinstance(data, (int, float, str)):
        return [[data]]
    arr = np.array(data)
    if arr.ndim == 0:
        return [[arr.item()]]
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    # Convert to native Python types for JSON
    rows = []
    for row in arr:
        r = []
        for val in row:
            if isinstance(val, (np.integer,)):
                r.append(int(val))
            elif isinstance(val, (np.floating,)):
                r.append(float(val))
            elif isinstance(val, (np.bool_,)):
                r.append(bool(val))
            else:
                r.append(str(val) if val is not None else "")
        rows.append(r)
    return rows


def Send(datos, encabezados=None, clave="default"):
    """
    Funcion principal llamada por Excel: =P.Send(datos, encabezados, clave)
    
    Args:
        datos: matriz 2D (rango de Excel sin headers)
        encabezados: fila 1xM con nombres (rango de headers)
        clave: nombre del key en el bridge
    
    Returns:
        str: mensaje de exito con cantidad de filas enviadas
    """
    try:
        rows = _to_rows(datos)
        ncols = len(rows[0]) if rows else 0
        headers = _get_headers(encabezados, ncols)
        
        os.makedirs(_BRIDGE_DIR, exist_ok=True)
        
        # Clear previous bridge files (only keep current dataset)
        for f in os.listdir(_BRIDGE_DIR):
            if f.endswith('.json'):
                os.remove(os.path.join(_BRIDGE_DIR, f))
        
        if isinstance(clave, (list, np.ndarray)):
            clave = str(np.array(clave).flatten()[0])
        if isinstance(clave, bool) or clave is None:
            clave = "default"
        clave = str(clave).strip() if clave else "default"
        
        filepath = os.path.join(_BRIDGE_DIR, f"{clave}.json")
        payload = {
            "columns": headers,
            "rows": rows,
            "timestamp": time.time(),
            "source": "excel",
            "count": len(rows)
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(payload, f)
        
        return f"{len(rows)} filas enviadas al TaskPane"
    
    except Exception as e:
        return f"Error: {e}"


def Receive(clave="result"):
    """
    Funcion llamada por Excel: =P.Receive(clave)
    Lee datos escritos por el TaskPane.
    
    Args:
        clave: nombre del key en el bridge (default: "result")
    
    Returns:
        Los datos almacenados o mensaje de estado
    """
    try:
        if isinstance(clave, (list, np.ndarray)):
            clave = str(np.array(clave).flatten()[0])
        clave = str(clave).strip() if clave else "result"
        
        filepath = os.path.join(_BRIDGE_DIR, f"{clave}.json")
        if not os.path.isfile(filepath):
            return f"Vacio: no hay datos para '{clave}'"
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Return the data content
        result = data.get("data", data.get("rows"))
        if result is None:
            return "Vacio: archivo sin datos"
        return result
    
    except Exception as e:
        return f"Error: {e}"

# ============================================================================
# NEVEN: GeoLive — =P.GeoLive(lat, lon, datos, encabezados)
# ============================================================================
# Envia datos geoespaciales al TaskPane via bridge.
# NO genera HTML — usa P.Geodata() para eso.
#
# Flujo recomendado:
#   Celda 1: =P.Geodata(B2:B21, C2:C21, D2:J21, 3)   <- genera mapa HTML
#   TaskPane: "Cargar Mapa (Geodata)" <- carga el HTML generado
#
# O para envio de datos al bridge (analisis en Studio):
#   =P.GeoLive(B2:B21, C2:C21, D2:J21, D1:J1)
# ============================================================================

import json
import os
import time
import numpy as np

_BRIDGE_DIR = r"C:\NEVEN\bridge"


def _gl_flatten_col(data):
    """Convierte una columna Excel (Nx1) a lista plana."""
    if data is None or isinstance(data, bool):
        return []
    if isinstance(data, (int, float)):
        return [float(data)]
    arr = np.array(data, dtype=float).flatten()
    return arr.tolist()


def _gl_to_matrix(data):
    """Convierte rango Excel a matriz 2D."""
    if data is None or isinstance(data, bool):
        return []
    if isinstance(data, (int, float, str)):
        return [[data]]
    if isinstance(data, (list, tuple)):
        rows = []
        for row in data:
            if isinstance(row, bool):
                continue
            if isinstance(row, (int, float, str)):
                rows.append([row])
            elif isinstance(row, (list, tuple)):
                r = []
                for val in row:
                    if isinstance(val, bool):
                        r.append("")
                    elif val is None:
                        r.append("")
                    else:
                        r.append(val)
                rows.append(r)
            else:
                rows.append([str(row)])
        return rows
    arr = np.array(data)
    if arr.ndim == 0:
        return [[arr.item()]]
    if arr.ndim == 1:
        arr = arr.reshape(-1, 1)
    rows = []
    for row in arr:
        r = []
        for val in row:
            if isinstance(val, (np.integer,)):
                r.append(int(val))
            elif isinstance(val, (np.floating,)):
                r.append(float(val))
            elif isinstance(val, (np.bool_,)):
                r.append("")
            else:
                r.append(str(val) if val is not None else "")
        rows.append(r)
    return rows


def _gl_get_headers(enc, ncols):
    """Extrae nombres de columnas."""
    if enc is None or isinstance(enc, bool) or (isinstance(enc, str) and enc.strip() == ""):
        return [f"Var{i+1}" for i in range(ncols)]
    if isinstance(enc, (list, np.ndarray)):
        arr = np.array(enc).flatten()
        return [str(x) for x in arr[:ncols]]
    return [f"Var{i+1}" for i in range(ncols)]


def GeoLive(lat, lon, datos=None, encabezados=None):
    """
    =P.GeoLive(lat, lon, datos, encabezados)

    Envia datos geoespaciales al bridge para el TaskPane.
    """
    try:
        lats = _gl_flatten_col(lat)
        lons = _gl_flatten_col(lon)
        n = min(len(lats), len(lons))

        data_rows = []
        headers = []
        if datos is not None and not isinstance(datos, bool):
            data_rows = _gl_to_matrix(datos)
            ncols = len(data_rows[0]) if data_rows else 0
            headers = _gl_get_headers(encabezados, ncols)

        points = []
        for i in range(n):
            point = {"lat": lats[i], "lon": lons[i]}
            if i < len(data_rows):
                for j, h in enumerate(headers):
                    if j < len(data_rows[i]):
                        point[h] = data_rows[i][j]
            points.append(point)

        os.makedirs(_BRIDGE_DIR, exist_ok=True)
        for f in os.listdir(_BRIDGE_DIR):
            if f.endswith('.json'):
                os.remove(os.path.join(_BRIDGE_DIR, f))

        filepath = os.path.join(_BRIDGE_DIR, "geolive.json")
        payload = {
            "type": "GS",
            "columns": ["lat", "lon"] + headers,
            "points": points,
            "count": n,
            "timestamp": time.time(),
            "source": "excel",
            "center_lat": sum(lats) / n if n > 0 else 0,
            "center_lon": sum(lons) / n if n > 0 else 0
        }

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(payload, f)

        # Generate the HTML map via Geodata (loaded in global namespace)
        try:
            Geodata(lat, lon, datos if (datos is not None and not isinstance(datos, bool)) else lat, 3)
        except Exception:
            pass

        # Signal active viewer to TaskPane
        _signal_active_viewer('geo-report.html')

        return f"GeoLive: {n} puntos -> NEVEN Studio"

    except Exception as e:
        return f"Error: {e}"

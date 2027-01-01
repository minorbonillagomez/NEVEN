# ─── Ejemplo: Distancia euclidiana ──────────────────────────────
# Uso en Excel: =P.Distancias(3, 4)   (distancia queda como alias)

import math

def Distancias(CoordX, CoordY):
    """Calcula la distancia euclidiana desde el origen al punto (CoordX, CoordY)"""
    return round(math.sqrt(CoordX**2 + CoordY**2), 4)
distancia = Distancias
register_function("Distancias",
    "Calcula la distancia euclidiana desde el origen al punto (CoordX, CoordY)",
    "An\u00e1lisis de datos",
    [{"name": "CoordX", "description": "Coordenada X del punto"},
     {"name": "CoordY", "description": "Coordenada Y del punto"}])
register_function("distancia",
    "Calcula la distancia euclidiana desde el origen al punto (CoordX, CoordY)",
    "An\u00e1lisis de datos",
    [{"name": "CoordX", "description": "Coordenada X del punto"},
     {"name": "CoordY", "description": "Coordenada Y del punto"}])

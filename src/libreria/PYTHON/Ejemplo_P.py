# ─── Ejemplo: Distancia euclidiana ──────────────────────────────
# Uso en Excel: =P.Distancias(3, 4)   (distancia queda como alias)

import math

def Distancias(x, y):
    """Calcula la distancia euclidiana desde el origen al punto (x, y)"""
    return round(math.sqrt(x**2 + y**2), 4)

distancia = Distancias
register_function("Distancias",
    "Calcula la distancia euclidiana desde el origen al punto (x, y)",
    "An\u00e1lisis de datos",
    [{"name": "x", "description": "Coordenada X del punto"},
     {"name": "y", "description": "Coordenada Y del punto"}])
register_function("distancia",
    "Calcula la distancia euclidiana desde el origen al punto (x, y)",
    "An\u00e1lisis de datos",
    [{"name": "x", "description": "Coordenada X del punto"},
     {"name": "y", "description": "Coordenada Y del punto"}])

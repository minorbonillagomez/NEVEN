# ─── Ejemplo: Distancia euclidiana ──────────────────────────────
# Uso en Excel: =P.distancia(3, 4)

import math

def distancia(x, y):
    """Calcula la distancia euclidiana desde el origen al punto (x, y)"""
    return round(math.sqrt(x**2 + y**2), 4)

register_function("distancia",
    "Calcula la distancia euclidiana desde el origen al punto (x, y)",
    "Matematica",
    [{"name": "x", "description": "Coordenada X del punto"},
     {"name": "y", "description": "Coordenada Y del punto"}])

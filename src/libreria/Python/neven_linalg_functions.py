"""
NEVEN Python linear algebra functions.
Provides: Cholesky (PM_Cholesky queda como alias)
Pure Python (no third-party dependencies). Loaded by ControlPython through
read_script_file, so nevenx_dispatch finds Cholesky and PM_Cholesky by name.
"""

_CHOLESKY_OUTPUTS = [
    "[1] L (lower triangular)",
    "[2] U = L'",
    "[3] L*L'",
    "[4] Maximum error |A - L*L'|",
]


def Cholesky(matriz, tipo_output=1):
    """Cholesky factorization A = L*L' of a symmetric positive definite matrix.

    tipo_output: 0 list outputs, 1 L, 2 U=L', 3 L*L', 4 max |A - L*L'|.
    Returns a list of lists (2D range), a float, or a string starting with
    "Error" when the input is invalid.
    """
    tipo_output = int(tipo_output)
    if tipo_output == 0:
        return list(_CHOLESKY_OUTPUTS)
    if tipo_output not in (1, 2, 3, 4):
        return "Error: tipo_output no valido. Use 0 para ver las salidas disponibles."
    if not isinstance(matriz, (list, tuple)) or len(matriz) == 0:
        return "Error: la matriz es requerida"
    rows = []
    for fila in matriz:
        if not isinstance(fila, (list, tuple)):
            fila = [fila]
        rows.append(list(fila))
    n = len(rows)
    if any(len(f) != n for f in rows):
        return "Error: la matriz debe ser cuadrada"
    try:
        a = [[float(x) for x in f] for f in rows]
    except (TypeError, ValueError):
        return "Error: la matriz contiene celdas vacias o no numericas"
    if any(x != x for f in a for x in f):
        return "Error: la matriz contiene valores NaN"
    escala = max(1.0, max(abs(x) for f in a for x in f))
    for i in range(n):
        for j in range(i):
            if abs(a[i][j] - a[j][i]) > 1e-8 * escala:
                return "Error: la matriz no es simetrica"
    # Cholesky-Banachiewicz
    low = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = sum(low[i][k] * low[j][k] for k in range(j))
            if i == j:
                d = a[i][i] - s
                if not d > 0.0:
                    return "Error: la matriz no es definida positiva"
                low[i][j] = d ** 0.5
            else:
                low[i][j] = (a[i][j] - s) / low[j][j]
    if tipo_output == 1:
        return low
    upper = [[low[j][i] for j in range(n)] for i in range(n)]
    if tipo_output == 2:
        return upper
    prod = [[sum(low[i][k] * low[j][k] for k in range(n)) for j in range(n)]
            for i in range(n)]
    if tipo_output == 3:
        return prod
    return max(abs(a[i][j] - prod[i][j]) for i in range(n) for j in range(n))
PM_Cholesky = Cholesky
register_function("Cholesky",
    "Factorización de Cholesky A = L*L' de una matriz simétrica definida positiva, sin encabezado. tipo_output 0 lista las salidas (1 a 4).",
    "\u00c1lgebra lineal",
    [{"name": "matriz", "description": "Matriz cuadrada simétrica definida positiva, sin encabezado"},
     {"name": "tipo_output", "description": "0:Ayuda, 1:L (triangular inferior), 2:U = L', 3:L*L', 4:Error máximo |A - L*L'| (def: 1)"}])
register_function("PM_Cholesky",
    "Factorización de Cholesky A = L*L' de una matriz simétrica definida positiva, sin encabezado. tipo_output 0 lista las salidas (1 a 4).",
    "\u00c1lgebra lineal",
    [{"name": "matriz", "description": "Matriz cuadrada simétrica definida positiva, sin encabezado"},
     {"name": "tipo_output", "description": "0:Ayuda, 1:L (triangular inferior), 2:U = L', 3:L*L', 4:Error máximo |A - L*L'| (def: 1)"}])

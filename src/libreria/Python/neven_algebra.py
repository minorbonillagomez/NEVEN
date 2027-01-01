# NEVEN: Algebra lineal en Python (Descomposicion, PropiedadesMatriz, ResolverSistema).
# Contrato unico: 7 posiciones, doble precision completa, salida numerica sin encabezado ni redondeo.
# Mismos catalogos y convenciones de signo y orden que R4XCL-MT-AlgebraLineal.R y J4XCL-MT-AlgebraLineal.jl (paridad R/J/P).
# Solo usa numpy. Ayudantes en neven_contrato.py (el host los carga en el mismo espacio de nombres).
# Funciones disponibles desde Excel:
#   =P.Descomposicion(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir)
#   =P.PropiedadesMatriz(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir)
#   =P.ResolverSistema(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir)
import numpy as np
try:
    from neven_contrato import NevenError, _ejecutar, _entero, _matriz_con_encabezado
except ImportError:
    pass  # ControlPython carga neven_contrato.py en el mismo espacio de nombres
_ALG_AYUDA_DESC = [
    "[01] L (triangular inferior, LU con pivoteo parcial)",
    "[02] U (triangular superior, LU)",
    "[03] P (matriz de permutacion, P*A = L*U)",
    "[04] Q (QR, con diagonal de R no negativa)",
    "[05] R (triangular superior, QR)",
    "[06] U de la SVD",
    "[07] Valores singulares (columna)",
    "[08] Vt de la SVD",
    "[09] Valores propios (descendentes; [Re Im] si hay complejos)",
    "[10] Vectores propios (columnas; bloques [Re Im] si hay complejos)",
    "[11] Pseudoinversa de Moore-Penrose",
]
_ALG_AYUDA_PROP = [
    "[01] Determinante",
    "[02] Rango",
    "[03] Traza",
    "[04] Numero de condicion (sigma max / sigma min)",
    "[05] Norma de Frobenius",
    "[06] Norma 1",
    "[07] Norma 2",
    "[08] Norma infinito",
]
_ALG_AYUDA_RESOL = [
    "[01] Solucion x de A*x = b (SetDatosY = b, una columna con encabezado)",
    "[02] Inversa de A",
]
# ---------- nucleos sobre matrices float64 limpias ----------
def _alg_cuadrada(A, que):
    if A.shape[0] != A.shape[1]:
        raise NevenError("{} exige una matriz cuadrada (la entrada es {}x{})".format(que, A.shape[0], A.shape[1]))
def _alg_signo_neg(v):
    """True si el primer componente no nulo del vector es negativo (hay que invertirlo)."""
    idx = np.nonzero(np.abs(v) > 1e-10)[0]
    return idx.size > 0 and v[idx[0]] < 0
def _alg_lu(A):
    m, n = A.shape
    k = min(m, n)
    U = A.copy()
    L = np.zeros((m, k))
    perm = np.arange(m)
    for j in range(k):
        p = j + int(np.argmax(np.abs(U[j:, j])))
        if p != j:
            U[[j, p], :] = U[[p, j], :]
            if j > 0:
                L[[j, p], :j] = L[[p, j], :j]
            perm[[j, p]] = perm[[p, j]]
        piv = U[j, j]
        if piv != 0 and j < m - 1:
            f = U[j + 1:, j] / piv
            L[j + 1:, j] = f
            U[j + 1:, j:] = U[j + 1:, j:] - np.outer(f, U[j, j:])
            U[j + 1:, j] = 0
        L[j, j] = 1
    return L, U[:k, :], np.eye(m)[perm, :]
def _alg_qr(A):
    Q, R = np.linalg.qr(A, mode="reduced")
    for i in range(min(R.shape[0], Q.shape[1])):
        if R[i, i] < 0:
            Q[:, i] = -Q[:, i]
            R[i, :] = -R[i, :]
    return Q, R
def _alg_svd(A):
    U, s, Vt = np.linalg.svd(A, full_matrices=False)
    U = U.copy()
    V = Vt.T.copy()
    for j in range(U.shape[1]):
        if _alg_signo_neg(U[:, j]):
            U[:, j] = -U[:, j]
            V[:, j] = -V[:, j]
    return U, s, V.T
def _alg_simetrica(A):
    return A.shape[0] == A.shape[1] and float(np.max(np.abs(A - A.T))) <= 1e-8 * max(1.0, float(np.max(np.abs(A))))
def _alg_eigen(A):
    """(valores, vectores) por valor propio descendente; complejos si los hay."""
    _alg_cuadrada(A, "Los valores y vectores propios")
    if _alg_simetrica(A):
        vals, V = np.linalg.eigh(A)
        o = np.argsort(-vals, kind="stable")
        vals, V = vals[o], V[:, o].copy()
        for j in range(V.shape[1]):
            if _alg_signo_neg(V[:, j]):
                V[:, j] = -V[:, j]
        return vals, V
    vals, V = np.linalg.eig(A)
    if np.iscomplexobj(vals) and np.all(vals.imag == 0):
        vals, V = vals.real, V.real
    if not np.iscomplexobj(vals):
        o = np.argsort(-vals, kind="stable")
        vals, V = vals[o], V[:, o].copy()
        for j in range(V.shape[1]):
            if _alg_signo_neg(V[:, j]):
                V[:, j] = -V[:, j]
        return vals, V
    o = sorted(range(len(vals)), key=lambda i: (-vals[i].real, -vals[i].imag))
    return vals[o], V[:, o]
def _alg_vals_salida(vals):
    if np.iscomplexobj(vals):
        return np.column_stack([vals.real, vals.imag])
    return np.asarray(vals, dtype=float).reshape(-1, 1)
def _alg_vecs_salida(V):
    return np.hstack([V.real, V.imag]) if np.iscomplexobj(V) else V
def _alg_rango(s, A):
    return 0 if len(s) == 0 else int(np.sum(s > max(A.shape) * np.finfo(float).eps * s[0]))
def _alg_pinv(A):
    U, s, Vt = _alg_svd(A)
    tol = 0.0 if len(s) == 0 else max(A.shape) * np.finfo(float).eps * s[0]
    k = int(np.sum(s > tol))
    if k == 0:
        return np.zeros((A.shape[1], A.shape[0]))
    return Vt[:k, :].T @ ((1.0 / s[:k])[:, None] * U[:, :k].T)
def _alg_cond(s):
    return float("inf") if s[-1] == 0 else float(s[0] / s[-1])
def _alg_comprobar_regular(A):
    s = np.linalg.svd(A, compute_uv=False)
    if s[-1] <= A.shape[0] * np.finfo(float).eps * s[0]:
        raise NevenError("la matriz es singular (o numericamente singular)")
def _alg_desc(A, to):
    if to <= 3:
        L, U, P = _alg_lu(A)
        return L if to == 1 else (U if to == 2 else P)
    if to <= 5:
        Q, R = _alg_qr(A)
        return Q if to == 4 else R
    if to <= 8:
        U, s, Vt = _alg_svd(A)
        return U if to == 6 else (s.reshape(-1, 1) if to == 7 else Vt)
    if to == 9:
        return _alg_vals_salida(_alg_eigen(A)[0])
    if to == 10:
        return _alg_vecs_salida(_alg_eigen(A)[1])
    return _alg_pinv(A)
def _alg_prop(A, to):
    if to == 1:
        _alg_cuadrada(A, "El determinante")
        return float(np.linalg.det(A))
    if to == 2:
        return float(_alg_rango(np.linalg.svd(A, compute_uv=False), A))
    if to == 3:
        _alg_cuadrada(A, "La traza")
        return float(np.trace(A))
    if to == 4:
        return _alg_cond(np.linalg.svd(A, compute_uv=False))
    if to == 5:
        return float(np.linalg.norm(A, "fro"))
    if to == 6:
        return float(np.linalg.norm(A, 1))
    if to == 7:
        return float(np.linalg.svd(A, compute_uv=False)[0])
    return float(np.linalg.norm(A, np.inf))
def _alg_resolver(A, b, to):
    _alg_cuadrada(A, "Resolver A*x = b" if to == 1 else "La inversa")
    _alg_comprobar_regular(A)
    if to == 2:
        return np.linalg.inv(A)
    if b is None:
        raise NevenError("SetDatosY (b) es obligatorio para la salida 1")
    if len(b) != A.shape[0]:
        raise NevenError("b tiene {} filas y A tiene {}".format(len(b), A.shape[0]))
    return np.linalg.solve(A, b).reshape(-1, 1)
# ---------- funciones del contrato ----------
def _alg_salida(r):
    """Escalar -> float; matriz -> lista de filas (rango de Excel)."""
    return r if isinstance(r, float) else np.asarray(r, dtype=float).tolist()
def _alg_entrada(SetDatosX, SetDatosY, TipoOutput, ayuda, usa_b):
    to = _entero(TipoOutput, 0, "TipoOutput", 0, len(ayuda))
    if to == 0:
        return to, None, None
    _, A = _matriz_con_encabezado(SetDatosX, "SetDatosX")
    b = None
    if usa_b and to == 1:
        _, B = _matriz_con_encabezado(SetDatosY, "SetDatosY")
        if B.shape[1] != 1:
            raise NevenError("SetDatosY debe ser una sola columna con encabezado")
        b = B[:, 0]
    return to, A, b
def Descomposicion(SetDatosX=None, SetDatosY=None, Escala=0, Categorica=0, Filtro=None, TipoOutput=0, SetDatosPredecir=None):
    """Factorizaciones de una matriz: LU, QR, SVD, valores y vectores propios, pseudoinversa. TipoOutput 0 lista las salidas (1 a 11)."""
    def f():
        to, A, _ = _alg_entrada(SetDatosX, SetDatosY, TipoOutput, _ALG_AYUDA_DESC, False)
        return [[s] for s in _ALG_AYUDA_DESC] if to == 0 else _alg_salida(_alg_desc(A, to))
    return _ejecutar("P", "Descomposicion", f)
def PropiedadesMatriz(SetDatosX=None, SetDatosY=None, Escala=0, Categorica=0, Filtro=None, TipoOutput=0, SetDatosPredecir=None):
    """Propiedades de una matriz: determinante, rango, traza, condicion y normas. TipoOutput 0 lista las salidas (1 a 8)."""
    def f():
        to, A, _ = _alg_entrada(SetDatosX, SetDatosY, TipoOutput, _ALG_AYUDA_PROP, False)
        return [[s] for s in _ALG_AYUDA_PROP] if to == 0 else _alg_salida(_alg_prop(A, to))
    return _ejecutar("P", "PropiedadesMatriz", f)
def ResolverSistema(SetDatosX=None, SetDatosY=None, Escala=0, Categorica=0, Filtro=None, TipoOutput=0, SetDatosPredecir=None):
    """Resuelve A*x = b (SetDatosY = b) o calcula la inversa de A. TipoOutput 0 lista las salidas (1 y 2)."""
    def f():
        to, A, b = _alg_entrada(SetDatosX, SetDatosY, TipoOutput, _ALG_AYUDA_RESOL, True)
        return [[s] for s in _ALG_AYUDA_RESOL] if to == 0 else _alg_salida(_alg_resolver(A, b, to))
    return _ejecutar("P", "ResolverSistema", f)
register_function("Descomposicion",
    "Factorizaciones de una matriz: LU, QR, SVD, valores y vectores propios, pseudoinversa. TipoOutput 0 lista las salidas (1 a 11). Encabezado en la fila 1.",
    "\u00c1lgebra lineal",
    [{"name": "SetDatosX", "description": "Matriz numérica, encabezado en la fila 1 (cuadrada salvo LU, QR, SVD y pseudoinversa)"},
     {"name": "SetDatosY", "description": "No se usa en esta función (reservado)"},
     {"name": "Escala", "description": "No se usa en esta función (reservado)"},
     {"name": "Categorica", "description": "No se usa en esta función (reservado)"},
     {"name": "Filtro", "description": "No se usa en esta función (reservado)"},
     {"name": "TipoOutput", "description": "0:Ayuda, 1:L, 2:U, 3:P, 4:Q, 5:R, 6:U SVD, 7:Val. singulares, 8:Vt, 9:Val. propios, 10:Vec. propios, 11:Pseudoinversa"},
     {"name": "SetDatosPredecir", "description": "No se usa en esta función (reservado)"}])
register_function("PropiedadesMatriz",
    "Propiedades de una matriz: determinante, rango, traza, condición y normas. TipoOutput 0 lista las salidas (1 a 8). Encabezado en la fila 1.",
    "\u00c1lgebra lineal",
    [{"name": "SetDatosX", "description": "Matriz numérica, encabezado en la fila 1 (cuadrada para determinante y traza)"},
     {"name": "SetDatosY", "description": "No se usa en esta función (reservado)"},
     {"name": "Escala", "description": "No se usa en esta función (reservado)"},
     {"name": "Categorica", "description": "No se usa en esta función (reservado)"},
     {"name": "Filtro", "description": "No se usa en esta función (reservado)"},
     {"name": "TipoOutput", "description": "0:Ayuda, 1:Determinante, 2:Rango, 3:Traza, 4:Num. condición, 5:Norma Frobenius, 6:Norma 1, 7:Norma 2, 8:Norma infinito"},
     {"name": "SetDatosPredecir", "description": "No se usa en esta función (reservado)"}])
register_function("ResolverSistema",
    "Resuelve el sistema A*x = b o calcula la inversa de A. TipoOutput 0 lista las salidas (1 y 2). Encabezado en la fila 1.",
    "\u00c1lgebra lineal",
    [{"name": "SetDatosX", "description": "Matriz cuadrada A, numérica, encabezado en la fila 1"},
     {"name": "SetDatosY", "description": "Vector b: una columna numérica con encabezado (solo para TipoOutput=1)"},
     {"name": "Escala", "description": "No se usa en esta función (reservado)"},
     {"name": "Categorica", "description": "No se usa en esta función (reservado)"},
     {"name": "Filtro", "description": "No se usa en esta función (reservado)"},
     {"name": "TipoOutput", "description": "0:Ayuda, 1:Solución x de A*x = b, 2:Inversa de A"},
     {"name": "SetDatosPredecir", "description": "No se usa en esta función (reservado)"}])

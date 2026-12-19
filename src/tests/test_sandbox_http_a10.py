# NEVEN - A-10: la sandbox se aplica tambien por HTTP (/api/r|python|julia) y en Data Lab,
# sin romper lo que hoy funciona (Run Script, Data Lab). Servidor real + motor falso.
import json
import threading
from unittest.mock import MagicMock

import pytest

from datalab_handler import DataLabHandler, validar_entradas

BLOQUEADOS = [
    ("r", "system('calc')"), ("r", "x <- 1; unlink('a')"), ("r", "sys tem('calc')"),
    ("python", "import os; os.system('calc')"), ("python", "eval('1+1')"), ("python", "os . system('x')"),
    ("julia", "run(`calc`)"), ("julia", "ccall(:f, Int, ())"), ("julia", "ENV[\"PATH\"]"),
]
LEGITIMOS = [
    ("r", "1+1"), ("r", "x <- c(1,2,3); mean(x)"), ("r", "# R\nsummary(dataset)\n"),
    ("python", "1+1"), ("python", "import math; math.sqrt(4)"), ("python", "# Python\nimport sys\nsys.version\n"),
    ("python", "# Python\nprint(\"hello from NEVEN\")\n"),
    ("julia", "sum([1,2,3])"), ("julia", "# Julia\nprintln(\"NEVEN Julia OK\")\n"),
]


@pytest.mark.parametrize("lang,codigo", BLOQUEADOS)
def test_codigo_bloqueado_da_403_y_no_llega_al_motor(creador_live, lang, codigo):
    L = creador_live
    st, js, _ = L["req"]("POST", "/api/" + lang, {"code": codigo})
    assert st == 403 and js["code"] == "sandbox_bloqueado" and js["status"] == "error"
    assert L["pipe"].usuario() == []


@pytest.mark.parametrize("lang,codigo", LEGITIMOS)
def test_codigo_legitimo_sigue_llegando_al_motor(creador_live, lang, codigo):
    L = creador_live
    st, js, _ = L["req"]("POST", "/api/" + lang, {"code": codigo})
    assert st == 200                                    # el motor falso responde con status error 200
    assert L["pipe"].usuario() == [codigo.splitlines()]


def test_sin_token_sigue_dando_401_antes_de_la_sandbox(creador_live):
    st, js, _ = creador_live["req"]("POST", "/api/r", {"code": "system('x')"}, token_ok=False)
    assert st == 401


def test_sandbox_no_disponible_falla_cerrado(creador_live, monkeypatch):
    L = creador_live
    monkeypatch.setattr(L["srv"], "_sandbox_guard", None)
    st, js, _ = L["req"]("POST", "/api/python", {"code": "1+1"})
    assert st == 503 and js["code"] == "sandbox_no_disponible"
    assert L["pipe"].usuario() == []


def test_codigo_vacio_o_no_texto_mantiene_su_error_400(creador_live):
    for cuerpo in ({"code": ""}, {}, {"code": 5}):
        st, js, _ = creador_live["req"]("POST", "/api/r", cuerpo)
        assert st == 400


def test_rpivot_no_acepta_codigo_del_cliente(creador_live):
    """/api/rpivot arma el R solo con los datos de DuckDB; ignora cualquier 'code' del cuerpo."""
    L = creador_live
    st, js, _ = L["req"]("POST", "/api/rpivot", {"code": "system('calc')", "max_rows": 5})
    assert st in (200, 400, 503)
    assert L["pipe"].usuario() == []


# ── Data Lab ──────────────────────────────────────────────────────────────────

def _db():
    db = MagicMock()
    res = MagicMock()
    res.description = [("col a",)]
    res.fetchall.return_value = [(1.0,), (2.0,)]
    cnt = MagicMock()
    cnt.fetchone.return_value = (2,)

    def ex(sql):
        db.sqls.append(sql)
        return cnt if "COUNT" in sql.upper() else res

    db.sqls = []
    db.execute.side_effect = ex
    return db


def _correr(body, lang_client=None):
    h = DataLabHandler()
    cliente = MagicMock()
    cliente.send_code.side_effect = RuntimeError("motor falso")
    r = h.handle_run(body, {"functions_dir": "C:\\no-existe\\functions"}, _db(), threading.Lock(),
                     lambda lang, reconnect=False: cliente)
    return r, cliente, h


def test_encabezado_con_comilla_queda_escapado_en_el_script_r():
    body = {"function_id": "AD_KMedias", "language": "r", "filter_clause": "",
            "column_roles": {"X": ['a"); system("calc") #']}}
    r, cliente, _ = _correr(body)
    assert cliente.send_code.call_count == 1
    lineas = cliente.send_code.call_args[0][0]
    asigna = [l for l in lineas if l.startswith("data_X <- ")][0]
    assert asigna == r'data_X <- data[, c("a\"); system(\"calc\") #"), drop=FALSE]'


def test_encabezado_con_barra_invertida_se_escapa():
    body = {"function_id": "AD_KMedias", "language": "r", "column_roles": {"X": ["a\\"]}}
    r, cliente, _ = _correr(body)
    asigna = [l for l in cliente.send_code.call_args[0][0] if l.startswith("data_X <- ")][0]
    assert asigna == 'data_X <- data[, c("a\\\\"), drop=FALSE]'


def test_encabezado_con_comilla_en_sql_se_duplica():
    body = {"function_id": "AD_KMedias", "language": "r", "column_roles": {"X": ['a"b']}}
    h = DataLabHandler()
    db = _db()
    h.handle_run(body, {}, db, threading.Lock(), lambda *a, **k: MagicMock())
    sel = [s for s in db.sqls if s.startswith("SELECT \"")][0]
    assert sel == 'SELECT "a""b" FROM dataset'


@pytest.mark.parametrize("fid", ["x'); system('c", "a b", "../x", "a;b", "x" * 81, 'a"b', "a\nb", "a`b"])
def test_function_id_invalido_se_rechaza(fid):
    body = {"function_id": fid, "language": "r", "column_roles": {"X": ["c"]}}
    r, cliente, _ = _correr(body)
    assert r["status"] == "error" and r["code"] == "VALIDATION_ERROR"
    cliente.send_code.assert_not_called()


@pytest.mark.parametrize("col", ["a\nb", "a\x00b", "a\rb", "x" * 257, "", 5])
def test_columnas_con_control_o_demasiado_largas_se_rechazan(col):
    body = {"function_id": "AD_KMedias", "language": "r", "column_roles": {"X": [col]}}
    r, cliente, _ = _correr(body)
    assert r["status"] == "error" and r["code"] == "VALIDATION_ERROR"
    cliente.send_code.assert_not_called()


@pytest.mark.parametrize("params", [{"a b": 1}, {"k)": 1}, {"1k": 1}, {"k": [1, 2]}, {"k": {"a": 1}},
                                    {"k": "a\nb"}, {"k": float("nan")}, {"k": float("inf")}])
def test_parametros_invalidos_se_rechazan(params):
    body = {"function_id": "AD_KMedias", "language": "r", "column_roles": {"X": ["c"]}, "parameters": params}
    r, cliente, _ = _correr(body)
    assert r["status"] == "error" and r["code"] in ("VALIDATION_ERROR",)
    cliente.send_code.assert_not_called()


def test_parametro_de_texto_con_codigo_peligroso_lo_bloquea_la_sandbox():
    body = {"function_id": "AD_KMedias", "language": "r", "column_roles": {"X": ["c"]},
            "parameters": {"k": "system('calc')"}}
    r, cliente, _ = _correr(body)
    assert r["status"] == "error" and r["code"] == "SANDBOX_BLOCKED"
    cliente.send_code.assert_not_called()


def test_parametro_de_texto_con_comilla_se_escapa():
    body = {"function_id": "AD_KMedias", "language": "r", "column_roles": {"X": ["c"]},
            "parameters": {"Ruta_Archivo": "C:\\datos\\o'brien.csv", "n": 3, "flag": True, "x": 2.5}}
    r, cliente, _ = _correr(body)
    llamada = [l for l in cliente.send_code.call_args[0][0] if l.startswith("result <- ")][0]
    assert "Ruta_Archivo='C:\\\\datos\\\\o\\'brien.csv'" in llamada
    assert "n=3" in llamada and "flag=TRUE" in llamada and "x=2.5" in llamada


@pytest.mark.parametrize("filtro", ["a > 1; DROP TABLE dataset", "a > 1 -- x", "a > 1 /* x */",
                                    "a IN (SELECT 1)", "a > (SELECT max(b) FROM dataset)",
                                    "x = read_csv('C:/NEVEN/neven-config.json')", "a > 1 UNION SELECT 1",
                                    "glob('C:/*') = a", "'abc", "a > 1\nOR b = 2", "getenv('X') = a",
                                    "x" * 2001])
def test_filter_clause_peligroso_se_rechaza(filtro):
    body = {"function_id": "AD_KMedias", "language": "r", "column_roles": {"X": ["c"]},
            "filter_clause": filtro}
    h = DataLabHandler()
    db = _db()
    cliente = MagicMock()
    r = h.handle_run(body, {}, db, threading.Lock(), lambda *a, **k: cliente)
    assert r["status"] == "error" and r["code"] == "FILTER_ERROR"
    assert db.sqls == []                                 # ni siquiera llega a DuckDB
    cliente.send_code.assert_not_called()


@pytest.mark.parametrize("filtro", ["educ > 12 AND female = 1", "\"col a\" >= 3.5", "name = 'Select From'",
                                    "name LIKE '%a;b%'", "x BETWEEN 1 AND 2 OR y IS NULL", "wage/hours > 5",
                                    "export > 100 AND load < 3"])
def test_filter_clause_legitimo_pasa(filtro):
    body = {"function_id": "AD_KMedias", "language": "r", "column_roles": {"X": ["col a"]},
            "filter_clause": filtro}
    h = DataLabHandler()
    db = _db()
    cliente = MagicMock()
    cliente.send_code.side_effect = RuntimeError("motor falso")
    h.handle_run(body, {}, db, threading.Lock(), lambda *a, **k: cliente)
    assert any(s.endswith("WHERE " + filtro) for s in db.sqls)


def test_datalab_legitimo_con_espacios_tildes_y_parentesis_sigue_igual():
    body = {"function_id": "AD_KMedias", "language": "r", "filter_clause": "",
            "column_roles": {"X": ["Año (miles)", "col a", "Ingreso $"], "Y": ["y"]},
            "parameters": {"K": 3, "Metodo": "kmeans", "Escala": True}}
    r, cliente, _ = _correr(body)
    lineas = cliente.send_code.call_args[0][0]
    assert 'data_X <- data[, c("Año (miles)", "col a", "Ingreso $"), drop=FALSE]' in lineas
    assert 'data_Y <- data[, c("y"), drop=FALSE]' in lineas


def test_datalab_ds_wooldridge_sigue_pasando_la_validacion():
    assert validar_entradas("DS_Wooldridge", {}, {}, "") is None


def test_sin_sandbox_data_lab_falla_cerrado(monkeypatch):
    import datalab_handler
    monkeypatch.setattr(datalab_handler, "_sandbox_guard", None)
    r, cliente, _ = _correr({"function_id": "AD_KMedias", "language": "r", "column_roles": {"X": ["c"]}})
    assert r["status"] == "error" and r["code"] == "SANDBOX_UNAVAILABLE"
    cliente.send_code.assert_not_called()


def test_function_ids_reales_de_los_sidecars_pasan_la_validacion():
    import glob
    import os
    src = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
    ids = []
    for p in glob.glob(os.path.join(src, "Install", "functions", "*.json")):
        d = json.load(open(p, encoding="utf-8-sig"))
        if isinstance(d, dict) and d.get("id"):
            ids.append(d["id"])
    assert len(ids) > 20
    for i in ids:
        assert validar_entradas(i, {}, {}, "") is None, i

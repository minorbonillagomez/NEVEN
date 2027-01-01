# NEVEN - /api/load rechaza encabezados repetidos antes de tocar la tabla `dataset`: el dataset anterior
# sigue existiendo y el mensaje nombra la columna repetida. Servidor real, motores falsos (fixture creador_live).
# No toca C:\NEVEN, Studio, Excel ni la nube.
def _carga(columnas, filas):
    return {"columns": columnas, "types": {c: "text" for c in columnas}, "data": filas}
def test_carga_con_encabezados_repetidos_se_rechaza_y_conserva_el_dataset(creador_live):
    req = creador_live["req"]
    st, js, _ = req("POST", "/api/load", _carga(["a", "b"], [["1", "x"], ["2", "y"]]))
    assert st == 200 and js["status"] == "ok", js
    st, js, _ = req("POST", "/api/load", _carga(["sepal", "variety", "variety"], [["1", "A", "B"]]))
    assert st == 400, (st, js)
    assert js["status"] == "error"
    assert "variety" in js["message"] and "repetid" in js["message"].lower(), js["message"]
    st, js, _ = req("POST", "/api/query", {"sql": "SELECT a, b FROM dataset ORDER BY a"})
    assert st == 200 and js["status"] == "ok", js
    assert js["rows"] == [["1", "x"], ["2", "y"]], js
def test_encabezados_que_solo_difieren_en_mayusculas_tambien_se_rechazan(creador_live):
    req = creador_live["req"]
    st, js, _ = req("POST", "/api/load", _carga(["a", "b"], [["1", "x"]]))
    assert st == 200, js
    st, js, _ = req("POST", "/api/load", _carga(["Variety", "variety"], [["1", "A"]]))
    assert st == 400 and "repetid" in js["message"].lower(), (st, js)
    st, js, _ = req("POST", "/api/query", {"sql": "SELECT COUNT(*) AS n FROM dataset"})
    assert st == 200 and js["rows"] == [["1"]], js
def test_carga_con_encabezados_distintos_sigue_funcionando(creador_live):
    req = creador_live["req"]
    st, js, _ = req("POST", "/api/load", _carga(["x", "y"], [["1", "2"], ["3", "4"]]))
    assert st == 200 and js["rows_loaded"] == 2, js
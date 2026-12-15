"""Los alias de NevenX.R y aliases.json resuelven a una funcion R con el mismo uso de mayusculas.
NevenX.R busca el destino con exists(), que distingue mayusculas (Excel no). Un alias que apunta a
'ST_AutoRegresivos' cuando la funcion es 'ST_Autoregresivos' queda roto.
"""
import json
import os
import sys

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(SRC, "scripts"))
import neven_lint  # noqa: E402

# D6: ST_Autoregresivos pasa a llamarse ARIMA; "ARIMA" deja de ser alias y los demas apuntan a la funcion nueva.
# depuracion-2 (decision 4 del autor): SeriesTiempo apunta a SeriesTemporales, no a ARIMA.
ALIAS_ROTOS = ["AR", "AutoRegresivo", "ST_Autoregresivos"]
DESTINO = "ARIMA"


def test_alias_json_y_tabla_r_apuntan_al_destino_correcto():
    with open(os.path.join(SRC, "Install", "functions", "aliases.json"), encoding="utf-8") as f:
        data = json.load(f)
    tabla = neven_lint.load_r_alias_table(os.path.join(SRC, "libreria", "R", "R4XCL-0-NevenX.R"))
    for a in ALIAS_ROTOS:
        assert data["alias_to_function"][a] == DESTINO
        assert tabla[a] == DESTINO
    assert data["function_to_aliases"][DESTINO] == ALIAS_ROTOS
    assert data["alias_to_function"]["SeriesTiempo"] == "SeriesTemporales"
    assert tabla["SeriesTiempo"] == "SeriesTemporales"


def test_sidecar_series_tiempo_usa_el_nombre_exacto():
    with open(os.path.join(SRC, "Install", "functions", "R4XCL-RG-SeriesTiempo.json"), encoding="utf-8") as f:
        j = json.load(f)
    nombres = [x.get("function_name_xll") for x in (j if isinstance(j, list) else [j])]
    assert DESTINO in nombres or DESTINO in json.dumps(j)
    assert "ST_AutoRegresivos" not in json.dumps(j)
    assert j.get("function_name_xll") == DESTINO


def test_cf06_sensible_a_mayusculas_en_el_repo():
    res = neven_lint.analyze("repo", None, neven_lint.REPO, with_docs=False)
    assert res["reglas"]["CF-06"]["lista_no_cumplen"] == [], res["reglas"]["CF-06"]["detalle"]["fantasmas"]


def test_cf06_detecta_destino_con_otras_mayusculas(tmp_path):
    lib = tmp_path / "src" / "libreria" / "R"
    lib.mkdir(parents=True)
    (tmp_path / "src" / "libreria" / "JULIA").mkdir()
    (tmp_path / "src" / "libreria" / "PYTHON").mkdir()
    fx = tmp_path / "src" / "Install" / "functions"
    fx.mkdir(parents=True)
    (fx / "aliases.json").write_text(json.dumps({"alias_to_function": {"Viejo": "Destino"},
                                                 "function_to_aliases": {"Destino": ["Viejo"]}}), encoding="utf-8")
    (lib / "R4XCL-ZZ-Dest.R").write_text(
        "destino <- function(SetDatosX, SetDatosY = NULL, Escala = 0, Categorica = 0, Filtro = NULL,\n"
        "                    TipoOutput = 0, SetDatosPredecir = NULL) {\n  SetDatosX\n}\n"
        'attr(destino, "description") <- list(Detalle = "x")\nattr(destino, "category") <- "Pruebas"\n',
        encoding="ascii", newline="\n")
    res = neven_lint.analyze("repo", None, str(tmp_path), with_docs=False)
    assert "Viejo" in res["reglas"]["CF-06"]["lista_no_cumplen"]

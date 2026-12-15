"""Integridad de los sidecars y aliases de ROC/AUC y Cholesky."""
import glob
import json
import os
import re

import pytest

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FUNCS = os.path.join(SRC, "Install", "functions")
NEW = ["RG_ROC.json", "MT_Cholesky_R.json", "MT_Cholesky_Julia.json", "MT_Cholesky_Python.json"]
LIBS = {"r": "R", "julia": "JULIA", "python": "PYTHON"}
R_FILES = ["R4XCL-RG-ROC.R", "R4XCL-MT-Cholesky.R", "R4XCL-0-NevenX.R"]


def _load(name):
    with open(os.path.join(FUNCS, name), encoding="utf-8-sig") as f:
        return json.load(f)


def _all_sidecars():
    out = {}
    for p in glob.glob(os.path.join(FUNCS, "*.json")):
        name = os.path.basename(p)
        if name == "aliases.json":
            continue
        try:
            out[name] = _load(name)
        except ValueError:
            pass
    return out


def test_ids_and_xll_names_unique():
    ids, xll = {}, {}
    for name, j in _all_sidecars().items():
        if "id" in j:
            assert j["id"] not in ids, f"id duplicado {j['id']}: {name} y {ids[j['id']]}"
            ids[j["id"]] = name
        if j.get("function_name_xll"):
            key = (j["languages"][0], j["function_name_xll"])
            assert key not in xll, f"function_name_xll duplicado por motor: {name} y {xll[key]}"
            xll[key] = name


@pytest.mark.parametrize("name", NEW)
def test_new_sidecar_fields(name):
    j = _load(name)
    assert j["file"] == os.path.basename(j["file"])
    assert 0 in [t["id"] for t in j["tipo_outputs"]]
    assert j["nevenx_positions"]
    lang = j["languages"][0]
    path = os.path.join(SRC, "libreria", LIBS[lang], j["file"])
    assert os.path.isfile(path)
    text = open(path, encoding="utf-8-sig").read()
    fn = j["function_name_xll"]
    if lang == "r":
        assert re.search(r"^" + re.escape(fn) + r" <- function", text, re.M)
    elif lang == "julia":
        assert re.search(r"^function " + re.escape(fn) + r"\(", text, re.M)
    else:
        assert re.search(r"^def " + re.escape(fn) + r"\(", text, re.M)


def test_aliases_json():
    with open(os.path.join(FUNCS, "aliases.json"), encoding="utf-8-sig") as f:
        a = json.load(f)
    a2f = a["alias_to_function"]
    xll = {j.get("function_name_xll") for j in _all_sidecars().values()}
    for alias in ["ROC", "AUC", "CurvaROC"]:
        assert a2f[alias] == "MR_ROC"
    # D6: MM_Cholesky pasa a llamarse Cholesky; el nombre viejo queda como alias
    for alias in ["Choleski", "MM_Cholesky"]:
        assert a2f[alias] == "Cholesky"
    assert "Cholesky" not in a2f
    assert {"MR_ROC", "Cholesky"} <= xll
    assert a["function_to_aliases"]["MR_ROC"] == ["ROC", "AUC", "CurvaROC"]
    assert a["function_to_aliases"]["Cholesky"] == ["Choleski", "MM_Cholesky"]


def test_neven_aliases_table_in_dispatcher():
    text = open(os.path.join(SRC, "libreria", "R", "R4XCL-0-NevenX.R"), encoding="ascii").read()
    for alias, fn in [("ROC", "MR_ROC"), ("AUC", "MR_ROC"), ("CurvaROC", "MR_ROC"),
                      ("MM_Cholesky", "Cholesky"), ("Choleski", "Cholesky")]:
        assert re.search(r'"' + alias + r'"\s*=\s*"' + fn + r'"', text), alias


@pytest.mark.parametrize("name", R_FILES)
def test_r_files_ascii_no_bom_balanced(name):
    data = open(os.path.join(SRC, "libreria", "R", name), "rb").read()
    assert not data.startswith(b"\xef\xbb\xbf")
    data.decode("ascii")
    text = data.decode("ascii")
    assert text.count("{") == text.count("}")


def test_sidecar_format_doc_has_mt():
    text = open(os.path.join(SRC, "docs", "SIDECAR_FORMAT.md"), encoding="utf-8").read()
    assert re.search(r"\|\s*`MT`\s*\|\s*Matematicas", text)
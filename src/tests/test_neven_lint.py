"""El lint de conformidad (Fase 0, modo informe) corre y produce el informe.

No verifica conformidad: solo que el script se ejecuta sobre el repositorio, que
no falla y que el informe Markdown y JSON contiene las doce reglas CF-01..CF-12.
"""
import json
import os
import sys

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(SRC, "scripts"))

import neven_lint  # noqa: E402

RULE_IDS = ["CF-%02d" % i for i in range(1, 16)]


def test_lint_runs_and_writes_report(tmp_path):
    out_json = tmp_path / "linea-base.json"
    out_md = tmp_path / "linea-base.md"
    rc = neven_lint.main(["--out-json", str(out_json), "--out-md", str(out_md)])
    assert rc == 0
    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert data["modo"] == "informe"
    rules = data["repositorio"]["reglas"]
    assert sorted(rules) == RULE_IDS
    for r in rules.values():
        assert r["cumplen"] + r["no_cumplen"] == r["aplicables"] or r["aplicables"] == 0
    md = out_md.read_text(encoding="utf-8")
    for rid in RULE_IDS:
        assert "## " + rid in md
    assert "Sidecars fantasma" in md and "Aliases fantasma" in md

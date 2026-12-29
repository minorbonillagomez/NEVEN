# NEVEN - Audiobook UX (D13 y D15 del checklist limpio, 28-12-2026):
#   D13  la interfaz muestra la ruta completa de cada archivo que deja el servidor (M4B, Markdown) con
#        Copiar ruta y Abrir carpeta; el servidor solo informa de archivos que existen.
#   D15  las carpetas de datos viven bajo Audiobook-Outputs\ (uploads, output, models), el instalador las declara
#        y el servidor migra una sola vez, sin perder datos, las carpetas antiguas.
# Los servidores se ejercitan en subprocesos sobre una copia temporal de src\Audiobook: nada se escribe
# fuera de directorios temporales y no se toca C:\NEVEN.
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

_SRC = pathlib.Path(__file__).resolve().parent.parent
_AUDIOBOOK = _SRC / "Audiobook"
_INSTALL = _SRC / "Install"
_TASKPANE = _SRC / "TaskPane"
_JS_CHECK = _SRC / "tests" / "js" / "audiobook_paths_check.js"
TOKEN = "secret-ux-" + "b" * 33


def _text(path):
    return pathlib.Path(path).read_text(encoding="utf-8-sig")


def _load_data_paths(name="data_paths_ux"):
    spec = importlib.util.spec_from_file_location(name, _AUDIOBOOK / "data_paths.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def dp():
    return _load_data_paths()


@pytest.fixture
def install(tmp_path):
    """Copia de src\\Audiobook en <tmp>\\inst\\Audiobook: el servidor ve <tmp>\\inst como carpeta de instalacion."""
    root = tmp_path / "inst"
    shutil.copytree(_AUDIOBOOK, root / "Audiobook", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return root


def _files(root):
    return {os.path.relpath(os.path.join(d, f), root): hashlib.sha256(pathlib.Path(d, f).read_bytes()).hexdigest()
            for d, _, fs in os.walk(root) for f in fs}


# 1. create_app: rutas nuevas, creadas y escribibles
_APP_SCRIPT = r'''
import json, os, sys
sys.path.insert(0, os.getcwd())
import neven_audiobook_server as s
kw = json.loads(sys.argv[1])
app = s.create_app(token_file=kw.get("token_file"), upload_folder=kw.get("upload"), output_folder=kw.get("output"))
print("RESULT=" + json.dumps({"upload": app.config["UPLOAD_FOLDER"], "output": app.config["OUTPUT_FOLDER"]}))
'''


def _run_app(install, **kw):
    pytest.importorskip("flask")
    token = install / "session.token"
    token.write_text(TOKEN, encoding="utf-8")
    kw["token_file"] = str(token)
    env = dict(os.environ, PYTHONUTF8="1")
    r = subprocess.run([sys.executable, "-c", _APP_SCRIPT, json.dumps(kw)], cwd=str(install / "Audiobook"),
                       capture_output=True, text=True, encoding="utf-8", timeout=180, env=env,
                       stdin=subprocess.DEVNULL)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    line = [l for l in r.stdout.splitlines() if l.startswith("RESULT=")][-1]
    return json.loads(line[len("RESULT="):]), r.stdout


def test_default_folders_are_created_under_audiobooks_and_writable(install):
    res, _ = _run_app(install)
    root = install / "Audiobook-Outputs"
    assert pathlib.Path(res["upload"]) == root / "uploads"
    assert pathlib.Path(res["output"]) == root / "output"
    for name in ("uploads", "output", "models"):
        folder = root / name
        assert folder.is_dir(), name
        probe = folder / "probe.txt"
        probe.write_text("x", encoding="utf-8")
        assert probe.read_text(encoding="utf-8") == "x"
    for name in ("uploads", "output", "models"):
        assert not (install / name).exists(), "no se debe crear " + name + " en la raiz de la instalacion"


def test_explicit_folders_are_honoured_and_not_migrated(install, tmp_path):
    legacy = install / "output"
    legacy.mkdir()
    (legacy / "viejo.m4b").write_bytes(b"datos")
    custom = tmp_path / "otra" / "salida"
    res, out = _run_app(install, output=str(custom))
    assert pathlib.Path(res["output"]) == custom and custom.is_dir()
    assert (legacy / "viejo.m4b").read_bytes() == b"datos", "una salida explicita no migra la antigua"
    assert not (install / "Audiobook-Outputs" / "output").exists()
    assert "Migracion" not in out


def test_piper_default_models_dir_is_under_audiobooks(dp):
    assert dp.models_dir("X:\\NEVEN") == os.path.join("X:\\NEVEN", "Audiobook-Outputs", "models")
    piper = _text(_AUDIOBOOK / "tts" / "piper_tts.py")
    assert "data_paths.models_dir()" in piper and '"..", "..", "models"' not in piper
    for legacy in ('os.path.join(base_dir, "uploads")', 'os.path.join(base_dir, "output")'):
        assert legacy not in _text(_AUDIOBOOK / "neven_audiobook_server.py")
        assert legacy not in _text(_AUDIOBOOK / "main_server.py")


# 2. migracion
def _legacy(base, name, files):
    folder = pathlib.Path(base, name)
    for rel, data in files.items():
        p = folder / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return folder


def test_migration_moves_everything_when_new_is_absent(dp, tmp_path):
    data = {"a.pdf": b"A" * 1000, "sub/b.md": b"B" * 10}
    _legacy(tmp_path, "uploads", data)
    _legacy(tmp_path, "output", {"x.m4b": b"M" * 5000, "x.md": b"# x"})
    before = {n: _files(tmp_path / n) for n in ("uploads", "output")}
    msgs = []
    res = dp.migrate_legacy(str(tmp_path), names=("uploads", "output"), log=msgs.append)
    assert [r["action"] for r in res] == ["renamed", "renamed"]
    for n in ("uploads", "output"):
        assert not (tmp_path / n).exists()
        assert _files(tmp_path / "Audiobook-Outputs" / n) == before[n]
    assert len(msgs) == 2 and all("Migracion" in m for m in msgs)


def test_migration_uses_an_existing_empty_new_folder(dp, tmp_path):
    _legacy(tmp_path, "uploads", {"a.pdf": b"A"})
    (tmp_path / "Audiobook-Outputs" / "uploads").mkdir(parents=True)
    res = dp.migrate_legacy(str(tmp_path), names=("uploads",), log=lambda m: None)
    assert res[0]["action"] == "renamed"
    assert (tmp_path / "Audiobook-Outputs" / "uploads" / "a.pdf").read_bytes() == b"A"


def test_migration_never_overwrites_a_non_empty_new_folder(dp, tmp_path):
    _legacy(tmp_path, "output", {"viejo.m4b": b"OLD"})
    _legacy(tmp_path / "Audiobook-Outputs", "output", {"nuevo.m4b": b"NEW"})
    msgs = []
    res = dp.migrate_legacy(str(tmp_path), names=("output",), log=msgs.append)
    assert res[0]["action"] == "target_not_empty"
    assert (tmp_path / "output" / "viejo.m4b").read_bytes() == b"OLD"
    assert (tmp_path / "Audiobook-Outputs" / "output" / "nuevo.m4b").read_bytes() == b"NEW"
    assert not (tmp_path / "Audiobook-Outputs" / "output" / "viejo.m4b").exists()
    assert msgs and "no se mueve nada" in msgs[0]


def test_migration_ignores_missing_or_empty_legacy_and_is_idempotent(dp, tmp_path):
    (tmp_path / "uploads").mkdir()
    res = dp.migrate_legacy(str(tmp_path), log=lambda m: None)
    assert {r["action"] for r in res} == {"none"}
    assert (tmp_path / "uploads").is_dir() and not (tmp_path / "Audiobook-Outputs").exists()
    _legacy(tmp_path, "output", {"a.m4b": b"1"})
    dp.migrate_legacy(str(tmp_path), log=lambda m: None)
    again = dp.migrate_legacy(str(tmp_path), log=lambda m: None)
    assert {r["action"] for r in again} == {"none"}
    assert (tmp_path / "Audiobook-Outputs" / "output" / "a.m4b").read_bytes() == b"1"


def test_migration_of_models_moves_only_piper_files(dp, tmp_path):
    _legacy(tmp_path, "models", {"es_MX-claude-high.onnx": b"ONNX" * 100, "es_MX-claude-high.onnx.json": b"{}",
                                 "distilbart-summarizer/model.safetensors": b"OTRO", "notas.txt": b"x"})
    res = dp.migrate_legacy(str(tmp_path), names=("models",), log=lambda m: None)
    assert res[0]["action"] == "moved_files"
    new = tmp_path / "Audiobook-Outputs" / "models"
    assert sorted(p.name for p in new.iterdir()) == ["es_MX-claude-high.onnx", "es_MX-claude-high.onnx.json"]
    old = tmp_path / "models"
    assert (old / "distilbart-summarizer" / "model.safetensors").read_bytes() == b"OTRO"
    assert (old / "notas.txt").exists()
    # sin modelos de Piper no se toca nada
    other = tmp_path / "otro"
    _legacy(other, "models", {"distilbart-summarizer/model.safetensors": b"OTRO"})
    res = dp.migrate_legacy(str(other), names=("models",), log=lambda m: None)
    assert res[0]["action"] == "none" and not (other / "Audiobook-Outputs").exists()


def test_migration_copy_fallback_verifies_before_deleting(dp, tmp_path, monkeypatch):
    _legacy(tmp_path, "output", {"a.m4b": b"A" * 3000, "sub/b.md": b"B"})
    before = _files(tmp_path / "output")
    real_rename = os.rename
    calls = {"n": 0}

    def rename(src, dst):  # el primer rename (la carpeta entera) falla; el de staging a destino funciona
        calls["n"] += 1
        if calls["n"] == 1:
            raise PermissionError("en uso")
        return real_rename(src, dst)
    monkeypatch.setattr(dp.os, "rename", rename)
    res = dp.migrate_legacy(str(tmp_path), names=("output",), log=lambda m: None)
    assert res[0]["action"] == "copied"
    assert _files(tmp_path / "Audiobook-Outputs" / "output") == before
    assert not (tmp_path / "output").exists()
    assert not (tmp_path / "Audiobook-Outputs" / "output.migrating").exists()


def test_migration_keeps_the_original_when_the_copy_does_not_match(dp, tmp_path, monkeypatch):
    _legacy(tmp_path, "output", {"a.m4b": b"A" * 3000})
    before = _files(tmp_path / "output")
    monkeypatch.setattr(dp.os, "rename", lambda s, d: (_ for _ in ()).throw(PermissionError("en uso")))
    real_copytree = shutil.copytree

    def corrupt_copy(src, dst, *a, **k):
        out = real_copytree(src, dst, *a, **k)
        pathlib.Path(dst, "a.m4b").write_bytes(b"A" * 2999 + b"Z")  # mismo tamano, otro contenido
        return out
    monkeypatch.setattr(dp.shutil, "copytree", corrupt_copy)
    msgs = []
    res = dp.migrate_legacy(str(tmp_path), names=("output",), log=msgs.append)
    assert res[0]["action"] == "failed"
    assert _files(tmp_path / "output") == before, "el original no se toca"
    assert not (tmp_path / "Audiobook-Outputs" / "output").exists()
    assert not (tmp_path / "Audiobook-Outputs" / "output.migrating").exists()
    assert any("ERROR" in m for m in msgs)


def test_server_migrates_the_old_folders_on_first_start(install):
    _legacy(install, "uploads", {"1_libro.pdf": b"PDF" * 100})
    _legacy(install, "output", {"1_libro.m4b": b"M4B" * 500, "1_libro.md": b"# t"})
    _legacy(install, "models", {"es_ES-davefx-medium.onnx": b"O" * 64})
    before = {n: _files(install / n) for n in ("uploads", "output")}
    res, out = _run_app(install)
    root = install / "Audiobook-Outputs"
    for n in ("uploads", "output"):
        assert _files(root / n) == before[n]
        assert not (install / n).exists()
    assert (root / "models" / "es_ES-davefx-medium.onnx").read_bytes() == b"O" * 64
    assert not (install / "models" / "es_ES-davefx-medium.onnx").exists()
    assert out.count("Migracion:") >= 3
    # segundo arranque: nada que migrar y los datos siguen
    _, out2 = _run_app(install)
    assert "Migracion" not in out2
    assert _files(root / "output") == before["output"]


# 3. servidor: abrir carpeta y rutas informadas
_ENDPOINT_SCRIPT = r'''
import json, os, sys
sys.path.insert(0, os.getcwd())
import neven_audiobook_server as s
kw = json.loads(sys.argv[1])
app = s.create_app(port=5599, studio_ports={5555}, token_file=kw["token_file"])
import api.routes as r
calls = []
r._launch_explorer = calls.append
c = app.test_client()
H = {"X-NEVEN-Token": kw["token"]}
out = {}
for label, body in kw["cases"]:
    resp = c.post("/api/open-folder", json=body, headers=H, base_url="http://localhost:5599")
    out[label] = [resp.status_code, resp.get_json()]
resp = c.post("/api/open-folder", json={"path": "x"}, base_url="http://localhost:5599")
out["sin_secreto"] = [resp.status_code, None]
out["existing"] = [r._existing_file(kw["file"]), r._existing_file(kw["missing"]), r._existing_file(None), r._existing_file("")]
out["calls"] = calls
print("RESULT=" + json.dumps(out))
'''


def test_open_folder_endpoint_only_opens_existing_files_inside_output(install, tmp_path):
    pytest.importorskip("flask")
    if os.name != "nt":
        pytest.skip("el Explorador solo existe en Windows")
    out_dir = install / "Audiobook-Outputs" / "output"
    out_dir.mkdir(parents=True)
    book = out_dir / "Libro con espacios.m4b"
    book.write_bytes(b"M4B")
    sibling = install / "Audiobook-Outputs" / "output_x"
    sibling.mkdir()
    (sibling / "evil.m4b").write_bytes(b"E")
    secret = install / "secret.txt"
    secret.write_text("S", encoding="utf-8")
    token = install / "session.token"
    token.write_text(TOKEN, encoding="utf-8")
    cases = [("ok", {"path": str(book)}),
             ("ok_relativo", {"path": "Libro con espacios.m4b"}),
             ("sin_path", {}),
             ("vacio", {"path": "  "}),
             ("fuera", {"path": str(secret)}),
             ("traversal", {"path": "..\\..\\secret.txt"}),
             ("hermano", {"path": str(sibling / "evil.m4b")}),
             ("carpeta", {"path": str(out_dir)}),
             ("no_existe", {"path": str(out_dir / "no-existe.m4b")}),
             ("tipo", {"path": 5})]
    kw = {"token_file": str(token), "token": TOKEN, "cases": cases, "file": str(book),
          "missing": str(out_dir / "no-existe.m4b")}
    r = subprocess.run([sys.executable, "-c", _ENDPOINT_SCRIPT, json.dumps(kw)], cwd=str(install / "Audiobook"),
                       capture_output=True, text=True, encoding="utf-8", timeout=180,
                       env=dict(os.environ, PYTHONUTF8="1"), stdin=subprocess.DEVNULL)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    out = json.loads([l for l in r.stdout.splitlines() if l.startswith("RESULT=")][-1][len("RESULT="):])
    assert out["ok"][0] == 200 and out["ok"][1]["folder"] == os.path.realpath(str(out_dir))
    assert out["ok_relativo"][0] == 200
    assert out["sin_path"][0] == 400 and out["vacio"][0] == 400 and out["tipo"][0] == 400
    for rejected in ("fuera", "traversal", "hermano"):
        assert out[rejected][0] == 403, rejected
    assert out["carpeta"][0] == 404 and out["no_existe"][0] == 404
    assert out["sin_secreto"][0] == 401
    assert out["calls"] == [os.path.realpath(str(book)), os.path.realpath(str(book))], "el Explorador solo se lanza para archivos validos"
    assert out["existing"] == [str(book), None, None, None]


def test_job_results_report_only_files_the_pipeline_wrote():
    routes = _text(_AUDIOBOOK / "api" / "routes.py")
    assert "'output_path': _existing_file(result.output_path)" in routes
    assert "'markdown_path': _existing_file(result.markdown_path)" in routes
    assert "'output_path': _existing_file(output_path)" in routes
    assert "'markdown_path': _existing_file(md_path)" in routes
    assert routes.count("'output_folder': output_folder,") >= 2


# 4. TaskPane: ids, version del script y pruebas con DOM simulado
def test_taskpane_has_the_rows_and_buttons_audiobook_js_uses():
    html = _text(_TASKPANE / "taskpane.html")
    js = _text(_TASKPANE / "audiobook.js")
    block = js[js.index("const PATH_SLOTS = {"): js.index("};", js.index("const PATH_SLOTS = {"))]
    ids = re.findall(r"'((?:audiobook|btn-audiobook)-[a-z0-9-]+)'", block)
    assert len(ids) == 12, ids  # 3 filas x (fila, texto, copiar, abrir)
    for i in ids:
        assert html.count('id="%s"' % i) == 1, i
    assert re.search(r'<script src="audiobook\.js\?v=(?!20260819")\d+"></script>', html), \
        "audiobook.js cambio: hay que subir ?v= para que Studio no use la copia en cache"


@pytest.mark.skipif(not shutil.which("node"), reason="node no esta en el PATH")
def test_taskpane_shows_paths_with_copy_and_open_folder():
    r = subprocess.run(["node", str(_JS_CHECK)], capture_output=True, timeout=60)
    out = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
    assert r.returncode == 0, out
    assert "todos los casos pasaron" in out


# 5. Instaladores
def test_permissions_declare_the_new_folders_and_keep_the_old_ones_for_migration():
    text = _text(_INSTALL / "Set-InstallPermissions.ps1")
    dirs = text[text.index("$script:DataDirs = @("): text.index("$script:LegacyDataDirs = @(")]
    for rel in ("Audiobook-Outputs", "Audiobook-Outputs\\uploads", "Audiobook-Outputs\\output", "Audiobook-Outputs\\models"):
        assert re.search(r"Path = '%s'" % re.escape(rel), dirs), rel
    for old in ("uploads", "output", "models"):
        assert not re.search(r"Path = '%s'" % old, dirs), old
    legacy = text[text.index("$script:LegacyDataDirs = @("): text.index("$script:DataFiles = @(")]
    for old in ("uploads", "output", "models"):
        assert re.search(r"Path = '%s'" % old, legacy), old
    # las antiguas siguen en la clase datos (clasificacion, linea base y concesion), pero no se crean
    assert text.count("($script:DataDirs + $script:LegacyDataDirs)") == 3
    create = text[text.index("function New-DataClassPath"): text.index("function Remove-ForeignGrant")]
    assert "$script:DataDirs" in create and "LegacyDataDirs" not in create


def test_installers_create_the_new_folders_and_the_uninstaller_keeps_the_data():
    nsi = _text(_INSTALL / "NEVEN-Setup.nsi")
    for rel in ("Audiobook-Outputs", "Audiobook-Outputs\\uploads", "Audiobook-Outputs\\output", "Audiobook-Outputs\\models"):
        assert 'CreateDirectory "$INSTDIR\\%s"' % rel in nsi, rel
        assert 'RMDir "$INSTDIR\\%s"' % rel in nsi, rel
        assert 'RMDir /r "$INSTDIR\\%s"' % rel not in nsi, rel
    for old in ("uploads", "output", "models"):
        assert 'RMDir /r "$INSTDIR\\%s"' % old not in nsi
    assert 'RMDir /r "$INSTDIR\\Audiobook-Outputs"' not in nsi
    ps = _text(_INSTALL / "Install-NEVEN.ps1")
    body = ps[ps.index("function Initialize-UserDirectories"): ps.index("function Copy-ExampleFiles")]
    for name in ("'Audiobook-Outputs'", "'uploads'", "'output'", "'models'"):
        assert name in body, name


def test_build_and_sync_do_not_ship_user_data_folders():
    for name in ("Build-Setup.ps1", "Sync-Dist.ps1"):
        text = _text(_INSTALL / name)
        assert not re.search(r"['\\]Audiobook-Outputs['\\]", text), name  # solo existe la carpeta de codigo Audiobook

def test_intermediate_audiobooks_folder_is_moved_when_new_absent(dp, tmp_path):
    _legacy(tmp_path / "Audiobooks", "output", {"a.m4b": b"1"})
    res = dp.migrate_legacy(str(tmp_path))
    assert (tmp_path / "Audiobook-Outputs" / "output" / "a.m4b").read_bytes() == b"1"
    assert not (tmp_path / "Audiobooks").exists()
    assert any(r["name"] == "Audiobooks" and r["action"] in ("renamed", "copied") for r in res)


def test_intermediate_audiobooks_folder_is_not_merged_when_both_have_content(dp, tmp_path):
    _legacy(tmp_path / "Audiobooks", "output", {"viejo.m4b": b"OLD"})
    _legacy(tmp_path / "Audiobook-Outputs", "output", {"nuevo.m4b": b"NEW"})
    res = dp.migrate_legacy(str(tmp_path))
    assert (tmp_path / "Audiobooks" / "output" / "viejo.m4b").read_bytes() == b"OLD"
    assert (tmp_path / "Audiobook-Outputs" / "output" / "nuevo.m4b").read_bytes() == b"NEW"
    assert not (tmp_path / "Audiobook-Outputs" / "output" / "viejo.m4b").exists()
    assert any(r["name"] == "Audiobooks" and r["action"] == "target_not_empty" for r in res)


def test_intermediate_audiobooks_folder_is_moved_when_new_has_only_empty_subfolders(dp, tmp_path):
    _legacy(tmp_path / "Audiobooks", "output", {"x.m4b": b"1"})
    for sub in ("uploads", "output", "models"):
        (tmp_path / "Audiobook-Outputs" / sub).mkdir(parents=True)
    res = dp.migrate_legacy(str(tmp_path))
    assert (tmp_path / "Audiobook-Outputs" / "output" / "x.m4b").read_bytes() == b"1"
    assert not (tmp_path / "Audiobooks").exists()
    assert any(r["name"] == "Audiobooks" and r["action"] in ("renamed", "copied") for r in res)

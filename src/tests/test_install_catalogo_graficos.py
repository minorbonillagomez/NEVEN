# NEVEN - Fase 0 de NEVEN.Grafico: el catalogo de graficos de anyplot (361 graficos) viaja en el instalador
# junto con su aviso MIT, y con solo lo que entrega, /api/charts/{id}/code devuelve codigo en vez de None.
#
# Antes de esta fase el catalogo no viajaba: Build-Setup.ps1 no lo nombraba y external/anyplot era un gitlink
# sin .gitmodules, de modo que en una instalacion limpia ChartOntology.get_implementation() resolvia contra un
# C:\NEVEN\external\anyplot vacio y devolvia None.
#
# La prueba del criterio (test_sync_chart_catalog_entrega_el_codigo_que_pide_la_galeria) no toca C:\NEVEN:
# arma una raiz de prueba en tmp_path, la puebla con el mismo script que usa el empaquetado y resuelve el
# endpoint contra ella con NEVEN_HOME.
import hashlib
import importlib
import os
import re
import shutil
import subprocess
import sys

import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_INSTALL = os.path.join(_SRC, "Install")
_CATALOGO = os.path.join(_SRC, "docs", "ontologia", "graficos")
_ANYPLOT = os.path.join(_SRC, "external", "anyplot")
_ONTOLOGIA = os.path.join(_SRC, "scripts", "ontology", "ontology")
_SYNC = os.path.join(_INSTALL, "Sync-ChartCatalog.ps1")
_POWERSHELL = shutil.which("powershell") or shutil.which("pwsh")
_SIN_POWERSHELL = pytest.mark.skipif(_POWERSHELL is None, reason="powershell no esta disponible")

# SHA-256 del LICENSE de anyplot en el commit vendorizado (8b025cac4ebc522e1263c35776b862d0fe74cf2c).
_SHA_LICENSE = "2055bc85243b6dc16bad6194af038027690e134aeb141b9a288f2df938e22242"
_COMMIT = "8b025cac4ebc522e1263c35776b862d0fe74cf2c"

# Muestra declarada del criterio de la fase: seis graficos por cuatro lenguajes, una libreria de cada uno.
# Cuatro vienen de tramos distintos del catalogo ordenado (acf-pacf primero, scatter-basic hacia el final) y
# dos son de los 36 que entraron con el upstream 8b025cac (flowchart-basic, scatter-density). Las cuatro
# librerias las declaran los 361 graficos del catalogo, asi que la muestra no depende del grafico elegido.
_IDS_MUESTRA = ("acf-pacf", "alluvial-basic", "area-basic", "scatter-basic", "flowchart-basic", "scatter-density")
_IMPLS_MUESTRA = (
    ("javascript", "echarts", "javascript/echarts.js"),
    ("python", "matplotlib", "python/matplotlib.py"),
    ("r", "ggplot2", "r/ggplot2.R"),
    ("julia", "makie", "julia/makie.jl"),
)


def _leer(*partes):
    with open(os.path.join(*partes), encoding="utf-8-sig") as fh:
        return fh.read()


def _sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _ids_del_catalogo():
    return sorted(n[:-5] for n in os.listdir(_CATALOGO) if n.endswith(".yaml") and not n.startswith("_"))


def _correr_sync(source, dest, catalog_dir):
    proc = subprocess.run(
        [_POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", _SYNC,
         "-Source", str(source), "-Dest", str(dest), "-CatalogDir", str(catalog_dir)],
        capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
    return proc.returncode, proc.stdout + proc.stderr


def _fuente_reducida(tmp_path):
    """Copia a tmp_path la fuente del catalogo recortada a la muestra, y sus YAML."""
    src = tmp_path / "repo-external-anyplot"
    cat = tmp_path / "repo-docs-graficos"
    cat.mkdir()
    (src / "plots").mkdir(parents=True)
    shutil.copyfile(os.path.join(_ANYPLOT, "LICENSE"), src / "LICENSE")
    for cid in _IDS_MUESTRA:
        shutil.copytree(os.path.join(_ANYPLOT, "plots", cid), src / "plots" / cid)
        shutil.copyfile(os.path.join(_CATALOGO, cid + ".yaml"), cat / (cid + ".yaml"))
    return src, cat


def _cargar_handlers(monkeypatch, root):
    """Importa chart_handlers resolviendo contra <root> como si fuera la carpeta de instalacion."""
    pytest.importorskip("yaml", reason="ChartOntology necesita PyYAML")
    monkeypatch.setenv("NEVEN_HOME", str(root))
    monkeypatch.syspath_prepend(_ONTOLOGIA)
    for nombre in ("chart_ontology", "chart_handlers"):
        sys.modules.pop(nombre, None)
    import chart_handlers
    return importlib.reload(chart_handlers)


# 1. El aviso MIT viaja con el codigo y es el del upstream, byte a byte
def test_el_aviso_mit_vendorizado_coincide_byte_a_byte_con_el_upstream():
    licencia = os.path.join(_ANYPLOT, "LICENSE")
    assert os.path.isfile(licencia), "el aviso MIT tiene que estar junto al codigo vendorizado"
    assert _sha256(licencia) == _SHA_LICENSE
    with open(licencia, "rb") as fh:
        crudo = fh.read()
    assert b"\r\n" not in crudo, "el original usa LF; convertirlo a CRLF cambia el fichero"
    assert b"Copyright (c) 2025-2026 Markus Neusinger" in crudo
    # Un solo aviso en el repositorio: el que acompana a los YAML derivados lo escribe el empaquetado
    # desde este mismo fichero, asi que no hay una segunda copia que pueda divergir del original.
    assert not os.path.exists(os.path.join(_CATALOGO, "LICENSE-anyplot"))


def test_git_no_convierte_los_fines_de_linea_del_catalogo():
    """Sin esto, core.autocrlf reescribe el aviso al clonar y deja de coincidir byte a byte."""
    atributos = _leer(_SRC, ".gitattributes")
    assert "external/anyplot/** -text" in atributos
    assert not os.path.exists(os.path.join(os.path.dirname(_SRC), ".gitmodules")), \
        "el catalogo esta vendorizado; un submodulo volveria a dejar la carpeta vacia en un clon nuevo"


# 2. Lo vendorizado cubre el catalogo y no arrastra los informes de calidad
def test_el_catalogo_vendorizado_cubre_los_361_graficos_sin_metadata():
    ids = _ids_del_catalogo()
    assert len(ids) == 361
    sin_impl, sin_spec, con_metadata = [], [], []
    for cid in ids:
        base = os.path.join(_ANYPLOT, "plots", cid)
        impl = os.path.join(base, "implementations")
        # Los marcadores de git de anyplot (.gitkeep) no son implementaciones: una carpeta que solo los
        # tenga deja el grafico sin codigo, que es lo que paso con chromaticity-cie1931-gamut.
        reales = [f for _r, _d, fs in os.walk(impl) for f in fs if not f.startswith(".")]
        if not os.path.isdir(impl) or not reales:
            sin_impl.append(cid)
        if not os.path.isfile(os.path.join(base, "specification.md")):
            sin_spec.append(cid)
        if os.path.isdir(os.path.join(base, "metadata")):
            con_metadata.append(cid)
    assert not sin_impl, sin_impl[:10]
    assert not sin_spec, sin_spec[:10]
    assert not con_metadata, con_metadata[:10]


def test_ninguna_implementacion_declarada_falta_en_lo_vendorizado():
    """Cada ruta de implementations[lenguaje][libreria] de cada YAML existe bajo external/anyplot."""
    yaml_mod = pytest.importorskip("yaml")
    faltan, declaradas, marcadores = [], 0, []
    for cid in _ids_del_catalogo():
        with open(os.path.join(_CATALOGO, cid + ".yaml"), encoding="utf-8") as fh:
            datos = yaml_mod.safe_load(fh)
        for libs in (datos.get("implementations") or {}).values():
            for libreria, rel in libs.items():
                declaradas += 1
                if libreria.startswith("."):
                    marcadores.append(cid + ": " + libreria)
                if not os.path.isfile(os.path.join(_ANYPLOT, *rel.split("/"))):
                    faltan.append(rel)
    assert declaradas == 5403, declaradas
    assert not faltan, faltan[:10]
    # La Galeria pinta un boton por libreria declarada: un .gitkeep se veria como "python / .gitkeep"
    # y el endpoint devolveria un fichero vacio.
    assert not marcadores, marcadores[:10]


def test_api_charts_stats_declara_los_361_graficos(monkeypatch):
    handlers = _cargar_handlers(monkeypatch, _SRC)  # <_SRC>\docs\ontologia\graficos es el catalogo real
    respuesta, status = handlers.handle_charts_request("api/charts/stats", "")
    assert status == 200 and respuesta["status"] == "ok"
    assert respuesta["total_charts"] == 361, respuesta
    assert not [lib for lib in respuesta["by_library"] if lib.startswith(".")], respuesta["by_library"]


# 3. El criterio de la fase: con solo lo que entrega el instalador, el endpoint devuelve codigo
@_SIN_POWERSHELL
def test_sync_chart_catalog_entrega_el_codigo_que_pide_la_galeria(tmp_path, monkeypatch):
    root = tmp_path / "NEVEN"
    (root / "docs" / "ontologia" / "graficos").mkdir(parents=True)
    src, cat = _fuente_reducida(tmp_path)
    for cid in _IDS_MUESTRA:
        shutil.copyfile(os.path.join(_CATALOGO, cid + ".yaml"),
                        root / "docs" / "ontologia" / "graficos" / (cid + ".yaml"))

    # Control: con los YAML pero sin el catalogo, que es lo que habia antes de esta fase, no hay codigo.
    previo = _cargar_handlers(monkeypatch, root)
    resp, status = previo.handle_charts_request("api/charts/scatter-basic/code",
                                                "language=python&library=matplotlib")
    assert status == 400 and resp["status"] == "error"

    codigo, salida = _correr_sync(src, root, cat)
    assert codigo == 0, salida
    assert (root / "external" / "anyplot" / "LICENSE").is_file(), salida
    assert _sha256(str(root / "external" / "anyplot" / "LICENSE")) == _SHA_LICENSE
    assert not list((root / "external" / "anyplot").rglob("metadata"))
    assert not list((root / "external" / "anyplot").rglob(".gitkeep"))
    # El aviso tambien queda junto a los YAML derivados, escrito desde el mismo fichero.
    aviso_yaml = root / "docs" / "ontologia" / "graficos" / "LICENSE-anyplot"
    assert aviso_yaml.is_file(), salida
    assert _sha256(str(aviso_yaml)) == _SHA_LICENSE

    handlers = _cargar_handlers(monkeypatch, root)
    for cid in _IDS_MUESTRA:
        assert (root / "external" / "anyplot" / "plots" / cid / "specification.md").is_file()
        for lenguaje, libreria, rel in _IMPLS_MUESTRA:
            resp, status = handlers.handle_charts_request(
                "api/charts/%s/code" % cid, "language=%s&library=%s" % (lenguaje, libreria))
            assert status == 200, (cid, lenguaje, libreria, resp)
            assert resp["status"] == "ok", (cid, lenguaje, libreria, resp)
            assert resp["code"], (cid, lenguaje, libreria)
            entregado = (root / "external" / "anyplot" / "plots" / cid / "implementations").joinpath(*rel.split("/"))
            assert resp["code"] == entregado.read_text(encoding="utf-8")


@_SIN_POWERSHELL
def test_sync_chart_catalog_no_entrega_el_codigo_sin_el_aviso_mit(tmp_path):
    root = tmp_path / "NEVEN"
    root.mkdir()
    src, cat = _fuente_reducida(tmp_path)
    os.remove(src / "LICENSE")
    codigo, salida = _correr_sync(src, root, cat)
    assert codigo != 0, salida
    assert "LICENSE" in salida
    assert not (root / "external").exists(), "sin el aviso no se copia ni una implementacion"


# 4. Empaquetado: los cuatro caminos que llevan el catalogo al usuario lo nombran
def test_el_empaquetado_entrega_el_catalogo_con_su_aviso():
    build = _leer(_INSTALL, "Build-Setup.ps1")
    assert "Sync-ChartCatalog.ps1'" in build and "-Dest $distDir" in build
    assert "docs\\TERCEROS.md" in build

    sync = _leer(_INSTALL, "Sync-Dist.ps1")
    assert "ChartCatalogSource" in sync and "Sync-ChartCatalog.ps1'" in sync

    nsi = _leer(_INSTALL, "NEVEN-Setup.nsi")
    assert 'SetOutPath "$INSTDIR\\external\\anyplot"' in nsi
    # El aviso se incluye por su nombre, no por un comodin que pudiera no alcanzarlo.
    assert 'File "Dist\\external\\anyplot\\LICENSE"' in nsi
    assert 'File /r "Dist\\external\\anyplot\\plots"' in nsi
    assert 'RMDir /r "$INSTDIR\\external\\anyplot"' in nsi
    assert 'RMDir /r "$INSTDIR\\external"' not in nsi

    assert "external\\anyplot\\LICENSE" in _leer(_INSTALL, "Check-NSISSyntax.ps1")

    ps1 = _leer(_INSTALL, "Install-NEVEN.ps1")
    assert "'external\\anyplot'" in ps1
    # G20: la carpeta ya no se busca solo junto al script, sino con Get-PayloadDir (el .exe ejecuta el
    # instalador desde $INSTDIR, donde la carga util esta en la raiz y no en un Dist\ hermano).
    bloque = ps1[ps1.index("$srcCatalog = Get-PayloadDir"):ps1.index("# Deploy the Audiobook server")]
    assert "Join-Path $srcCatalog 'LICENSE'" in bloque and "not deployed" in bloque


def test_el_aviso_de_terceros_nombra_anyplot_su_licencia_y_su_version():
    terceros = _leer(_SRC, "docs", "TERCEROS.md")
    assert "Markus Neusinger" in terceros
    assert "MIT" in terceros
    assert "https://github.com/MarkusNeusinger/anyplot" in terceros
    assert _COMMIT in terceros
    assert re.search(r"361 graficos", terceros)
    assert _SHA_LICENSE.upper() in terceros

"""La version de la entrega es 3.0.0 en todos los sitios que la declaran, y el LICENSE esta en la raiz.

Antes de esta prueba el repositorio declaraba cuatro versiones a la vez: 2.0.0 en CMake, en
NEVEN-Setup.nsi y en el manifiesto de Studio, 2.4.3 en ``RJ2XCL_VERSION`` (la unica que el
usuario ve en ejecucion) y 1.0.0.1 en el Ribbon. Fallan si alguna vuelve a aparecer.

``Install/neven-config.template.json`` conserva a proposito ``"version": "2.0"``: es la version
del formato del fichero de configuracion, no la del producto, y ningun codigo la compara con la
version del producto. Cambiarla invalidaria las configuraciones existentes.

No necesitan Excel, Office, R, Julia ni Python embebido.
"""
import json
import os
import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ROOT = os.path.dirname(_SRC)
_INSTALL = os.path.join(_SRC, "Install")
_RIBBON_RC = ["RJ2XCLRibbon.rc", "RJ2XCLRibbon_utf8.rc"]


def _read(path):
    with open(path, "rb") as fh:
        return fh.read().decode("utf-8", errors="replace")


def test_nsis_declara_3_0_0():
    text = _read(os.path.join(_INSTALL, "NEVEN-Setup.nsi"))
    assert '!define VERSION "3.0.0"' in text
    assert '!define VERSION "2.0.0"' not in text


def test_build_setup_nombra_el_zip_y_el_manifiesto_con_3_0_0():
    text = _read(os.path.join(_INSTALL, "Build-Setup.ps1"))
    assert "NEVEN-v3.0.0-Setup.zip" in text
    assert "version = '3.0.0'" in text
    assert "NEVEN-v2.0-Setup.zip" not in text
    assert "version = '2.0.0'" not in text


def test_build_installers_pasa_3_0_0_0_a_ps2exe():
    text = _read(os.path.join(_INSTALL, "Build-Installers.ps1"))
    assert text.count('-version "3.0.0.0"') == 2
    assert '-version "2.0.0.0"' not in text


def test_manifiesto_de_studio_declara_3_0_0_0():
    text = _read(os.path.join(_SRC, "TaskPane", "manifest.xml"))
    assert "<Version>3.0.0.0</Version>" in text
    assert "<Version>2.0.0.0</Version>" not in text


def test_cmake_declara_3_0_0():
    text = _read(os.path.join(_SRC, "CMakeLists.txt"))
    assert "project(NEVEN VERSION 3.0.0 LANGUAGES CXX)" in text
    assert "VERSION 2.0.0" not in text


def test_la_version_que_ve_el_usuario_es_3_0_0():
    text = _read(os.path.join(_SRC, "Core", "include", "rj2xcl_version.h"))
    assert '#define RJ2XCL_VERSION L"3.0.0"' in text
    assert "2.4.3" not in text


@pytest.mark.parametrize("name", _RIBBON_RC)
def test_el_recurso_del_ribbon_declara_3_0_0_0(name):
    text = _read(os.path.join(_SRC, "Ribbon", name))
    assert "FILEVERSION 3,0,0,0" in text
    assert "PRODUCTVERSION 3,0,0,0" in text
    assert 'VALUE "FileVersion", "3.0.0.0"' in text
    assert 'VALUE "ProductVersion", "3.0.0.0"' in text
    assert "1,0,0,1" not in text
    assert "1.0.0.1" not in text


def test_los_rotulos_de_los_instaladores_dicen_v3_0_0():
    assert "NEVEN Installer v3.0.0" in _read(os.path.join(_INSTALL, "Install-NEVEN.ps1"))
    assert "title NEVEN Installer v3.0.0" in _read(os.path.join(_INSTALL, "Install-NEVEN.cmd"))
    assert "title NEVEN Uninstaller v3.0.0" in _read(os.path.join(_INSTALL, "Uninstall-NEVEN.cmd"))


def test_el_acerca_de_que_ve_el_usuario_dice_3_0_0():
    # RJ_About y RJ_About_Dialog son las dos unicas cadenas de version que el usuario lee dentro de
    # Excel. Declaraban v2.0 mientras RJ2XCL_VERSION decia 3.0.0, es decir el mismo binario se
    # presentaba con dos versiones distintas.
    with open(os.path.join(_SRC, "Core", "src", "basic_functions.cc"), "rb") as fh:
        text = fh.read().decode("latin-1")
    assert '"NEVEN v3.0.0 - Open Source' in text
    assert "v2.0" not in text


# La guia de inicio, el manual de primeros pasos, las metricas y el README del instalador le dicen al
# usuario que extraiga el ZIP que produce Build-Setup.ps1; nombrar el de la version anterior lo manda a
# un fichero que el empaquetado ya no genera. src/Releases/README.md queda fuera a proposito: es el
# registro del lanzamiento de agosto de 2026 y ahi NEVEN-v2.0-Setup.zip es el nombre correcto.
_DOCS_QUE_NOMBRAN_EL_ZIP = [
    os.path.join(_INSTALL, "README.md"),
    os.path.join(_SRC, "docs", "Contexto", "Guia_inicio_rapido.md"),
    os.path.join(_SRC, "docs", "Contexto", "Manual_de_primeros_pasos.md"),
    os.path.join(_SRC, "docs", "Contexto", "Metricas_de_proyecto.md"),
    os.path.join(_SRC, "docs", "Docusaurus", "inicio-rapido.md"),
]


@pytest.mark.parametrize("path", _DOCS_QUE_NOMBRAN_EL_ZIP)
def test_la_documentacion_actual_nombra_el_zip_de_3_0_0(path):
    text = _read(path)
    assert "NEVEN-v3.0.0-Setup.zip" in text
    assert "NEVEN-v2.0-Setup.zip" not in text


def test_el_license_esta_en_la_raiz_del_repositorio():
    assert os.path.isfile(os.path.join(_ROOT, "LICENSE"))
    assert not os.path.exists(os.path.join(_SRC, "LICENSE"))
    assert "GNU GENERAL PUBLIC LICENSE" in _read(os.path.join(_ROOT, "LICENSE")).upper()


def test_los_readme_apuntan_al_license_de_la_raiz():
    raiz = _read(os.path.join(_ROOT, "README.md"))
    assert "src/LICENSE" not in raiz
    assert "`LICENSE`" in raiz
    assert "(LICENSE)" not in _read(os.path.join(_SRC, "README.md"))


def test_la_plantilla_de_configuracion_conserva_la_version_del_formato():
    with open(os.path.join(_INSTALL, "neven-config.template.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    # "version" aqui es la del formato del fichero de configuracion, no la del producto:
    # ningun codigo la compara con RJ2XCL_VERSION y cambiarla invalida las configuraciones ya creadas.
    assert data["version"] == "2.0"


def test_el_acerca_de_de_studio_dice_3_0_0():
    # La tarjeta "Acerca de NEVEN" de la pestana Ayuda es el otro sitio donde el usuario lee la
    # version del producto, esta vez dentro de Studio en vez de dentro de Excel. Ningun .js rellena
    # id="ayuda-version" en ejecucion y ningun endpoint del servidor devuelve la version: lo que se
    # lee es el literal del HTML, y el fichero viaja en el paquete (Test-PackagePayload.ps1 lo exige).
    text = _read(os.path.join(_SRC, "TaskPane", "taskpane.html"))
    assert '<span style="font-weight:600" id="ayuda-version">v3.0.0</span>' in text
    assert ">v2.0<" not in text


# Piezas que viajan en el paquete y declaran un "2.0" que NO es la version del producto: cada una es
# la version de su propio componente (el modulo de audiolibros, el editor de presentaciones
# vendorizado, el formato de configuracion de Studio y la ontologia de extraccion). Criterio escrito:
# se conservan tal cual. Reetiquetarlas borraria la version del componente, que es un dato util para
# quien lo mantiene, y retirar del paquete el VERSION.md y el README.md del editor quitaria la
# documentacion del componente vendorizado. Lo que la prueba fija es la lista: si aparece otra pieza
# que declara una version, hay que decidir que hacer con ella en vez de dejarla pasar.
_VERSIONES_DE_COMPONENTE = [
    (os.path.join(_SRC, "TaskPane", "audiobook.js"), "@version 2.0.0"),
    (os.path.join(_SRC, "CreadorPresentaciones", "VERSION.md"), "2.0.0 ESTABLE"),
    (os.path.join(_SRC, "CreadorPresentaciones", "README.md"), "2.0.0"),
    (os.path.join(_SRC, "ControlPython", "startup", "config_manager.py"), 'CONFIG_VERSION = "2.0"'),
    (os.path.join(_INSTALL, "prompts", "ontology_extraction_v2.txt"), "Ontologia NEVEN v2.0"),
]


# Los ejemplos que viajan en el paquete firman su salida con el nombre y la version de la herramienta
# que los genero. Firmaban "RJ2XCL v2.0": es la version del producto, con el nombre interno que solo se
# conserva en el C++ por compatibilidad de ABI, y contradecia la unica version de la entrega. Las filas
# con fecha de las tablas de evolucion (docs\Contexto\Descripcion.md, Metricas_de_proyecto.md) quedan
# fuera a proposito: ahi "RJ2XCL v2.0 | Abr 2026" describe un hito, no la version vigente.
_EJEMPLOS_FIRMADOS = [
    os.path.join(_SRC, "libreria", "EJEMPLOS", "Notebooks", "excel_dashboard.jl"),
    os.path.join(_SRC, "libreria", "EJEMPLOS", "Notebooks", "excel_data.jl"),
    os.path.join(_SRC, "libreria", "EJEMPLOS", "Quarto", "analisis_ventas.qmd"),
    os.path.join(_SRC, "libreria", "EJEMPLOS", "Quarto", "data_report.qmd"),
    os.path.join(_SRC, "libreria", "EJEMPLOS", "Quarto", "julia_stats.qmd"),
    os.path.join(_SRC, "libreria", "EJEMPLOS", "Quarto", "test_report.qmd"),
]


@pytest.mark.parametrize("path", _EJEMPLOS_FIRMADOS)
def test_los_ejemplos_entregados_firman_con_la_version_del_producto(path):
    text = _read(path)
    assert "NEVEN v3.0.0" in text
    assert "RJ2XCL v2.0" not in text


@pytest.mark.parametrize("path,cadena", _VERSIONES_DE_COMPONENTE)
def test_las_versiones_de_componente_siguen_siendo_del_componente(path, cadena):
    # No declara la version del producto: ningun codigo la compara con RJ2XCL_VERSION y ninguna de
    # las dos pantallas donde el usuario lee la version de NEVEN (el Acerca de de Excel y la tarjeta
    # de Studio) la muestra.
    assert cadena in _read(path)

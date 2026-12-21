"""Un solo manifiesto de NEVEN Studio, registrado solo por HKCU WEF\\Developer (INV-INS-06).
Fallan si el repo vuelve a tener varias copias del manifiesto del complemento,
si el manifiesto canonico pierde ``VersionOverrides`` (sin ellas no hay pestana ni
boton en la cinta) o usa ``http://localhost:5555`` (Studio sirve por https), o si
un instalador vuelve al mecanismo de catalogo de carpeta compartida
(``{NEVEN-STUDIO-CATALOG}``), que Office puede ignorar y que exige UNC/``C$``.
No necesitan Excel, Office ni registro (``INV-TEST-03``).
"""
import os
import re
import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_INSTALL = os.path.join(_SRC, "Install")
_CANONICAL = os.path.join(_SRC, "TaskPane", "manifest.xml")
_STUDIO_ID = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
_AI_ID = "b9c8d7e6-f5a4-3210-9876-fedcba654321"
_SKIP_DIRS = {"Dist", "Build", "_deps", "node_modules", ".git", "__pycache__", "Releases"}


def _read(path):
    with open(path, "rb") as fh:
        return fh.read().decode("utf-8", errors="replace")


def _xml_files():
    for dirpath, dirnames, filenames in os.walk(_SRC):
        dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS]
        for name in filenames:
            if name.lower().endswith(".xml"):
                yield os.path.join(dirpath, name)


def _ids(text):
    return re.findall(r"<Id>\s*([0-9a-fA-F-]{36})\s*</Id>", text)


def test_only_one_manifest_has_the_studio_id():
    owners = [p for p in _xml_files() if _STUDIO_ID in [i.lower() for i in _ids(_read(p))]]
    assert [os.path.relpath(p, _SRC) for p in owners] == [os.path.join("TaskPane", "manifest.xml")]


def test_neven_ai_manifests_keep_their_own_id():
    ai_dir = os.path.join(_SRC, "AgentService")
    found = 0
    for name in os.listdir(ai_dir):
        if name.startswith("manifest") and name.endswith(".xml"):
            text = _read(os.path.join(ai_dir, name))
            assert _STUDIO_ID not in text
            assert _AI_ID in text
            found += 1
    assert found >= 1


def test_canonical_manifest_has_version_overrides_and_https_only():
    text = _read(_CANONICAL)
    assert "<VersionOverrides" in text
    assert 'id="NEVENStudioButton"' in text
    assert "http://localhost:5555" not in text
    locations = re.findall(r'<SourceLocation[^>]*DefaultValue="([^"]*)"', text)
    assert locations and all(v.startswith("https://localhost:5555/") for v in locations)
    for app_domain in re.findall(r"<AppDomain>([^<]*)</AppDomain>", text):
        assert app_domain.startswith("https://localhost:5555")
    assert not open(_CANONICAL, "rb").read().startswith(b"\xef\xbb\xbf")


def test_no_manifest_in_the_repo_uses_http_studio_origin():
    for path in _xml_files():
        text = _read(path)
        if _STUDIO_ID in text:
            assert "http://localhost:5555" not in text, path


def test_repair_script_is_ascii_without_bom():
    data = open(os.path.join(_INSTALL, "Repair-NEVENTaskPane.ps1"), "rb").read()
    assert not data.startswith(b"\xef\xbb\xbf")
    data.decode("ascii")


_REMOVED_MECHANISM = [
    "neven-studio-catalog",
    "trustedcatalogs",
    "addin\\catalog",
    "addin/catalog",
    "catalog\\manifest.xml",
    "manifest-share",
    "taskpane\\manifest.xml",
]
_INSTALLER_FILES = [
    "Install-NEVEN.ps1",
    "Uninstall-NEVEN.ps1",
    "NEVEN-Setup.nsi",
    "Check-NSISSyntax.ps1",
    "Build-Installers.ps1",
]
_PACKAGING_FILES = ["Build-Setup.ps1", "Sync-Dist.ps1"]


@pytest.mark.parametrize("name", _INSTALLER_FILES)
def test_installers_do_not_use_the_removed_manifests_or_catalog(name):
    text = _read(os.path.join(_INSTALL, name)).lower()
    for term in _REMOVED_MECHANISM:
        assert term not in text, f"{name} still mentions {term!r}"


@pytest.mark.parametrize("name", _PACKAGING_FILES)
def test_packaging_does_not_use_the_removed_catalog(name):
    text = _read(os.path.join(_INSTALL, name)).lower()
    for term in _REMOVED_MECHANISM[:3] + ["catalog\\manifest.xml", "manifest-share"]:
        assert term not in text, f"{name} still mentions {term!r}"


def test_only_the_repair_script_names_the_legacy_catalog():
    holders = []
    for dirpath, dirnames, filenames in os.walk(_INSTALL):
        dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS]
        for name in filenames:
            if name.lower().endswith((".ps1", ".nsi", ".cmd", ".bat", ".json", ".md")):
                if "NEVEN-STUDIO-CATALOG" in _read(os.path.join(dirpath, name)):
                    holders.append(name)
    assert holders == ["Repair-NEVENTaskPane.ps1"]


def test_nsi_ships_the_manifest_and_registers_through_the_repair_script():
    nsi = _read(os.path.join(_INSTALL, "NEVEN-Setup.nsi"))
    assert 'File "Dist\\manifest.xml"' in nsi
    assert 'File "Repair-NEVENTaskPane.ps1"' in nsi
    assert re.search(r"Repair-NEVENTaskPane\.ps1\"[^\r\n]*-Apply", nsi)
    assert re.search(r"Repair-NEVENTaskPane\.ps1\"[^\r\n]*-Uninstall", nsi)
    # contrato con tests/repo_hygiene_tests.cc (INV-INS-05)
    assert "Set-InstallPermissions.ps1" in nsi
    assert nsi.count("Pop $0") >= 3
    for m in re.finditer(r"Pop \$0", nsi):
        assert "StrCmp $0" in nsi[m.start():m.start() + 900]


def test_packaging_takes_the_manifest_from_the_repo():
    build = _read(os.path.join(_INSTALL, "Build-Setup.ps1"))
    assert re.search(r"Sync-File \(Join-Path \$repoRoot 'TaskPane\\manifest\.xml'\)\s+\(Join-Path \$distDir 'manifest\.xml'\)", build)
    sync = _read(os.path.join(_INSTALL, "Sync-Dist.ps1"))
    assert "'manifest.xml'," not in sync.split("$Directories")[0]
    assert "..\\TaskPane\\manifest.xml" in sync
    assert "Join-Path $DistDir 'manifest.xml'" in sync


def test_zip_installer_registers_through_the_repair_script():
    text = _read(os.path.join(_INSTALL, "Install-NEVEN.ps1"))
    assert "Repair-NEVENTaskPane.ps1" in text
    assert "-Apply -Silent" in text
    assert "-Uninstall -Apply -Silent" in text
    assert "New-SmbShare" not in text
    assert "Get-SmbShare" not in text
    template = _read(os.path.join(_INSTALL, "Uninstall-NEVEN.ps1"))
    assert "Repair-NEVENTaskPane.ps1" in template and "-Uninstall -Apply" in template


_DOCS = [
    os.path.join("docs", "Mantenimiento", "TROUBLESHOOTING.md"),
    os.path.join("docs", "Contexto", "Manual_de_mantenimiento.md"),
    os.path.join("docs", "Docusaurus", "21-office-addin.md"),
    os.path.join("Install", "README.md"),
]


@pytest.mark.parametrize("rel", _DOCS)
def test_docs_describe_the_repair_command_not_the_shared_catalog(rel):
    text = _read(os.path.join(_SRC, rel))
    assert "Repair-NEVENTaskPane.ps1" in text
    assert "\\\\localhost\\C$\\NEVEN\\catalog" not in text
    assert "NEVEN-STUDIO-CATALOG" not in text


def test_ontology_declares_the_invariant():
    import yaml
    path = os.path.join(_SRC, "docs", "ontologia", "neven-core", "neven-ontology-p4.yaml")
    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    text = _read(path)
    assert "INV-INS-06" in text
    assert "Repair-NEVENTaskPane.ps1" in text
    assert data is not None

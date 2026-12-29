"""Guardia de autorizacion de Deploy-NEVEN.ps1 -Aprobado (plantilla src\\Install\\deploy-template).

Nada de esto toca C:\\NEVEN ni C:\\NEVEN_autorizaciones: los despliegues reales corren contra una copia temporal
(-DestRoot) con su propia carpeta de autorizaciones (-AuthDir). Contra la raiz real solo se ejecutan casos que
terminan antes de tocar nada (-DryRun o un rechazo de argumentos), nunca -Aprobado.
Ejecutar: C:\\Users\\Minor Bonilla G\\AppData\\Local\\Programs\\Python\\Python312\\python.exe -m pytest src\\tests\\test_deploy_guard.py
"""
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

INSTALL = Path(__file__).resolve().parent.parent / "Install"
TEMPLATE = INSTALL / "deploy-template"
DEPLOY = TEMPLATE / "Deploy-NEVEN.ps1"
NEWMAN = TEMPLATE / "New-Manifest.ps1"
AUTORIZAR = INSTALL / "Autorizar-Despliegue.ps1"
TASK = "tarea-prueba"

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="PowerShell 5.1 de Windows")


def ps(args, cwd=None):
    r = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass"] + args,
        capture_output=True, cwd=cwd, timeout=180)
    out = (r.stdout + r.stderr).decode("utf-8", errors="replace")
    return r.returncode, out


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S.0000000Z")


class Env:
    """Paquete de despliegue + raiz de destino temporal."""

    def __init__(self, base):
        self.base = base
        self.dest = base / "NEVEN"
        self.auth = base / "auth"
        self.pkg = base / "pkg"
        for d in ("startup", "taskpane", "skills"):
            (self.dest / d).mkdir(parents=True)
        (self.dest / ".neven-test-root").write_text("prueba", encoding="utf-8")
        (self.pkg / "files").mkdir(parents=True)
        shutil.copy(DEPLOY, self.pkg / "Deploy-NEVEN.ps1")
        self.old_a = b"viejo a\n"
        self.old_srv = b"servidor viejo\n"
        (self.dest / "skills" / "a.md").write_bytes(self.old_a)
        (self.dest / "startup" / "neven_http_server.py").write_bytes(self.old_srv)
        specs = [
            ("skills", "skills\\a.md", b"nuevo a\n", self.old_a),
            ("skills", "skills\\b.md", b"nuevo b\n", None),
            ("studio", "startup\\neven_http_server.py", b"servidor nuevo\n", self.old_srv),
        ]
        files = []
        for i, (item, rel, new, old) in enumerate(specs, 1):
            art = self.pkg / "files" / ("%03d__%s" % (i, rel.replace("\\", "__")))
            art.write_bytes(new)
            files.append({
                "name": Path(rel).name, "item": item, "required": False,
                "action": "replace" if old is not None else "copy",
                "source": str(art), "destination": "C:\\NEVEN\\" + rel, "relative": rel,
                "sourceSha256": sha(art),
                "destSha256Current": hashlib.sha256(old).hexdigest().upper() if old is not None else None,
                "bytes": len(new)})
        self.manifest_data = {
            "task": TASK, "commit": "abc1234", "branch": "rama", "generated": "2026-12-28 10:00:00",
            "prodRoot": "C:\\NEVEN", "backupBase": "C:\\", "items": ["skills", "studio"],
            "itemsFueraDeAll": [], "requiredItems": [], "files": files}
        self.manifest = self.pkg / "manifest.json"
        self.write_manifest()

    def write_manifest(self, extra=""):
        self.manifest.write_text(json.dumps(self.manifest_data, indent=2) + extra, encoding="utf-8")

    @property
    def mhash(self):
        return sha(self.manifest)

    def ok_file(self, task=TASK):
        return self.auth / ("deploy-%s.ok" % task)

    def authorize(self, task=TASK, mhash=None, created=None, expires=None, minutes=30):
        created = created or datetime.now(timezone.utc)
        expires = expires or created + timedelta(minutes=minutes)
        self.auth.mkdir(exist_ok=True)
        self.ok_file(task).write_text(json.dumps({
            "task": task, "manifestSha256": mhash or self.mhash,
            "createdUtc": iso(created), "expiresUtc": iso(expires), "createdBy": "prueba"}), encoding="utf-8")

    def deploy(self, *flags):
        args = ["-File", str(self.pkg / "Deploy-NEVEN.ps1"), "-DestRoot", str(self.dest),
                "-AuthDir", str(self.auth)] + list(flags)
        return ps(args)

    def read(self, rel):
        p = self.dest / rel
        return p.read_bytes() if p.exists() else None

    def log(self):
        p = self.auth / "deploy-log.txt"
        return p.read_text(encoding="utf-8") if p.exists() else ""


@pytest.fixture
def env(tmp_path):
    return Env(tmp_path)


def sin_cambios(env):
    assert env.read("skills/a.md") == env.old_a
    assert env.read("skills/b.md") is None
    assert env.read("startup/neven_http_server.py") == env.old_srv


# ---------- rechazos ----------
def test_rechaza_sin_archivo(env):
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 3 and "NO AUTORIZADO" in out, out
    sin_cambios(env)
    assert "RECHAZADO" in env.log()


def test_rechaza_hash_distinto(env):
    env.authorize(mhash="0" * 64)
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 3 and "otro manifest.json" in out, out
    sin_cambios(env)
    assert env.ok_file().exists(), "un rechazo no consume la autorizacion"


def test_rechaza_si_el_manifiesto_cambia_tras_autorizar(env):
    env.authorize()
    env.write_manifest(extra="\n")
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 3 and "otro manifest.json" in out, out
    sin_cambios(env)


def test_rechaza_caducada(env):
    ahora = datetime.now(timezone.utc)
    env.authorize(created=ahora - timedelta(minutes=40), expires=ahora - timedelta(minutes=10))
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 3 and "caduco" in out, out
    sin_cambios(env)


def test_rechaza_otra_tarea(env):
    env.authorize()
    data = json.loads(env.ok_file().read_text(encoding="utf-8"))
    data["task"] = "otra-tarea"
    env.ok_file().write_text(json.dumps(data), encoding="utf-8")
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 3 and "otra-tarea" in out, out
    sin_cambios(env)


def test_rechaza_autorizacion_con_vida_excesiva(env):
    env.authorize(minutes=24 * 60)
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 3 and "mas de 60 minutos" in out, out
    sin_cambios(env)


def test_rechaza_archivo_corrupto_o_incompleto(env):
    env.auth.mkdir()
    env.ok_file().write_text("no es json", encoding="utf-8")
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 3, out
    env.ok_file().write_text(json.dumps({"task": TASK}), encoding="utf-8")
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 3 and "incompleta" in out, out
    sin_cambios(env)


def test_rechaza_manifiesto_sin_tarea(env):
    del env.manifest_data["task"]
    env.write_manifest()
    env.authorize()
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 3 and "nombre de tarea" in out, out
    sin_cambios(env)


def test_rechaza_tarea_con_ruta(env):
    env.manifest_data["task"] = "..\\..\\x"
    env.write_manifest()
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 3 and "nombre de tarea" in out, out
    sin_cambios(env)


# ---------- aceptacion ----------
def test_acepta_valida_y_la_borra(env):
    env.authorize()
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 0, out
    assert env.read("skills/a.md") == b"nuevo a\n" and env.read("skills/b.md") == b"nuevo b\n"
    assert env.read("startup/neven_http_server.py") == env.old_srv, "el item studio no se eligio"
    assert not env.ok_file().exists(), "un solo uso"
    assert not list(env.auth.glob("*.usado-*")), "la autorizacion consumida se borra"
    assert not list(env.dest.rglob("*.neven-tmp")), "sin temporales"
    assert "DESPLEGADO" in env.log()
    # repetir con la autorizacion consumida: se niega
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 3 and "NO AUTORIZADO" in out, out


def test_deploy_extremo_a_extremo_con_el_ayudante(env):
    rc, out = ps(["-File", str(AUTORIZAR), "-Task", TASK, "-Manifest", str(env.manifest), "-AuthDir", str(env.auth)])
    assert rc == 0 and env.mhash in out and "AUTORIZADO" in out, out
    data = json.loads(env.ok_file().read_text(encoding="utf-8"))
    assert data["manifestSha256"] == env.mhash and data["task"] == TASK
    rc, out = env.deploy("-Aprobado", "-Items", "all", "-ConfirmoStudio")
    assert rc == 0, out
    assert env.read("skills/a.md") == b"nuevo a\n"
    assert env.read("startup/neven_http_server.py") == b"servidor nuevo\n"
    backups = list(env.base.glob("NEVEN_backup_*"))
    assert len(backups) == 1 and (backups[0] / "skills" / "a.md").read_bytes() == env.old_a
    assert not env.ok_file().exists()


# ---------- DryRun y rollback ----------
def test_dryrun_nunca_exige_autorizacion(env):
    rc, out = env.deploy("-DryRun", "-Items", "all")
    assert rc == 0 and "DRY RUN completado" in out, out
    sin_cambios(env)
    rc, out = env.deploy("-Aprobado", "-DryRun", "-Items", "all")
    assert rc == 0, out
    sin_cambios(env)
    assert not list(env.base.glob("NEVEN_backup_*"))


def test_rollback_dryrun_nunca_exige_autorizacion(env):
    rc, out = env.deploy("-Rollback", "-DryRun")
    assert rc == 0, out


def test_rollback_real_no_exige_autorizacion_pero_se_registra(env):
    env.authorize()
    assert env.deploy("-Aprobado", "-Items", "all", "-ConfirmoStudio")[0] == 0
    assert not env.ok_file().exists()
    rc, out = env.deploy("-Rollback", "-Aprobado", "-Items", "all")
    assert rc == 0 and "Rollback verificado" in out, out
    sin_cambios(env)
    log = env.log()
    assert "ROLLBACK-REAL inicio" in log and "ROLLBACK-REAL fin OK" in log


# ---------- guardia de Excel y motores (procesos simulados) ----------
def test_excel_abierto_bloquea_el_despliegue_real(env):
    env.authorize()
    rc, out = env.deploy("-Aprobado", "-Items", "studio", "-ConfirmoStudio", "-SimularProcesos", "EXCEL")
    assert rc == 1 and "EXCEL.EXE esta en ejecucion" in out, out
    sin_cambios(env)
    assert env.ok_file().exists(), "si el despliegue no se hizo, la autorizacion sigue hasta caducar"


def test_motores_vivos_bloquean(env):
    env.authorize()
    rc, out = env.deploy("-Aprobado", "-Items", "studio", "-ConfirmoStudio", "-SimularProcesos", "ControlR")
    assert rc == 1 and "Motores vivos" in out, out
    sin_cambios(env)


def test_studio_vivo_exige_confirmacion(env):
    env.authorize()
    rc, out = env.deploy("-Aprobado", "-Items", "studio", "-SimularProcesos", "studio")
    assert rc == 1 and "-ConfirmoStudio" in out, out
    sin_cambios(env)


def test_excel_solo_avisa_si_no_hay_binarios(env):
    env.authorize()
    rc, out = env.deploy("-Aprobado", "-Items", "skills", "-SimularProcesos", "EXCEL")
    assert rc == 0 and "AVISO: EXCEL.EXE" in out, out


def test_excel_en_dryrun_solo_avisa(env):
    rc, out = env.deploy("-DryRun", "-Items", "studio", "-SimularProcesos", "EXCEL")
    assert rc == 0 and "AVISO" in out, out


# ---------- produccion: los argumentos de prueba se rechazan (solo -DryRun contra la raiz real) ----------
@pytest.mark.parametrize("extra", [["-AuthDir", "C:\\temp\\x"], ["-SimularProcesos", "EXCEL"]])
@pytest.mark.parametrize("root", ["C:\\NEVEN", "C:\\NEVEN\\", "c:\\neven\\startup\\..", "C:\\NEVEN\\sub"])
def test_argumentos_de_prueba_se_rechazan_en_produccion(env, root, extra):
    rc, out = ps(["-File", str(env.pkg / "Deploy-NEVEN.ps1"), "-DryRun", "-DestRoot", root] + extra)
    assert rc == 3 and "solo existen para pruebas" in out, out


def _funcion_es_produccion(ruta):
    """Evalua Test-EsProduccion extraida del script por AST (sin ejecutar el script)."""
    cmd = (
        "$t=$null;$e=$null;$ast=[Management.Automation.Language.Parser]::ParseFile('%s',[ref]$t,[ref]$e);"
        "$fn=$ast.Find({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Test-EsProduccion'},$true);"
        "$ProdRoot='C:\\NEVEN'; . ([scriptblock]::Create($fn.Extent.Text)); Test-EsProduccion '%s'" % (DEPLOY, ruta))
    rc, out = ps(["-Command", cmd])
    assert rc == 0, out
    return out.strip() == "True"


@pytest.mark.parametrize("ruta,esperado", [
    ("C:\\NEVEN", True), ("C:\\NEVEN\\", True), ("c:\\neven", True), ("C:\\NEVEN\\a\\..", True),
    ("C:\\NEVEN\\startup", True), ("C:\\x\\..\\NEVEN", True),
    ("C:\\NEVEN_autorizaciones", False), ("C:\\NEVEN2", False), ("C:\\temp\\NEVEN", False), ("D:\\NEVEN", False)])
def test_deteccion_de_produccion(ruta, esperado):
    assert _funcion_es_produccion(ruta) is esperado


# ---------- raiz de prueba: evidencia positiva (fail closed) ----------
@pytest.mark.parametrize("raiz", [
    "\\\\localhost\\C$\\NEVEN", "\\\\?\\C:\\NEVEN", "\\\\.\\C:\\NEVEN", "\\\\?\\UNC\\localhost\\C$\\NEVEN",
    "C:\\temp\\NEVEN", "C:\\", "D:\\NEVEN_x", "relativa\\NEVEN"])
def test_raiz_que_no_es_de_prueba_ni_produccion_se_rechaza(env, raiz):
    # con -AuthDir propio y procesos simulados: lo que un paso usaria para saltarse la guardia
    rc, out = ps(["-File", str(env.pkg / "Deploy-NEVEN.ps1"), "-Aprobado", "-DestRoot", raiz,
                  "-AuthDir", str(env.auth), "-SimularProcesos", "EXCEL", "-Items", "skills"])
    assert rc == 3 and "raiz de prueba valida" in out, out
def test_raiz_de_prueba_sin_marcador_se_rechaza(env):
    (env.dest / ".neven-test-root").unlink()
    env.authorize()
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 3 and "marcador" in out, out
    sin_cambios(env)
    assert env.ok_file().exists()
def test_raiz_de_prueba_con_junction_se_rechaza(env):
    real = env.base / "real"
    shutil.copytree(env.dest, real)
    link = env.base / "enlace"
    r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(real)], capture_output=True)
    if r.returncode != 0:
        pytest.skip("no se pudo crear el junction")
    rc, out = ps(["-File", str(env.pkg / "Deploy-NEVEN.ps1"), "-DryRun", "-DestRoot", str(link), "-AuthDir", str(env.auth)])
    assert rc == 3 and "junction" in out, out
    # un junction en un directorio intermedio tambien
    rc, out = ps(["-File", str(env.pkg / "Deploy-NEVEN.ps1"), "-DryRun", "-DestRoot", str(link / "skills"), "-AuthDir", str(env.auth)])
    assert rc == 3, out
    subprocess.run(["cmd", "/c", "rmdir", str(link)], capture_output=True)
# ---------- rollback: solo un backup creado por este script ----------
def _desplegar(env):
    env.authorize()
    rc, out = env.deploy("-Aprobado", "-Items", "all", "-ConfirmoStudio")
    assert rc == 0, out
    return list(env.base.glob("NEVEN_backup_*"))[0]
def test_rollback_rechaza_backup_falsificado_fuera_de_la_base(env):
    bk = _desplegar(env)
    falso = env.base / "sub" / "NEVEN_backup_falso"
    shutil.copytree(bk, falso)
    rc, out = env.deploy("-Rollback", "-Aprobado", "-Items", "all", "-BackupDir", str(falso))
    assert rc == 3 and "ROLLBACK RECHAZADO" in out and "directamente en" in out, out
    assert env.read("skills/a.md") == b"nuevo a\n"
def test_rollback_rechaza_backup_con_nombre_valido_pero_sin_registro(env):
    bk = _desplegar(env)
    falso = env.base / "NEVEN_backup_20990101-000000"
    shutil.copytree(bk, falso)
    rc, out = env.deploy("-Rollback", "-Aprobado", "-Items", "all", "-BackupDir", str(falso))
    assert rc == 3 and "ROLLBACK RECHAZADO" in out and "deploy-log.txt" in out, out
    assert env.read("skills/a.md") == b"nuevo a\n"
    assert "RECHAZADO | rollback" in env.log()
def test_rollback_rechaza_si_no_hay_registro_de_despliegues(env):
    bk = _desplegar(env)
    (env.auth / "deploy-log.txt").unlink()
    rc, out = env.deploy("-Rollback", "-Aprobado", "-Items", "all", "-BackupDir", str(bk))
    assert rc == 3 and "ROLLBACK RECHAZADO" in out, out
    assert env.read("skills/a.md") == b"nuevo a\n"
def test_rollback_con_el_backup_legitimo_por_ruta_explicita(env):
    bk = _desplegar(env)
    rc, out = env.deploy("-Rollback", "-Aprobado", "-Items", "all", "-BackupDir", str(bk))
    assert rc == 0, out
    sin_cambios(env)
# ---------- un solo uso, tambien con ejecuciones simultaneas ----------
def test_dos_ejecuciones_simultaneas_con_una_autorizacion(env):
    env.authorize()
    args = ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(env.pkg / "Deploy-NEVEN.ps1"),
            "-DestRoot", str(env.dest), "-AuthDir", str(env.auth), "-Aprobado", "-Items", "skills"]
    procs = [subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for _ in range(2)]
    salidas = [p.communicate(timeout=180)[0].decode("utf-8", errors="replace") for p in procs]
    codes = [p.returncode for p in procs]
    assert sorted(codes)[0] == 0 and sorted(codes)[1] != 0, (codes, salidas)
    assert env.read("skills/a.md") == b"nuevo a\n"
    assert len(list(env.base.glob("NEVEN_backup_*"))) == 1
    assert not env.ok_file().exists() and not list(env.auth.glob("*.usado-*")), salidas
def test_autorizacion_se_consume_si_el_despliegue_empieza_y_falla(env):
    env.authorize()
    (env.dest / "skills" / "b.md").write_bytes(b"ya existe")  # el manifiesto lo marca como nuevo: falla en la precondicion
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 1, out
    assert env.ok_file().exists(), "falla antes de escribir: no se consume"
def test_cero_archivos_elegidos_falla_sin_consumir_la_autorizacion(env):
    # Caso real: manifiesto sin requiredItems y -Aprobado elegia 0 de N y decia "verificado por hash". Ahora el default es "todos"; -Items required reproduce el caso.
    env.authorize()
    antes = {r: env.read(r) for r in ("skills/a.md", "skills/b.md", "startup/neven_http_server.py")}
    rc, out = env.deploy("-Aprobado", "-Items", "required", "-ConfirmoStudio")
    assert rc == 2, out
    assert "0 de 3" in out and "No se consumio la autorizacion" in out, out
    assert "verificado por hash" not in out, out
    assert env.ok_file().exists() and not list(env.auth.glob("*.usado-*")), "la autorizacion no debe consumirse"
    assert not list(env.base.glob("NEVEN_backup_*")), "no debe crearse backup"
    assert {r: env.read(r) for r in antes} == antes
    assert "RECHAZADO" in env.log() and "DESPLEGANDO" not in env.log()
    # la misma autorizacion sigue sirviendo con -Items y el resumen cuenta copiados frente al total
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 0, out
    assert "Archivos copiados: 2 de 3" in out and "omitido [studio]" in out, out
    assert not env.ok_file().exists()
def test_sin_items_el_dryrun_elige_todos_los_items(env):
    rc, out = env.deploy("-DryRun")
    assert rc == 0, out
    assert "3 de 3 archivos" in out and "skills, studio" in out, out
    assert "[omitido:" not in out, out
    sin_cambios(env)


def test_sin_items_el_despliegue_real_copia_todos_incluidos_no_obligatorios(env):
    env.authorize()
    rc, out = env.deploy("-Aprobado", "-ConfirmoStudio")
    assert rc == 0, out
    assert env.read("skills/a.md") == b"nuevo a\n" and env.read("skills/b.md") == b"nuevo b\n"
    assert env.read("startup/neven_http_server.py") == b"servidor nuevo\n"
    assert "Archivos copiados: 3 de 3 del manifiesto. Omitidos: 0" in out, out
    assert not env.ok_file().exists() and not list(env.auth.glob("*.usado-*"))


def test_items_explicito_mantiene_obligatorios_mas_los_pedidos(env):
    env.manifest_data["requiredItems"] = ["skills"]
    env.write_manifest()
    rc, out = env.deploy("-DryRun", "-Items", "required")
    assert rc == 0 and "2 de 3 archivos" in out, out
    rc, out = env.deploy("-DryRun", "-Items", "studio")
    assert rc == 0 and "3 de 3 archivos" in out, out


def test_sin_items_no_elige_los_items_fuera_de_all(env):
    env.manifest_data["itemsFueraDeAll"] = ["studio"]
    env.write_manifest()
    rc, out = env.deploy("-DryRun")
    assert rc == 0 and "2 de 3 archivos" in out and "[omitido:studio]" in out, out
    rc, out = env.deploy("-DryRun", "-Items", "studio")
    assert rc == 0 and "1 de 3 archivos" in out, out


def test_rollback_sin_items_cubre_todo_el_manifiesto(env):
    env.authorize()
    assert env.deploy("-Aprobado", "-ConfirmoStudio")[0] == 0
    rc, out = env.deploy("-Rollback", "-Aprobado")
    assert rc == 0, out
    sin_cambios(env)

# ---------- ayudante del orquestador ----------
def test_ayudante_rechaza_tarea_distinta_y_limites(env):
    rc, out = ps(["-File", str(AUTORIZAR), "-Task", "otra", "-Manifest", str(env.manifest), "-AuthDir", str(env.auth)])
    assert rc != 0 and "No se autoriza" in out, out
    assert not env.ok_file("otra").exists()
    rc, out = ps(["-File", str(AUTORIZAR), "-Task", TASK, "-Manifest", str(env.manifest), "-Minutos", "61", "-AuthDir", str(env.auth)])
    assert rc != 0
    rc, out = ps(["-File", str(AUTORIZAR), "-Task", "..\\x", "-Manifest", str(env.manifest), "-AuthDir", str(env.auth)])
    assert rc != 0 and "no valido" in out, out
    rc, out = ps(["-File", str(AUTORIZAR), "-Task", TASK, "-AuthDir", str(env.auth)])
    assert rc != 0 and "-Manifest" in out


def test_ayudante_caducidad_y_revocar(env):
    rc, out = ps(["-File", str(AUTORIZAR), "-Task", TASK, "-Manifest", str(env.manifest), "-AuthDir", str(env.auth)])
    assert rc == 0, out
    d = json.loads(env.ok_file().read_text(encoding="utf-8"))
    c = datetime.strptime(d["createdUtc"][:19], "%Y-%m-%dT%H:%M:%S")
    e = datetime.strptime(d["expiresUtc"][:19], "%Y-%m-%dT%H:%M:%S")
    assert e - c == timedelta(minutes=30)
    rc, out = ps(["-File", str(AUTORIZAR), "-Task", TASK, "-Revocar", "-AuthDir", str(env.auth)])
    assert rc == 0 and not env.ok_file().exists()
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 3, out


# ---------- New-Manifest + deploy sobre un repo temporal ----------
def test_new_manifest_escribe_la_tarea_y_el_flujo_completo(tmp_path):
    repo = tmp_path / "wt"
    (repo / "src" / "startup").mkdir(parents=True)
    (repo / "src" / "startup" / "neven_http_server.py").write_bytes(b"print('v2')\n")
    (repo / "src" / "skills").mkdir()
    (repo / "src" / "skills" / "nuevo.md").write_bytes(b"hola\n")
    for cmd in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
        subprocess.run(["git", "-C", str(repo)] + cmd, check=True, capture_output=True)
    prod = tmp_path / "prod"
    (prod / "startup").mkdir(parents=True)
    (prod / "taskpane").mkdir()
    (prod / "skills").mkdir()
    (prod / ".neven-test-root").write_text("prueba", encoding="utf-8")
    (prod / "startup" / "neven_http_server.py").write_bytes(b"print('v1')\n")
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    shutil.copy(DEPLOY, pkg / "Deploy-NEVEN.ps1")
    shutil.copy(NEWMAN, pkg / "New-Manifest.ps1")
    (pkg / "deploy-spec.json").write_text(json.dumps({
        "requiredItems": [], "itemsFueraDeAll": [], "items": [
            {"item": "skills", "files": [{"source": "src\\skills\\nuevo.md", "relative": "skills\\nuevo.md"}]},
            {"item": "studio", "files": [{"source": "src\\startup\\neven_http_server.py", "relative": "startup\\neven_http_server.py"}]}]}), encoding="utf-8")
    rc, out = ps(["-File", str(pkg / "New-Manifest.ps1"), "-Task", "demo", "-Worktree", str(repo), "-ProdRoot", str(prod), "-BackupBase", str(tmp_path) + "\\"])
    assert rc == 0, out
    m = json.loads((pkg / "manifest.json").read_text(encoding="utf-8"))
    assert m["task"] == "demo" and len(m["files"]) == 2
    mh = sha(pkg / "manifest.json")
    assert mh in out
    auth = tmp_path / "auth"
    rc, out = ps(["-File", str(pkg / "Deploy-NEVEN.ps1"), "-DestRoot", str(prod), "-AuthDir", str(auth), "-Aprobado", "-Items", "all", "-ConfirmoStudio"])
    assert rc == 3, out
    assert (prod / "skills" / "nuevo.md").exists() is False
    rc, out = ps(["-File", str(AUTORIZAR), "-Task", "demo", "-Manifest", str(pkg / "manifest.json"), "-AuthDir", str(auth)])
    assert rc == 0, out
    rc, out = ps(["-File", str(pkg / "Deploy-NEVEN.ps1"), "-DestRoot", str(prod), "-AuthDir", str(auth), "-Aprobado", "-Items", "all", "-ConfirmoStudio"])
    assert rc == 0, out
    assert (prod / "skills" / "nuevo.md").read_bytes() == b"hola\n"
    assert (prod / "startup" / "neven_http_server.py").read_bytes() == b"print('v2')\n"
    assert not (auth / "deploy-demo.ok").exists()


# ---------- calidad de los archivos ----------
@pytest.mark.parametrize("p", [DEPLOY, NEWMAN, AUTORIZAR])
def test_parser_powershell_sin_errores(p):
    cmd = "$t=$null;$e=$null;[void][Management.Automation.Language.Parser]::ParseFile('%s',[ref]$t,[ref]$e);$e.Count" % p
    rc, out = ps(["-Command", cmd])
    assert rc == 0 and out.strip() == "0", out


def test_codificacion_de_los_archivos():
    for p in (DEPLOY, NEWMAN, AUTORIZAR, TEMPLATE / "LEEME.md"):
        b = p.read_bytes()
        if p.suffix == ".ps1":
            assert all(x < 128 for x in b.removeprefix(b"\xef\xbb\xbf")), p
    assert DEPLOY.read_bytes()[:3] == b"\xef\xbb\xbf", "Deploy-NEVEN.ps1 conserva el BOM de la copia de origen"
    assert NEWMAN.read_bytes()[:3] != b"\xef\xbb\xbf"
    assert AUTORIZAR.read_bytes()[:3] != b"\xef\xbb\xbf"
    (TEMPLATE / "LEEME.md").read_bytes().decode("utf-8")


def test_rollback_real_tras_un_despliegue_que_falla_a_medias(env):
    env.authorize()
    (env.dest / "skills" / "b.md.neven-tmp").mkdir()  # el temporal de b.md no se puede crear: a.md ya esta copiado
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 1 and "Copia fallida" in out, out
    assert env.read("skills/a.md") == b"nuevo a\n", "el fallo es parcial"
    assert "DESPLEGANDO" in env.log() and "DESPLEGADO |" not in env.log()
    rc, out = env.deploy("-Rollback", "-Aprobado", "-Items", "skills")
    assert rc == 0 and "Rollback verificado" in out, out
    assert env.read("skills/a.md") == env.old_a and env.read("skills/b.md") is None


def test_raiz_de_prueba_con_junction_en_un_subdirectorio_se_rechaza(env):
    fuera = env.base / "fuera"
    fuera.mkdir()
    shutil.rmtree(env.dest / "skills")
    r = subprocess.run(["cmd", "/c", "mklink", "/J", str(env.dest / "skills"), str(fuera)], capture_output=True)
    if r.returncode != 0:
        pytest.skip("no se pudo crear el junction")
    try:
        env.authorize()
        for flags in (["-DryRun"], ["-Aprobado"]):
            rc, out = env.deploy(*flags, "-Items", "skills")
            assert rc == 3 and "junction" in out, out
        assert not list(fuera.iterdir()), "nada se escribio a traves del junction"
        assert env.ok_file().exists()
    finally:
        subprocess.run(["cmd", "/c", "rmdir", str(env.dest / "skills")], capture_output=True)


def test_nombre_de_tarea_con_salto_de_linea_final_se_rechaza(env):
    env.manifest_data["task"] = "tarea\n"
    env.write_manifest()
    rc, out = env.deploy("-Aprobado", "-Items", "skills")
    assert rc == 3 and "nombre de tarea" in out, out
    rc, out = ps(["-File", str(AUTORIZAR), "-Task", "tarea\n", "-Manifest", str(env.manifest), "-AuthDir", str(env.auth)])
    assert rc != 0
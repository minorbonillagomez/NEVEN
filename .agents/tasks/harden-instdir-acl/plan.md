# Plan de implementacion — endurecer los permisos de `$INSTDIR` y hacer verificable el endurecimiento

Worktree: `f:\ANTIGRAVITY\2026\NEVEN\.worktrees\harden-instdir-acl` (rama `harden-instdir-acl`, base `dac6156`, arbol limpio).
Todas las rutas relativas de este plan son relativas a ese worktree. Las rutas relativas escritas en la
terminal caen en el checkout principal, asi que cada comando lleva ruta absoluta o `cwd` explicito.

---

## 1. Los dos hallazgos, con su enunciado y su evidencia

Texto literal de los hallazgos 1 y 2 de
`f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\cierre-hallazgos-motores\review.md` (seccion *Issues*),
cuyo veredicto en `review.json` es `APPROVED`:

> 1. **`icacls` sin comprobar su codigo de salida** (confirmado): `NEVEN-Setup.nsi` L114-116
>    hace `Pop $0` y lo manda a `DetailPrint`, sin `StrCmp`. Si el endurecimiento falla, el
>    script desplegado queda escribible y nadie se entera. Comprobar `$0` como ya se hace
>    con el bloque de deteccion (L208-211).

> 2. **El resto de `$INSTDIR` sigue modificable por cualquier usuario autenticado**
>    (confirmado, preexistente): la misma herencia que motiva el hallazgo 6 cubre
>    `startup\*.py`, `functions\*.R` y `TaskPane\*`, que NEVEN ejecuta sin que el usuario los
>    invoque. Endurecer tambien esos arboles o declarar la exposicion residual en
>    `P4 install_scripts.permisos_script_desplegado`.

El mismo informe los recoge en su **Watch for**:

> el `icacls` que endurece el script desplegado hace `Pop $0` y solo lo
> imprime, sin comprobarlo, asi que un fallo del endurecimiento pasa callado (confirmado).
> El resto de `$INSTDIR` sigue heredando `Authenticated Users:(M)` y ahi viven ficheros que
> NEVEN ejecuta (`startup\*.py`, `functions\*.R`, `TaskPane\*`), cosa que el texto nuevo de
> P4 no menciona (confirmado, preexistente).

Y en *High-level view*:

> El endurecimiento de la DACL cubre el fichero que el instalador invita a ejecutar, no el
> resto del arbol instalado. La medicion que lo motiva (`Authenticated Users:(I)(M)`
> heredado de `C:\`) aplica igual a los `.py` y `.R` que NEVEN ejecuta por su cuenta, y eso
> queda fuera tanto del cambio como del texto de P4.

Evidencia independiente en la auditoria previa
(`f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\auditoria-neven\informe-auditoria.md`), hallazgo `SEC-09`:

> | 9a | Permisos del directorio de produccion `C:\NEVEN\` | **CONFIRMADA (alta)** | `NT AUTHORITY\Authenticated Users : Modify` sobre `C:\NEVEN`, `C:\NEVEN\functions` y `C:\NEVEN\certs` -> `SEC-09` |

> | `SEC-09` | Alta en multiusuario, Media en maquina de un solo usuario | `C:\NEVEN`, `C:\NEVEN\functions` y `C:\NEVEN\certs` con `Authenticated Users : Modify` heredado de `C:\`; el instalador no llama a `icacls` ni `Set-Acl` | `Get-Acl` (solo lectura); `src\Install\Install-NEVEN.ps1` | VERIFICADO |

Estado en el codigo (leido en este worktree):

- `src/Install/NEVEN-Setup.nsi` L106-116: el comentario describe la herencia de `C:\`, y la unica
  operacion de permisos del producto es un `icacls` sobre `$INSTDIR\Install-NEVEN.ps1` cuyo `Pop $0`
  solo va a `DetailPrint`. El patron correcto ya existe 90 lineas mas abajo, L208-213:
  `StrCmp $0 "0" engine_detection_done 0` + `IfSilent` + `MessageBox`.
- `src/Install/Install-NEVEN.ps1` (2674 lineas): no hay ni un `icacls` ni un `Set-Acl` en todo el
  fichero (comprobado sobre `src/Install/*.ps1`). El camino de instalacion directa no endurece nada.
- `src/docs/ontologia/neven-core/neven-ontology-p4.yaml` L391-405
  (`install_scripts.permisos_script_desplegado`) solo habla del script desplegado y de que
  `neven-config.json` conserva su DACL heredada a proposito.

---

## 2. Decision abierta, ya resuelta por el usuario

**Que debe hacer el instalador cuando no puede aplicar los permisos** (por ejemplo sin elevacion,
o sobre un sistema de ficheros que no soporta DACL).

> RESPUESTA DEL USUARIO (literal): "vamos con 3!". Opcion 3 = CONTINUAR SOLO SI EL USUARIO ACEPTA
> EL RIESGO DE FORMA EXPLICITA.
>
> Significado operativo para los items 4 y 5:
> - Si el instalador NO puede aplicar los permisos (sin elevacion, o sistema de ficheros sin DACL),
>   muestra el motivo exacto y la exposicion residual, y pregunta si desea continuar sin el
>   endurecimiento. Solo continua si responde que si; si responde que no, aborta limpiamente sin
>   dejar la instalacion a medias.
> - La aceptacion debe quedar registrada en install.log (que fallo, que el usuario acepto, cuando).
>   Nunca se oculta en silencio.
> - En el .nsi, usa un MessageBox con opcion de cancelar. En Install-NEVEN.ps1, usa una
>   confirmacion explicita.
> - Para instalaciones desatendidas (silent, sin consola interactiva), una pregunta no es posible:
>   DECIDE tu la conducta segura para ese caso (mi criterio es que sin confirmacion explicita NO se
>   continua, es decir aborta con el motivo en install.log) y dejala documentada en el plan y en P4,
>   como decision derivada de esta respuesta.
>
> RESTRICCION QUE APLICA A TODO: el modo -ConfigureOnly de Install-NEVEN.ps1 (reconfigurar motores
> sin reinstalar, decision (c) ya tomada) NO debe pedir elevacion ni preguntar por permisos. Debe
> seguir funcionando sin administrador. Anade un test que lo demuestre.

### 2.1 Decisiones derivadas de esa respuesta

**(a) Modo desatendido: abortar.** En `-Silent` y bajo `IfSilent` no hay confirmacion posible, asi
que el instalador no continua: registra en `install.log` el motivo exacto y el codigo de salida de
la operacion que fallo, lo imprime, y termina con codigo distinto de cero. Es el criterio del
usuario y es el unico compatible con "solo continua si responde que si": una instalacion
desatendida no responde.

**(b) "Sin dejar la instalacion a medias" obliga a preguntar antes de desplegar.** El
endurecimiento tiene que aplicarse al final, cuando ya no queda nada por escribir, de modo que una
pregunta puesta solo ahi llegaria con el arbol ya copiado. Por eso el script del item 1 gana un
modo `-Probe` que mide si el endurecimiento es posible antes de que se copie el primer fichero:
crea `$InstallDir\.neven-acl-probe`, le aplica el modelo de ACE de la raiz, lo audita, lo borra y
devuelve el mismo codigo de salida que la auditoria. Quedan dos puntos de pregunta con un unico
texto compartido:

1. **Antes de desplegar** (`-Probe` con codigo distinto de cero): se pregunta y, si el usuario
   cancela, no se ha escrito nada todavia. Abortar ahi es literalmente limpio.
2. **Al final** (aplicacion real con codigo distinto de cero, caso que el sondeo no vio): se
   pregunta igual, y lo que queda al cancelar es distinto en cada camino, asi que el mensaje lo
   dice tal cual. En el `.nsi` el punto esta dentro de `SecCore` y las secciones de registro COM,
   catalogo de confianza, ubicacion de confianza y accesos directos van despues (L216-268), de modo
   que cancelar deja los ficheros copiados pero NEVEN sin activar en Excel. En el `.ps1` el punto
   esta despues de la fase 4, que ya registro el XLL y el Ribbon, asi que cancelar ahi deja una
   instalacion registrada y sin endurecer. En los dos casos el mensaje remite al desinstalador de
   `$INSTDIR` (`Uninstall-NEVEN.exe` en el camino NSIS, `Uninstall-NEVEN.ps1` en el otro) para
   retirar lo hecho. No se inventa una vuelta atras automatica: NSIS no la tiene y escribirla a
   mano en el `.ps1` seria codigo de desinstalacion duplicado.

Si el sondeo pasa y el usuario acepta, la aceptacion se registra y no se vuelve a preguntar: el
riesgo ya esta aceptado para esa instalacion.

**(c) `-ConfigureOnly` no toca permisos ni pide elevacion.** La restriccion se cumple por
construccion: el modo sale en `Install-NEVEN.ps1` L2298 (`Exit-Installer 0`), y tanto el sondeo
(L2331-2336) como la fase de permisos (L2662-2670) viven despues de ese punto. El item 6 lo
convierte en algo medido en vez de algo deducido, y el item 7 lo fija como invariante de codigo
fuente para que no se pueda romper sin que un test lo diga.

---

## 3. Modelo de permisos que implementa el plan

Dos clases, una sola tabla declarada que vive en el script nuevo del item 1 y que usan tanto la
aplicacion como la auditoria.

**Clase codigo** (sin herencia, `Authenticated Users` solo lectura y ejecucion): la raiz
`$INSTDIR` y, por herencia desde ella, `NEVEN64.xll`, `NEVENRibbon.dll`, `ControlR.exe`,
`ControlJulia.exe`, `ControlPython.exe`, `NEVEN Studio.vbs`, `NEVEN_studio.ico`,
`Install-NEVEN.ps1`, `Set-InstallPermissions.ps1`, `Uninstall-NEVEN.*`, `neven-languages.json`,
`packages-manifest.json`, `neven_julia.dll`, y los arboles `startup\`, `TaskPane\`, `libreria\`,
`ontology\`, `docs\`, `examples\`, `catalog\`, `scripts\` y `certs\`.
Una sola llamada `icacls` sobre la raiz con ACE heredables resuelve todo el arbol: los hijos que
hoy traen ACE heredados `(I)` los pierden y reciben los nuevos.

ACE de la raiz (SID, no nombres, porque los grupos estan localizados; es el criterio que ya usa
el `.nsi` en L113-114):

| SID | Rights | Para que |
|---|---|---|
| `S-1-5-32-544` | `(OI)(CI)(F)` | Administradores |
| `S-1-5-18` | `(OI)(CI)(F)` | SYSTEM |
| `S-1-5-11` | `(OI)(CI)(RX)` | Usuarios autenticados: leer y ejecutar |
| `S-1-3-0` | `(OI)(CI)(IO)(F)` | CREATOR OWNER sobre objetos nuevos; `/inheritance:r` lo borraria y sin el, un directorio creado en tiempo de ejecucion no seria escribible por quien lo creo |
| `S-1-5-11` | `(AD)` en la raiz, sin propagar | Crear subdirectorios en la raiz, que es lo que necesitan los `os.makedirs` de tiempo de ejecucion. No se concede `(WD)`: anadir **ficheros** al directorio de los ejecutables es plantado de DLL junto a `ControlR.exe`, y la auditoria previa dejo abierta justamente esa reserva (`9d`: `AddDllDirectory` sin `SetDefaultDllDirectories`) |

**Clase datos** (conservan escritura; el script los crea si faltan y luego concede
`S-1-5-11:(OI)(CI)(M)` a los directorios y `S-1-5-11:(RX,W)` a los ficheros):

| Ruta | Quien escribe ahi, sin elevacion |
|---|---|
| `functions\` | `POST /api/functions/create` (`src/TaskPane/neven_http_server.py` L2729-2743), `/api/script/save` (L2847-2858), y el `FileWatchService` que vigila ese directorio (P2 `libreria_r` L696-700) |
| `prompts\` | Guardado de prompts, mas `prompts\backup` y `prompts\custom` (`neven_http_server.py` L1831-1862) |
| `logs\`, `temp\`, `graphics\`, `notebooks\` | Directorios de usuario que ya crea el instalador (`.nsi` L144-148) |
| `data\` | Indice del RAG, creado en el primer uso (`Install-NEVEN.ps1` L700-712) |
| `workspace\` | `viewersDir` por defecto (`neven_http_server.py` L496, L1043) |
| `webview2-data\` | Perfil de WebView2 (`Core/.../ConfigService.h` L231-234, `ViewerManager.cc` L377, `ContentPipeline.cc` L50) |
| `crashes\` | Volcados del `CrashHandler` (`CrashHandler.cc` L249) |
| `user-charts\` | `neven_http_server.py` L3197 |
| `bridge\` | `neven_http_server.py` L4357 y L4373 |
| `neven-config.json` y `neven-config.json.bak` | `neven_http_server.py` L4747, `config_manager.save()` (L274-282) e `Install-NEVEN.ps1 -ConfigureOnly`. P4 L403-404 declara que esa DACL heredada se conserva a proposito |
| `install.log` | `-ConfigureOnly` reabre el log existente (`Install-NEVEN.ps1` L2276-2278) |
| `packages-status-cache.json`, `neven.log` | `package_manager_service.py` L52-53, L149-161. El script los crea vacios para que el servicio pueda seguir escribiendolos sin permiso de anadir ficheros en la raiz |

Los dos ficheros de la clase datos reciben `(RX,W)` y no `(M)`: escribirlos es `open(path,"w")`
en sitio, no hace falta `DELETE`, y hoy tienen `(M)` heredado, asi que el cambio restringe.

**Exposicion residual, que el script imprime y P4 declara** (item 8). Ninguna linea de este plan
concede un permiso que hoy no exista:

1. `functions\` y `prompts\` siguen escribibles por cualquier usuario autenticado, y NEVEN carga
   `functions\*.R` en R dentro de Excel (P2 `libreria_r` L517). Cerrarlo exige una decision de
   producto sobre `/api/functions/create`, `/api/script/save`, el `FileWatchService` y el flujo
   documentado en `src/docs/COMO_AGREGAR_FUNCIONES.md`, que esta fuera de esta tarea.
2. `neven-config.json` sigue escribible. Es el fichero por el que se puede apagar el sandbox
   (`SEC-14` de la auditoria previa) y es el que reescriben Studio > Settings > Motores y
   `-ConfigureOnly`.
3. `certs\localhost.key` deja de ser escribible pero sigue siendo legible por usuarios
   autenticados, porque el servidor HTTP lo lee sin elevar. `SEC-09` lo cubre aparte.
4. `studio.pid` y `neven_julia.version` ya no se pueden crear en la raiz desde una sesion sin
   privilegios. El primero no lo consume nadie y `write_pid_file` ya avisa por stderr
   (`start_studio.py` L819-826). El segundo implica que generar la sysimage despues de instalar
   necesita una consola elevada.
5. Desinstalar sin elevacion ya no borra los ficheros endurecidos (item 9).

---

## 4. Invariantes de la ontologia que acotan el cambio

Leidas en `src/docs/ontologia/neven-core/`:

- `INV-INS-01` (P4 L527): no commitear `neven-config.json` con credenciales. Ningun item toca
  ficheros de configuracion reales; `repo_hygiene_tests.cc` L405 ya lo vigila.
- `INV-INS-04` (P4 L555): los JSON desplegados son UTF-8 sin BOM. El item 1 crea
  `packages-status-cache.json` con `{}`, asi que debe escribirlo sin BOM
  (`[System.IO.File]::WriteAllText` con `UTF8Encoding($false)`, como manda la regla de copia a
  produccion del proyecto).
- `INV-INS-02` y `INV-INS-03` (P4 L537, L546): registro COM y backup del config en modo
  actualizacion. El item 4 coloca la fase nueva despues de ambos, de modo que no los altera.
- `INV-TEST-03` (P4, seccion `tests`): los tests no requieren Excel, R, Julia ni Python. El test
  del item 2 mide ACL reales sobre un arbol sintetico en `TEMP` y no necesita ningun motor; el
  del item 7 solo lee ficheros del repositorio.
- `INV-TEST-01/02` (P4): `rj2xcl_tests` y `mock_engine_backend` siguen siendo los objetivos de
  ctest; el item 7 solo anade dos `TEST_F` al fichero ya compilado en `src/tests/CMakeLists.txt`.
- `INV-SR-01/02/05` (P1 `startup_r`) y `INV-NX-01/02`, `INV-SJ-*`, `INV-LR-*` (P2): hablan de
  encoding y contenido de los `.R` y de los sidecars desplegados en `C:\NEVEN\functions`. El plan
  no cambia ningun `.R` ni ningun sidecar, y deja `functions\` escribible, asi que el flujo de
  despliegue de esas invariantes sigue funcionando sin elevacion.
- `INV-SB-01..05` (P2 `studio_backend`): el servidor HTTP escribe `neven-config.json` y
  `functions\`. La clase datos las preserva.
- `INV-BLD-04` (P4): empaquetado del template de config. No se toca.
- Ninguna invariante existente queda violada, asi que no hay que modificar su enunciado. El item 8
  **anade** `INV-INS-05` y reescribe la clave descriptiva `permisos_script_desplegado`, que no es
  una invariante. La auditoria previa ya pedia esa adicion: *"Ninguna de las 62 invariantes cubre
  (a) las ACL del directorio de produccion `C:\NEVEN\`"*.

---

## 5. Como se construye la comprobacion automatizada de permisos

Cinco piezas, que juntas cubren lo que exige la verificacion (medir permisos sobre una instalacion
real, fallar si un usuario sin privilegios puede escribir en algo que NEVEN ejecuta, demostrar que
una operacion de permisos fallida se detecta, y demostrar que `-ConfigureOnly` sigue sin tocar
permisos):

1. **El medidor** es el propio script del item 1 con `-AuditOnly`. Recorre `$InstallDir` con
   `Get-ChildItem -Force -Recurse`, clasifica cada ruta contra la tabla declarada y, por ruta, lee
   `(Get-Acl $ruta)`. Mide la ACL real del disco, no texto de `icacls`, asi que no depende del
   idioma de los grupos. Reglas:
   - ACE `Allow` cuyo SID traducido no esta en el conjunto privilegiado
     (`S-1-5-32-544`, `S-1-5-18`, `S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464`)
     y cuyos `FileSystemRights` cruzan la mascara de escritura
     (`WriteData`/`CreateFiles`, `AppendData`/`CreateDirectories`, `Delete`,
     `DeleteSubdirectoriesAndFiles`, `ChangePermissions`, `TakeOwnership`) menos la mascara
     declarada como permitida para esa ruta, produce un hallazgo `WritableByNonPrivileged`.
     `WriteAttributes` y `WriteExtendedAttributes` quedan fuera de la mascara porque no permiten
     cambiar lo que NEVEN ejecuta; el script lo dice en un comentario.
   - Se ignoran los ACE con `PropagationFlags` `InheritOnly`, que no conceden nada sobre el objeto
     que los lleva. Es lo que hace valido el ACE de `CREATOR OWNER` de la raiz.
   - Mascara permitida por ruta: raiz `CreateDirectories`; directorios de la clase datos, toda la
     mascara; ficheros de la clase datos, `WriteData` y `AppendData`; clase codigo, ninguna.
   - Dueno de una ruta de clase codigo fuera del conjunto privilegiado: hallazgo
     `OwnedByNonPrivileged`. El dueno siempre puede reescribir la DACL, asi que una instalacion
     hecha sin elevacion se detecta por aqui.
   - ACE no privilegiado con `Delete` o `DeleteSubdirectoriesAndFiles` sobre el **padre** de
     `$InstallDir`: hallazgo `ParentAllowsReplace`. En un `C:\` por defecto no se dispara, porque
     `Authenticated Users` tiene ahi `(AD)` y no `(DC)`.
2. **La demostracion de que un fallo se detecta** es el modo de aplicacion del mismo script: cada
   `icacls` pasa por un unico helper que captura salida y `$LASTEXITCODE` y registra
   `{Path, Args, ExitCode, Output, Ok}`. Un codigo distinto de cero produce un hallazgo
   `OperationFailed` y cambia el codigo de salida. Codigos de salida del script: `0` sin hallazgos,
   `1` con hallazgos de ACL, `2` si alguna operacion fallo.
3. **El arnes automatizado** es el pytest del item 2, que construye en `tmp_path` un arbol con la
   forma real de una instalacion, le concede a mano `Authenticated Users:(M)` y comprueba las tres
   direcciones: el auditor falla y nombra `startup\neven_http_server.py` antes de endurecer; no
   queda ningun `WritableByNonPrivileged` despues de endurecer; y una operacion imposible se
   reporta como `OperationFailed` con codigo `2` en vez de pasar inadvertida. No necesita
   elevacion porque el usuario es dueno del arbol que crea en `TEMP` y por tanto puede cambiar su
   DACL.

4. **El sondeo previo** (`-Probe`, decision derivada 2.1b) reutiliza esas dos piezas sin anadir
   reglas nuevas: aplica el modelo de ACE de la raiz a un subdirectorio temporal dentro del
   destino, lo audita con las mismas reglas, lo borra y devuelve el mismo codigo de salida. Mide,
   no adivina: una unidad de red sin DACL o una cuenta sin privilegios se detectan igual que en la
   auditoria final.
5. **El contrato de `-ConfigureOnly`** se mide en `src/tests/test_configure_only.py` (item 6)
   comparando el SDDL de `neven-config.json` y del directorio antes y despues de la ejecucion:
   si el modo tocara permisos, el SDDL cambiaria. Lo complementa el invariante de codigo fuente del
   item 7, que exige que el bloque `if ($ConfigureOnly)` no mencione ni el script de permisos ni
   `icacls` ni `RunAs`.

Sobre una instalacion real el mismo medidor es un comando:
`powershell -NoProfile -File C:\NEVEN\Set-InstallPermissions.ps1 -InstallDir C:\NEVEN -AuditOnly`.
Por eso el script se despliega en `$INSTDIR` (item 5) y queda como `como_verificar` de
`INV-INS-05`.

El item 7 anade, ademas, el guardian de regresion que corre en CI: el workflow
`.github/workflows/build-and-test.yml` ejecuta ctest y no ejecuta pytest, asi que la unica parte
que se dispara sola en CI son los dos `TEST_F` de `repo_hygiene_tests.cc`.

---

# Implementation Plan

- [ ] 1. Crear `src/Install/Set-InstallPermissions.ps1`: un solo fichero con la tabla declarada de
      la seccion 3, el modo de aplicacion y el modo `-AuditOnly`, parametros
      `-InstallDir` (por defecto `C:\NEVEN`), `-AuditOnly`, `-Probe`, `-Json`, un helper unico
      `Invoke-Icacls` que registra salida y `$LASTEXITCODE` de cada operacion, y los codigos de
      salida `0`/`1`/`2` de la seccion 5. En modo aplicacion: crea los directorios de la clase
      datos que falten, crea `packages-status-cache.json` (`{}`, UTF-8 sin BOM, `INV-INS-04`) y
      `neven.log` vacio si no existen, aplica los ACE de la raiz, concede los de la clase datos y
      termina ejecutando su propia auditoria. En `-Probe`: crea `$InstallDir\.neven-acl-probe`, le
      aplica el modelo de ACE de la raiz, lo audita, lo borra en un `finally` pase lo que pase, y
      devuelve el codigo de la auditoria. La salida humana imprime que quedo de solo lectura, que
      sigue escribible con su motivo, y la lista de exposicion residual de la seccion 3, que es la
      parte que la politica del producto exige hacer visible. El motivo del fallo y esa lista se
      emiten en una sola funcion, porque los dos puntos de pregunta de los items 4 y 5 comparten
      ese texto.
      Files: `src/Install/Set-InstallPermissions.ps1`
      Verify: desde un `.ps1` auxiliar en `f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\harden-instdir-acl\`
      (fuera del worktree, para que no entre en ningun commit), crear un arbol de prueba en
      `$env:TEMP`, correr el script en modo aplicacion y luego con `-AuditOnly -Json`: la primera
      llamada devuelve 0, la segunda imprime JSON sin hallazgos `WritableByNonPrivileged`, y
      `-Probe` devuelve 0 sin dejar `.neven-acl-probe` en el arbol.

- [ ] 2. Anadir `src/tests/test_install_permissions.py` siguiendo el patron de
      `src/tests/test_configure_only.py` (`shutil.which("powershell.exe")` y `pytest.skip`,
      fixture de modulo con `tmp_path_factory`, aserciones sobre el resultado real). Casos: arbol
      sintetico con `icacls ... /grant "*S-1-5-11:(OI)(CI)(M)"` y `-AuditOnly` -> codigo 1 y un
      hallazgo `WritableByNonPrivileged` que nombra `startup\neven_http_server.py` y
      `NEVEN64.xll`; tras aplicar -> sin hallazgos de esa clase y los directorios de datos
      (`functions`, `logs`, `webview2-data`) siguen escribibles; operacion imposible
      (`-InstallDir` a una ruta inexistente) -> codigo 2 y hallazgo `OperationFailed` con el
      codigo de `icacls`; `-Probe` sobre un arbol donde el endurecimiento es posible -> codigo 0 y
      ningun resto de `.neven-acl-probe`; y `-Json` emite JSON parseable. Depende del item 1.
      Files: `src/tests/test_install_permissions.py`
      Verify: `python -m pytest src/tests/test_install_permissions.py -v` desde el worktree, todos
      los casos pasan (o se saltan si no hay `powershell.exe`, que en esta maquina si lo hay).

- [ ] 3. Commit de los items 1 y 2 antes de tocar el instalador, para que el script y su test
      queden en la rama aunque la sesion se interrumpa.
      Files: ninguno nuevo
      Verify: `git -C <worktree> log --oneline -1` muestra el commit y `git status --short` sale vacio.

- [ ] 4. Integrar el script en `src/Install/Install-NEVEN.ps1` en dos puntos, segun la decision de
      la seccion 2. **Sondeo**, insertado entre `Initialize-LogFile -Path $logPath` (L2336) y el
      `Write-Log 'Installation started'` (L2338), es decir con el log ya abierto y antes de la fase
      3 (L2373) que copia el primer fichero: llama al script con `-Probe` y, si el codigo no es 0,
      imprime el motivo y la exposicion residual que el script emite, registra ambos con
      `Write-Log -Level WARN`, y pide confirmacion explicita con `Read-Host` (el estilo de
      `Get-UserChoices`, L525-591). Si el usuario no acepta: `Write-Log ... -Level ERROR`,
      `Close-LogFile` y `Exit-Installer 1`, sin haber desplegado nada. Si acepta: registrar la
      aceptacion en `install.log` con fecha, motivo y codigo, que es lo que pide la respuesta del
      usuario, y marcar `$script:HasWarnings`. En `-Silent`, decision derivada 2.1a: no se
      pregunta, se registra y se aborta con `Exit-Installer 1`.
      **Aplicacion**, como fase nueva entre la copia de `Uninstall-NEVEN.cmd` (L2662-2667) y
      `Close-LogFile` (L2669-2670). Tiene que ir ahi y no en la fase 7: el endurecimiento quita la
      escritura sobre la raiz y `New-Uninstaller` (L2660) todavia escribe `Uninstall-NEVEN.ps1`
      dentro de `$INSTDIR`. Llama a `Join-Path $PSScriptRoot 'Set-InstallPermissions.ps1'`, lee el
      codigo de salida y lo registra. Si no es 0 y el sondeo no habia avisado, misma pregunta con
      el texto compartido, mas la frase de que NEVEN no quedo activado en Excel y que
      `Uninstall-NEVEN.ps1` de `$INSTDIR` retira lo copiado; si el riesgo ya se acepto en el
      sondeo, no se vuelve a preguntar y solo se registra. Si el script no esta junto al
      instalador, decirlo con `Write-Log ... -Level WARN` en vez de callarlo, como ya hace el
      bloque de `Deploy-UserDocs.ps1` (L2555-2560). Los dos puntos viven despues del
      `Exit-Installer 0` de `-ConfigureOnly` (L2298), que es lo que cumple la restriccion de la
      seccion 2. Depende del item 1.
      Files: `src/Install/Install-NEVEN.ps1`
      Verify: `python -m pytest src/tests/test_configure_only.py -v` sigue en 6 passed, que es la
      prueba de que `-ConfigureOnly` no entra por ninguno de los dos puntos nuevos: ese test
      ejecuta el instalador real con `-ConfigureOnly -Silent` y exige codigo de salida 0, cosa
      imposible si el modo tocara permisos o abortara por ellos.

- [ ] 5. Reescribir el bloque de permisos de `src/Install/NEVEN-Setup.nsi`, con los mismos dos
      puntos del item 4. Borrar el `icacls` inline y su `Pop $0` sin comprobar (L106-116), y
      desplegar el script nuevo con `File "Set-InstallPermissions.ps1"` junto a
      `File "Install-NEVEN.ps1"` (L104). **Sondeo** justo despues de `SetOutPath "$INSTDIR"` (L85) y
      antes del primer `File` (L87), con `InitPluginsDir` + `File "/oname=$PLUGINSDIR\..."` y la
      ruta absoluta de `powershell.exe`, igual que el bloque de deteccion (L194-206): `Pop $0`,
      `DetailPrint`, `StrCmp $0 "0"` para seguir, y si no, `IfSilent` a una rama que hace
      `DetailPrint` del motivo y `Abort` (decision derivada 2.1a), o un
      `MessageBox MB_OKCANCEL|MB_ICONEXCLAMATION` con el motivo y la exposicion residual que
      termina en `Abort` cuando el usuario cancela. En L85-87 no se ha copiado nada todavia, asi
      que ese `Abort` no deja instalacion a medias. **Aplicacion** al final de `SecCore`, despues
      de la etiqueta `engine_detection_done:` (L213) y antes de `SectionEnd` (L214), con el mismo
      patron de `Pop $0` + `StrCmp` + `IfSilent` + `MessageBox`, que es lo que pide el hallazgo 1;
      si el usuario cancela ahi, el mensaje dice que NEVEN no quedo activado en Excel (las
      secciones de registro COM, catalogo y accesos directos van despues, L216-268) y que
      `Uninstall-NEVEN.exe` de `$INSTDIR` retira lo copiado. El codigo de salida se registra
      siempre con `DetailPrint`, tambien cuando es 0. Anadir `Set-InstallPermissions.ps1` a la
      lista de `Delete` del desinstalador (L299-301) y a los ficheros que
      `src/Install/Check-NSISSyntax.ps1` copia al temporal (L68-70), porque si no `makensis` no
      encuentra el fichero nuevo. Depende de los items 1 y 4.
      Files: `src/Install/NEVEN-Setup.nsi`, `src/Install/Check-NSISSyntax.ps1`
      Verify: `powershell -NoProfile -File src\Install\Check-NSISSyntax.ps1` desde el worktree
      termina en exit 0 (es la unica via: `makensis` sobre el `.nsi` tal cual aborta en L62 por el
      `Dist/` sin poblar, en la base igual que en la rama).

- [ ] 6. Demostrar con una medicion que `-ConfigureOnly` sigue sin tocar permisos ni pedir
      elevacion, que es la restriccion de la seccion 2. En `src/tests/test_configure_only.py`,
      ampliar la fixture `configured` (L29-71) para guardar, antes de lanzar el instalador, el SDDL
      del directorio de trabajo y el de `neven-config.json`
      (`(Get-Acl <ruta>).GetSecurityDescriptorSddlForm('All')` via `powershell -NoProfile
      -Command`), y anadir dos tests: el SDDL de ambos es identico despues de la ejecucion, y la
      salida del instalador no contiene `Set-InstallPermissions` ni `icacls` ni `RunAs`. La fixture
      ya corre el instalador real con `-ConfigureOnly -Silent` sobre una copia de la plantilla y ya
      exige codigo de salida 0, asi que solo hay que medir lo que falta. Depende del item 4.
      Files: `src/tests/test_configure_only.py`
      Verify: `python -m pytest src/tests/test_configure_only.py -v`: los 6 casos de hoy mas los 2
      nuevos, 8 passed.

- [ ] 7. Anadir a `src/tests/repo_hygiene_tests.cc` dos `TEST_F` con el patron de
      `ConfigTemplateDeclaresEnabledForTheThreeEngines` (L390) y `ReadProjectFile`:
      `InstallerChecksEveryPermissionOperationExitCode`, que sobre `Install/NEVEN-Setup.nsi` exige
      que no quede ningun `icacls` inline, que aparezca la llamada a `Set-InstallPermissions.ps1`
      y que cada `Pop $0` tenga un `StrCmp $0` dentro de una ventana de caracteres, que es
      exactamente la regresion del hallazgo 1, y que sobre `Install/Install-NEVEN.ps1` exige la
      referencia al script; y `ConfigureOnlyDoesNotTouchPermissions`, que extrae el bloque entre
      `if ($ConfigureOnly) {` y su `Exit-Installer 0` y exige que no mencione
      `Set-InstallPermissions`, `icacls`, `Set-Acl` ni `RunAs`. Es el unico guardian que corre en
      CI, porque `.github/workflows/build-and-test.yml` ejecuta ctest y no pytest. Depende de los
      items 4, 5 y 6.
      Files: `src/tests/repo_hygiene_tests.cc`
      Verify: configurar y construir con el cmake de Visual Studio
      (`C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe`):
      `cmake -S src -B src/Build -A x64 -DBUILD_TESTS=ON -DSKIP_LANGUAGE_TARGETS=ON`, construir
      `NEVEN_Core`, `rj2xcl_tests` y `mock_engine_backend` en Release, y desde `src/Build`
      `ctest --output-on-failure -C Release --timeout 120`: pasan los 426 de hoy mas los dos
      nuevos, 428/428. Comprobacion acotada mientras se itera:
      `ctest --output-on-failure -C Release -R RepoHygiene`.

- [ ] 8. Documentar el modelo y cerrar el hallazgo 2 por su via documental, que es la que el
      informe acepta: en `src/docs/ontologia/neven-core/neven-ontology-p4.yaml`, sustituir
      `install_scripts.permisos_script_desplegado` (L391-405) por una clave `permisos_instalacion`
      que describa las dos clases, la lista de exposicion residual de la seccion 3 y el
      `como_verificar` con el comando `-AuditOnly`; anadir `Set-InstallPermissions.ps1` a
      `install_scripts.fuentes.archivos` (L380-390); y anadir `INV-INS-05` con el enunciado "los
      ficheros que NEVEN ejecuta en `$INSTDIR` no son modificables por usuarios sin privilegios, y
      toda operacion de permisos comprueba su codigo de salida". La misma clave recoge las
      decisiones de la seccion 2: la aceptacion explicita del riesgo con registro en `install.log`,
      el aborto en modo desatendido (2.1a) y que `-ConfigureOnly` no toca permisos ni pide
      elevacion (2.1c), esto ultimo tambien como `como_verificar` que apunta al test del item 6.
      Actualizar tambien `src/SECURITY.md` con el modelo y el comando de auditoria, y la tabla de
      contenido de `src/Install/README.md` (L9-15). Comillas simples para las rutas de Windows y
      para los comandos del YAML. Depende de los items 1, 4, 5 y 6.
      Files: `src/docs/ontologia/neven-core/neven-ontology-p4.yaml`, `src/SECURITY.md`,
      `src/Install/README.md`
      Verify: `python -c "import yaml; yaml.safe_load(open('src/docs/ontologia/neven-core/neven-ontology-p4.yaml', encoding='utf-8')); print('OK')"`
      imprime OK, y `ctest --output-on-failure -C Release -R RepoHygiene` sigue en verde.

- [ ] 9. Hacer visible, en los dos desinstaladores de PowerShell, que una instalacion endurecida no
      se borra sin elevacion. Hoy `src/Install/Uninstall-NEVEN.ps1` (L178-200) lanza un proceso de
      limpieza desacoplado que reintenta cinco veces y se traga el fallo, mientras la consola ya
      dijo `NEVEN directory will be removed`. Cambio minimo y sin tocar la logica de borrado:
      comprobar elevacion con `WindowsPrincipal`/`WindowsBuiltInRole::Administrator` y, si no la
      hay, decir que `C:\NEVEN` puede quedarse y como terminar. El mismo texto en la copia que
      genera `New-Uninstaller` (`src/Install/Install-NEVEN.ps1` L1952-2114), que es la que acaba
      en `$INSTDIR`. Consecuencia directa del item 5; sin esto el endurecimiento crea un fallo
      silencioso nuevo, que es justo lo que la politica del producto prohibe.
      Files: `src/Install/Uninstall-NEVEN.ps1`, `src/Install/Install-NEVEN.ps1`
      Verify: `python -m pytest src/tests/test_configure_only.py -v` en 8 passed y
      `powershell -NoProfile -Command "& { . <ruta>\Uninstall-NEVEN.ps1 }"` no se ejecuta en esta
      verificacion; basta `powershell -NoProfile -Command "[scriptblock]::Create((Get-Content -Raw src\Install\Uninstall-NEVEN.ps1)) | Out-Null"`
      para confirmar que el fichero sigue siendo PowerShell valido.

- [ ] 10. Verificacion final completa y commit. Secuencia: `cmake -S src -B src/Build -A x64
      -DBUILD_TESTS=ON -DSKIP_LANGUAGE_TARGETS=ON`; construir `NEVEN_Core`, `rj2xcl_tests` y
      `mock_engine_backend` en Release; `ctest --output-on-failure -C Release --timeout 120` desde
      `src/Build`; `python -m pytest src/tests/test_install_permissions.py src/tests/test_configure_only.py -v`;
      `powershell -NoProfile -File src\Install\Check-NSISSyntax.ps1`. Registrar las cifras en el
      mensaje de commit. Commits incrementales por item, siempre en la rama del worktree, sin push
      ni merge.
      Files: ninguno nuevo
      Verify: ctest 428/428, pytest sin fallos (`test_configure_only.py` 8 passed),
      `Check-NSISSyntax.ps1` exit 0, `git status --short` vacio y `git log --oneline` con un commit
      por item.

Notas de ejecucion:

- Esta terminal corta los comandos largos de varias lineas. Escribir un `.ps1` en
  `f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\harden-instdir-acl\` y ejecutarlo con
  `powershell -NoProfile -File`. Ese directorio esta fuera del worktree, asi que los auxiliares no
  pueden entrar en un commit.
- `cmake` y `ctest` no estan en el PATH: viven en
  `C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin`
  (cmake 3.31.6-msvc6).
- `src/Build` no existe en este worktree, asi que el primer `ctest` necesita configurar y
  construir antes.
- Correr pytest antes de ctest no rompe nada: el test de higiene de `__pycache__` pregunta a git y
  no al disco.
- No tocar `NEVEN-SIM`, congelado por decision del usuario. Ninguna ruta de este plan entra ahi.

---

## Digest

### `src/Install/Set-InstallPermissions.ps1` (nuevo, item 1)
Bloque: fichero completo. Contenido: bloque de ayuda `<# .SYNOPSIS ... #>`, `param([string]$InstallDir
= 'C:\NEVEN', [switch]$AuditOnly, [switch]$Probe, [switch]$Json)`, tabla declarada (ruta relativa,
clase, tipo, mascara permitida para no privilegiados, motivo), `Invoke-Icacls` (captura salida y
`$LASTEXITCODE`), aplicacion (crear datos que falten, ACE de la raiz, concesiones de la clase
datos), sondeo (`.neven-acl-probe` con `try/finally`), auditoria (`Get-Acl` por ruta, cuatro
clases de hallazgo, codigos de salida 0/1/2) y la funcion unica que imprime motivo y exposicion
residual, que es el texto que reutilizan los dos puntos de pregunta de los items 4 y 5.
Test que lo cubre: `src/tests/test_install_permissions.py` (item 2).
Verificado: no existe hoy ningun `icacls` ni `Set-Acl` en `src/Install/*.ps1` (busqueda sobre todo
el directorio), asi que no hay codigo previo que reutilizar; el unico `icacls` del producto es la
linea 114 del `.nsi`. `icacls.exe` esta en `C:\WINDOWS\system32\icacls.exe`.

### `src/Install/NEVEN-Setup.nsi` (item 5)
Bloques a cambiar:
- L85 `SetOutPath "$INSTDIR"`, seguido en L87 del primer `File "Dist\NEVEN64.xll"`: entre esas dos
  lineas entra el sondeo, que es el unico punto del `.nsi` donde `$INSTDIR` ya existe y todavia no
  se ha copiado nada.
- L104 `File "Install-NEVEN.ps1"`: anadir al lado `File "Set-InstallPermissions.ps1"`.
- L106-116: comentario de la herencia de `C:\` + `nsExec::ExecToLog '"$SYSDIR\icacls.exe"
  "$INSTDIR\Install-NEVEN.ps1" /inheritance:r /grant:r "*S-1-5-32-544:(F)" "*S-1-5-18:(F)"
  "*S-1-5-11:(RX)"'` + `Pop $0` + `DetailPrint "DACL de Install-NEVEN.ps1: codigo $0"`. Se borra
  entero; el comentario util pasa al script nuevo.
- L194-213: patron a imitar, `InitPluginsDir` + `File "/oname=$PLUGINSDIR\Install-NEVEN.ps1"` +
  `nsExec::ExecToLog '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy
  Bypass -File ...'` + `Pop $0` + `DetailPrint` + `StrCmp $0 "0" engine_detection_done 0` +
  `IfSilent` + `MessageBox MB_OK|MB_ICONEXCLAMATION`. El bloque nuevo va despues de
  `engine_detection_done:` (L213) y antes de `SectionEnd` (L214).
- L299-301, lista de `Delete` del desinstalador: anadir `$INSTDIR\Set-InstallPermissions.ps1`.
Test que lo cubre: `src/tests/repo_hygiene_tests.cc` (item 7) y
`src/Install/Check-NSISSyntax.ps1`.
Verificado: `makensis` no llega a parsear estas secciones sin un `Dist/` poblado, por eso la
comprobacion es `Check-NSISSyntax.ps1`; el fichero tiene 316 lineas, `SecCore` va de L82 a L214 y
las secciones de registro COM, catalogo de confianza, ubicacion de confianza y accesos directos
van despues, L216-268, que es lo que hace que un `Abort` en `SecCore` no deje NEVEN activado en
Excel.

### `src/Install/Check-NSISSyntax.ps1` (item 5)
Bloque: L68-70, `Copy-Item $nsi $workDir` / `Copy-Item (Join-Path $scriptDir 'Install-NEVEN.ps1')
$workDir` / `Copy-Item (Join-Path $scriptDir 'license.rtf') $workDir`. Anadir la copia de
`Set-InstallPermissions.ps1`.
Test que lo cubre: el propio script, que es la verificacion del item 5.
Verificado: el script hace `SKIP` con exit 0 si no hay `makensis.exe` (L45-48), y el informe de
revision registra que con el bloque de `icacls` dentro daba exit 0 en `dac6156`.

### `src/Install/Install-NEVEN.ps1` (items 4 y 9)
Bloques a cambiar:
- L2331-2336, `$logPath = Join-Path $choices.InstallDir 'install.log'` + creacion del directorio +
  `Initialize-LogFile -Path $logPath`, seguido en L2338 de `Write-Log 'Installation started'`:
  entre L2336 y L2338 entra el sondeo. El log ya esta abierto, de modo que la aceptacion del
  riesgo se puede registrar, y la fase 3 que copia ficheros no empieza hasta L2373-2376.
- L2662-2670, entre `Copy-Item $uninstallCmd ...` + `Write-Log 'Copied Uninstall-NEVEN.cmd to
  install directory'` y `Close-LogFile`: ahi entra la fase de aplicacion.
- `New-Uninstaller` (L1952-2114), que construye la copia del desinstalador como array `$lines`:
  ahi entra el aviso de elevacion del item 9.
Contexto leido que condiciona la insercion: `param` L40-45 (`$InstallDir`, `$DistDir`, `$Silent`,
`$ConfigureOnly`); `Write-Log` L77-93 con niveles `INFO|WARN|ERROR` y escritura a `$script:LogFile`;
`Exit-Installer` L60-71, que con `-Silent` no espera `Read-Host`; `Get-UserChoices` L525-591, el
estilo de pregunta interactiva del instalador; el modo `-ConfigureOnly` L2266-2298 que termina en
`Exit-Installer 0`; `Install-NEVENFiles` L597-733; `Test-Installation` L1851-1914 y
`Show-InstallationResult` L1916-1950; fase 7 L2651-2657; `New-Uninstaller` L2660.
Test que lo cubre: `src/tests/test_configure_only.py` (6 passed hoy, 8 tras el item 6) y los dos
`TEST_F` del item 7.
Verificado: el fichero tiene 2674 lineas; no contiene `icacls` ni `Set-Acl`; el bloque
`if ($ConfigureOnly)` ocupa L2266-2298 y sale con `Exit-Installer 0` antes de los dos puntos
nuevos, que es lo que cumple la restriccion de la seccion 2.

### `src/Install/Uninstall-NEVEN.ps1` (item 9)
Bloque: L178-200, el `$cleanupCode` desacoplado con cinco reintentos y `catch { Start-Sleep }`, mas
el resumen L202-213 que imprime `NEVEN directory will be removed` sin comprobar nada.
Test que lo cubre: ninguno hoy; la verificacion es que el fichero siga siendo PowerShell valido.
Verificado: 187 lineas segun el conteo del directorio; `$NEVENHome` esta fijado a `C:\NEVEN`
(L35) y el borrado no comprueba elevacion en ningun punto.

### `src/tests/test_install_permissions.py` (nuevo, item 2)
Bloque: fichero completo, con el patron de `test_configure_only.py`: docstring, `_SRC =
os.path.dirname(os.path.dirname(os.path.abspath(__file__)))`, `_POWERSHELL =
shutil.which("powershell.exe")`, fixture `scope="module"` con `tmp_path_factory`, `subprocess.run`
con `capture_output=True` y `timeout`.
Verificado: `pytest 8.4.2` y `Python 3.12.10` en esta maquina; no hay `conftest.py` ni
`pytest.ini`, los tests se recogen por ruta; CI no ejecuta pytest.

### `src/tests/test_configure_only.py` (item 6)
Bloque: fixture `configured` L29-71 (`tmp_path_factory`, copia de
`Install/neven-config.template.json`, `subprocess.run` del instalador real con
`-ConfigureOnly -Silent -InstallDir`, `assert proc.returncode == 0`) y los seis tests L74-134
(`test_the_config_stays_utf8_without_bom`, `..._boolean_enabled`, `..._home_is_either_empty...`,
`..._gone_home`, `..._manual_home`, `..._auto_start_engines_is_derived_from_enabled`). Se amplia la
fixture con el SDDL previo de `work` y de `neven-config.json`, y se anaden dos tests.
Test que lo cubre: el propio pytest.
Verificado: hoy da 6 passed segun el informe de revision de `dac6156`; la fixture ya comprueba que
`-ConfigureOnly` no puede tocar la instalacion de produccion, porque trabaja sobre `tmp_path`.

### `src/tests/repo_hygiene_tests.cc` (item 7)
Bloque: anadir dos `TEST_F` al final del fichero (18.467 bytes). Helpers existentes:
`ReadProjectFile(relative_path)` L31-38 (resuelve contra `CMAKE_SOURCE_DIR`, que `src/tests/
CMakeLists.txt` define como `target_compile_definitions(... CMAKE_SOURCE_DIR="${CMAKE_SOURCE_DIR}")`
y apunta a `src/`), `GitListFiles` L82-96, `HasGetIDsOfNamesEntry` L108-126. Tests vecinos del
mismo estilo: `ConfigTemplateDeclaresEnabledForTheThreeEngines` L390,
`RealConfigIsNotInTheRepository` L405, `AddinPackagesTheConfigTemplate` L414.
Test que lo cubre: el propio ctest.
Verificado: `repo_hygiene_tests.cc` ya esta en la lista de fuentes de `rj2xcl_tests`
(`src/tests/CMakeLists.txt` L24), y `gtest_discover_tests(rj2xcl_tests)` registra cada `TEST_F`,
asi que el total pasa de 426 a 428 sin tocar CMake.

### `src/docs/ontologia/neven-core/neven-ontology-p4.yaml` (item 8)
Bloques a cambiar: `install_scripts.fuentes.archivos` L380-390; `permisos_script_desplegado`
L391-405 (descripcion y `como_verificar: 'icacls C:\NEVEN\Install-NEVEN.ps1   # sin (I), Usuarios
solo (RX)'`); `invariantes` L527-566, donde viven `INV-INS-01` a `INV-INS-04` y donde entra
`INV-INS-05`. Bloque vecino que no se toca: `verificacion_sintaxis_nsis` L406-413.
Test que lo cubre: `ctest -R RepoHygiene` y `yaml.safe_load`.
Verificado: el fichero tiene 41.184 bytes; las unicas apariciones de permisos y ACL en las cuatro
ontologias estan en P4 L391-405 y L789.

### `src/SECURITY.md` y `src/Install/README.md` (item 8)
Bloques: en `README.md`, la tabla de contenido L9-15 que lista los `.ps1` del directorio. En
`SECURITY.md`, una seccion nueva con el modelo de permisos y el comando de auditoria.
Verificado: `src/SECURITY.md` existe; la auditoria previa lo cita como el documento que presenta
el sandbox como control principal.

### Comandos de construccion y prueba verificados en esta exploracion
- `cmake 3.31.6-msvc6` en
  `C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin`.
- `Python 3.12.10`, `pytest 8.4.2`.
- `src/Build` no existe en el worktree: hay que configurar antes del primer ctest.
- Linea base registrada en el informe de revision para `dac6156`: ctest 426/426 y
  `test_configure_only.py` 6 passed. No se reejecutaron aqui; la primera ejecucion completa del
  item 10 es la que confirma la cifra.

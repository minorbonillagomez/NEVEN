# Informe: manifiesto único y registro duradero de NEVEN Studio

Rama `fix/studio-manifest-durable` (worktree `F:\ANTIGRAVITY\2026\NEVEN_wt\studio-manifest-durable`). 21-12-2026.
No se escribió el registro real, no se copió ni borró nada en `C:\NEVEN`, no se tocó Excel, Studio ni procesos Control*. El script de reparación solo se ejecutó con `-DryRun` (salida en `dryrun-output.txt`).

## 1. Diseño

| Pieza | Decisión |
|---|---|
| Manifiesto | Uno solo: `src\TaskPane\manifest.xml`. Es `C:\NEVEN\manifest.xml` v3.1.0.0 copiado byte a byte con `[System.IO.File]::Copy` (MD5 `F844165A...`), con una sola normalización: se quitó la línea `<AppDomain>http://localhost:5555</AppDomain>` (4949 a 4899 bytes). Conserva https, `VersionOverrides` (pestaña NEVEN y botón NEVEN Studio) y `AppDomains` https. Se eliminó del repo `src\Addin\catalog\manifest.xml` (3.0.2.0, tercer manifiesto con el mismo Id). Los manifiestos de NEVEN AI (`src\AgentService`, Id `b9c8d7e6-...`, puerto 5556) no se tocaron. |
| Mecanismo | Uno solo: valor (REG_SZ) bajo `HKCU\Software\Microsoft\Office\16.0\WEF\Developer` con nombre = Id del manifiesto (`a1b2c3d4-e5f6-7890-abcd-ef1234567890`) y dato = `<NEVEN home>\manifest.xml`. El valor antiguo `NEVENStudio` se trata como legado y se sustituye. Por usuario, sin administrador, sin UNC ni `C$`. |
| Lógica | Una sola implementación: `src\Install\Repair-NEVENTaskPane.ps1`. La llaman `Install-NEVEN.ps1` (flujo zip), `NEVEN-Setup.nsi` (flujo exe) y ambos desinstaladores, como proceso hijo de `powershell.exe`, igual que `Set-InstallPermissions.ps1`. Los nombres antiguos (`{NEVEN-STUDIO-CATALOG}`, `catalog\`, `manifest-share\`, `taskpane\manifest.xml`) solo aparecen en ese script. |
| Empaquetado | `Build-Setup.ps1` y `Sync-Dist.ps1` copian `src\TaskPane\manifest.xml` a `Dist\manifest.xml` (ya no desde `C:\NEVEN`, que puede tener ediciones a mano) y descartan cualquier `taskpane\manifest.xml` viejo del Dist. El NSI incluye `Dist\manifest.xml` y `Repair-NEVENTaskPane.ps1`. `Check-NSISSyntax.ps1` se ajustó y compila con makensis: `OK`. |
| Desinstalación | Ambos desinstaladores llaman al script con `-Uninstall -Apply`, con la copia de seguridad en `%TEMP%\NEVEN_backup_taskpane_uninstall`. Solo se quita el valor con nombre Id si apunta a `<NEVEN home>\manifest.xml`, más los restos antiguos de NEVEN. |

### Qué hace el script (`-DryRun` por defecto, `-Apply`, `-Uninstall`)

Registra o refresca el valor con nombre = Id. Elimina solo entradas de NEVEN:

- `TrustedCatalogs\{NEVEN-STUDIO-CATALOG}` (no es GUID, lo escribían los instaladores anteriores).
- La subclave `Developer\<Id>` solo si su `Manifest` apunta a `taskpane\`, `catalog\` o `manifest-share\` bajo el directorio de NEVEN. Si apunta a otro sitio, se conserva y se avisa.
- Valores de `Developer` con otro nombre (entre ellos el `NEVENStudio` anterior) cuyo dato sea una copia antigua de NEVEN o el mismo manifiesto canónico con otro nombre.
- Copias antiguas `taskpane\manifest.xml`, `catalog\manifest.xml` y `manifest-share\manifest.xml`, solo si su `<Id>` es el de Studio. `manifest-ai.xml` y cualquier otro Id se conservan; la carpeta se quita solo si queda vacía.

No toca catálogos de la organización, catálogos GUID creados por el usuario (si uno apunta dentro de `C:\NEVEN` solo imprime `[WARN]`), BUKLO ni NEVEN AI.

Con `-Apply` primero exporta `Developer.reg` y `TrustedCatalogs.reg` con `reg export` y copia con verificación SHA-256 cada fichero que va a borrar o reemplazar en `C:\NEVEN_backup_taskpane_<yyyyMMdd-HHmmss>`. Si una copia falla, aborta con código 2 sin cambiar nada.

Verificación posterior (`[OK]`/`[WARN]`, código 1 si falla alguna): el valor existe, el archivo existe, el `<Id>` coincide, todo `SourceLocation` y toda URL empieza por `https://localhost:5555/`, no queda `http://localhost:5555` y hay `VersionOverrides`. Los instaladores registran el resultado en su log y avisan (el NSI con un cuadro de mensaje si no es silencioso).

Códigos de salida: 0 correcto, 1 verificación fallida, 2 error. `-Apply` junto con `-DryRun` sale con 2. El parámetro `-RegistryRoot` permite apuntar a otra ruta de registro; todos los accesos pasan por funciones `Reg-*` que los tests sustituyen por un almacén en memoria.

## 2. Formato del valor `WEF\Developer` (verificado, con límites)

**Lo que dice Microsoft**

- "Uninstall add-ins under development" (https://learn.microsoft.com/en-us/office/dev/add-ins/testing/uninstall-add-in), sección *Remove the local registration*: en `HKCU\Software\Microsoft\Office\16.0\WEF\Developer` "the **Data** value for each entry is the path to the add-in's manifest. The **Name** value varies depending on which version of which tool was used... If Visual Studio was used, the name is typically also the path to the manifest. For other tools, the name is typically the add-in's ID. When an Office application launches, it reloads all add-ins listed in this key". Además: "Expand the Developer node... Look for a subkey whose name is the same ghost add-in's ID. If it is there, delete it". Conclusión: Office lee el dato (ruta del manifiesto); el nombre del valor es libre.
- Código de la herramienta oficial `office-addin-dev-settings` (https://raw.githubusercontent.com/OfficeDev/Office-Addin-Scripts/master/packages/office-addin-dev-settings/src/dev-settings-windows.ts): `registerAddIn` escribe `addStringValue(HKCU\SOFTWARE\Microsoft\Office\16.0\Wef\Developer, manifest.id, manifestPath)`, es decir, valor con nombre = Id del complemento y dato = ruta; antes se usaba la ruta como nombre (`deleteValue(key, manifestPath) // in case the manifest path was previously used as the key`). Las subclaves `Developer\<Id>` las usa para ajustes de depuración (`UseDirectDebugger`, `UseLiveReload`, `SourceBundle*`...), no para registrar el manifiesto.
- Catálogo de carpeta compartida (https://learn.microsoft.com/en-us/office/dev/add-ins/testing/create-a-network-shared-folder-catalog-for-task-pane-and-content-add-ins): las claves `TrustedCatalogs\{GUID}` llevan `Id` igual al GUID, `Url` UNC y `Flags`. `{NEVEN-STUDIO-CATALOG}` no cumple (no es GUID, no escribía `Id`).

**Lo medido en esta máquina (solo lectura, 21-12-2026)**

| Clave | Contenido | Última escritura |
|---|---|---|
| `...\WEF\Developer` | valor `NEVENStudio` [REG_SZ] = `C:\NEVEN\manifest.xml` | 03-09-2026 |
| `...\WEF\Developer\a1b2c3d4-...` | `Manifest` = `file:///C:/NEVEN/taskpane/manifest.xml`, `Status` = 1 (DWORD) | 27-07-2026 |
| `...\WEF\TrustedCatalogs\{D062EE4B-...}` y `{D895C21F-...}` | `Id`, `Url` UNC a `C$\NEVEN\...`, `Flags` | 21-10-2026 |

Se leyó la fecha de última escritura con `RegQueryInfoKey` (ver `dryrun-output.txt`, sección A, para los valores). La subclave `<Id>` es anterior en dos meses al valor `NEVENStudio` y a los manifiestos actuales, y apunta a un manifiesto distinto del que apunta el valor. Excel se abrió muchas veces desde entonces sin reescribirla. Por tanto no la crea ni la actualiza el arranque de Office a partir del valor, y ningún instalador de NEVEN la escribe. Es un resto de una prueba anterior.

**Decisión sobre el nombre (revisión 2).** Nombre del valor = Id del manifiesto, fijado en el script (`$script:ValueName`). Motivos: es el formato que escribe `office-addin-dev-settings` (Microsoft), y el nombre `NEVENStudio` ya existe en esta máquina, que es justo donde el botón NEVEN Studio no aparecía; repetirlo reproduciría el estado que falla. La documentación de Microsoft dice que Office usa el dato y que el nombre "varía", así que ambos formatos son compatibles en teoría, pero solo el del Id está respaldado por la herramienta oficial. Un valor `NEVENStudio` que apunta a un manifiesto de NEVEN se elimina en la reparación (queda en la copia `Developer.reg`). Uno que apunta a otro sitio no se toca. **Tampoco se ha probado en esta máquina que Office cargue el complemento solo con el valor con nombre Id**: la prueba manual de la sección 4 lo decide.
**Tampoco está probado** si Office crea la subclave `Developer\<Id>` por sí mismo. Por eso el script no la crea y solo la borra cuando apunta a una copia antigua de NEVEN.

## 3. Verificación ejecutada

| Comprobación | Resultado |
|---|---|
| `python -m pytest tests/test_studio_manifest_durable.py tests/test_repair_neventtaskpane.py tests/test_configure_only.py tests/test_b08_single_http_server.py tests/test_visor_taskpane.py tests/test_install_permissions.py -q` (desde `src\`, Python 3.12) | 75 passed |
| `Check-NSISSyntax.ps1` (makensis real) | `OK: makensis compilo NEVEN-Setup.nsi completo (codigo 0)` |
| Análisis sintáctico de `Install-NEVEN.ps1`, `Uninstall-NEVEN.ps1`, `Build-Setup.ps1`, `Sync-Dist.ps1`, `Check-NSISSyntax.ps1`, `Repair-NEVENTaskPane.ps1` | 0 errores |
| `Repair-NEVENTaskPane.ps1 -DryRun` en esta máquina | `dryrun-output.txt` |
| `ctest` | No se ejecutó: no se tocó C++ y el worktree no tiene directorio de build. `repo_hygiene_tests.cc` (líneas 424-470) exige `Set-InstallPermissions.ps1` en el NSI y al menos 3 `Pop $0` cada uno seguido de `StrCmp $0`; `test_nsi_ships_the_manifest_and_registers_through_the_repair_script` comprueba lo mismo sobre el NSI nuevo. Pendiente: confirmar 527/527 en un build real antes de integrar. |

Los tests de comportamiento (16) usan un almacén de registro en memoria y un `InstallDir` temporal. Cubren: DryRun sin cambios, aplicación con limpieza de legado y conservación de BUKLO, catálogos GUID y `manifest-ai.xml`, copias de seguridad, idempotencia, instalación limpia, reemplazo con `-ManifestSource`, subclave `<Id>` que apunta a otro sitio, desinstalación selectiva, cinco casos de verificación fallida (manifiesto ausente, `http` en AppDomain, `http` en SourceLocation, sin `VersionOverrides`, Id incorrecto), fallo de copia de seguridad y `-Apply` con `-DryRun`. Los de repositorio fallan si hay más de un manifiesto con el Id de Studio, si algún origen usa `http://localhost:5555`, si falta `VersionOverrides`, o si un instalador nombra de nuevo el catálogo, `manifest-share`, `catalog\manifest.xml` o `TaskPane\manifest.xml`.

### Resultado del DryRun en esta máquina

Con `-ManifestSource` del repo, el plan es: reemplazar `C:\NEVEN\manifest.xml` (la copia de 27-11 trae el AppDomain `http`), borrar la subclave `Developer\a1b2c3d4-...` (apunta a `taskpane\manifest.xml`), borrar `taskpane\manifest.xml`, `catalog\manifest.xml` y `manifest-share\manifest.xml`. El valor `NEVENStudio` se sustituye por el valor con nombre Id (`[SETVALUE]` y `[REMOVEVALUE]`) y la verificación en seco avisa de que el valor con nombre Id aún no existe. Se conservan `BUKLO`, `catalog\manifest-ai.xml` y los dos catálogos GUID, que solo producen `[WARN]` porque apuntan dentro de `C:\NEVEN`: tras la reparación quedarán apuntando a carpetas sin manifiesto Studio (`manifest-share` desaparece) y conviene quitarlos en Excel > Centro de confianza > Catálogos de complementos de confianza. Sin `-ManifestSource` el plan es el mismo salvo el reemplazo, y la verificación avisa de que el manifiesto instalado aún contiene `http://localhost:5555`.

## 4. Pasos de prueba manual para el autor

Nada de esto se ejecutó aquí.

**A. Reparar esta máquina (con Excel cerrado)**

1. Cerrar Excel. En el Administrador de tareas no debe quedar `EXCEL.EXE`. Studio puede seguir arriba.
2. Mostrar el plan, sin cambios:
   `powershell -NoProfile -File F:\ANTIGRAVITY\2026\NEVEN_wt\studio-manifest-durable\src\Install\Repair-NEVENTaskPane.ps1 -DryRun -ManifestSource F:\ANTIGRAVITY\2026\NEVEN_wt\studio-manifest-durable\src\TaskPane\manifest.xml`
   Debe coincidir con `dryrun-output.txt`, sección C.
3. Aplicar: el mismo comando con `-Apply` en lugar de `-DryRun`. Debe imprimir las rutas de copia de seguridad en `C:\NEVEN_backup_taskpane_<fecha>` y terminar con `[OK]` en las seis comprobaciones (código 0).
4. Abrir Excel y comprobar que `Insertar > Complementos` lista NEVEN Studio y que aparece la pestaña NEVEN con el botón NEVEN Studio. Pulsar el botón de la cinta NEVEN Studio (COM) y comprobar que se abre el panel.
5. Cerrar Excel por completo y repetir el paso 4 dos veces más: tres arranques consecutivos con el complemento listado y el panel abriendo.
6. Si no aparece en ninguno: no editar el registro a mano. Guardar `Developer.reg` y la salida de `-DryRun` y avisar, porque el mecanismo queda sin validar.
7. Opcional: quitar los dos catálogos GUID de Excel > Centro de confianza > Catálogos de complementos de confianza (ahora apuntan dentro de `C:\NEVEN` y ya no sirven).
8. Deshacer si hace falta: doble clic en `Developer.reg` y `TrustedCatalogs.reg` de la carpeta de copia, y copiar de vuelta los ficheros de `files\`.

**B. Instalación limpia (pendiente: no hay perfil nuevo ni VM en esta máquina)**

1. En una VM o un perfil de Windows nuevo con Office instalado, sin `C:\NEVEN`: construir con `Build-Setup.ps1` (zip) y `makensis` (exe), e instalar.
2. Comprobar que existen `C:\NEVEN\manifest.xml` y `C:\NEVEN\Repair-NEVENTaskPane.ps1`, que `WEF\Developer` tiene un valor con nombre `a1b2c3d4-e5f6-7890-abcd-ef1234567890` (dato `C:\NEVEN\manifest.xml`), sin valor `NEVENStudio`, y que no existen `TrustedCatalogs\{NEVEN-STUDIO-CATALOG}`, `catalog\` ni `manifest-share\`.
3. Abrir Excel tres veces seguidas y comprobar el complemento y el botón del panel. Probar con un usuario sin derechos de administrador si el instalador lo permite (el registro es HKCU; el instalador elevado escribe en el HKCU del usuario que elevó).
4. Desinstalar y comprobar que desaparece el valor con nombre Id y que no se tocan catálogos de la organización ni BUKLO.

## 5. Pendientes y límites

- Copiar la ontología actualizada a `C:\NEVEN\docs\ontologia\` (el rol lo prohibía): `src\docs\ontologia\neven-core\neven-ontology-p4.yaml`, invariante `INV-INS-06`.
- `CHAT.md` no se escribió (solo lectura). El autor debe anotar el cambio.
- `ctest` 527/527 sin confirmar (ver sección 3).
- Un instalador elevado con credenciales de otro usuario registra el complemento en el HKCU de esa cuenta. Es una limitación del mecanismo por usuario; el comando de reparación sirve para el usuario real.
- El `-Apply` desde `Install-NEVEN.ps1` convertido a `.exe` con ps2exe copia `Repair-NEVENTaskPane.ps1` desde `$PSScriptRoot`. Si no lo encuentra, avisa y deja el comando de reparación en el log; no aborta.

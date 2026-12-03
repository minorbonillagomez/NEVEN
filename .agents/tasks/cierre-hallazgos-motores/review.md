# Cierre de los ocho hallazgos de motores opcionales y arreglo del test de higiene

La rama cierra los ocho hallazgos no bloqueantes que dejo la revision de `8e34a27` y
arregla el falso positivo de `DeadCode_PycacheDirectory_DoesNotExist`. El hallazgo
principal queda resuelto por los dos extremos: `start_studio.languages_from_engine_config`
ya no deja que `preferences.auto_start_engines` habilite nada, solo recorta la lista de
motores con `enabled`, y `Update-NEVENConfig` reescribe esa lista desde el `enabled` ya
persistido en la misma pasada, igual que hace el POST de `/api/engines/config`. El
hallazgo 6 se invierte con una medicion real de la ACL: `-ConfigureOnly` no necesitaba
elevacion, pero el `Install-NEVEN.ps1` desplegado en `$INSTDIR` era modificable por
cualquier usuario autenticado, asi que el `.nsi` le quita la herencia con `icacls`. El
test de higiene pasa a preguntarle al indice de git en vez de al disco, que es lo que el
requisito 13.2 dice literalmente ("el repositorio SHALL no contener el directorio
startup/__pycache__/").

**Watch for:** el `icacls` que endurece el script desplegado hace `Pop $0` y solo lo
imprime, sin comprobarlo, asi que un fallo del endurecimiento pasa callado (confirmado).
El resto de `$INSTDIR` sigue heredando `Authenticated Users:(M)` y ahi viven ficheros que
NEVEN ejecuta (`startup\*.py`, `functions\*.R`, `TaskPane\*`), cosa que el texto nuevo de
P4 no menciona (confirmado, preexistente). Hay un tercer escritor de
`preferences.auto_start_engines` que ni la tabla de `MOTORES_OPCIONALES.md` ni P2
reconocen: `ConfigManager.Preferences` lo trae con valor por defecto `["python"]` y
`mgr.save()` lo escribe sobre `C:\NEVEN\neven-config.json` (confirmado el mecanismo,
probable el impacto).

**Verdict**: APPROVED

## High-level view

La precedencia quedo donde la politica del producto la pone. `enabled` es ahora la
decision y `auto_start_engines` solo puede quitar motores de la lista que arranca Studio,
nunca anadirlos, con los dos escritores de `enabled` refrescandola. La capa que sigue
ganando sobre `enabled` es `Standalone.languages`, que era un hallazgo aceptado de la
pasada anterior y sigue documentado como tal.

El contrato de `home` cambia de dueno de forma deliberada: un valor escrito a mano
sobrevive mientras su directorio exista, y el instalador solo lo vacia cuando el
directorio desaparecio o cuando apunta a la instalacion que la deteccion acaba de
rechazar por version. El efecto secundario es que un override manual a una version
inadecuada que la deteccion no inspecciona entra con prioridad 1000 sin que nadie
revalide la version, que es el precio del hallazgo 2.

El endurecimiento de la DACL cubre el fichero que el instalador invita a ejecutar, no el
resto del arbol instalado. La medicion que lo motiva (`Authenticated Users:(I)(M)`
heredado de `C:\`) aplica igual a los `.py` y `.R` que NEVEN ejecuta por su cuenta, y eso
queda fuera tanto del cambio como del texto de P4.

El test de higiene sigue distinguiendo lo que importa, un `.pyc` versionado de un `.pyc`
local, y ahora se salta cuando no puede preguntarle a git.

La cobertura nueva no es toda igual de automatica. El test del Ribbon es un ctest y corre
en CI; `test_configure_only.py` lo recoge cualquier `pytest src/tests`, aunque el workflow
de GitHub no ejecuta pytest en ningun momento; y `Check-NSISSyntax.ps1` no lo invoca nada,
ni CMake, ni `Build-Installers.ps1`, ni CI, asi que para el `.nsi` lo que hay es una
herramienta, no una comprobacion que se dispare sola.

El hallazgo 7 se cierra por la via documental, que la revision aceptaba, y la nota 1 nueva
clasifica bien las dos familias. La razon que da para no registrar stubs no responde a la
variante que la revision proponia.

La politica del producto se respeta y las invariantes tocadas se tratan por el camino
correcto: ninguna linea agregada descarga, instala ni empaqueta un motor, e
`INV-RIBBON-01` conserva su enunciado y solo cambia su `como_verificar`.

<details>
<summary>Issues (10)</summary>

1. **`icacls` sin comprobar su codigo de salida** (confirmado): `NEVEN-Setup.nsi` L114-116
   hace `Pop $0` y lo manda a `DetailPrint`, sin `StrCmp`. Si el endurecimiento falla, el
   script desplegado queda escribible y nadie se entera. Comprobar `$0` como ya se hace
   con el bloque de deteccion (L208-211).
2. **El resto de `$INSTDIR` sigue modificable por cualquier usuario autenticado**
   (confirmado, preexistente): la misma herencia que motiva el hallazgo 6 cubre
   `startup\*.py`, `functions\*.R` y `TaskPane\*`, que NEVEN ejecuta sin que el usuario los
   invoque. Endurecer tambien esos arboles o declarar la exposicion residual en
   `P4 install_scripts.permisos_script_desplegado`.
3. **Tercer escritor de `preferences.auto_start_engines`** (confirmado el mecanismo,
   probable el impacto): `config_manager.py` L130 define el campo con default
   `["python"]`, `load()` solo lo sobrescribe si la clave existe y `save()` lo persiste en
   `C:\NEVEN\neven-config.json` desde los endpoints de perfiles de IA. Sobre un config sin
   seccion `preferences` eso recorta Studio a Python con R habilitado. Derivarlo del
   `enabled` tambien ahi, u omitir la clave si nadie la toco, y corregir la tabla de
   `MOTORES_OPCIONALES.md` L28 y P2, que hablan de dos escritores.
4. **`ENGINE_INFO_UNREACHABLE` arranca en `true`** (confirmado): `taskpane.js` L1162 lo
   inicializa en `true` y solo lo baja tras una lectura con exito, asi que un Run Script
   lanzado antes de que resuelva el primer `fetch` dice que el servidor no responde y
   manda reiniciarlo. Usar un tercer estado para "todavia no leido".
5. **`home` manual sin validacion de version** (confirmado): conservar el override
   mientras su directorio exista deja pasar una instalacion por debajo del minimo si
   `Find-R`/`Find-Julia`/`Find-Python` no la inspeccionan, y `LanguageService` no revalida
   despues de `GetBestVersion`. Validar la version del override o avisar al usuario.
6. **`Check-NSISSyntax.ps1` no lo invoca nada** (confirmado): no aparece en CMake, ni en
   `Build-Installers.ps1`, ni en `.github/workflows/build-and-test.yml`. Llamarlo desde el
   paso de empaquetado para que el `.nsi` se compile cada vez que se construye el
   instalador.
7. **El pytest completo no llega a 0 fallos** (confirmado la cifra, probable la
   preexistencia): `dac6156` registra 95 passed y 2 failed en `test_datalab_handler.py`,
   mas un error de coleccion en `test_package_manager_service.py`. Ninguno de esos
   ficheros ni `datalab_handler.py` los toca la rama, y CI no ejecuta pytest, asi que no
   hay linea base registrada. Medir esos dos fallos sobre `master` y abrirles tarea propia.
8. **`MOTORES_OPCIONALES.md` dice 425/425 y la suite tiene 426** (confirmado): la linea
   175 quedo con la cifra anterior al test del Ribbon que anade el mismo commit, cuyo
   mensaje registra 426/426. Corregir el numero.
9. **Mapeo motor a identificador duplicado en el instalador** (confirmado, menor): el
   bloque nuevo de `Update-NEVENConfig` lleva su propia lista
   `@{R,r},{Julia,julia},{Python,python}` al lado de la que ya construye
   `Get-EngineStatus`. Un cuarto motor habria que anadirlo en los dos sitios. Derivar el
   identificador de los objetos de estado.
10. **La razon para no registrar stubs no responde a lo que se proponia** (confirmado,
    menor): la nota 1 argumenta que `INV-CORE-01` prohibe registrar fuera de `xlAutoOpen`,
    pero la variante de la revision era justamente un stub registrado dentro de
    `xlAutoOpen` y fuera de `GetServices()`, que no desplazaria las claves de
    `BCALL`/`BEXEC`. El hallazgo 7 queda cerrado por la via documental; corregir el
    argumento solo importa si se retoma la idea de los stubs.

</details>

<details>
<summary>Details</summary>

## Las capas que deciden que motor arranca

El orden que aplica `resolve_languages` sigue teniendo cuatro entradas, pero la tercera ya
no es una decision paralela:

```
--languages (CLI)  ->  Standalone.languages  ->  enabled recortado por auto_start_engines
                            (manual)              (instalador, POST)      (recorte)
```

`languages_from_engine_config` construye primero la lista de `enabled` y solo despues, si
`preferences.auto_start_engines` es una lista, devuelve la interseccion. Si la clave falta
o no es una lista no recorta nada, de modo que el fallo cae del lado de `enabled`. Los
tres casos nuevos de `test_engine_availability.py` cubren la lista que nombra un motor
desactivado, la que nombra un motor sin seccion y la que no nombra ningun motor habilitado.

Por el lado del instalador, la lista se escribe despues del bucle que fija `enabled`, asi
que la deriva del valor ya persistido, incluido el `enabled: false` que el modo
actualizacion preserva. Los dos puntos donde esto podia romperse en silencio no lo hacen:
`ConvertTo-Json -Depth 10` serializa un array de un elemento o vacio como `["r"]` y `[]`,
no como escalar (verificado en PowerShell 5.1.26100), y el bloque nuevo vive en el mismo
`try` que ya fallaria antes al patchear `$config.NEVEN.functionsDirectory`.

Lo que falta es el tercer escritor. `ControlPython/startup/config_manager.py` define

```python
auto_start_engines: List[str] = field(default_factory=lambda: ["python"])
```

y en `load()` solo reemplaza `self.preferences` cuando el fichero trae la clave
`preferences`. `save()` escribe el objeto completo, incluido `"preferences":
self.preferences.to_dict()`, sobre `DEFAULT_CONFIG_PATH = C:\NEVEN\neven-config.json`, y
`mgr.save()` se invoca desde varios endpoints del servidor (L1494, L1523, L1539, L1555,
L1626, L1655, L1671). El camino concreto: una instalacion cuyo bloque de deteccion fallo
se queda con la plantilla, que no trae `preferences`; el usuario guarda un perfil de IA; y
Studio pasa a arrancar solo Python aunque R siga con `enabled: true`. El resultado es el
mismo que antes de esta rama, porque la lista ganaba de todas formas, asi que no es una
regresion. Lo que es nuevo es la afirmacion de la tabla y de P2 de que los dos escritores
de `enabled` son los unicos que escriben esa lista.

## Quien manda sobre `home`

`Get-EngineStatus` separa ahora `Path` de `RejectedPath`: publica `Path` solo cuando el
motor es `Available`, y deja en `RejectedPath` la instalacion encontrada pero rechazada
por version. `Update-NEVENConfig` usa esa segunda propiedad para vaciar un `home` que
apunte precisamente a lo que la deteccion rechazo, y conserva el resto mientras
`Test-Path -PathType Container` lo encuentre.

Queda una asimetria. La comparacion por igualdad de rutas solo protege del caso que la
deteccion vio. Un R 3.6 instalado donde `Find-R` no mira sigue sobreviviendo en `home`
como override de prioridad 1000, y `language_service.cc` acepta cualquier `home_path` no
vacio sin volver a comprobar la version. Es el precio del hallazgo 2, que pedia
exactamente esto, pero el chequeo de version del instalador deja de ser una garantia de
extremo a extremo.

El `Path` que ya no se publica no lo necesita nadie mas: `Show-EngineSummary` filtra por
`Available`, y las lineas que imprimen la ruta de un motor inadecuado (L414-417, L445-448,
L476-479) leen el objeto de `Find-*`.

## El test de higiene y el requisito 13.2

El cambio sustituye una comprobacion de existencia en disco por una consulta a
`git ls-files` sobre `CMAKE_SOURCE_DIR`, con un control positivo (`CMakeLists.txt`) que
provoca `GTEST_SKIP` si git no esta o el arbol no es un checkout. Eso lo alinea con el
texto del requisito, que habla del repositorio y no del disco
(`.kiro/specs/security-remediation/requirements.md` L194), y con el `.gitignore`, que
excluye `__pycache__/` y `*.pyc` por el requisito 4 de la misma spec. El test no se vuelve
vacuo: el pathspec `*.pyc` de git casa recursivamente, y el control que describe `6e16cdd`
(pasa con un `.pyc` local, falla con `git add -f` del mismo fichero) prueba las dos
direcciones.

Dos limites. El pathspec se ancla en `src/`, de modo que un `.pyc` versionado fuera de ese
subarbol no lo ve nadie. Y sin git en el PATH el test se convierte en un skip, que no es
lo mismo que una comprobacion que corrio.

## Lo que la cobertura nueva alcanza

`test_configure_only.py` ejecuta el instalador real, asi que lo primero que revise es si
puede tocar la instalacion de produccion. No puede: el modo `-ConfigureOnly` lee y escribe
`Join-Path $InstallDir 'neven-config.json'`, redirige el log solo si existe
`$InstallDir\install.log`, y sale antes de cualquier despliegue, registro o instalacion de
paquetes.

El test del Ribbon extrae cada `onAction`/`getPressed` del XML y exige las tres patas. La
pata del enum se comprueba por subcadena, que por si sola admitiria un nombre que sea
prefijo de otro, pero las otras dos piden `L"nombre"` exacto y `case DispIds::nombre:`.

Donde el cierre del hallazgo 8 es mas flojo es en el `.nsi`. `Check-NSISSyntax.ps1` hace lo
que promete, compilar el script completo contra un `Dist/` de relleno, pero nadie lo llama:
no esta en CMake, ni en `Build-Installers.ps1`, ni en el workflow de CI, que se limita a
configurar, construir y correr `ctest`. Mientras siga asi, el bloque de `icacls` y el de
deteccion vuelven a quedar sin comprobar en cuanto alguien edite el `.nsi` sin recordar el
comando.

## Verificacion leida de los commits

No reejecute las suites. La evidencia registrada es consistente con el diff y con lo que
exigia la tarea:

- `6e16cdd` reporta `ctest -R RepoHygiene` 17/17 y los dos controles del test nuevo.
- `dac6156` reporta `ctest --output-on-failure -C Release --timeout 120` 426/426 ejecutado
  despues de pytest y con cinco `__pycache__` en el arbol, que es exactamente el defecto
  que el orquestador habia reproducido (424/425). Los 426 cuadran: 425 anteriores mas
  `RibbonCallbacksAreWiredInTheThreePlaces`.
- `1c00254` reporta `test_engine_availability.py` 50 passed (47 mas los 3 nuevos) y dos
  ejecuciones de `-ConfigureOnly`, una real y otra con la deteccion stubbeada, que cubren
  las tres ramas nuevas de `home`.
- `dac6156` reporta `Check-NSISSyntax.ps1` exit 0 con el bloque de `icacls` dentro, y
  `test_configure_only.py` 6 passed.

La cifra que no cuadra con la tarea es la del pytest completo: 2 failed y un error de
coleccion. `src/tests/test_datalab_handler.py`, `src/tests/test_package_manager_service.py`
y `src/TaskPane/datalab_handler.py` no aparecen en `git diff master...HEAD --name-only`,
asi que no son regresion de esta rama, pero el "0 fallos" que pedia la verificacion no se
alcanza y no hay una medicion de `master` que lo respalde.

## Politica, restricciones e invariantes

Ninguna linea agregada contiene `Invoke-WebRequest`, `Start-BitsTransfer`, `curl`, `wget`,
`winget`, `choco`, `msiexec`, `ExecWait`, `pip install` ni `install.packages`: la rama
sigue informando y enlazando, sin instalar motores. El aviso del servidor caido no
disfraza el problema de motor ausente ni remite a una pantalla que no cargaria.

No hay ficheros `.R` en el diff, asi que la regla de ASCII sin BOM y llaves balanceadas no
entra en juego; el unico encoding en juego es el del config, que `test_configure_only.py`
vigila contra el BOM por `INV-INS-04`. Los dos YAML modificados usan comillas simples para
las rutas de Windows y el commit registra su `yaml.safe_load`. `INV-RIBBON-01` conserva su
enunciado y solo gana un `como_verificar` ejecutable. El arbol del worktree esta limpio y
la rama `cierre-hallazgos-motores` no se ha empujado ni fusionado.

</details>

<details>
<summary>Ficheros tocados</summary>

| Fichero | Que cambio |
|---|---|
| `src/TaskPane/start_studio.py` | `auto_start_engines` pasa de ganar sobre `enabled` a recortarlo |
| `src/Install/Install-NEVEN.ps1` | `Path` solo para motores adecuados, `RejectedPath` nuevo, `home` manual conservado, `auto_start_engines` reescrito desde `enabled` |
| `src/Install/NEVEN-Setup.nsi` | `icacls` sobre el `Install-NEVEN.ps1` desplegado; el aviso menciona la elevacion solo para carpetas protegidas |
| `src/Install/Check-NSISSyntax.ps1` | Nuevo: compila el `.nsi` completo contra un `Dist/` de relleno |
| `src/TaskPane/taskpane.js` | `ENGINE_INFO_UNREACHABLE` separa servidor caido de motor ausente; el selector anota `(desactivado)` |
| `src/tests/repo_hygiene_tests.cc` | El test de `__pycache__` consulta `git ls-files`; test nuevo del cableado del Ribbon |
| `src/tests/test_configure_only.py` | Nuevo: contrato de `-ConfigureOnly` sobre una copia de la plantilla |
| `src/tests/test_engine_availability.py` | Tres casos del recorte de `auto_start_engines` |
| `src/docs/MOTORES_OPCIONALES.md` | Nota 1 de las familias de funciones, precedencia nueva, tabla de cierre de los ocho hallazgos |
| `src/docs/ontologia/neven-core/neven-ontology-p1.yaml` | `como_verificar` de `INV-RIBBON-01` apunta al test |
| `src/docs/ontologia/neven-core/neven-ontology-p2.yaml` | Los dos escritores de `enabled` derivan `auto_start_engines` |
| `src/docs/ontologia/neven-core/neven-ontology-p4.yaml` | Permisos del script desplegado, comprobador del `.nsi`, contrato de `home` |

Diff completo: `git -C f:\ANTIGRAVITY\2026\NEVEN\.worktrees\cierre-hallazgos-motores diff master...HEAD`

</details>

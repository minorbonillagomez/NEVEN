# Cómo usar el SKILL neven-crear-funcion con tu propio agente de IA

Esta guía es para ti, no para el agente. Explica cómo agregar el SKILL a un agente de IA que tú ya usas (por ejemplo Claude, Kiro u otro que soporte el formato Agent Skills) para que te ayude a crear funciones nuevas de Excel en NEVEN.

## Qué hace el SKILL

Le describes en español qué quieres calcular y el agente produce dos archivos nuevos para NEVEN: el código de la función (`usr_<Nombre>.R`, `.jl` o `.py`) y su sidecar JSON (`UC_<Nombre>_<Motor>.json`). Antes de escribir código revisa qué librerías necesita el cálculo y si están instaladas. Después prueba la función contra un valor de referencia que tú apruebas y la verifica con el lint y el simulador de registro de NEVEN. Al terminar, la función se llama desde Excel como `=R.Nombre(...)`, `=J.Nombre(...)` o `=P.Nombre(...)`.

NEVEN Studio ya no incluye el asistente "Crear función NEVEN" en la pestaña Data IA (está congelado por defecto). El SKILL es el camino para crear funciones, y lo ejecuta el agente que tú elijas.

## Dónde está el SKILL

El instalador de NEVEN lo copia en la carpeta de NEVEN:

```
C:\NEVEN\skills\neven-crear-funcion\
```

Si instalaste NEVEN en otra carpeta, es `<carpeta de NEVEN>\skills\neven-crear-funcion`. La carpeta contiene `SKILL.md` (las instrucciones del agente), `references\`, `assets\` y `scripts\`. Copia o referencia la carpeta completa, no solo `SKILL.md`.

Nota: en `C:\NEVEN\skills` también se instalan otros 5 skills que usan el Profesor de Economía y el Excel Consultant de Studio (`citation-verification`, `econometria`, `excel-consultant`, `statistical-analysis` y `unslop-academic`). No son para editar ni para agregar a tu agente.

## Requisitos

- NEVEN instalado en la misma máquina donde corre tu agente. El agente lee el estado real de tu instalación (carpeta `functions`, motores detectados) y escribe archivos en tu equipo.
- Python 3.8 o superior para los dos scripts del SKILL, `verificar_funcion.py` y `evaluar_entorno.py`. Usan solo la biblioteca estándar y corren en tu equipo, no envían nada a la red.
- El motor de la función que quieras crear: R 4.6.1 o Julia 1.12.6 según el caso. Para funciones en Python basta el Python de NEVEN. Si falta un motor, el agente te lo dice y se detiene.
- Un agente que pueda ejecutar comandos locales y escribir archivos en una carpeta tuya. El agente que usas sigue sus propias reglas de privacidad: el texto de tu pedido y el código que se escribe pasan por el servicio de IA que ese agente utilice.

## Cómo agregarlo a tu agente

Un agente compatible con Agent Skills (https://agentskills.io/specification) detecta un SKILL por su carpeta. El SKILL cumple ese formato: `SKILL.md` con los campos `name` y `description` en el encabezado, y las carpetas `references\`, `assets\` y `scripts\`. Lo habitual es copiar la carpeta completa al directorio de skills del agente, de usuario (vale para todos tus proyectos) o de proyecto:

| Agente | Directorio de usuario | Directorio de proyecto |
|--------|----------------------|------------------------|
| Claude Code | `%USERPROFILE%\.claude\skills\` | `.claude\skills\` |
| Kiro | `%USERPROFILE%\.kiro\skills\` | `.kiro\skills\` |
| Otro agente | el que indique su documentación | el que indique su documentación |

Ejemplo en PowerShell (usuario de Claude Code):

```powershell
Copy-Item -Recurse 'C:\NEVEN\skills\neven-crear-funcion' "$env:USERPROFILE\.claude\skills\neven-crear-funcion"
```

Revisa la documentación de tu agente: las rutas pueden cambiar entre versiones, y algunos agentes piden reiniciar la sesión o recargar los skills. Para comprobar que quedó cargado, pídele al agente "crea una función para NEVEN" y confirma que sigue el flujo del SKILL (pregunta qué quieres calcular, propone un nombre y evalúa librerías).

Si tu agente solo acepta instrucciones en texto, pega el contenido de `SKILL.md` como instrucciones y dale acceso de lectura a la carpeta del SKILL para que encuentre `references\` y `scripts\`.

## Reglas que el SKILL cumple (y que puedes exigirle)

- **Solo crea archivos propios, con prefijo `usr_`.** Nunca modifica NEVEN ni archivos de `C:\NEVEN\functions` que ya existan, y no reemplaza ningún archivo.
- **Tú apruebas cada paso.** Pide tu aprobación sobre la descripción de la función, el nombre, las librerías, el código y la prueba. Nunca da un paso por aprobado.
- **Nunca instala paquetes de Julia.** Si la función necesita un paquete de Julia que falta, el agente te dice el comando que debes ejecutar tú. Los paquetes de R y Python solo se instalan con tu confirmación explícita, desde CRAN o PyPI.
- **Solo ASCII, sin tildes.** Los archivos de la función y su sidecar no llevan tildes ni caracteres no ASCII, y la ñ se escribe `nh` en los nombres y textos (por ejemplo `Estimacion`, `anho`). Las tildes de la ayuda en Excel las muestra NEVEN a partir de su propia ortografía.
- **Los archivos van a `C:\NEVEN\functions` solo después de que lo apruebes.** Mientras tanto viven en una carpeta de trabajo, `%USERPROFILE%\NEVEN-funciones\<Nombre>\`. Al aprobar, el agente copia únicamente los dos archivos de la función nueva.
- **No lee tus credenciales.** No abre `neven-config.json` ni variables de entorno con claves.

## Después de crear la función

1. Revisa los dos archivos que el agente dejó en `C:\NEVEN\functions` (o cópialos tú mismo desde la carpeta de trabajo).
2. Reinicia Excel para que NEVEN registre la función nueva.
3. Prueba la fórmula en una celda con el ejemplo numérico que acordaste con el agente.

Si algo sale mal, borra los dos archivos `usr_<Nombre>.*` y `UC_<Nombre>_*.json` de `C:\NEVEN\functions` y reinicia Excel. El SKILL no toca nada más.

## Volver a activar el asistente de Studio

El asistente integrado sigue en el código y se enciende con la clave `TaskPane.creadorFunciones` de `C:\NEVEN\neven-config.json`. Con `true` y después de reiniciar Studio reaparece el panel "Crear función NEVEN". Con `false` (valor por defecto) no aparece.

```json
"TaskPane": {
  "creadorFunciones": true
}
```

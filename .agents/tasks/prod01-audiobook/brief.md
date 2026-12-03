Tarea para el proyecto NEVEN (add-in XLL de C++17 para Excel que integra R, Julia y Python; tesis de maestria de Minor Bonilla Gomez, UCR). Repositorio: f:\ANTIGRAVITY\2026\NEVEN, rama master en be74bd3 (pusheada). Produccion: C:\NEVEN\, que ejecuta master hasta be74bd3 y funciona entero (verificado por el usuario en Excel).

OBJETIVO: cerrar PROD-01, el ultimo hallazgo CRITICO de la auditoria, que corresponde al item A-02 del plan de trabajo ("puerto y bind del servidor de audiolibros", estimado en 2-3 jornadas). Sintoma visible para el usuario: la pestana Audiolibros de NEVEN Studio muestra "Servidor no disponible".

PUNTO DE PARTIDA, leerlo antes de planificar (el orquestador no lo ha leido en detalle):
- f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\auditoria-neven\informe-auditoria.md: fila PROD-01 (linea ~269) y la fila SEC-16 de la tabla de seguridad (linea ~631). Segun el informe, PROD-01 dice: tres servicios reclaman el puerto 5556; _handle_audiobook_start da por vivo el servidor con un connect_ex a ciegas y el error de bind se pierde; y es la causa de que el arreglo de la descarga de audiolibros (commit 9eba8b1) nunca se pudiera probar. SEC-16 dice que el servidor de audiolibros escucha en 0.0.0.0 con CORS * y sin autenticacion, con endpoints de subida, generacion y configuracion de clave de terceros (src\Audiobook\neven_audiobook_server.py:38-45, 376-382; src\Audiobook\api\routes.py).
- f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\auditoria-neven\plan-de-trabajo.md: item A-02, y A-03 para no pisarlo.

HECHOS VERIFICADOS POR EL ORQUESTADOR EN PRODUCCION:
- neven-config.json de produccion define en la seccion TaskPane port=5555 y fallbackPort=5556: el servidor principal cae al 5556 si el 5555 esta ocupado.
- El AgentService se sirve en el 5556: agent.html (src\AgentService\static\agent.html) usa 'http://localhost:5556' como servicio por defecto.
- El servidor principal escucha por HTTPS con el certificado C:\NEVEN\certs\localhost.crt; el servidor de audiolibros no se ha comprobado.
- El servidor principal exige desde SEC-01 un secreto de sesion (header X-NEVEN-Token, inyectado como meta en las paginas que sirve) y rechaza Origin y Host que no sean localhost con el puerto exacto del servidor.

ALCANCE. Dentro: lo que el plan asigna a A-02. Es decir, un puerto propio y sin conflicto para el servidor de audiolibros, con bind a 127.0.0.1 en lugar de 0.0.0.0, que un fallo de bind se detecte y se informe en vez de perderse, y que el arranque deje de dar por vivo cualquier cosa que conteste en el puerto. Fuera, salvo que el plan lo meta en A-02: A-03 (endpoint de descarga, URLs y verificacion), la autenticacion completa del servidor de audiolibros y los demas SEC-*. Si al leer el plan resulta que cerrar SEC-16 exige algo que A-02 no cubre, marcarlo y preguntar al usuario antes de ampliar el alcance.

DECISION ABIERTA: el numero de puerto del servidor de audiolibros lo decide el plan con evidencia (que no lo use ningun otro servicio de NEVEN ni el fallbackPort), y debe ser configurable en neven-config.json. Si el cambio obliga al usuario a hacer algo distinto (editar su configuracion a mano, o abrir otro lanzador), marcarlo y preguntar al usuario antes de implementarlo; NO elegir por el.

POLITICA DEL PRODUCTO, ya fijada y no negociable: lo que falta o falla se informa al usuario con su motivo, nunca se oculta en silencio. NEVEN asume una instalacion de un solo usuario por maquina por ahora (declarado en src\SECURITY.md).

TRES COPIAS DEL SERVIDOR: el servidor HTTP principal tiene tres copias que ya divergen (src\startup, src\TaskPane y src\ControlPython\startup\neven_http_server.py); sincronizarlas es el item B-08, fuera de esta tarea. Si _handle_audiobook_start u otra parte del servidor principal cambia, aplicar el mismo parche en las tres.

DESPLIEGUE A PRODUCCION, como en las dos tareas anteriores: manifiesto con hash de origen y de destino actual, copia de seguridad nueva de cada fichero reemplazado en C:\NEVEN_backup_<AAAAMMDD-HHMM>\ verificada por hash, y vuelta atras probada en seco. Reutilizar los scripts de f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\fix-https-julia\deploy\ y f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\deploy-prod-5fac7fd\ (Deploy-NEVEN.ps1 y Rollback-NEVEN.ps1 con -DryRun y -Manifest). El despliegue debe detener el servidor de produccion (python C:\NEVEN\taskpane\start_studio.py) y el de audiolibros si estan en marcha, y negarse si Excel esta abierto.

PUNTO DE CONTROL OBLIGATORIO antes de copiar nada a C:\NEVEN\: pausar con send_message severity warning mostrando el manifiesto, la copia de seguridad y la vuelta atras, y pedir que se cierre Excel. El orquestador contestara en lenguaje natural ("APROBADO", "confirmado"...): NO exigir que la respuesta empiece por una frase exacta.

VERIFICACION:
1. Del agente: ctest completo (hoy 438 de 438); python src\scripts\run_python_tests.py sin fallos nuevos (14 esperado-fallo declarados en src\tests\python_baseline_failures.txt); tests nuevos que arranquen los servidores reales y demuestren que no comparten puerto, que el de audiolibros solo escucha en 127.0.0.1 y que un puerto ocupado produce un error visible en vez de un falso "vivo"; y en produccion, tras desplegar, que el servidor principal sigue respondiendo 200 por https en 5555 y que el de audiolibros responde en su puerto.
2. Del usuario, pedida por send_message al final: abrir NEVEN Studio y comprobar que la pestana Audiolibros ya no dice "Servidor no disponible" y que puede iniciar una conversion o descarga sencilla; y confirmar que R.ACP, J.ACP, P.ACP, el Ribbon y el panel NEVEN Studio de Excel siguen funcionando.
3. Si algo falla y no se arregla en el acto, ejecutar la vuelta atras y confirmar por hash.

RESTRICCIONES:
- Worktree en f:\ANTIGRAVITY\2026\NEVEN\.worktrees\<nombre> sobre master be74bd3, con commits incrementales. Sin push ni merge (los decide el orquestador con el usuario). El checkout principal tiene ficheros sin commitear: no tocarlos.
- Respetar las invariantes de la ontologia en f:\ANTIGRAVITY\2026\NEVEN\src\docs\ontologia\neven-core\neven-ontology-p1.yaml a p4.yaml (en especial P2 studio_backend INV-SB-01..05). Si una invariante debe cambiar, primero se actualiza la ontologia y se justifica.
- No modificar neven-config.json de produccion sin respaldarlo antes y sin decirlo. No tocar NEVEN-SIM. No commitear credenciales ni claves de terceros (el servidor de audiolibros configura una clave de un servicio externo: no la leas ni la copies a ningun log).
- Copiar a produccion con [System.IO.File]::Copy(), nunca Copy-Item. Ficheros .py en UTF-8 sin BOM. Limpiar __pycache__ en las carpetas de produccion tocadas.
- Ningun paso escribe en f:\ANTIGRAVITY\2026\NEVEN\.kiro\contexto\CHAT.md.

NOTAS DE ENTORNO, verificadas: cmake y ctest NO estan en el PATH; estan en C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin. Los comandos largos de varias lineas se truncan en esta terminal: escribir un .ps1, ejecutarlo con powershell -NoProfile -File y redirigir su salida a un fichero. Operaciones dependientes en secuencia, nunca en paralelo. En PowerShell, dentro de comillas dobles el acento grave es caracter de escape. Si el servidor de produccion esta en marcha, 4 tests de Python fallan por el mutex de instancia unica: pararlo antes de correr la suite, o repetir la suite con el servidor parado. curl desde esta terminal a https://localhost:5555 a veces no obtiene respuesta aunque el servidor este vivo; comprobar tambien con Get-NetTCPConnection.

TAMANO: tarea mediana (servidor de audiolibros, servidor principal en tres copias y configuracion), con despliegue a produccion.

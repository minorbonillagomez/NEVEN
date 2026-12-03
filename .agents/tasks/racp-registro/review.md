# Revision racp-registro (commit 3082b98)
Veredicto: APROBADO, sin bloqueantes.

Evidencia
1. TipoOutput de ACP mide 222 caracteres (medido en el worktree). Empieza por 0:Ayuda, incluye 14:Informe visual y usa Correlacion en ASCII. Detalle tambien queda en ASCII. El .R no tiene BOM y los hashes coinciden con los de deploy\files. El archivo conserva 10 lineas con tildes en comentarios y mensajes de error que ya estaban en master. No son ayudas ni parte de este cambio; el despliegue las escribe en UTF-8 sin BOM sin alterarlas.
2. Barrida: el coder registra Rscript sobre 120 funciones y 175 ayudas, con maximo 222 y ninguna sobre 255. Reviso Julia y Python de libreria: no hay cadenas de ayuda de mas de 250 caracteres. Las que superan ese tamano son JS incrustado y listas de stopwords.
3. CF-13 esta en neven_lint.py: R mide attr(f,"description") y Python mide register_function. Esta en ENFORCED y en SIN_LISTA_BLANCA, y enforce() ignora la lista blanca para esa regla. La linea base solo anade "CF-13": []. Los tests cubren 256 (falla, aun estando en la lista blanca), 255 (pasa) y el repo real sin violaciones.
4. CONTRATO_FUNCIONES.md y Plantilla.R documentan la regla.
5. El mensaje del commit registra testthat sin fallos (107, 48 y 49 casos), pytest 8 passed, lint --enforce OK y ctest 466/466. No se reejecuto nada.
6. Deploy: files\ contiene solo R4XCL-AD-ACP.R. El manifiesto tiene sha256 de origen y de destino actual. El hash actual de C:\NEVEN coincide con el del manifiesto, asi que no se desplego nada y el backup no existe. Deploy-NEVEN.ps1 exige -Aprobado, se niega con Excel abierto o si el backup existe, y escribe el .R con ReadAllText/WriteAllText UTF-8 sin BOM. Verifica hashes antes y despues de copiar. Rollback-NEVEN.ps1 y postcheck.ps1 existen, y el README indica reiniciar Excel y buscar "ERR register function" para R.ACP.
7. Restricciones: el diff no toca C++ ni CHAT.md, solo hay un commit local y el worktree esta limpio. El cambio de CHAT.md que aparece en el checkout principal no es de este commit.

Limitacion aceptada (no bloquea)
La regla CF-13 estatica solo mide literales de cadena. Las ayudas construidas dinamicamente quedan cubiertas solo por la barrida con Rscript. El propio lint lo declara.

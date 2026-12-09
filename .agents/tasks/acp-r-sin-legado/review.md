# Retiro de la forma antigua de R.ACP / R.AD_ACP.C

R.ACP queda solo con la forma del contrato. Una llamada con un escalar numerico en la posicion 2 devuelve el error pedido, y el resto del catalogo no cambia. El paquete de despliegue cumple lo exigido.

Watch for: Prueba NEVEN*.xlsx (5 libros) usa `=R.ACP(C2:D13,4,1)`, que dara error tras el despliegue. El informe lo declara y propone borrar la prueba (confirmed, no bloqueante).

**Verdict**: APPROVED

## High-level view

El cambio en codigo es de 4 lineas. Se elimina el reordenamiento de argumentos de la forma antigua y queda un `stop()` con el texto exacto del requisito. Los tests de paridad, visor y envoltorios se migraron a la forma del contrato. El commit registra 68, 125 y 107 PASS, lint --enforce OK, y una aceptacion con USArrests (TipoOutput 0..14 x Escala 0/1) identica a la version previa.

El despliegue es un solo archivo, con manifest sha256, backup con SHA256SUMS, rechazo si EXCEL corre, parada si el destino difiere del fuente previo, y rollback. El informe lista cada formula afectada con su reescritura.

<details>
<summary>Issues (3)</summary>

1. **Libros de prueba con forma antigua** (confirmed) - `Prueba NEVEN*.xlsx` F5 pasara a mostrar error; el usuario debe borrar la prueba o reescribirla, como indica el informe.
2. **Deteccion solo para escalar numerico** (possible, informativo) - una forma antigua con Escala como texto o celda unica con dim no nula no se detecta, pero cae en las validaciones normales de SetDatosX/Escala; sin accion.
3. **CHAT.md modificado en el arbol principal** (confirmed, fuera del alcance) - `git status` del repo principal lo muestra modificado, pero no esta en el diff de la rama ni lo toca este trabajo; confirmar que es de otra sesion.

</details>

<details>
<summary>Details</summary>

## Ruta de error en R.ACP

La condicion `is.numeric(SetDatosY) && length==1 && is.null(dim)` es la misma que ya usaba la ruta de compatibilidad, por lo que detecta exactamente las llamadas que antes se reenrutaban. El mensaje coincide palabra por palabra con el requisito y el prefijo `#NEVEN! R.ACP:` lo agrega ControlR (con el alias, el nombre usado). Una celda unica pasada como rango llega con dim y no se confunde con el escalar. El test verifica el mensaje con regex, el alias AD_ACP.C y la forma nueva con Filtro.

## Paridad, documentacion y sidecar

CONTRATO_FUNCIONES.md 5.3 y Diccionario_Funciones.md describen la forma como retirada en R, J y P. Las 14 salidas del catalogo no se tocaron. El sidecar no cita la forma antigua y no se modifico, lo cual es correcto. En el diff solo hay 6 archivos, sin libros ni CHAT.md.

## Paquete de despliegue

Hash de `files/R4XCL-AD-ACP.R` igual al del worktree (55788211...). El destino actual en C:\NEVEN (5bc7e680...) es el `sha256_dest_before` del manifest, asi que la comprobacion de coincidencia pasara. C:\NEVEN no se modifico. El script exige `-Aprobado` salvo en `-DryRun`, rechaza con Excel abierto, valida BOM y llaves del origen, y verifica el hash tras copiar. El rollback elige el backup mas reciente que contenga el archivo y comprueba el hash restaurado. En este momento hay un EXCEL.EXE abierto, de modo que el despliegue real se negara hasta que el usuario lo cierre.

## Pruebas

Se aceptan los resultados registrados en el commit; no se re-ejecutaron. No hay prueba automatica del despliegue (-Rollback) ejecutada contra C:\NEVEN, lo cual es coherente con no tocar produccion.

</details>

<details>
<summary>File map</summary>

R4XCL-AD-ACP.R: ruta de compatibilidad sustituida por stop(). CONTRATO_FUNCIONES.md, Diccionario_Funciones.md: forma retirada. test_acp_paridad.R, test_visor_r.R, test_contrato_envoltorios.R: llamadas migradas. Diff completo: `git diff master...HEAD`.

</details>
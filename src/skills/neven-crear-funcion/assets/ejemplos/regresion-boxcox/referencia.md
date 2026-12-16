# R.RegresionBoxCox: registro de cómo se creó

Función creada siguiendo `SKILL.md` paso a paso. Todo lo que sigue es salida real de la máquina de desarrollo (15-12-2026).

## Pedido

"Quiero estimar una regresión donde la variable que explico necesita una transformación de Box-Cox. Que la función encuentre el mejor lambda, me dé su intervalo de confianza y los coeficientes del modelo con la variable transformada."

## Paso 2. Nombre

`python scripts/verificar_funcion.py --nombre RegresionBoxCox` -> `NOMBRE LIBRE`. Existen `RegresionLineal`, `RegresionBinaria`, `Regresion2SLS` y otras; ninguna con ese nombre.

## Paso 3. Evaluación de librerías

`python scripts/evaluar_entorno.py --paquetes R:MASS,car,deSolve`:

| Librería | Motor | Estado | Decisión |
|---|---|---|---|
| MASS | R 4.6.1 | instalada (7.3.65) | Solo como referencia en la prueba (`MASS::boxcox`); la función no la usa |
| car | R 4.6.1 | instalada (3.1.5) | Solo como referencia en la prueba (`car::powerTransform`, `car::testTransform`); la función no la usa |
| deSolve | R 4.6.1 | **ausente** | No hace falta; no se instala |
| stats (base) | R | siempre disponible | La función usa solo `stats` (`optimize`, `uniroot`, `qr`, `qchisq`, `pt`) |

Decisión: **R base**. La función no depende de ningún paquete que el usuario tenga que instalar. Si `MASS` o `car` faltaran, `probar_RegresionBoxCox.R` informa cuál falta y usa la otra referencia; sin ninguna de las dos, la prueba falla.

## Paso 4. Firma

`R.RegresionBoxCox(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir, LambdaMin, LambdaMax, Nivel)`, 10 argumentos. `SetDatosY` obligatoria y estrictamente positiva. `Escala` queda reservada: centrar Y la volvería negativa. `TipoOutput`: 0 ayuda, 1 lambda e intervalo, 2 coeficientes, 3 perfil de verosimilitud, 4 ajustados y residuos, 5 predicción en la escala original. Categoría: Regresión.

## Paso 5. Decisiones de diseño

- Log-verosimilitud perfilada `L(λ) = -n/2 · log(RSS(λ)/n) + (λ-1) · Σ log y`, con `y(λ) = (y^λ - 1)/λ` (log y si λ = 0). Búsqueda en una rejilla de 201 valores y refinamiento con `optimize(tol = 1e-10)`.
- Intervalo de razón de verosimilitudes: los λ con `L(λ̂) - L(λ) <= qchisq(Nivel, 1)/2`, con `uniroot`. Si el intervalo toca el borde del rango de búsqueda, la tabla lo avisa (último indicador de `TipoOutput 1`).
- Los coeficientes y errores estándar son los de `lm(y(λ̂) ~ X)`: **no incluyen la incertidumbre de λ̂** (se declara aquí; es lo habitual en la práctica).
- Predicciones sin corrección de sesgo: devuelven `(λ ẑ + 1)^(1/λ)`, que estima la mediana condicional, no la media.
- Todos los auxiliares son locales a la función: no agrega nombres al espacio global de R.

## Paso 7. Prueba contra referencia

`Rscript --vanilla probar_RegresionBoxCox.R` -> código de salida 0, `RESULTADO: todas las comprobaciones pasaron`. Tres conjuntos: `cars` (publicado con R, n = 50), `mtcars` con `mpg ~ wt + hp` (n = 32) y una muestra simulada con λ verdadero 0,5 (semilla 2026, n = 120).

| Comprobación | cars | mtcars | simulada | Tolerancia |
|---|---|---|---|---|
| λ̂ de la función | 0,430599 | -0,115681 | 0,384873 | |
| λ̂ contra `MASS::boxcox` (rejilla 0,001) | 4,0E-04 | 3,2E-04 | 1,3E-04 | 1E-3 |
| Límite inferior del IC contra `MASS::boxcox` | 6,2E-04 | 7,2E-05 | 7,9E-04 | 2E-3 |
| Límite superior del IC contra `MASS::boxcox` | 6,1E-04 | 8,5E-04 | 2,2E-04 | 2E-3 |
| Perfil de verosimilitud contra `MASS::boxcox`: la diferencia es una constante con rango | 1,0E-12 | 1,6E-12 | 5,4E-13 | 1E-8 |
| λ̂ contra `car::powerTransform` | 1,8E-06 | 1,4E-07 | 6,8E-09 | 1E-3 |
| Estadístico RV contra λ = 0 y λ = 1 contra `car::testTransform` | 2,6E-10 | 5,2E-13 | 4,3E-14 | 1E-3 |
| Coeficientes, EE, t y p contra `lm()` con la misma transformación | 0 | 0 | 0 | 1E-8 |
| Residuos contra `lm()` | dentro | dentro | dentro | 1E-8 |

Además: el IC de 95 % de la muestra simulada, [0,2622; 0,5072], contiene el λ verdadero 0,5; el nivel 0,99 da un intervalo más ancho que 0,95; un argumento vacío (`NULL`) toma el valor por defecto; `Filtro` excluye 10 filas (N = 40); un rango de búsqueda estrecho activa el aviso; 11 casos de error (Y con valores menores o iguales a cero, Y con cero, filas distintas, `SetDatosY` ausente, `Nivel` fuera de (0,1), `LambdaMin >= LambdaMax`, `TipoOutput` inexistente, `TipoOutput 5` sin `SetDatosPredecir`, columnas distintas, variables colineales, lambda no numérico) se detienen todos con un mensaje de una línea.

## Qué falló y se corrigió durante el piloto

- **El intervalo de `car::powerTransform` no es comparable.** El plan preveía compararlo con tolerancia 1E-2; la primera ejecución dio diferencias de 1,7E-2 (`cars`) y 2,2E-2 (`mtcars`). La causa: `car::confint` entrega un intervalo de **Wald** (aproximación cuadrática en el óptimo), no de razón de verosimilitudes (`summary(powerTransform)` lo rotula "Wald Lwr/Upr Bnd"). Se sustituyó esa comparación por la de las pruebas de razón de verosimilitudes de `car::testTransform`, que sí miden lo mismo. La función no cambió.
- **La comparación del perfil con `MASS::boxcox` estaba mal planteada** (restaba máximos tomados sobre rejillas distintas, diferencia de 3E-2). Se cambió a comprobar que la diferencia entre ambos perfiles es una constante aditiva (rango 1E-12). La función no cambió.
- Ninguna comprobación de la función falló.

## Paso 8. Verificación del contrato

`python scripts/verificar_funcion.py --nuevos assets/ejemplos/regresion-boxcox --solo R` -> salida 0, `RESULTADO: CUMPLE el contrato`. El archivo es ASCII sin BOM (0 bytes mayores que 127; primeros bytes `# + +`). Categoría que Excel recibirá: `Regresión`. Cuadro fx: 10 argumentos.

## Lo que no se comprobó

Aparición de la función en Excel y presentación de las tildes del cuadro fx en Excel (no se abre Excel en esta tarea). La prueba llama a la función desde R con rangos construidos como los entrega ControlR; no pasa por ControlR.

# Respuesta del autor a la PAUSA 1 (Fase 1, Paso B)

Fuente: notificacion del orquestador, registrada tambien en `.agents\tasks\contrato-unico\decisiones.md`, seccion "Decisiones de la Pausa 1". Texto literal:

B1.a: CREAR las 8 funciones de Excel que envuelven los .Studio.R (Jerarquico, DavidsonMacKinnon, FGLS, Heckit, NeweyWest, RESET, ECM, VAR), con nombre corto, firma del contrato y categoria; sus sidecars dejan de ser fantasma.

B1.b: ANTES de borrar cualquier alias (los 15 propuestos y los 13 restantes), validar uso cero en: libros de ejemplo del repo y de C:\NEVEN, libros del autor (F:\ordenar\*.xlsx y subcarpetas, leyendo formulas con openpyxl), documentacion, TaskPane/Studio/DataLab, codigo y tests. Borrar solo los de impacto cero; los demas se redirigen al nombre real. Reportar la tabla de uso.

B2: ELIMINAR la ACP de R4XCL-RG-ML-Avanzado.R; NO crear R.ACPResumen. R.ACP() = AD_ACP.C. Si alguna salida de la ACP de ML no existe en AD_ACP.C, agregarla como nuevo TipoOutput de R.ACP(). Corregir la salida 11 rota de AD_ACP.C. Reportar que cambia para los libros que hoy usan =R.ACP.

B3: de acuerdo con tu recomendacion (repo en Binaria, Aleatorios, ACP, 2SLS; probar UT-InstalaPaqueterias antes; functions.jl con produccion para KNN y Regresion).

B4: nombres cortos y 14 categorias aceptados. Colision J.KNN: prevalece JML_KNN; el otro KNN de Julia queda como alias o se retira tras validar uso cero (misma regla B1.b).

Continua con el PASO C. Si al validar B1.b aparece uso real de algun alias, no lo borres: anotalo en el informe.
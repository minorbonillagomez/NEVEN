# Decisiones del autor sobre src/docs/Latex/NEVEN_Paper.tex (18-12-2026)

Aprobado por el autor en la sesion del orquestador. Aplicar exactamente; no tocar otras lineas.
Dato verificado: C:\NEVEN\neven_julia.dll pesa 1.070 MB (no 415 MB).
Cifras de .agents/tasks/pluto-etapa0/mediciones.md.

| Linea (en base 0bf6f6f / master) | Hoy | Cambio aprobado |
|---|---|---|
| 110 | `ControlJulia.exe (Julia 1.12.6 con sysimage precompilada de 415MB)` | `ControlJulia.exe (Julia 1.12.6)` |
| 151 | `Motor Julia + sysimage 415MB` | `Motor Julia` |
| 252 | Nota sobre Julia sysimage (cold start, 415MB) | Reemplazar por el texto de abajo (version CON cifras) |
| 544 | `Tiempo de inicio Julia (con sysimage) & $\sim$5s \\` | Quitar la fila |
| 546 | `Tamaño sysimage Julia & 415MB \\` | Quitar la fila |
| 591 | `Post-Julia sysimage & 7.2 & 119 & Julia arranca en segundos \\` | Opcion B: `Post-Julia sysimage & 7.2 & 119 & Sysimage Julia (luego opcional) \\` |

Texto aprobado para la linea 252 (LaTeX):

```latex
\textbf{Nota sobre el arranque de Julia:} NEVEN no depende de una imagen precompilada. La primera vez que se usa un paquete de Julia, este se compila y esa espera ocurre una sola vez; en los usos siguientes el paquete se carga desde la caché. Una imagen precompilada sigue siendo opcional: acelera la carga de los paquetes del usuario a cambio de espacio en disco, memoria y unos segundos más de arranque. Con imagen, \texttt{using CairoMakie} tarda 0{,}002\,s y el primer gráfico 0{,}8\,s; sin ella, entre 3{,}3 y 3{,}6\,s y entre 10{,}8 y 13{,}9\,s por sesión. La imagen ocupa unos 1{,}07\,GB en disco y unos 770\,MB de memoria.
```

Reglas: UTF-8 sin BOM; sin em-dashes nuevos; verificar que el .tex compila si hay toolchain, y si no, al menos balance de llaves y entornos.

# Software de terceros distribuido con NEVEN

NEVEN se distribuye bajo la GPL v3 (ver `LICENSE`). Este documento recoge el software
de terceros que viaja dentro del instalador y la licencia bajo la que cada uno se
redistribuye. El texto completo de cada licencia acompana a los ficheros
correspondientes dentro de la carpeta de instalacion.

## anyplot

| Campo | Valor |
|---|---|
| Autor | Markus Neusinger |
| Licencia | MIT |
| Repositorio | https://github.com/MarkusNeusinger/anyplot |
| Version distribuida | commit `8b025cac4ebc522e1263c35776b862d0fe74cf2c` |
| Catalogo | 361 graficos, 5 415 implementaciones en 15 librerias de JavaScript, Python, R y Julia |
| Texto de la licencia | `external\anyplot\LICENSE`, con una copia byte a byte en `docs\ontologia\graficos\LICENSE-anyplot` |

La Galeria de graficos de NEVEN Studio muestra y deja copiar el codigo de cada grafico
del catalogo de anyplot. Lo que se redistribuye es, por cada grafico,
`external\anyplot\plots\<id>\implementations\` y `external\anyplot\plots\<id>\specification.md`.
Los informes de calidad de anyplot (`plots\<id>\metadata\`) no se redistribuyen.

Los ficheros YAML de `docs\ontologia\graficos\` son material derivado del catalogo:
describen cada grafico y apuntan a su implementacion.

La licencia MIT exige que su aviso de copyright acompane a toda copia o porcion
sustancial del software. Por eso `external\anyplot\LICENSE` es una copia byte a byte
del original (SHA-256 `2055BC85243B6DC16BAD6194AF038027690E134AEB141B9A288F2DF938E22242`)
y el empaquetado del instalador falla si falta, de modo que el codigo no puede
entregarse sin su aviso. El aviso que queda junto a los YAML derivados
(`docs\ontologia\graficos\LICENSE-anyplot`) lo escribe el propio empaquetado desde ese
mismo fichero: el repositorio guarda un solo aviso, que es el que no puede divergir del
original.

El catalogo de anyplot trae un grafico sin ninguna implementacion
(`chromaticity-cie1931-gamut`, con la carpeta de Python vacia en el commit distribuido).
NEVEN no lo incluye: cada uno de los 361 graficos del catalogo trae codigo en los cuatro
lenguajes.

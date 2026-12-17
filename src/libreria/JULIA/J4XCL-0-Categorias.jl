# Categorias de las funciones Julia visibles en Excel (CONTRATO_FUNCIONES.md, seccion 8).
# NEVEN.ListFunctions (functions.jl) consulta este Dict; lo que no esta aqui queda en "Julia".
# Cada nombre anterior (alias) lleva la misma categoria que el nombre nuevo.
# Archivo ASCII: las tildes van como escapes \u para no depender de la codificacion de carga.
const _neven_categorias = Dict{String,String}(
    # Analisis de datos
    "ACP" => "An\u00e1lisis de datos",
    "KMedias" => "An\u00e1lisis de datos",
    "JML_Clustering" => "An\u00e1lisis de datos",
    "Clustering" => "An\u00e1lisis de datos",
    "Descriptiva" => "An\u00e1lisis de datos",
    "JML_Estadistica" => "An\u00e1lisis de datos",
    "Estadistica" => "An\u00e1lisis de datos",
    # Regresion
    "RegresionLineal" => "Regresi\u00f3n",
    "JML_Regresion" => "Regresi\u00f3n",
    "Regresion" => "Regresi\u00f3n",
    # Aprendizaje automatico
    "KNN" => "Aprendizaje autom\u00e1tico",
    "JML_KNN" => "Aprendizaje autom\u00e1tico",
    "JML_Clasificacion" => "Aprendizaje autom\u00e1tico",
    "Clasificacion" => "Aprendizaje autom\u00e1tico",
    "ArbolDecision" => "Aprendizaje autom\u00e1tico",
    "RandomForest" => "Aprendizaje autom\u00e1tico",
    "GradientBoosting" => "Aprendizaje autom\u00e1tico",
    "RedNeuronal" => "Aprendizaje autom\u00e1tico",
    # Algebra lineal
    "Descomposicion" => "\u00c1lgebra lineal",
    "PropiedadesMatriz" => "\u00c1lgebra lineal",
    "ResolverSistema" => "\u00c1lgebra lineal",
    "Cholesky" => "\u00c1lgebra lineal",
    "JM_Cholesky" => "\u00c1lgebra lineal",
    "JM_Algebra" => "\u00c1lgebra lineal",
    "Algebra" => "\u00c1lgebra lineal",
    # Calculo numerico
    "Derivada" => "C\u00e1lculo num\u00e9rico",
    "Integral" => "C\u00e1lculo num\u00e9rico",
    "Raices" => "C\u00e1lculo num\u00e9rico",
    "Interpolacion" => "C\u00e1lculo num\u00e9rico",
    "Taylor" => "C\u00e1lculo num\u00e9rico",
    "JM_Calculo" => "C\u00e1lculo num\u00e9rico",
    "Calculo" => "C\u00e1lculo num\u00e9rico",
    # Ecuaciones diferenciales
    "EDO" => "Ecuaciones diferenciales",
    "JM_EDO" => "Ecuaciones diferenciales",
    # Optimizacion
    "Optimizar" => "Optimizaci\u00f3n",
    "JO_Optimizar" => "Optimizaci\u00f3n",
    # Manejo de datos
    "Archivos" => "Manejo de datos",
    "JC_Archivos" => "Manejo de datos",
    "JC_Transformar" => "Manejo de datos",
    "Transformar" => "Manejo de datos",
    "JC_Utilidades" => "Manejo de datos",
    "Utilidades" => "Manejo de datos",
    # Sistema y utilidades
    "Instalar" => "Sistema y utilidades",
    "Paquetes" => "Sistema y utilidades",
    "Verificar" => "Sistema y utilidades",
    # Ejemplos
    "InteresCompuesto" => "Ejemplos",
)
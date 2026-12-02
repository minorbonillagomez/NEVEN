# =========================================================================
# NEVEN: MOTOR DE EXTRACCIÓN DE OUTPUTS
# =========================================================================
#
# NOTA: Las funciones Extraer_outputs(), .neven_procesar_valor() y
# .neven_consolidar() están definidas canónicamente en startup/startup.r
# (se cargan automáticamente al inicio de cada sesión R).
#
# Este archivo se mantiene vacío para evitar duplicación.
# Los procedimientos de la librería (R4XCL-RG-*.R) invocan Extraer_outputs()
# que ya está disponible en el entorno global via startup.r.
# =========================================================================

# =========================================================================
# Ayudantes del contrato unico para envoltorios de funciones .Studio
# (una funcion de Excel que reutiliza el calculo de su .Studio.R)
# =========================================================================

# TRUE si un argumento opcional llego vacio desde Excel.
R4XCL_INT_VACIO <- function(x) {
  is.null(x) || length(x) == 0 || (!is.null(dim(x)) && nrow(x) < 1)
}

# Convierte Y y X (rangos con encabezado) en dos data.frame numericos listos
# para las funciones .Studio. Aplica Escala, Categorica y Filtro.
R4XCL_INT_DATOS_YX <- function(SetDatosX, SetDatosY, Escala = 0, Filtro = NULL, Categorica = 0) {
  if (missing(SetDatosY) || R4XCL_INT_VACIO(SetDatosY)) {
    stop("SetDatosY es obligatorio (rango de la variable dependiente con encabezado).")
  }
  DT <- R4XCL_INT_DATOS(SetDatosY = SetDatosY, SetDatosX = SetDatosX, Escala = Escala,
                        Filtro = Filtro, Categorica = Categorica)
  DT$PESOS <- NULL
  list(Y = DT[, 1, drop = FALSE], X = DT[, -1, drop = FALSE])
}

# Tabla de ayuda (TipoOutput = 0): numero de salida y nombre de cada una.
R4XCL_INT_SALIDAS <- function(Salidas) {
  data.frame(TipoOutput = c(0L, seq_along(Salidas)),
             Salida     = c("Esta ayuda", Salidas),
             stringsAsFactors = FALSE)
}

# Selecciona la salida numero TipoOutput de los slots que devuelve una funcion
# .Studio (r_object_to_slots) y la convierte a un objeto que Excel pueda mostrar.
R4XCL_INT_SLOTS <- function(Slots, TipoOutput = 1) {
  nombres    <- as.character(Slots$name)
  TipoOutput <- suppressWarnings(as.integer(TipoOutput))
  if (is.na(TipoOutput) || TipoOutput < 1 || TipoOutput > length(nombres)) {
    stop(sprintf("TipoOutput %s no existe; use 0 para ver las salidas (1 a %d).",
                 as.character(TipoOutput), length(nombres)))
  }
  tipo  <- as.character(Slots$type[TipoOutput])
  valor <- as.character(Slots$value[TipoOutput])
  switch(tipo,
    table  = as.data.frame(jsonlite::fromJSON(valor), stringsAsFactors = FALSE),
    vector = unlist(jsonlite::fromJSON(valor)),
    scalar = jsonlite::fromJSON(valor),
    valor
  )
}

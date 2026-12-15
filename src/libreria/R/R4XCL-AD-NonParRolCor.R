# repositorio_cran <- "https://packagemanager.rstudio.com/cran/2022-05-06"
# options(repos = c(CRAN = repositorio_cran))
# 
# install.packages("gtools")
# install.packages("pracma")
# install.packages("doParallel")
# 
# options(repos = c(CRAN = "https://cloud.r-project.org/"))
# 
# ruta_paquete<-"M:/R4XCL/PROCESO DOCUMENTAL/VERSION 2025/PONENCIAS/NonParRolCor_0.8.0.tar.gz"
# 
# install.packages(
#    ruta_paquete, 
#    repos = NULL, 
#    type = "source",
#    verbose = FALSE,  # Suprimir mensajes detallados
#    quiet = TRUE      # Mostrar advertencias y errores
# )

# Constructores Plotly para el visor (si fallan, se publica el dibujo original como imagen).
.neven_rolcor_linea <- function(corcoefs, critval, left_win, righ_win, titulo) {
   y <- as.numeric(corcoefs)
   if (length(y) == 0L) stop("sin coeficientes de correlacion")
   centro <- if (length(left_win) == length(y) && length(righ_win) == length(y)) {
      (as.numeric(left_win) + as.numeric(righ_win)) / 2
   } else {
      seq_along(y)
   }
   cv <- unique(as.numeric(critval))
   cv <- cv[is.finite(cv)]
   traza <- list(type = "scatter", mode = "lines", x = I(centro), y = I(round(y, 4)),
                 name = "Correlacion", line = list(color = "#3498db"))
   lineas <- lapply(cv, function(v) {
      list(type = "line", xref = "paper", yref = "y", x0 = 0, x1 = 1, y0 = v, y1 = v,
           line = list(dash = "dash", color = "#e74c3c"))
   })
   list(data = list(traza),
        layout = list(title = list(text = titulo), showlegend = FALSE,
                      xaxis = list(title = list(text = "Ventana (centro)")),
                      yaxis = list(title = list(text = "Correlacion")),
                      shapes = lineas))
}
CorrelacionMovil <- function(
      SetDatosX,
      MCSim,
      Np,
      Widthwin,
      prob
)
{
   library(NonParRolCor)
   Procedimientos <- R4XCL_INT_PROCEDIMIENTOS()
   DT <- R4XCL_INT_DATOS(
      SetDatosY=NULL,
      SetDatosX=SetDatosX,
      Escala=NULL,
      Filtro=NULL,
      Categorica=0,
      Ponderadores = NULL
   )
   
   X_Y <- rolcor_estim_1win(
                as.matrix(DT),
                CorMethod="pearson", 
                widthwin=Widthwin, 
                Align="center",
                rmltrd=TRUE, 
                Scale=TRUE,
                MCSim=MCSim, 
                Np=Np, 
                prob=prob
               )

   titulo <- "Correlacion movil no parametrica"
   grafico <- tryCatch(
      .neven_rolcor_linea(X_Y$Correlation_coefficients, X_Y$CRITVAL,
                          X_Y$left_win, X_Y$righ_win, titulo),
      error = function(e) {
         function() plot_rolcor_estim_1win(
            as.matrix(DT),
            corcoefs= X_Y$Correlation_coefficients,
            CRITVAL=X_Y$CRITVAL, 
            widthwin=Widthwin,
            left_win=X_Y$left_win, 
            righ_win=X_Y$righ_win
         )
      })
   return(.neven_visor(grafico, nombre = "AD_NonParRolCor", titulo = titulo,
                       huella = colnames(DT)))
}

AD_plot_rolcor_estim_heatmap <- function(SetDatosX,
                                         MCSim,
                                         Np,
                                         Widthwin1,
                                         WidthwinN)
{
   library(NonParRolCor)

   TYPEWIDTHWIN="PARTIAL"
   
   # Number of Monte-Carlo simulations (MCSim), please use at least 1000.
   # WARNING: MCSim=2, it's just to test this example!
   Procedimientos <- R4XCL_INT_PROCEDIMIENTOS()
   DT <- R4XCL_INT_DATOS(SetDatosX=SetDatosX)
   #DT <- syntheticdata[1:350,]
   
   X_Y <- rolcor_estim_heatmap(
                            DT, #syntheticdata[1:350,], 
                            CorMethod="pearson",
                            typewidthwin=TYPEWIDTHWIN, 
                            widthwin_1=Widthwin1,
                            widthwin_N=WidthwinN, 
                            Align="center", 
                            rmltrd=TRUE,
                            Scale=TRUE, 
                            MCSim=MCSim, 
                            Np=Np)
   
   titulo <- "Mapa de calor de correlacion movil"
   grafico <- tryCatch({
      m <- as.matrix(X_Y$matcor)
      ventanas <- if (length(X_Y$Windows) == nrow(m)) X_Y$Windows else NULL
      .neven_visor_heatmap(m, y = ventanas, titulo = titulo, zmin = -1, zmax = 1)
   }, error = function(e) {
      function() plot_rolcor_estim_heatmap(
                             DT,
                             X_Y$matcor, 
                             X_Y$CRITVAL,
                             Rwidthwin=X_Y$Windows, 
                             typewidthwin=TYPEWIDTHWIN,
                             widthwin_1=Widthwin1, 
                             widthwin_N=WidthwinN)
   })
   return(.neven_visor(grafico, nombre = "AD_plot_rolcor_estim_heatmap", titulo = titulo,
                       huella = colnames(DT)))
}

AD_prueba = function()
{
   
   library(NonParRolCor)
   MCSim <- 2
   Np <- 2
   TYPEWIDTHWIN="PARTIAL"
   # Number of Monte-Carlo simulations (MCSim), please use at least 1000.
   # WARNING: MCSim=2, it's just to test this example!
   X_Y <- rolcor_estim_heatmap(syntheticdata[1:350,], CorMethod="pearson",
                               typewidthwin=TYPEWIDTHWIN, widthwin_1=29,
                               widthwin_N=51, Align="center", rmltrd=TRUE,
                               Scale=TRUE, MCSim=MCSim, Np=Np)
   plot_rolcor_estim_heatmap(syntheticdata[1:350,], X_Y$matcor, X_Y$CRITVAL,
                             Rwidthwin=X_Y$Windows, typewidthwin=TYPEWIDTHWIN,
                             widthwin_1=29, widthwin_N=51)
}
attr(CorrelacionMovil, "description") <- list(
  Detalle = "Calcula la correlaci\u00f3n m\u00f3vil no param\u00e9trica entre dos series y gr\u00e1fica sus valores cr\u00edticos",
  SetDatosX = "Dos series num\u00e9ricas en columnas, encabezado en la fila 1",
  MCSim = "Cantidad de simulaciones Monte Carlo (usar al menos 1000)",
  Np = "Cantidad de procesadores para el c\u00e1lculo en paralelo",
  Widthwin = "Ancho de la ventana m\u00f3vil, en observaciones",
  prob = "Probabilidad del valor cr\u00edtico, entre 0 y 1 (ej: 0.95)"
)
attr(CorrelacionMovil, "category") <- "An\u00e1lisis de datos"
# Nombre anterior (D6): =R.AD_NonParRolCor() sigue funcionando como alias de =R.CorrelacionMovil().
AD_NonParRolCor <- CorrelacionMovil

import re, sys
B = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src\libreria\R" + "\\"

def rd(f):
    return open(B + f, "rb").read().decode("utf8")

def wr(f, t):
    open(B + f, "wb").write(t.encode("utf8"))

def crlf(s):
    return s.replace("\r\n", "\n").replace("\n", "\r\n")

# ---------------- AD_ACP.R ----------------
t = rd("R4XCL-AD-ACP.R")
i = t.index("  }else if(TipoOutput == 11){")
j = t.index("  }else if(TipoOutput == 12){")
nuevo11 = crlf("""  }else if(TipoOutput == 11){  
    #:::::::::::::::::::::::::::::::    
    # Prediccion fuera de muestra
    #:::::::::::::::::::::::::::::::
    sin_datos <- is.null(SetDatosPredecir) || length(SetDatosPredecir) == 0 ||
                 (is.data.frame(SetDatosPredecir) && nrow(SetDatosPredecir) < 2)
    if(sin_datos){
      OutPut <- res.pca$scores
    }else{
      # Los datos nuevos se proyectan sobre el modelo ajustado con los datos sin escalar
      # (princomp con cor=TRUE estandariza internamente con la media y la desviacion del ajuste).
      DT0   <- R4XCL_INT_DATOS(SetDatosX=SetDatosX, Escala=0, Filtro=Filtro)
      Nuevo <- R4XCL_INT_DATOS(SetDatosX=SetDatosPredecir, Escala=0, Filtro=NULL)
      if (ncol(Nuevo) != ncol(DT0)) {
        stop("SetDatosPredecir debe tener las mismas columnas que SetDatosX.")
      }
      colnames(Nuevo) <- colnames(DT0)
      A <- predict(princomp(DT0, cor = TRUE), newdata = Nuevo)
      OutPut <- data.frame("R4XCL_PrediccionFueraDeMuestra"= A)
    }
""")
t = t[:i] + nuevo11 + t[j:]

# salida 14: informe visual (viene de la ACP de ML-Avanzado, que se retira)
k = t.index("  }else if(TipoOutput == 99){")
salida14 = crlf("""  }else if(TipoOutput == 14){
    #:::::::::::::::::::::::::::::::
    # Informe visual en el Viewer (antes TipoOutput 5 de la ACP de ML-Avanzado)
    #:::::::::::::::::::::::::::::::
    if (!exists(".ml_html_report", mode = "function")) {
      stop("Falta .ml_html_report (R4XCL-RG-ML-Avanzado.R no esta cargado).")
    }
    var_exp  <- res.pca$sdev^2 / sum(res.pca$sdev^2)
    comp_df  <- data.frame(name = paste0("PC", seq_along(var_exp)),
                           val  = round(var_exp, 4),
                           stringsAsFactors = FALSE)
    metrics  <- list(Componentes = length(var_exp),
                     VarPC1      = round(var_exp[1] * 100, 2),
                     N           = N,
                     Variables   = P)
    params   <- list(Algoritmo = "ACP / PCA", Componentes = as.character(length(var_exp)),
                     Plataforma = "R / princomp")
    OutPut   <- .ml_html_report("ACP (PCA)", metrics, comp_df, NULL, NULL, params)
""")
t = t[:k] + salida14 + t[k:]

# ACP como nombre corto oficial (D6): R.ACP = AD_ACP.C; AD_ACP.C sigue funcionando como alias
t = t.rstrip("\r\n") + "\r\n" + crlf("""# Nombre corto oficial (D6, F1-2): =R.ACP() ejecuta AD_ACP.C. AD_ACP.C sigue siendo valido.
ACP <- AD_ACP.C
""")
wr("R4XCL-AD-ACP.R", t)

# ---------------- ML-Avanzado: retirar ACP ----------------
t = rd("R4XCL-RG-ML-Avanzado.R")
i = t.index("ACP <- function(SetDatosX, n_componentes = 2, TipoOutput = 0) {")
t = t[:i].rstrip("\r\n") + "\r\n"
wr("R4XCL-RG-ML-Avanzado.R", t)

# ---------------- Interno-2: lista de procedimientos ----------------
t = rd("R4XCL-0-Interno-2.R")
old = '        "[13] Tabla_Completa_Outputs"\r\n      )\r\n  Mat_Algebra'
assert old in t
new = '        "[13] Tabla_Completa_Outputs",\r\n        "[14] Informe visual en el Viewer"\r\n      )\r\n  Mat_Algebra'
t = t.replace(old, new, 1)
wr("R4XCL-0-Interno-2.R", t)
print("ok")

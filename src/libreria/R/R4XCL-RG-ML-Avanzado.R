.ml_html_report <- function(model_name, metrics, importances, confusion, classes, params) {
    metrics_json <- paste0("{", paste(sapply(names(metrics), function(k) {
        v <- metrics[[k]]
        if (is.numeric(v)) paste0('"', k, '":', v)
        else paste0('"', k, '":"', v, '"')
    }), collapse=","), "}")
    imp_json <- if (!is.null(importances) && length(importances) > 0) {
        paste0("[", paste(sapply(seq_len(nrow(importances)), function(i) {
            paste0('["', importances[i,1], '",', importances[i,2], ']')
        }), collapse=","), "]")
    } else "[]"
    conf_json <- if (!is.null(confusion) && length(confusion) > 0) {
        paste0("[", paste(apply(confusion, 1, function(row) {
            paste0("[", paste(row, collapse=","), "]")
        }), collapse=","), "]")
    } else "[]"
    cls_json <- if (!is.null(classes) && length(classes) > 0) {
        paste0("[", paste(sapply(classes, function(c) paste0('"', c, '"')), collapse=","), "]")
    } else "[]"
    params_json <- paste0("{", paste(sapply(names(params), function(k) {
        paste0('"', k, '":"', params[[k]], '"')
    }), collapse=","), "}")
    html <- paste0('<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>NEVEN ML - ', model_name, '</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:"Segoe UI",sans-serif;background:#2d2d2d;color:#e0e0e0;padding:20px}
h1{color:#a8e600;font-size:20px;margin-bottom:4px}
.sub{color:#b0b0b0;font-size:11px;margin-bottom:16px}
.stats{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0}
.st{background:#4a4a4a;border-radius:6px;padding:12px 18px;text-align:center;min-width:100px}
.st .v{font-size:20px;font-weight:700;color:#a8e600}
.st .l{font-size:9px;color:#b0b0b0;margin-top:2px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px}
.card{background:#383838;border-radius:8px;padding:16px}
.card h2{color:#8bc34a;font-size:12px;text-transform:uppercase;letter-spacing:1px;margin-bottom:10px}
.chart{height:300px}
.params{font-size:11px;color:#b0b0b0;margin-top:12px;padding:10px;background:#4a4a4a;border-radius:6px;line-height:1.8}
.params b{color:#8bc34a}
</style></head><body>
<h1>NEVEN ML Studio - ', model_name, '</h1>
<p class="sub">Resultado del entrenamiento | R</p>
<div class="stats" id="stats"></div>
<div class="grid">
  <div class="card"><h2>Importancia de Variables</h2><div class="chart" id="ch1"></div></div>
  <div class="card"><h2>Matriz de Confusion</h2><div class="chart" id="ch2"></div></div>
</div>
<div class="params" id="info"></div>
<script>
var metrics=', metrics_json, ',imp=', imp_json, ',conf=', conf_json, ',cls=', cls_json, ',params=', params_json, ';
var s="";for(var k in metrics){var v=metrics[k];if(typeof v==="number")v=v.toFixed(4);s+=\'<div class="st"><div class="v">\'+v+\'</div><div class="l">\'+k+\'</div></div>\';}
document.getElementById("stats").innerHTML=s;
if(imp.length){var n=imp.map(x=>x[0]).reverse(),v=imp.map(x=>x[1]).reverse();Plotly.newPlot("ch1",[{y:n,x:v,type:"bar",orientation:"h",marker:{color:"#a8e600"}}],{paper_bgcolor:"#383838",plot_bgcolor:"#383838",font:{color:"#b0b0b0",size:10},xaxis:{gridcolor:"#4a4a4a"},yaxis:{gridcolor:"#4a4a4a"},margin:{t:5,r:10,b:30,l:80}},{responsive:true})}
else{document.getElementById("ch1").innerHTML=\'<p style="color:#555;padding:20px">No disponible</p>\'}
if(conf.length&&cls.length){Plotly.newPlot("ch2",[{z:conf,x:cls,y:cls,type:"heatmap",colorscale:[[0,"#2d2d2d"],[1,"#a8e600"]],showscale:false}],{paper_bgcolor:"#383838",plot_bgcolor:"#383838",font:{color:"#b0b0b0",size:10},xaxis:{title:"Predicho"},yaxis:{title:"Real"},margin:{t:5,r:10,b:40,l:50}},{responsive:true})}
else{document.getElementById("ch2").innerHTML=\'<p style="color:#555;padding:20px">No disponible</p>\'}
var p="<b>Modelo:</b> ', model_name, '<br>";for(var k in params)p+="<b>"+k+":</b> "+params[k]+"<br>";
document.getElementById("info").innerHTML=p;
</script></body></html>')
    path <- "C:/NEVEN/workspace/ml-report.html"
    writeLines(html, path, useBytes = TRUE)
    return(path)
}

RandomForest <- function(SetDatosX, SetDatosY, ntree = 500, TipoOutput = 0) {
    if (!requireNamespace("randomForest", quietly = TRUE)) {
        return("Instale randomForest")
    }
    TipoOutput <- as.integer(TipoOutput)
    if (TipoOutput == 0) {
        return(c(
            paste0("=== Random Forest (n=", ntree, ") -- Outputs Disponibles ==="),
            "[0] Esta lista",
            "[1] Metricas del modelo",
            "[2] Importancia de variables",
            "[3] Predicciones del modelo",
            "[4] Confusion / OOB",
            "[5] Reporte"
        ))
    }
    X <- as.data.frame(SetDatosX)
    y <- if (is.matrix(SetDatosY)) as.vector(SetDatosY) else SetDatosY
    es_clasif <- is.factor(y) || is.character(y) || length(unique(y)) <= 10
    if (es_clasif) y <- as.factor(y)
    modelo <- randomForest::randomForest(X, y, ntree = as.integer(ntree), importance = TRUE)
    if (TipoOutput == 1) {
        pred <- predict(modelo)
        if (es_clasif) {
            acc <- sum(pred == y) / length(y)
            return(c(
                paste0("=== Random Forest (n=", ntree, ") -- Metricas ==="),
                paste("Accuracy:", round(acc * 100, 2), "%"),
                paste("N:", length(y)),
                paste("Variables:", ncol(X)),
                paste("Clases:", paste(levels(y), collapse=", "))
            ))
        } else {
            return(c(
                paste0("=== Random Forest Regresion (n=", ntree, ") ==="),
                paste("R2:", round(modelo$rsq[ntree], 4)),
                paste("N:", length(y))
            ))
        }
    }
    if (TipoOutput == 2) {
        imp <- randomForest::importance(modelo)
        gini_col <- ncol(imp)
        imp_vals <- imp[, gini_col]
        imp_norm <- imp_vals / max(imp_vals)
        ord <- order(imp_norm, decreasing = TRUE)
        resultado <- c(paste0("=== Random Forest (n=", ntree, ") -- Importancia de Variables ==="))
        for (i in ord) {
            bar <- paste(rep("#", round(imp_norm[i] * 40)), collapse = "")
            resultado <- c(resultado, sprintf("  %s     %.4f %s", rownames(imp)[i], imp_norm[i], bar))
        }
        return(resultado)
    }
    if (TipoOutput == 3) {
        return(as.character(predict(modelo)))
    }
    if (TipoOutput == 4) {
        pred <- predict(modelo)
        if (es_clasif) {
            cm <- table(Real=y, Predicho=pred)
            cls <- levels(y)
            resultado <- c(paste0("=== Random Forest (n=", ntree, ") -- Matriz de Confusion ==="),
                           paste("Real\\Pred |", paste(cls, collapse=" | ")))
            for (i in seq_along(cls)) {
                resultado <- c(resultado, paste(cls[i], "|", paste(cm[i,], collapse=" | ")))
            }
            acc <- sum(pred == y) / length(y)
            resultado <- c(resultado, "", paste("Accuracy:", round(acc*100, 2), "%"))
            return(resultado)
        }
    }
    if (TipoOutput == 5) {
        pred <- predict(modelo)
        acc <- sum(pred == y) / length(y)
        imp <- randomForest::importance(modelo)
        gini_col <- ncol(imp)
        imp_vals <- imp[, gini_col]
        imp_norm <- imp_vals / max(imp_vals)
        ord <- order(imp_norm, decreasing = TRUE)
        imp_df <- data.frame(name=rownames(imp)[ord], val=round(imp_norm[ord], 4), stringsAsFactors=FALSE)
        cm <- as.matrix(table(Real=y, Predicho=pred))
        cls <- levels(y)
        metrics <- list(Accuracy=round(acc, 4), N=length(y), Variables=ncol(X), Arboles=as.integer(ntree))
        params <- list(Algoritmo="Random Forest", Arboles=as.character(ntree), Plataforma="R / randomForest")
        return(.ml_html_report("Random Forest", metrics, imp_df, cm, cls, params))
    }
    return("TipoOutput no valido")
}

KNN <- function(SetDatosX, SetDatosY, K = 5, TipoOutput = 0) {
    if (!requireNamespace("class", quietly = TRUE)) {
        return("Instale class: =R.instalar(\"class\")")
    }
    TipoOutput <- as.integer(TipoOutput)
    if (TipoOutput == 0) {
        return(c(
            paste0("=== KNN (K=", K, ") -- Outputs Disponibles ==="),
            "[0] Esta lista",
            "[1] Metricas del modelo (Accuracy)",
            "[2] (No disponible para KNN)",
            "[3] Predicciones del modelo",
            "[4] Matriz de confusion",
            "[5] Reporte visual en Viewer"
        ))
    }
    X <- as.matrix(SetDatosX)
    y <- as.factor(if (is.matrix(SetDatosY)) as.vector(SetDatosY) else SetDatosY)
    k <- as.integer(K)
    pred_loo <- class::knn.cv(X, y, k = k)
    acc <- sum(pred_loo == y) / length(y)
    if (TipoOutput == 1) {
        return(c(
            paste0("=== KNN (K=", k, ") -- Metricas ==="),
            paste("Accuracy LOO-CV:", round(acc * 100, 2), "%"),
            paste("N:", length(y)),
            paste("Variables:", ncol(X)),
            paste("Clases:", paste(levels(y), collapse = ", "))
        ))
    }
    if (TipoOutput == 2) {
        return("(Importancia no disponible para KNN)")
    }
    if (TipoOutput == 3) {
        return(as.character(pred_loo))
    }
    if (TipoOutput == 4) {
        cm <- table(Real=y, Predicho=pred_loo)
        cls <- levels(y)
        resultado <- c(paste0("=== KNN (K=", k, ") -- Matriz de Confusion ==="),
                       paste("Real\\Pred |", paste(cls, collapse=" | ")))
        for (i in seq_along(cls)) {
            resultado <- c(resultado, paste(cls[i], "|", paste(cm[i,], collapse=" | ")))
        }
        resultado <- c(resultado, "", paste("Accuracy:", round(acc*100, 2), "%"))
        return(resultado)
    }
    if (TipoOutput == 5) {
        cm <- as.matrix(table(Real=y, Predicho=pred_loo))
        cls <- levels(y)
        metrics <- list(Accuracy=round(acc, 4), N=length(y), Variables=ncol(X), K=k)
        params <- list(Algoritmo="K-Nearest Neighbors", K=as.character(k), Plataforma="R / class")
        return(.ml_html_report("KNN", metrics, NULL, cm, cls, params))
    }
    return("TipoOutput no valido")
}

GradientBoosting <- function(SetDatosX, SetDatosY, n_trees = 100, TipoOutput = 0) {
    if (!requireNamespace("gbm", quietly = TRUE)) {
        return("Instale gbm: =R.instalar(\"gbm\")")
    }
    TipoOutput <- as.integer(TipoOutput)
    if (TipoOutput == 0) {
        return(c(
            paste0("=== Gradient Boosting (n=", n_trees, ") -- Outputs Disponibles ==="),
            "[0] Esta lista",
            "[1] Metricas del modelo",
            "[2] Importancia de variables",
            "[3] Predicciones del modelo",
            "[4] (No disponible)",
            "[5] Reporte visual en Viewer"
        ))
    }
    X <- as.data.frame(SetDatosX)
    y <- if (is.matrix(SetDatosY)) as.vector(SetDatosY) else SetDatosY
    es_clasif <- is.factor(y) || is.character(y) || length(unique(y)) <= 5
    datos <- cbind(X, .target = if(es_clasif) as.numeric(as.factor(y)) - 1 else as.numeric(y))
    distrib <- if(es_clasif) "bernoulli" else "gaussian"
    modelo <- gbm::gbm(.target ~ ., data = datos, distribution = distrib,
                        n.trees = as.integer(n_trees), interaction.depth = 3,
                        shrinkage = 0.1, cv.folds = 3, verbose = FALSE)
    best_iter <- gbm::gbm.perf(modelo, method = "cv", plot.it = FALSE)
    if (TipoOutput == 1) {
        resultado <- c(
            paste0("=== Gradient Boosting (n=", n_trees, ") -- Metricas ==="),
            paste("Distribucion:", distrib),
            paste("Mejor iteracion (CV):", best_iter),
            paste("N:", nrow(datos))
        )
        if (!es_clasif) {
            pred <- predict(modelo, n.trees = best_iter)
            r2 <- 1 - sum((datos$.target - pred)^2) / sum((datos$.target - mean(datos$.target))^2)
            resultado <- c(resultado, paste("R2:", round(r2, 4)))
        }
        return(resultado)
    }
    if (TipoOutput == 2) {
        imp <- summary(modelo, plotit = FALSE)
        imp_norm <- imp$rel.inf / max(imp$rel.inf)
        resultado <- c(paste0("=== Gradient Boosting (n=", n_trees, ") -- Importancia de Variables ==="))
        for (i in seq_len(nrow(imp))) {
            bar <- paste(rep("#", round(imp_norm[i] * 40)), collapse = "")
            resultado <- c(resultado, sprintf("  %s     %.4f %s", imp$var[i], imp_norm[i], bar))
        }
        return(resultado)
    }
    if (TipoOutput == 3) {
        return(as.character(predict(modelo, n.trees = best_iter)))
    }
    if (TipoOutput == 4) {
        if (es_clasif) {
            pred <- ifelse(predict(modelo, n.trees = best_iter) > 0.5, 1, 0)
            real <- datos$.target
            cm <- table(Real=real, Predicho=pred)
            resultado <- c(paste0("=== Gradient Boosting (n=", n_trees, ") -- Matriz de Confusion ==="))
            resultado <- c(resultado, paste("  0 vs 1:", paste(cm, collapse=" | ")))
            resultado <- c(resultado, "", paste("N:", length(real)))
            return(resultado)
        }
        return("(Confusion no disponible para regresion)")
    }
    if (TipoOutput == 5) {
        imp_df <- NULL
        imp_s <- summary(modelo, plotit = FALSE)
        if (nrow(imp_s) > 0) {
            imp_norm <- imp_s$rel.inf / max(imp_s$rel.inf)
            imp_df <- data.frame(name=as.character(imp_s$var), val=round(imp_norm, 4), stringsAsFactors=FALSE)
        }
        cm_data <- NULL; cls <- NULL
        if (es_clasif) {
            pred_gb <- ifelse(predict(modelo, n.trees = best_iter) > 0.5, 1, 0)
            cm_data <- as.matrix(table(Real=datos$.target, Predicho=pred_gb))
            cls <- c("0", "1")
        }
        metrics <- list(N=nrow(datos), Variables=ncol(X), Estimadores=as.integer(n_trees), MejorIter=best_iter)
        params <- list(Algoritmo="Gradient Boosting", Estimadores=as.character(n_trees), Distribucion=distrib, Plataforma="R / gbm")
        return(.ml_html_report("Gradient Boosting", metrics, imp_df, cm_data, cls, params))
    }
    return("TipoOutput no valido")
}

RedNeuronal <- function(SetDatosX, SetDatosY, size = 10, TipoOutput = 0) {
    if (!requireNamespace("nnet", quietly = TRUE)) {
        return("Instale nnet: =R.instalar(\"nnet\")")
    }
    TipoOutput <- as.integer(TipoOutput)
    if (TipoOutput == 0) {
        return(c(
            paste0("=== Red Neuronal (size=", size, ") -- Outputs Disponibles ==="),
            "[0] Esta lista",
            "[1] Metricas del modelo",
            "[2] (No disponible)",
            "[3] Predicciones del modelo",
            "[4] Matriz de confusion",
            "[5] Reporte visual en Viewer"
        ))
    }
    X <- as.data.frame(SetDatosX)
    y <- if (is.matrix(SetDatosY)) as.vector(SetDatosY) else SetDatosY
    es_clasif <- is.factor(y) || is.character(y) || length(unique(y)) <= 10
    datos <- cbind(X, .target = if(es_clasif) as.factor(y) else as.numeric(y))
    if (es_clasif) {
        modelo <- nnet::nnet(.target ~ ., data = datos, size = as.integer(size), maxit = 500, trace = FALSE)
        pred <- predict(modelo, type = "class")
        acc <- sum(pred == y) / length(y)
        if (TipoOutput == 1) {
            return(c(
                paste0("=== Red Neuronal (size=", size, ") -- Metricas ==="),
                paste("Accuracy:", round(acc * 100, 2), "%"),
                paste("N:", length(y)),
                paste("Neuronas ocultas:", size)
            ))
        }
        if (TipoOutput == 2) {
            return(c(
                paste0("=== Red Neuronal (size=", size, ") -- Arquitectura ==="),
                paste("Neuronas entrada:", ncol(X)),
                paste("Neuronas ocultas:", size),
                paste("Neuronas salida:", length(levels(as.factor(y)))),
                paste("Pesos totales:", length(modelo$wts))
            ))
        }
        if (TipoOutput == 3) return(as.character(pred))
        if (TipoOutput == 4) {
            cm <- table(Real=as.factor(y), Predicho=as.factor(pred))
            cls <- levels(as.factor(y))
            resultado <- c(paste0("=== Red Neuronal -- Matriz de Confusion ==="),
                           paste("Real\\Pred |", paste(cls, collapse=" | ")))
            for (i in seq_along(cls)) {
                resultado <- c(resultado, paste(cls[i], "|", paste(cm[i,], collapse=" | ")))
            }
            resultado <- c(resultado, "", paste("Accuracy:", round(acc*100, 2), "%"))
            return(resultado)
        }
    } else {
        modelo <- nnet::nnet(.target ~ ., data = datos, size = as.integer(size), linout = TRUE, maxit = 500, trace = FALSE)
        pred <- predict(modelo)
        r2 <- 1 - sum((datos$.target - pred)^2) / sum((datos$.target - mean(datos$.target))^2)
        if (TipoOutput == 1) {
            return(c(
                paste0("=== Red Neuronal Regresion (size=", size, ") -- Metricas ==="),
                paste("R2:", round(r2, 4)),
                paste("N:", nrow(datos))
            ))
        }
        if (TipoOutput == 2) {
            return(c(
                paste0("=== Red Neuronal (size=", size, ") -- Arquitectura ==="),
                paste("Neuronas entrada:", ncol(X)),
                paste("Neuronas ocultas:", size),
                paste("Neuronas salida:", length(levels(as.factor(y)))),
                paste("Pesos totales:", length(modelo$wts))
            ))
        }
        if (TipoOutput == 3) return(as.character(pred))
    }
    if (TipoOutput == 5) {
        cm_data <- NULL; cls <- NULL
        if (es_clasif) {
            pred_nn <- predict(modelo, type = "class")
            acc_nn <- sum(pred_nn == y) / length(y)
            cm_data <- as.matrix(table(Real=as.factor(y), Predicho=as.factor(pred_nn)))
            cls <- levels(as.factor(y))
            metrics <- list(Accuracy=round(acc_nn, 4), N=length(y), Neuronas=as.integer(size))
        } else {
            metrics <- list(R2=round(r2, 4), N=nrow(datos), Neuronas=as.integer(size))
        }
        params <- list(Algoritmo="Red Neuronal (MLP)", Neuronas=as.character(size), Plataforma="R / nnet")
        return(.ml_html_report("Red Neuronal", metrics, NULL, cm_data, cls, params))
    }
    return("TipoOutput no valido")
}

ACP <- function(SetDatosX, n_componentes = 2, TipoOutput = 0) {
    TipoOutput <- as.integer(TipoOutput)
    X <- as.matrix(SetDatosX)
    nc <- min(as.integer(n_componentes), ncol(X), nrow(X))
    if (TipoOutput == 0) {
        return(c(
            paste0("=== ACP (n=", nc, ") -- Outputs Disponibles ==="),
            "[0] Esta lista",
            "[1] Varianza explicada por componente",
            "[2] Loadings (pesos)",
            "[3] Coordenadas (scores)",
            "[4] Eigenvalues",
            "[5] Reporte visual en Viewer"
        ))
    }
    pca <- prcomp(X, center = TRUE, scale. = TRUE, rank. = nc)
    var_exp <- (pca$sdev^2) / sum(pca$sdev^2)
    if (TipoOutput == 1) {
        resultado <- c(paste0("=== ACP (n=", nc, ") -- Varianza Explicada ==="))
        acum <- 0
        for (i in seq_len(nc)) {
            acum <- acum + var_exp[i]
            resultado <- c(resultado, sprintf("  PC%d: %.2f%% (acum: %.2f%%)", i, var_exp[i]*100, acum*100))
        }
        resultado <- c(resultado, "", sprintf("Total: %.2f%%", acum*100))
        return(resultado)
    }
    if (TipoOutput == 2) {
        resultado <- c("=== ACP -- Loadings ===")
        for (i in seq_len(nc)) {
            vals <- paste(round(pca$rotation[,i], 4), collapse = ", ")
            resultado <- c(resultado, paste0("  PC", i, ": ", vals))
        }
        return(resultado)
    }
    if (TipoOutput == 3) {
        return(pca$x[, seq_len(nc)])
    }
    if (TipoOutput == 4) {
        resultado <- c("=== ACP -- Eigenvalues ===")
        for (i in seq_along(pca$sdev)) {
            resultado <- c(resultado, sprintf("  L%d: %.4f", i, pca$sdev[i]^2))
        }
        return(resultado)
    }
    if (TipoOutput == 5) {
        var_exp <- (pca$sdev^2) / sum(pca$sdev^2)
        loadings_df <- data.frame(
            name=paste0("PC", seq_len(nc)),
            val=round(var_exp[seq_len(nc)], 4),
            stringsAsFactors=FALSE
        )
        metrics <- list(Componentes=nc, VarTotal=round(sum(var_exp[seq_len(nc)])*100, 2), N=nrow(X), Variables=ncol(X))
        params <- list(Algoritmo="ACP / PCA", Componentes=as.character(nc), Plataforma="R / prcomp")
        return(.ml_html_report("ACP (PCA)", metrics, loadings_df, NULL, NULL, params))
    }
    return("TipoOutput no valido")
}
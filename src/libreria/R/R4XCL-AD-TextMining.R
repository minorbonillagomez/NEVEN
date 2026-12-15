#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# TEXT MINING                                          +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

AnalizarTexto <- function(
                          RUTA_FL=NULL,
                          RUTA_SW=NULL,
                          MAXWORDS=200, 
                          QPALABRASRESUMEN=100,
                          IDIOMA=1,
                          TipoOutput=0
                          )
{
  #http://www.sthda.com/english/wiki/text-mining-and-word-cloud-fundamentals-in-r-5-simple-steps-you-should-know
  
  library(tm)
  library(SnowballC)
  library(wordcloud)
  library(RColorBrewer)
  require(svDialogs)
  require(tcltk)
  
  #print(file.choose(new = FALSE))

  
  #-------------------------->>>   
  # [1] PREPARACION DE DATOS Y PARAMETROS  
  #-------------------------->>>  
  
  set.seed(123456)

  IDIOMA         = c("spanish","english")
  
  #-------------------------->>> 
  # [2] PROCEDIMIENTO ANALITICO
  #-------------------------->>> 

  text     = readLines(RUTA_FL)
  docs     = Corpus(VectorSource(text))
  
  toSpace <- content_transformer(function (x , pattern ) gsub(pattern, " ", x))
  docs    <- tm_map(docs, toSpace, "/")
  docs    <- tm_map(docs, toSpace, "@")
  docs    <- tm_map(docs, toSpace, "\\|")
  
  # Convert the text to lower case
  docs <- tm_map(docs, content_transformer(tolower))

  # Remove numbers
  docs <- tm_map(docs, removeNumbers)
  
  # Remove english common stopwords
  docs <- tm_map(docs, removeWords, stopwords(IDIOMA[1]))
  
  # Remove your own stop word specify your stopwords as a character vector
  
  if (!is.null(RUTA_SW)) {
    StopWords = readLines(RUTA_SW)
    docs <- tm_map(docs, removeWords, StopWords)
  }
  
  # Remove punctuations
  docs <- tm_map(docs, removePunctuation)
  
  # Eliminate extra white spaces
  docs <- tm_map(docs, stripWhitespace)
  
  # Text stemming
  docs <- tm_map(docs, stemDocument)
  
  dtm <- TermDocumentMatrix(docs)
  m   <- as.matrix(dtm)
  v   <- sort(rowSums(m),decreasing=TRUE)
  d   <- data.frame(word = names(v),freq=v)
  
  #-------------------------->>> 
  # [3] PREPARACION DE RESULTADOS
  #-------------------------->>> 
  
  if (TipoOutput == 0){
    
    OutPut = "WordCloud"
  
  }else if(TipoOutput == 1){   
    
    # La nube de palabras no tiene equivalente Plotly: el helper del visor captura el dibujo
    OutPut = .neven_visor(
      function() wordcloud(
                    words = d$word, 
                    freq = d$freq, 
                    min.freq = 1,
                    max.words=MAXWORDS, 
                    random.order=FALSE, 
                    rot.per=0.35, 
                    colors=brewer.pal(8, "Dark2")
                    ),
      nombre = "TM_TextMining.1", titulo = "Nube de palabras", huella = basename(RUTA_FL))
  }else if(TipoOutput == 2){   
    
    OutPut = head(d, QPALABRASRESUMEN) 
    
  }else if(TipoOutput == 3){
    top = head(d, 10)
    OutPut = .neven_visor(
      list(data = list(list(type = "bar", orientation = "h",
                            x = I(as.numeric(rev(top$freq))), y = I(as.character(rev(top$word))),
                            marker = list(color = "#e74c3c"))),
           layout = list(title = list(text = "Palabras mas frecuentes"),
                         xaxis = list(title = list(text = "Frecuencia")),
                         yaxis = list(type = "category"))),
      nombre = "TM_TextMining.3", titulo = "Palabras mas frecuentes", huella = basename(RUTA_FL))
  }else if(TipoOutput == 4){   
  
    OutPut = findFreqTerms(dtm, lowfreq = 4)
    
  }else{   
  
    OutPut = "Revisar parámetros disponibles" 
    
  }  
  
  #_________________________________________________________________   
  # [4] RESULTADO FINAL
  #_________________________________________________________________
  
  return(OutPut)
  
}

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++    
# FIN DE PROCEDIMIENTO                                 +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++ 

attr(AnalizarTexto, "description") <- list(
  Detalle = "Analiza un archivo de texto y calcula frecuencias de palabras o genera una nube de palabras",
  RUTA_FL = "Ruta del archivo de texto a procesar",
  RUTA_SW = "Ruta del archivo con las palabras por excluir",
  MAXWORDS = "Cantidad m\u00e1xima de palabras a procesar (200:Default)",
  QPALABRASRESUMEN = "Cantidad de palabras a mostrar en el resultado (100:Default)",
  IDIOMA = "1:Espa\u00f1ol, 2:Ingl\u00e9s (1:Default)",
  TipoOutput = "0:Nube de palabras, 1:Frecuencia (tabla), 2:Frecuencia (gr\u00e1fico), 3:T\u00e9rminos frecuentes"
)
attr(AnalizarTexto, "category") <- "Miner\u00eda de texto"
# Nombre anterior (D6): =R.TM_TextMining() sigue funcionando como alias de =R.AnalizarTexto().
TM_TextMining <- AnalizarTexto

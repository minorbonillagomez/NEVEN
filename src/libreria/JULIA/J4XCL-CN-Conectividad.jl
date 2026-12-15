#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# J4XCL - CONECTIVIDAD Y MANEJO DE DATOS               +
# CSV, JSON, transformaciones, utilidades              +
# Paquetes: stdlib (DelimitedFiles, Dates)             +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

using DelimitedFiles
using Dates

# =====================================================
# PROCEDIMIENTOS DISPONIBLES
# =====================================================

const PROC_ARCHIVOS = [
    "[01] Leer archivo CSV",
    "[02] Escribir datos a CSV",
    "[03] Leer archivo de texto delimitado",
    "[04] Información del archivo",
    "[05] Listar archivos en directorio"
]

const PROC_TRANSFORMACION = [
    "[01] Transponer datos",
    "[02] Ordenar por columna",
    "[03] Filtrar filas por condición",
    "[04] Seleccionar columnas",
    "[05] Agregar columna calculada",
    "[06] Valores únicos de columna",
    "[07] Frecuencias (tabla de conteo)",
    "[08] Unir dos tablas (horizontal)",
    "[09] Pivotar datos (reshape)"
]

const PROC_UTILIDADES = [
    "[01] Fecha y hora actual",
    "[02] Generar secuencia numérica",
    "[03] Generar datos aleatorios (Normal)",
    "[04] Generar datos aleatorios (Uniforme)",
    "[05] Tabla de frecuencias cruzadas",
    "[06] Buscar y reemplazar en datos",
    "[07] Redondear datos",
    "[08] Convertir tipos de datos"
]

# =====================================================
# ARCHIVOS Y DATOS
# =====================================================

"""
Lectura y escritura de archivos CSV y de texto, informacion de archivos y listado de carpetas.

# Arguments
- `Ruta`: Ruta del archivo; con TipoOutput 5, ruta de la carpeta.
- `Datos`: Rango de celdas a escribir. Solo se usa con TipoOutput 2.
- `Delimitador`: Caracter separador de columnas para TipoOutput 3 (Default coma).
- `TipoOutput`: 0 lista los procedimientos. 1 leer CSV, 2 escribir CSV, 3 leer con delimitador, 4 informacion del archivo, 5 listar carpeta.
"""
function JC_Archivos(Ruta="", Datos=nothing, Delimitador=",", TipoOutput=0)

    TipoOutput = Int(TipoOutput)

    if TipoOutput == 0
        return PROC_ARCHIVOS
    end

    ruta = string(Ruta)

    if TipoOutput == 1
        # Leer CSV
        if !isfile(ruta)
            return "Error: Archivo no encontrado: $ruta"
        end
        try
            data = readdlm(ruta, ',')
            return data
        catch e
            return "Error leyendo CSV: " * string(e)
        end

    elseif TipoOutput == 2
        # Escribir CSV
        if isnothing(Datos)
            return "Error: Datos es requerido para escribir"
        end
        try
            writedlm(ruta, Datos, ',')
            return "Archivo escrito: $ruta"
        catch e
            return "Error escribiendo CSV: " * string(e)
        end

    elseif TipoOutput == 3
        # Leer archivo delimitado
        if !isfile(ruta)
            return "Error: Archivo no encontrado: $ruta"
        end
        delim = length(string(Delimitador)) > 0 ? string(Delimitador)[1] : ','
        try
            data = readdlm(ruta, delim)
            return data
        catch e
            return "Error leyendo archivo: " * string(e)
        end

    elseif TipoOutput == 4
        # Información del archivo
        if !isfile(ruta)
            return "Error: Archivo no encontrado: $ruta"
        end
        info = stat(ruta)
        resultado = [
            "=== INFORMACIÓN DEL ARCHIVO ===",
            "Ruta: $ruta",
            "Tamaño: " * string(info.size) * " bytes",
            "Modificado: " * string(Dates.unix2datetime(info.mtime)),
            "Creado: " * string(Dates.unix2datetime(info.ctime))
        ]
        return resultado

    elseif TipoOutput == 5
        # Listar archivos en directorio
        if !isdir(ruta)
            return "Error: Directorio no encontrado: $ruta"
        end
        archivos = readdir(ruta)
        resultado = vcat(
            ["=== ARCHIVOS EN $ruta ==="],
            ["Total: $(length(archivos)) archivos"],
            archivos
        )
        return resultado

    else
        return "TipoOutput no válido. Use 0 para ver procedimientos disponibles."
    end
end

# =====================================================
# TRANSFORMACIÓN DE DATOS
# =====================================================

"""
Transformacion de datos tabulares: transponer, ordenar, filtrar, seleccionar columnas, unicos, frecuencias, unir y pivotar.

# Arguments
- `Datos`: Rango de datos a transformar.
- `Columna`: Numero de columna (Default 1). En seleccionar admite un vector de columnas.
- `Valor`: Valor de filtro (filtrar) o segunda tabla (unir). Opcional.
- `TipoOutput`: 0 lista los procedimientos. 1 transponer, 2 ordenar, 3 filtrar, 4 seleccionar, 5 columna calculada, 6 unicos, 7 frecuencias, 8 unir, 9 pivotar.
"""
function Transformar(Datos, Columna=1, Valor=nothing, TipoOutput=0)

    TipoOutput = Int(TipoOutput)

    if TipoOutput == 0
        return PROC_TRANSFORMACION
    end

    D = Datos

    if TipoOutput == 1
        # Transponer
        if isa(D, AbstractMatrix)
            return permutedims(D)
        elseif isa(D, AbstractVector)
            return reshape(D, 1, :)
        else
            return "Error: Datos debe ser una matriz o vector"
        end

    elseif TipoOutput == 2
        # Ordenar por columna
        if !isa(D, AbstractMatrix)
            return sort(vec(D))
        end
        col = Int(Columna)
        if col < 1 || col > size(D, 2)
            return "Error: Columna $col fuera de rango (1-$(size(D,2)))"
        end
        idx = sortperm(D[:, col])
        return D[idx, :]

    elseif TipoOutput == 3
        # Filtrar filas donde columna == valor
        if !isa(D, AbstractMatrix)
            return "Error: Datos debe ser una matriz"
        end
        col = Int(Columna)
        if isnothing(Valor)
            return "Error: Valor de filtro es requerido"
        end
        mask = D[:, col] .== Valor
        return D[mask, :]

    elseif TipoOutput == 4
        # Seleccionar columnas
        if !isa(D, AbstractMatrix)
            return D
        end
        if isa(Columna, AbstractArray)
            cols = Int.(vec(Columna))
        else
            cols = [Int(Columna)]
        end
        return D[:, cols]

    elseif TipoOutput == 5
        # Agregar columna calculada (suma de todas las columnas numéricas)
        if !isa(D, AbstractMatrix)
            return "Error: Datos debe ser una matriz"
        end
        D_float = try
            Float64.(D)
        catch
            return "Error: Los datos deben ser numéricos"
        end
        nueva_col = sum(D_float, dims=2)
        return hcat(D, nueva_col)

    elseif TipoOutput == 6
        # Valores únicos
        if isa(D, AbstractMatrix)
            col = Int(Columna)
            return unique(D[:, col])
        else
            return unique(vec(D))
        end

    elseif TipoOutput == 7
        # Tabla de frecuencias
        if isa(D, AbstractMatrix)
            col = Int(Columna)
            vals = D[:, col]
        else
            vals = vec(D)
        end
        unicos = unique(vals)
        resultado = vcat(
            ["Valor\tFrecuencia\t%"],
            [string(v, "\t", count(==(v), vals), "\t",
                round(count(==(v), vals) / length(vals) * 100, digits=1), "%")
             for v in sort(unicos)]
        )
        return resultado

    elseif TipoOutput == 8
        # Unir dos tablas horizontalmente
        if isnothing(Valor)
            return "Error: Pase la segunda tabla en el parámetro Valor"
        end
        D2 = Valor
        if size(D, 1) != size(D2, 1)
            return "Error: Las tablas deben tener el mismo número de filas"
        end
        return hcat(D, D2)

    elseif TipoOutput == 9
        # Pivotar (reshape): de largo a ancho
        if !isa(D, AbstractMatrix)
            return "Error: Datos debe ser una matriz"
        end
        n = size(D, 1)
        p = size(D, 2)
        new_cols = Int(Columna) > 0 ? Int(Columna) : p
        new_rows = Int(ceil(n * p / new_cols))
        flat = vec(permutedims(D))
        # Pad si es necesario
        while length(flat) < new_rows * new_cols
            push!(flat, 0)
        end
        return reshape(flat[1:new_rows*new_cols], new_rows, new_cols)

    else
        return "TipoOutput no válido. Use 0 para ver procedimientos disponibles."
    end
end

# =====================================================
# UTILIDADES
# =====================================================

"""
Utilidades generales: fecha y hora, secuencias, numeros aleatorios, cruce de vectores, buscar y reemplazar, redondeo y conversion de tipos.

# Arguments
- `Dato1`: Primer dato: inicio (TipoOutput 2), cantidad n (3 y 4), primer vector (5) o datos (6 a 8). No se usa en 1.
- `Dato2`: Segundo dato: fin (2), media (3), minimo (4), segundo vector (5), texto a buscar (6) o decimales (7).
- `Dato3`: Tercer dato: paso (2), desviacion estandar (3), maximo (4) o texto de reemplazo (6).
- `TipoOutput`: 0 lista los procedimientos. 1 fecha y hora, 2 secuencia, 3 normal, 4 uniforme, 5 cruzada, 6 reemplazar, 7 redondear, 8 convertir tipos.
"""
function JC_Utilidades(Dato1=0, Dato2=0, Dato3=0, TipoOutput=0)

    TipoOutput = Int(TipoOutput)

    if TipoOutput == 0
        return PROC_UTILIDADES
    end

    if TipoOutput == 1
        # Fecha y hora actual
        ahora = now()
        resultado = [
            "Fecha: " * Dates.format(ahora, "yyyy-mm-dd"),
            "Hora: " * Dates.format(ahora, "HH:MM:SS"),
            "Día de semana: " * string(dayofweek(ahora)),
            "Día del año: " * string(dayofyear(ahora)),
            "Semana del año: " * string(week(ahora)),
            "Timestamp: " * string(datetime2unix(ahora))
        ]
        return resultado

    elseif TipoOutput == 2
        # Generar secuencia numérica
        inicio = Float64(Dato1)
        fin_val = Float64(Dato2)
        paso = Float64(Dato3)
        if paso == 0; paso = 1.0; end
        return collect(inicio:paso:fin_val)

    elseif TipoOutput == 3
        # Datos aleatorios Normal(μ, σ)
        n = Int(Dato1) > 0 ? Int(Dato1) : 100
        mu = Float64(Dato2)
        sigma = Float64(Dato3) > 0 ? Float64(Dato3) : 1.0
        return mu .+ sigma .* randn(n)

    elseif TipoOutput == 4
        # Datos aleatorios Uniforme(a, b)
        n = Int(Dato1) > 0 ? Int(Dato1) : 100
        a = Float64(Dato2)
        b = Float64(Dato3) > a ? Float64(Dato3) : a + 1.0
        return a .+ (b - a) .* rand(n)

    elseif TipoOutput == 5
        # Tabla de frecuencias cruzadas
        # Dato1 y Dato2 son vectores
        if !isa(Dato1, AbstractArray) || !isa(Dato2, AbstractArray)
            return "Error: Dato1 y Dato2 deben ser vectores"
        end
        v1 = vec(Dato1)
        v2 = vec(Dato2)
        u1 = sort(unique(v1))
        u2 = sort(unique(v2))
        resultado = ["\t" * join(string.(u2), "\t")]
        for val1 in u1
            counts = [count(i -> v1[i] == val1 && v2[i] == val2, 1:length(v1)) for val2 in u2]
            push!(resultado, string(val1, "\t", join(string.(counts), "\t")))
        end
        return resultado

    elseif TipoOutput == 6
        # Buscar y reemplazar
        if !isa(Dato1, AbstractArray)
            return "Error: Dato1 debe ser los datos"
        end
        D = Dato1
        buscar = Dato2
        reemplazar = Dato3
        return replace(D, buscar => reemplazar)

    elseif TipoOutput == 7
        # Redondear datos
        if !isa(Dato1, AbstractArray)
            return round(Float64(Dato1), digits=Int(Dato2))
        end
        decimales = Int(Dato2) >= 0 ? Int(Dato2) : 2
        return round.(Float64.(Dato1), digits=decimales)

    elseif TipoOutput == 8
        # Convertir tipos
        if !isa(Dato1, AbstractArray)
            return "Error: Dato1 debe ser los datos"
        end
        try
            return Float64.(Dato1)
        catch
            return string.(Dato1)
        end

    else
        return "TipoOutput no válido. Use 0 para ver procedimientos disponibles."
    end
end

#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# FIN DE J4XCL-CN-Conectividad.jl                      +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

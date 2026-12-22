<#
.SYNOPSIS
    Cuenta las lineas de NEVEN con cloc, separando lo que distribuyen los instaladores.
.DESCRIPTION
    Solo lectura sobre el codigo. Escribe en -OutDir:
      listas\*.txt        listas de ficheros por categoria (entrada de cloc --list-file)
      cloc\*.txt|*.csv    salidas crudas de cloc (resumen y --by-file) por categoria
      grupos.csv          fichero -> categoria/grupo
      tablas.md           tablas regeneradas (las que copia informe.md)
    Categorias: A = propio distribuido, C = terceros/generado distribuido o compilado
    dentro de los binarios, T = pruebas (no se distribuyen), E = resto del repo (no
    distribuido por los instaladores).
    Definicion del conjunto distribuido: ver informe.md, seccion 1 (reglas $Rules).
.PARAMETER RepoRoot
    Raiz del repo (por defecto, tres niveles por encima de este script).
.PARAMETER Cloc
    Ruta de cloc.exe (por defecto: PATH o la instalacion de winget).
.PARAMETER OutDir
    Carpeta de resultados (por defecto, la carpeta de este script).
.PARAMETER SinVerificarDist
    Omite la verificacion contra src\Install\Dist (almacen local no versionado).
#>
param(
    [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path,
    [string]$Cloc = '',
    [string]$OutDir = $PSScriptRoot,
    [switch]$SinVerificarDist
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$utf8 = New-Object System.Text.UTF8Encoding($false)

if (-not $Cloc) {
    $cmd = Get-Command cloc -ErrorAction SilentlyContinue
    if ($cmd) { $Cloc = $cmd.Source }
    else {
        $Cloc = Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages\AlDanial.Cloc_Microsoft.Winget.Source_8wekyb3d8bbwe\cloc.exe'
    }
}
if (-not (Test-Path $Cloc)) { throw "cloc.exe no encontrado: $Cloc" }
Set-Location $RepoRoot

$commit = (git rev-parse HEAD).Trim()
$commitShort = (git rev-parse --short HEAD).Trim()
$fecha = Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'
$clocVer = (& $Cloc --version).Trim()

# ---------------------------------------------------------------------------
# 1. Reglas de clasificacion (el primero que coincide gana). Rutas con '/'.
# ---------------------------------------------------------------------------
$Rules = @(
    # Pruebas (no se distribuyen)
    @{ Cat='T'; Group='tests: src/tests';                   Rx='^src/(tests/|conftest\.py$|pytest\.ini$)' },
    @{ Cat='T'; Group='tests: NEVEN-SIM';                   Rx='^src/NEVEN-SIM/tests/' },
    @{ Cat='T'; Group='tests: TaskPane';                    Rx='^src/TaskPane/tests/' },
    @{ Cat='T'; Group='tests: ControlPython/startup';       Rx='^src/ControlPython/startup/test_' },
    # Codigo muerto o duplicado (no se distribuye)
    @{ Cat='E'; Group='legacy no compilado (ControlR/Julia)'; Rx='^src/(ControlR|ControlJulia)/legacy/' },
    @{ Cat='E'; Group='TaskPane/deprecated';                Rx='^src/TaskPane/deprecated/' },
    @{ Cat='E'; Group='Install/scripts (copias de src/startup)'; Rx='^src/Install/scripts/' },
    # Terceros / generado (se distribuye compilado en binarios o como fichero)
    @{ Cat='C'; Group='json11 (Dropbox, MIT) compilado en binarios'; Rx='^src/Common/json11/' },
    @{ Cat='C'; Group='protobuf generado (variable.pb.*)';  Rx='^src/PB/variable\.pb\.' },
    @{ Cat='C'; Group='OfficeTypes (.tlh/.tli generados por #import)'; Rx='^src/OfficeTypes/' },
    @{ Cat='C'; Group='Include (cabeceras mock R/Julia/Excel, solo compilacion)'; Rx='^src/Include/' },
    @{ Cat='C'; Group='Chart Gallery: catalogo anyplot (docs/ontologia/graficos)'; Rx='^docs/ontologia/graficos/' },
    @{ Cat='C'; Group='Chart Gallery: graph.jsonl derivado de anyplot'; Rx='^src/ontology/graficos/' },
    @{ Cat='C'; Group='PDF referencias de paquetes R (CRAN)'; Rx='^src/libreria/DOCUMENTACION/R/' },
    # Propio distribuido
    @{ Cat='A'; Group='C++ y build de los binarios (Core, Common, ControlR/Julia/Python, PB, Ribbon, Addin)'; Rx='^src/(Core/|Common/|ControlR/|ControlJulia/|PB/|Ribbon/|Addin/|CMakeLists\.txt$)|^src/ControlPython/(?!startup/)' },
    @{ Cat='A'; Group='startup (Python/R/Julia de arranque y servidor)'; Rx='^src/(startup/|ControlPython/startup/|scripts/ontology/ontology/chart_ontology\.py$)' },
    @{ Cat='A'; Group='TaskPane (NEVEN Studio)';            Rx='^src/TaskPane/' },
    @{ Cat='A'; Group='CreadorPresentaciones (taskpane/presentaciones)'; Rx='^src/CreadorPresentaciones/' },
    @{ Cat='A'; Group='libreria de funciones R/Julia/Python'; Rx='^src/libreria/(R|JULIA|PYTHON)/' },
    @{ Cat='A'; Group='sidecars y guias de funciones (Install/functions)'; Rx='^src/Install/functions/' },
    @{ Cat='A'; Group='ejemplos (libreria/EJEMPLOS)';        Rx='^src/libreria/EJEMPLOS/' },
    @{ Cat='A'; Group='docs distribuidas (RAG_GUIDE, neven-docs, Docusaurus, agent-context, ontologia)'; Rx='^src/docs/(RAG_GUIDE\.md$|neven-docs\.html$|Docusaurus/|agent-context/|ontologia/)' },
    @{ Cat='A'; Group='ontologias y datos de ontologia';     Rx='^(src/Install/(ontology|data/ontology)/|docs/ontologia/(algebra_lineal|excel|neven)/)' },
    @{ Cat='A'; Group='prompts de IA';                       Rx='^src/Install/prompts/' },
    @{ Cat='A'; Group='instaladores y configuracion (ps1, nsi, json, licencia)'; Rx='^src/Install/(Install-NEVEN\.(ps1|cmd)|Uninstall-NEVEN\.(ps1|cmd)|Set-InstallPermissions\.ps1|Repair-NEVENTaskPane\.ps1|NEVEN-Setup\.nsi|neven-languages\.json|packages-manifest\.json|neven-config\.template\.json|license\.(txt|rtf))$' },
    # No distribuido por los instaladores (referencia)
    @{ Cat='E'; Group='skills (no los copia ningun instalador)'; Rx='^src/skills/' },
    @{ Cat='E'; Group='NEVEN-SIM (XLL aparte, no esta en NSIS ni Sync-Dist)'; Rx='^src/NEVEN-SIM/' },
    @{ Cat='E'; Group='AgentService';                        Rx='^src/AgentService/' },
    @{ Cat='E'; Group='Audiobook';                           Rx='^src/Audiobook/' },
    @{ Cat='E'; Group='src/scripts y src/tools (desarrollo)'; Rx='^src/(scripts|tools)/' },
    @{ Cat='E'; Group='scripts de empaquetado (Build-*, Sync-Dist, Check-NSIS, Deploy-UserDocs)'; Rx='^src/Install/' },
    @{ Cat='E'; Group='src/docs no distribuidas';            Rx='^src/docs/' },
    @{ Cat='E'; Group='src: libreria resto, functions, ontology, otros'; Rx='^src/' },
    @{ Cat='X'; Group='fuera de src (android, .agents, .kiro, docs raiz...)'; Rx='.' }
)

$all = @(git -c core.quotepath=off ls-files)
$map = New-Object System.Collections.ArrayList
foreach ($p in $all) {
    foreach ($r in $Rules) {
        if ($p -match $r.Rx) {
            [void]$map.Add([pscustomobject]@{ Path=$p; Cat=$r.Cat; Group=$r.Group })
            break
        }
    }
}
# Solo los ficheros presentes en el arbol de trabajo
$map = @($map | Where-Object { (New-Object IO.FileInfo (Join-Path $RepoRoot $_.Path)).Exists })

foreach ($d in 'listas','cloc') { New-Item -ItemType Directory -Force (Join-Path $OutDir $d) | Out-Null }
[System.IO.File]::WriteAllText((Join-Path $OutDir 'grupos.csv'),
    (($map | ConvertTo-Csv -NoTypeInformation) -join "`r`n") + "`r`n", $utf8)

# ---------------------------------------------------------------------------
# 2. cloc por categoria (resumen + --by-file)
# ---------------------------------------------------------------------------
$CatNames = [ordered]@{ A='A_propio_distribuido'; C='C_terceros_generado'; T='T_pruebas'; E='E_no_distribuido_src' }
function ParseByFile([string]$path) {
    $out = New-Object System.Collections.ArrayList
    foreach ($ln in [System.IO.File]::ReadLines($path, [Text.Encoding]::UTF8)) {
        if ($ln -match '^([^,]+),(.+),(\d+),(\d+),(\d+)$' -and $Matches[1] -ne 'language' -and $Matches[2] -ne 'SUM') {
            [void]$out.Add([pscustomobject]@{ language=$Matches[1]; filename=$Matches[2].Replace('\','/'); blank=$Matches[3]; comment=$Matches[4]; code=$Matches[5] })
        }
    }
    return @($out)
}
$byFile = @{}
foreach ($c in $CatNames.Keys) {
    $files = @($map | Where-Object { $_.Cat -eq $c } | ForEach-Object { $_.Path })
    $list = Join-Path $OutDir ("listas\{0}.txt" -f $CatNames[$c])
    [System.IO.File]::WriteAllText($list, ($files -join "`n") + "`n", $utf8)
    $base = Join-Path $OutDir ("cloc\{0}" -f $CatNames[$c])
    & $Cloc "--list-file=$list" --skip-uniqueness --quiet "--out=$base.txt" | Out-Null
    & $Cloc "--list-file=$list" --skip-uniqueness --quiet --csv "--out=$base.csv" | Out-Null
    & $Cloc "--list-file=$list" --skip-uniqueness --quiet --by-file --csv "--out=${base}_por-fichero.csv" | Out-Null
    $rows = ParseByFile "${base}_por-fichero.csv"
    $byFile[$c] = $rows
}

# ---------------------------------------------------------------------------
# 3. Helpers de tablas
# ---------------------------------------------------------------------------
function Fmt([double]$n) { return ([string]::Format([Globalization.CultureInfo]::InvariantCulture, '{0:N0}', $n)).Replace(',', '.') }
$NoProg = @('Markdown','YAML','JSON','XML','CSV','Text','SVG','reStructuredText')
$grpOf = @{}; foreach ($m in $map) { $grpOf[$m.Path] = $m.Group }

function LangTable($rows) {
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine('| Lenguaje | Ficheros | Blancos | Comentarios | Codigo |')
    [void]$sb.AppendLine('|---|--:|--:|--:|--:|')
    $g = $rows | Group-Object language | ForEach-Object {
        $sb_=0;$sc_=0;$sk_=0
        foreach ($r_ in $_.Group) { $sb_ += [int]$r_.blank; $sc_ += [int]$r_.comment; $sk_ += [int]$r_.code }
        [pscustomobject]@{ L=$_.Name; F=$_.Count; B=$sb_; C=$sc_; K=$sk_ }
    } | Sort-Object K -Descending
    foreach ($x in $g) { [void]$sb.AppendLine(('| {0} | {1} | {2} | {3} | {4} |' -f $x.L,(Fmt $x.F),(Fmt $x.B),(Fmt $x.C),(Fmt $x.K))) }
    $tot = @{ F=@($rows).Count; B=0; C=0; K=0 }
    foreach ($x in $g) { $tot.B += $x.B; $tot.C += $x.C; $tot.K += $x.K }
    [void]$sb.AppendLine(('| **Total (todos los lenguajes cloc)** | {0} | {1} | {2} | {3} |' -f (Fmt $tot.F),(Fmt $tot.B),(Fmt $tot.C),(Fmt $tot.K)))
    $prog = @($g | Where-Object { $NoProg -notcontains $_.L })
    $pf=0;$pb=0;$pc=0;$pk=0; foreach ($x in $prog) { $pf+=$x.F;$pb+=$x.B;$pc+=$x.C;$pk+=$x.K }
    [void]$sb.AppendLine(('| **Solo lenguajes de programacion/marcado de UI** (sin Markdown, YAML, JSON, XML, CSV) | {0} | {1} | {2} | {3} |' -f (Fmt $pf),(Fmt $pb),(Fmt $pc),(Fmt $pk)))
    return $sb.ToString()
}
function GroupTable($rows, $cat) {
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine('| Grupo | Ficheros en lista | Ficheros contados | Blancos | Comentarios | Codigo |')
    [void]$sb.AppendLine('|---|--:|--:|--:|--:|--:|')
    $inList = $map | Where-Object { $_.Cat -eq $cat } | Group-Object Group
    foreach ($gi in ($inList | Sort-Object Name)) {
        $rr = @($rows | Where-Object { $grpOf[$_.filename] -eq $gi.Name })
        $b=0;$c=0;$k=0; foreach ($r in $rr) { $b+=[int]$r.blank; $c+=[int]$r.comment; $k+=[int]$r.code }
        [void]$sb.AppendLine(('| {0} | {1} | {2} | {3} | {4} | {5} |' -f $gi.Name,(Fmt $gi.Count),(Fmt $rr.Count),(Fmt $b),(Fmt $c),(Fmt $k)))
    }
    return $sb.ToString()
}
$TextExt = @('.nsi','.def','.txt','.jsonl','.sha256','.rgs','.idl','.cmd','.bat','.proto','.sh','.gitattributes','.gitignore','.rc','.h','.tlh','.tli','.rtf','.sample','.qmd')
function NotCounted($cat) {
    $counted = @{}; foreach ($r in $byFile[$cat]) { $counted[$r.filename] = $true }
    $miss = @($map | Where-Object { $_.Cat -eq $cat -and -not $counted.ContainsKey($_.Path) })
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine('| Extension | Ficheros | Bytes | Lineas no vacias (si es texto) |')
    [void]$sb.AppendLine('|---|--:|--:|--:|')
    $tf=0;$tb=0;$tl=0
    foreach ($e in ($miss | Group-Object { [IO.Path]::GetExtension($_.Path).ToLower() } | Sort-Object Count -Descending)) {
        $bytes = 0L; $nb = 0; $isText = $TextExt -contains $e.Name -or $e.Name -eq ''
        foreach ($f in $e.Group) {
            $fi = New-Object IO.FileInfo (Join-Path $RepoRoot $f.Path); if ($fi.Exists) { $bytes += $fi.Length }
            if ($isText) { foreach ($ln in [System.IO.File]::ReadLines($fi.FullName)) { if ($ln.Trim().Length -gt 0) { $nb++ } } }
        }
        $nbTxt = if ($isText) { Fmt $nb } else { '-' }
        $en = if ($e.Name) { $e.Name } else { '(sin extension)' }
        [void]$sb.AppendLine(('| {0} | {1} | {2} | {3} |' -f $en,(Fmt $e.Count),(Fmt $bytes),$nbTxt))
        $tf += $e.Count; $tb += $bytes; $tl += $nb
    }
    [void]$sb.AppendLine(('| **Total no contado por cloc** | {0} | {1} | {2} (solo texto reconocido) |' -f (Fmt $tf),(Fmt $tb),(Fmt $tl)))
    return $sb.ToString()
}

# ---------------------------------------------------------------------------
# 4. Metodo anterior (referencia): lineas no vacias de git ls-files src con exclusiones
# ---------------------------------------------------------------------------
function Lang-Of($p) {
    $n = [IO.Path]::GetFileName($p); $e = [IO.Path]::GetExtension($p).ToLower()
    if ($n -eq 'CMakeLists.txt') { return 'CMake' }
    switch ($e) {
        '.py' { 'Python' } '.cc' { 'C++' } '.h' { 'C++' } '.cpp' { 'C++' } '.hpp' { 'C++' }
        '.r' { 'R' } '.js' { 'JavaScript' } '.html' { 'HTML' } '.jl' { 'Julia' }
        '.ps1' { 'PowerShell' } '.css' { 'CSS' } '.nsi' { 'NSIS' } '.proto' { 'Protobuf' }
        default { $null }
    }
}
$exclOld = '^src/(Include|OfficeTypes|docs)/|^src/libreria/EJEMPLOS/|^src/PB/variable\.pb\.|/vendor/|\.min\.js$|/graficos/|chart-gallery'
$old = @{ P=@{}; T=@{} }
foreach ($p in ($all | Where-Object { $_ -like 'src/*' -and $_ -notmatch $exclOld })) {
    $l = Lang-Of $p; if (-not $l) { continue }
    $fp = Join-Path $RepoRoot $p; if (-not (Test-Path -LiteralPath $fp -PathType Leaf)) { continue }
    $n = 0; foreach ($ln in [System.IO.File]::ReadLines($fp)) { if ($ln.Trim().Length -gt 0) { $n++ } }
    $k = if ($p -match '/tests?/|/test_[^/]*$|^src/conftest\.py$') { 'T' } else { 'P' }
    if (-not $old[$k].ContainsKey($l)) { $old[$k][$l] = 0 }
    $old[$k][$l] += $n
}
function OldTable() {
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine('| Lenguaje | Producto (no vacias) | Pruebas (no vacias) |')
    [void]$sb.AppendLine('|---|--:|--:|')
    $langs = @($old.P.Keys) + @($old.T.Keys) | Sort-Object -Unique
    $tp=0;$tt=0
    foreach ($l in ($langs | Sort-Object { -1 * [int]$(if ($old.P.ContainsKey($_)) { $old.P[$_] } else { 0 }) })) {
        $a = if ($old.P.ContainsKey($l)) { $old.P[$l] } else { 0 }
        $b = if ($old.T.ContainsKey($l)) { $old.T[$l] } else { 0 }
        $tp += $a; $tt += $b
        [void]$sb.AppendLine(('| {0} | {1} | {2} |' -f $l,(Fmt $a),(Fmt $b)))
    }
    [void]$sb.AppendLine(('| **Total** | {0} | {1} |' -f (Fmt $tp),(Fmt $tt)))
    return $sb.ToString()
}

# ---------------------------------------------------------------------------
# 5. Binarios construidos (almacen local src\Install\Dist, no versionado) e instaladores
# ---------------------------------------------------------------------------
function BinTable() {
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine('| Fichero | Bytes | SHA-256 (8 primeros) | Modificado |')
    [void]$sb.AppendLine('|---|--:|---|---|')
    $dist = Join-Path $RepoRoot 'src\Install\Dist'
    $tb = 0L; $n = 0
    foreach ($f in 'NEVEN64.xll','NEVENRibbon.dll','ControlR.exe','ControlJulia.exe','ControlPython.exe') {
        $p = Join-Path $dist $f
        if (Test-Path $p) {
            $fi = Get-Item $p; $h = (Get-FileHash $p -Algorithm SHA256).Hash.Substring(0,8)
            [void]$sb.AppendLine(('| {0} | {1} | {2} | {3} |' -f $f,(Fmt $fi.Length),$h,$fi.LastWriteTime.ToString('yyyy-MM-dd HH:mm')))
            $tb += $fi.Length; $n++
        } else { [void]$sb.AppendLine("| $f | (no existe en Dist) | | |") }
    }
    [void]$sb.AppendLine(('| **Total binarios construidos** | {0} ({1} ficheros) | | |' -f (Fmt $tb),$n))
    foreach ($f in 'NEVEN-Setup.exe','NEVEN-v3.2-Setup.zip','Install-NEVEN.exe','Uninstall-NEVEN.exe') {
        $p = Join-Path $RepoRoot ('src\Install\' + $f)
        if (Test-Path $p) { $fi = Get-Item $p; [void]$sb.AppendLine(('| (instalador) {0} | {1} | | {2} |' -f $f,(Fmt $fi.Length),$fi.LastWriteTime.ToString('yyyy-MM-dd HH:mm'))) }
    }
    return $sb.ToString()
}

# ---------------------------------------------------------------------------
# 6. Duplicacion skills/vendor vs src/scripts
# ---------------------------------------------------------------------------
function DupTable() {
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine('| Copia en skills/.../vendor | Mismo contenido en otra ruta del repo |')
    [void]$sb.AppendLine('|---|---|')
    $byHash = @{}
    foreach ($line in (git ls-tree -r HEAD --full-name)) {
        $t = $line -split "`t", 2; $m = $t[0] -split ' '
        if ($m[1] -ne 'blob') { continue }
        if (-not $byHash.ContainsKey($m[2])) { $byHash[$m[2]] = New-Object System.Collections.ArrayList }
        [void]$byHash[$m[2]].Add($t[1])
    }
    foreach ($line in (git ls-tree -r HEAD --full-name -- src/skills)) {
        $t = $line -split "`t", 2; $m = $t[0] -split ' '
        if ($t[1] -notmatch '/vendor/') { continue }
        $o = @($byHash[$m[2]] | Where-Object { $_ -ne $t[1] -and $_ -notmatch '^(\.agents|android|\.worktrees)' })
        $os = if ($o.Count) { ($o -join '; ') } else { '(sin duplicado identico)' }
        [void]$sb.AppendLine(('| {0} | {1} |' -f $t[1],$os))
    }
    return $sb.ToString()
}

# ---------------------------------------------------------------------------
# 7. Verificacion contra Dist (almacen local no versionado)
# ---------------------------------------------------------------------------
function DistCheck() {
    $dist = Join-Path $RepoRoot 'src\Install\Dist'
    if ($SinVerificarDist -or -not (Test-Path $dist)) { return "(omitida)`n" }
    $byHash = @{}
    foreach ($line in (git ls-tree -r HEAD --full-name)) {
        $t = $line -split "`t", 2; $m = $t[0] -split ' '
        if ($m[1] -ne 'blob') { continue }
        if (-not $byHash.ContainsKey($m[2])) { $byHash[$m[2]] = New-Object System.Collections.ArrayList }
        [void]$byHash[$m[2]].Add($t[1])
    }
    $catOf = @{}; foreach ($m in $map) { $catOf[$m.Path] = $m.Cat }
    $files = @(Get-ChildItem $dist -Recurse -File -Force | Where-Object {
        $_.FullName -notmatch '\\(\.git|__pycache__|\.hypothesis|\.pytest_cache)\\' -and $_.Name -notmatch '\.(bak|log|tmp)$|\.bak_' })
    $files = @($files | Where-Object { $_.FullName.Substring($dist.Length + 1) -match '\\' })
    $paths = $files | ForEach-Object { $_.FullName.Replace('\','/') }
    $hashes = @($files | ForEach-Object { if ([IO.File]::Exists($_.FullName)) { (git hash-object -- $_.FullName.Replace('\','/')) } else { '(ilegible)' } })
    $res = @{ A=0; C=0; T=0; E=0; X=0; NoRepo=0; Bin=0 }
    $noRepo = New-Object System.Collections.ArrayList
    $noRepoFull = New-Object System.Collections.ArrayList
    for ($i = 0; $i -lt $files.Count; $i++) {
        $top = $files[$i].FullName.Substring($dist.Length + 1)
        if ($top -notmatch '\\') { $res.Bin++; continue }   # ficheros de la raiz de Dist
        $h = $hashes[$i]
        if ($byHash.ContainsKey($h)) {
            $cats = @($byHash[$h] | ForEach-Object { if ($catOf.ContainsKey($_)) { $catOf[$_] } })
            $pick = foreach ($c in 'A','C','T','E','X') { if ($cats -contains $c) { $c; break } }
            if ($pick) { $res[$pick]++ } else { $res.NoRepo++ }
        } else { $res.NoRepo++; [void]$noRepo.Add($top); [void]$noRepoFull.Add($files[$i].FullName) }
    }
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine('| Ficheros de Dist\<subcarpeta> (excluye raiz, .git, caches, .bak/.log) | Cantidad |')
    [void]$sb.AppendLine('|---|--:|')
    [void]$sb.AppendLine(('| Total en subcarpetas | {0} |' -f (Fmt ($files.Count - $res.Bin))))
    [void]$sb.AppendLine(('| Mismo contenido que un fichero de la categoria A (propio distribuido) | {0} |' -f (Fmt $res.A)))
    [void]$sb.AppendLine(('| Mismo contenido que un fichero de C (terceros/generado) | {0} |' -f (Fmt $res.C)))
    [void]$sb.AppendLine(('| Coincide solo con T (pruebas) | {0} |' -f (Fmt $res.T)))
    [void]$sb.AppendLine(('| Coincide solo con E (repo, no clasificado como distribuido) | {0} |' -f (Fmt $res.E)))
    [void]$sb.AppendLine(('| Coincide solo con ficheros fuera de src (X) | {0} |' -f (Fmt $res.X)))
    [void]$sb.AppendLine(('| Sin equivalente identico en el repo (contenido local o distinta version) | {0} |' -f (Fmt $res.NoRepo)))
    [void]$sb.AppendLine('')
    $sb.AppendLine('Sin equivalente en el repo, por subcarpeta de Dist:') | Out-Null
    foreach ($g in ($noRepo | Group-Object { ($_ -split '\\')[0] } | Sort-Object Count -Descending)) {
        [void]$sb.AppendLine(('- {0}: {1}' -f $g.Name,$g.Count))
    }
    $dl = Join-Path $OutDir 'listas\D_dist_sin_equivalente_en_repo.txt'
    [System.IO.File]::WriteAllText($dl, ($noRepoFull -join "`n") + "`n", $utf8)
    $db = Join-Path $OutDir 'cloc\D_dist_sin_equivalente_en_repo'
    & $Cloc "--list-file=$dl" --skip-uniqueness --quiet "--out=$db.txt" | Out-Null
    & $Cloc "--list-file=$dl" --skip-uniqueness --quiet --by-file --csv "--out=${db}_por-fichero.csv" | Out-Null
    $drows = ParseByFile "${db}_por-fichero.csv"
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('Lineas de esos ficheros de Dist sin equivalente en el repo (cloc):')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine((LangTable $drows))
    [System.IO.File]::WriteAllText((Join-Path $OutDir 'dist_sin_equivalente_en_repo.txt'), ($noRepo -join "`r`n") + "`r`n", $utf8)
    return $sb.ToString()
}

# ---------------------------------------------------------------------------
# 8. Cambios locales sobre el conjunto contado
# ---------------------------------------------------------------------------
$dirty = @(git diff --name-only HEAD) | Where-Object { $_ }
$setPaths = @{}; foreach ($m in $map) { if ($m.Cat -ne 'X') { $setPaths[$m.Path] = $true } }
$dirtyIn = @($dirty | Where-Object { $setPaths.ContainsKey($_) })

# ---------------------------------------------------------------------------
# 9. tablas.md
# ---------------------------------------------------------------------------
$sb = New-Object System.Text.StringBuilder
function W($s) { [void]$sb.AppendLine($s) }
W "<!-- Generado por Contar-NEVEN.ps1 | commit $commit | $fecha | $clocVer -->"
W ''
function SumRows($rows) {
    $b=0;$c=0;$k=0; foreach ($r in $rows) { $b+=[int]$r.blank; $c+=[int]$r.comment; $k+=[int]$r.code }
    return @{ F=@($rows).Count; B=$b; C=$c; K=$k }
}
function ProgRows($rows) { return @($rows | Where-Object { $NoProg -notcontains $_.language }) }
$binRows = @($byFile['A'] | Where-Object { $grpOf[$_.filename] -like 'C++ y build*' })
$srcRows = @($byFile['A'] | Where-Object { $grpOf[$_.filename] -notlike 'C++ y build*' })
W "## T0. Resumen (blancos / comentarios / codigo segun cloc)"
W ''
W '| Conjunto | Ficheros | Blancos | Comentarios | Codigo (todos los lenguajes) | Codigo (solo programacion) |'
W '|---|--:|--:|--:|--:|--:|'
foreach ($e in @(
    @('A1. Propio distribuido como fuente (scripts, JS/HTML, R/Julia/Python, docs, datos)', $srcRows),
    @('A2. Fuente C++/build de los binarios distribuidos', $binRows),
    @('**A. Propio distribuido (A1 + A2)**', $byFile['A']),
    @('T. Pruebas (no distribuidas)', $byFile['T']),
    @('C. Terceros y generado (distribuido o compilado en binarios)', $byFile['C']),
    @('E. Resto de src (no distribuido por los instaladores)', $byFile['E']))) {
    $s = SumRows $e[1]; $p = SumRows (ProgRows $e[1])
    W ('| {0} | {1} | {2} | {3} | {4} | {5} |' -f $e[0],(Fmt $s.F),(Fmt $s.B),(Fmt $s.C),(Fmt $s.K),(Fmt $p.K))
}
W ''
W "## T1. Propio distribuido (categoria A), por lenguaje"
W ''; W (LangTable $byFile['A'])
W "## T1b. A1: propio distribuido como fuente, por lenguaje"
W ''; W (LangTable $srcRows)
W "## T1c. A2: fuente C++/build de los binarios, por lenguaje"
W ''; W (LangTable $binRows)
W "## T2. Propio distribuido (A), por grupo"
W ''; W (GroupTable $byFile['A'] 'A')
W "## T3. Propio distribuido (A): ficheros que cloc no cuenta"
W ''; W (NotCounted 'A')
W "## T4. Pruebas, no distribuidas (categoria T), por lenguaje"
W ''; W (LangTable $byFile['T'])
W "## T5. Pruebas (T), por grupo"
W ''; W (GroupTable $byFile['T'] 'T')
W "## T6. Terceros y generado (categoria C), por lenguaje"
W ''; W (LangTable $byFile['C'])
W "## T7. Terceros y generado (C), por grupo"
W ''; W (GroupTable $byFile['C'] 'C')
W "## T8. Terceros y generado (C): ficheros que cloc no cuenta"
W ''; W (NotCounted 'C')
W "## T9. Binarios construidos e instaladores (src\Install\Dist, no versionado)"
W ''; W (BinTable)
W "## T10. Repo src no distribuido por los instaladores (categoria E), por lenguaje"
W ''; W (LangTable $byFile['E'])
W "## T11. No distribuido (E), por grupo"
W ''; W (GroupTable $byFile['E'] 'E')
W "## T12. Metodo anterior (lineas no vacias, git ls-files src con exclusiones)"
W ''; W (OldTable)
W "## T12b. Conciliacion: metodo anterior (producto) frente a cloc (A + E de src, codigo + comentarios)"
W ''
W '| Lenguaje (metodo anterior) | Metodo anterior, producto (no vacias) | cloc A + E (codigo + comentarios) | cloc A + E (solo codigo) | Diferencia (cloc codigo+comentarios menos anterior) |'
W '|---|--:|--:|--:|--:|'
$mapL = [ordered]@{ 'Python'=@('Python'); 'C++'=@('C++','C/C++ Header'); 'R'=@('R'); 'JavaScript'=@('JavaScript'); 'HTML'=@('HTML');
    'PowerShell'=@('PowerShell'); 'Julia'=@('Julia'); 'CSS'=@('CSS'); 'CMake'=@('CMake'); 'Protobuf'=@('Protocol Buffers') }
$ae = @($byFile['A']) + @($byFile['E'])
foreach ($k in $mapL.Keys) {
    $rr = @($ae | Where-Object { $mapL[$k] -contains $_.language }); $s = SumRows $rr
    $o = if ($old.P.ContainsKey($k)) { $old.P[$k] } else { 0 }
    W ('| {0} | {1} | {2} | {3} | {4} |' -f $k,(Fmt $o),(Fmt ($s.K + $s.C)),(Fmt $s.K),(Fmt ($s.K + $s.C - $o)))
}
W ''
W "## T13. Duplicacion skills/vendor"
W ''; W (DupTable)
W "## T14. Verificacion de las reglas contra src\Install\Dist"
W ''; W (DistCheck)
W "## T15. Ficheros del repo por categoria"
W ''
W '| Categoria | Ficheros |'
W '|---|--:|'
foreach ($g in ($map | Group-Object Cat | Sort-Object Name)) { W ('| {0} | {1} |' -f $g.Name,(Fmt $g.Count)) }
W ''
W ("Ficheros del conjunto (A, C, T, E) con cambios locales sin commit respecto de HEAD: {0}" -f $dirtyIn.Count)
[System.IO.File]::WriteAllText((Join-Path $OutDir 'tablas.md'), $sb.ToString(), $utf8)
Write-Host "Listo: $OutDir\tablas.md (commit $commitShort, $clocVer)"

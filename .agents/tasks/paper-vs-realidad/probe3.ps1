$p='F:\ANTIGRAVITY\2026\NEVEN\src\docs\Paper'
"== bib notes"
Select-String "$p\references.bib" -Pattern '^\s*note\s*=' | % { "$($_.LineNumber): $($_.Line.Trim())" }
"entries: " + (Select-String "$p\references.bib" -Pattern '^@\w+\{').Count
"== em-dash --- count per file"
$tot=0
foreach($f in (Get-ChildItem "$p\sections\*.tex") + (Get-Item "$p\main.tex")){ $c=([regex]::Matches((Get-Content $f.FullName -Raw),'---')).Count; $u=([regex]::Matches((Get-Content $f.FullName -Raw),[string][char]0x2014)).Count; $tot+=$c+$u; "$($f.Name) ---=$c emdash-unicode=$u" }
"TOTAL $tot"
"== pdf em-dash"
$t=Get-Content F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\paper-vs-realidad\pdf.txt -Raw
"pdf U+2014: " + ([regex]::Matches($t,[string][char]0x2014)).Count
"== paragraph with period inside"
Select-String "$p\sections\*.tex" -Pattern '\\paragraph\{[^}]*\.\}' | % { "$($_.Filename):$($_.LineNumber): $($_.Line.Trim().Substring(0,[Math]::Min(90,$_.Line.Trim().Length)))" }
"== typos"
Select-String "$p\sections\*.tex","$p\main.tex" -Pattern 'cinque|<v>|\{00,00,00\}' | select -first 12 | % { "$($_.Filename):$($_.LineNumber): $($_.Line.Trim().Substring(0,[Math]::Min(100,$_.Line.Trim().Length)))" }
"== tricolon-ish: no X, no Y"
Select-String "$p\sections\*.tex" -Pattern '\bno [a-z]+, no [a-z]+' | % { "$($_.Filename):$($_.LineNumber)" }
"== archetype antithesis"
Select-String "$p\sections\*.tex" -Pattern 'student|professor|analyst can' | select -first 8 | % { "$($_.Filename):$($_.LineNumber): $($_.Line.Trim().Substring(0,[Math]::Min(120,$_.Line.Trim().Length)))" }
"== sections vs arxiv-submission diffs"
foreach($f in Get-ChildItem "$p\sections\*.tex"){ $o="$p\arxiv-submission\sections\$($f.Name)"; if(Test-Path $o){ $a=(Get-FileHash $f.FullName).Hash; $b=(Get-FileHash $o).Hash; "$($f.Name) same=$($a -eq $b)" } else { "$($f.Name) not in arxiv" } }
"main.tex vs arxiv main.tex same=" + ((Get-FileHash "$p\main.tex").Hash -eq (Get-FileHash "$p\arxiv-submission\main.tex").Hash)
"bib same=" + ((Get-FileHash "$p\references.bib").Hash -eq (Get-FileHash "$p\arxiv-submission\references.bib").Hash)

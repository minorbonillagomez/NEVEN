$f='C:\NEVEN\functions'
"== ai_call"
Select-String "$f\*.py" -Pattern 'def ai_call' | % { "$($_.Filename):$($_.LineNumber): $($_.Line.Trim())" }
"== py functions"
foreach($x in Get-ChildItem $f -Filter *.py){ $c=(Select-String $x.FullName -Pattern '^def [A-Za-z]').Count; "$($x.Name) $c" }
"== MR_Binario.C signature"
Select-String "$f\R4XCL-RG-Binaria.R" -Pattern 'MR_Binario.C <- function' -Context 0,10 | % { $_.Context.PostContext -join ' ' ; $_.Line }
"== MR_Binario TipoOutput ==5 / ROC"
Select-String "$f\R4XCL-RG-Binaria.R" -Pattern 'TipoOutput\s*==\s*[0-9]+' | % { "$($_.LineNumber): $($_.Line.Trim().Substring(0,[Math]::Min(100,$_.Line.Trim().Length)))" } | select -first 20
Select-String "$f\R4XCL-RG-Binaria.R" -Pattern 'ROC|AUC|roc' | select -first 4 | % { "$($_.LineNumber): $($_.Line.Trim().Substring(0,[Math]::Min(100,$_.Line.Trim().Length)))" }
"== Panel signature"
Select-String "$f\R4XCL-RG-DatosPanel.R" -Pattern 'MR_PanelData.C <- function' -Context 0,10 | % { $_.Context.PostContext -join ' ' }
Select-String "$f\R4XCL-RG-DatosPanel.R" -Pattern 'Hausman|phtest|TipoOutput\s*==\s*(1|2|4|16)\b' | select -first 8 | % { "$($_.LineNumber): $($_.Line.Trim().Substring(0,[Math]::Min(100,$_.Line.Trim().Length)))" }
"== time series"
Select-String "$f\R4XCL-RG-SeriesTiempo.R" -Pattern 'adf|ADF|garch|GARCH|Ljung|arima|ets\(' | select -first 8 | % { "$($_.LineNumber): $($_.Line.Trim().Substring(0,[Math]::Min(100,$_.Line.Trim().Length)))" }
"== Dashboard"
Select-String "$f\R4XCL-AD-Dashboard.R" -Pattern 'tab|Tab' | select -first 6 | % { "$($_.LineNumber): $($_.Line.Trim().Substring(0,[Math]::Min(100,$_.Line.Trim().Length)))" }
"== J.Optimize"
Select-String "$f\*.jl" -Pattern 'Optimize' | select -first 3 | % { "$($_.Filename):$($_.LineNumber)" }
"== rapidcheck PBT count (src tests)"
(Get-ChildItem F:\ANTIGRAVITY\2026\NEVEN\src\tests -Recurse -Include *.cc | Select-String -Pattern 'RC_GTEST_PROP|rc::check').Count
"== viewer formats in code"
Select-String F:\ANTIGRAVITY\2026\NEVEN\src\Common\*.cc -Pattern '\.docx|\.pdf|\.md|\.qmd|pandoc' | select -first 8 | % { "$($_.Filename):$($_.LineNumber): $($_.Line.Trim().Substring(0,[Math]::Min(100,$_.Line.Trim().Length)))" }

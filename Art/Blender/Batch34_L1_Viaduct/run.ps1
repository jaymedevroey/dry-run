param([string]$Script = "build.py", [string]$Blend = "", [string]$Log = "run", [string]$Arguments = "")
# Detached background Blender run of a script in this folder; output in Builds/art-review/Batch34_L1_Viaduct/<Log>.txt
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
$dir = Join-Path $repo "Builds\art-review\Batch34_L1_Viaduct"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$out = Join-Path $dir "$Log.txt"
$argList = @("--background")
if ($Blend) { $argList += "`"$Blend`"" } else { $argList += "--factory-startup" }
$argList += @("--python", "`"$(Join-Path $PSScriptRoot $Script)`"", "--") + ($Arguments -split " " | Where-Object { $_ })
$p = Start-Process -FilePath $blender -ArgumentList $argList -WorkingDirectory $repo -RedirectStandardOutput $out -RedirectStandardError "$out.err" -WindowStyle Hidden -PassThru
"started pid $($p.Id) -> $out"

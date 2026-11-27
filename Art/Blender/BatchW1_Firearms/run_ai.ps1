# Starts one stage of ai_pistol.py detached (a remote shell call must return in about 2 minutes); the stage's own log
# is Builds\tmp_r3\<stage>.log, Blender's console output Builds\tmp_r3\<stage>.out.
#   powershell -File Art\Blender\BatchW1_Firearms\run_ai.ps1 -Stage prep -Arguments "--views"
param([string]$Stage = "prep", [string]$Arguments = "")
$repo = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
New-Item -ItemType Directory -Force "$repo\Builds\tmp_r3" | Out-Null
$cmd = "`"$blender`" --background --factory-startup --python `"$repo\Art\Blender\BatchW1_Firearms\ai_pistol.py`" -- $Stage $Arguments > `"$repo\Builds\tmp_r3\$Stage.out`" 2>&1"
$p = Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"$cmd`"" -WindowStyle Hidden -PassThru
"pid: $($p.Id)"

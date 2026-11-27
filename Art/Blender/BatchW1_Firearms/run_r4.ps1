# Starts one stage of pistol_r4.py detached (a remote shell call must return in about 2 minutes). The stage's own log
# is Builds\tmp_r4\<stage>.log, Blender's console output Builds\tmp_r4\<stage>.out; Builds\tmp_r4\<stage>.done appears
# when Blender has exited.
#   powershell -File Art\Blender\BatchW1_Firearms\run_r4.ps1 -Stage build
param([string]$Stage = "build", [string]$Arguments = "")
$repo = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
New-Item -ItemType Directory -Force "$repo\Builds\tmp_r4" | Out-Null
Remove-Item -ErrorAction SilentlyContinue "$repo\Builds\tmp_r4\$Stage.done"
$cmd = "`"$blender`" --background --factory-startup --python `"$repo\Art\Blender\BatchW1_Firearms\pistol_r4.py`" -- $Stage $Arguments > `"$repo\Builds\tmp_r4\$Stage.out`" 2>&1 & echo done > `"$repo\Builds\tmp_r4\$Stage.done`""
$p = Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"$cmd`"" -WindowStyle Hidden -PassThru
"pid: $($p.Id)"

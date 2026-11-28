# Starts a Blender job of this batch detached (a remote shell call must return in about 2 minutes).
#   powershell -File run.ps1 -Arguments "--stage bake" -Log bake
#   powershell -File run.ps1 -Arguments "--stage review --round 1" -Log review
# Output: Builds\arms-cache\<Log>.out (and the stage's own log).
param([string]$Arguments = "--stage review --round 1", [string]$Log = "review")
$repo = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
New-Item -ItemType Directory -Force -Path "$repo\Builds\arms-cache" | Out-Null
$cmd = "`"$blender`" --background --factory-startup --python `"$repo\Art\Blender\Batch11_FirstPersonArms\build.py`" -- $Arguments > `"$repo\Builds\arms-cache\$Log.out`" 2>&1"
$p = Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"$cmd`"" -WindowStyle Hidden -PassThru
"pid: $($p.Id)"

# Starts a Blender job of this batch detached (a remote shell call must return in about 2 minutes).
#   powershell -File run.ps1 -Script sim.py -Arguments "--state full --preview" -Log sim_full
#   powershell -File run.ps1 -Script build.py -Arguments "--round 1" -Log build
# Output and progress: Builds\bag-cache\<Log>.out (and the script's own log).
param([string]$Script = "build.py", [string]$Arguments = "--round 1", [string]$Log = "build")
$repo = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
New-Item -ItemType Directory -Force -Path "$repo\Builds\bag-cache" | Out-Null
$cmd = "`"$blender`" --background --factory-startup --python `"$repo\Art\Blender\Batch08b_LootBag\$Script`" -- $Arguments > `"$repo\Builds\bag-cache\$Log.out`" 2>&1"
$p = Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"$cmd`"" -WindowStyle Hidden -PassThru
"pid: $($p.Id)"
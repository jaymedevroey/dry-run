# Starts this batch's Blender build detached (a remote shell call must return in about 2 minutes); progress is in
# Builds\art-review\Batch43_L1_UpperFloor\run.log and round<N>\build.log.
param([string]$Arguments = "--round 1", [string]$Log = "run")
$repo = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
New-Item -ItemType Directory -Force -Path "$repo\Builds\art-review\Batch43_L1_UpperFloor" | Out-Null
$cmd = "`"$blender`" --background --factory-startup --python `"$repo\Art\Blender\Batch43_L1_UpperFloor\build.py`" -- $Arguments > `"$repo\Builds\art-review\Batch43_L1_UpperFloor\$Log.log`" 2>&1"
$p = Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"$cmd`"" -WindowStyle Hidden -PassThru
"pid: $($p.Id)"

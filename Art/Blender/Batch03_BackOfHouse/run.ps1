# Starts this batch's Blender build detached (a remote shell call must return in about 2 minutes); progress is in
# Builds\art-review\Batch03_BackOfHouse\run.log and round<N>\build.log. A full round rebuilds every model, FBX, LOD,
# metrics.json, the studio views, the contact sheet and the set shots from nothing.
param([string]$Arguments = "--round 1", [string]$Script = "build.py", [string]$Log = "run")
$repo = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
New-Item -ItemType Directory -Force -Path "$repo\Builds\art-review\Batch03_BackOfHouse" | Out-Null
$cmd = "`"$blender`" --background --factory-startup --python `"$repo\Art\Blender\Batch03_BackOfHouse\$Script`" -- $Arguments > `"$repo\Builds\art-review\Batch03_BackOfHouse\$Log.log`" 2>&1"
$p = Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"$cmd`"" -WindowStyle Hidden -PassThru
"pid: $($p.Id)"

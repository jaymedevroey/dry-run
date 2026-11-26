# Starts this batch's Blender build detached (a remote shell call must return in about 2 minutes); progress is in
# Builds\art-review\Batch08_ToolsGear\round<N>\build.log.
param([string]$Arguments = "--round 1")
$repo = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
New-Item -ItemType Directory -Force -Path "$repo\Builds\art-review\Batch08_ToolsGear" | Out-Null
$cmd = "`"$blender`" --background --factory-startup --python `"$repo\Art\Blender\Batch08_ToolsGear\build.py`" -- $Arguments > `"$repo\Builds\art-review\Batch08_ToolsGear\run.log`" 2>&1"
$p = Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"$cmd`"" -WindowStyle Hidden -PassThru
"pid: $($p.Id)"

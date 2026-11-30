$ErrorActionPreference = "Continue"
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
$log = Join-Path $repo "Builds\art-review\Batch23_L1_StreetFurniture\run.log"
New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
$argList = @("--background", "--factory-startup", "--python", (Join-Path $PSScriptRoot "build.py"), "--") + ($args)
Start-Process -FilePath $blender -ArgumentList $argList -WorkingDirectory $repo -RedirectStandardOutput $log -RedirectStandardError "$log.err" -WindowStyle Hidden
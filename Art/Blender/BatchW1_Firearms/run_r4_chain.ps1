# Runs several stages of pistol_r4.py one after another, detached; Builds\tmp_r4\chain.done appears at the end.
#   powershell -File Art\Blender\BatchW1_Firearms\run_r4_chain.ps1 -Stages "build,bake,export,views,metrics"
param([string]$Stages = "build,bake,export,views,metrics")
$repo = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
$tmp = "$repo\Builds\tmp_r4"
New-Item -ItemType Directory -Force $tmp | Out-Null
Remove-Item -ErrorAction SilentlyContinue "$tmp\chain.done"
$parts = @()
foreach ($s in $Stages.Split(",")) {
    $parts += "`"$blender`" --background --factory-startup --python `"$repo\Art\Blender\BatchW1_Firearms\pistol_r4.py`" -- $s > `"$tmp\$s.out`" 2>&1"
}
$cmd = ($parts -join " & ") + " & echo done > `"$tmp\chain.done`""
$p = Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"$cmd`"" -WindowStyle Hidden -PassThru
"pid: $($p.Id)"

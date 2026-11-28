# Runs stages of pistol_r5.py (or samples_r5.py) one after another, detached: a remote shell call must return in
# about 2 minutes. Each stage's Blender output goes to Builds\tmp_r5\<stage>.out; Builds\tmp_r5\chain.done appears at
# the end, Builds\tmp_r5\<stage>.ok after each stage that exited with code 0.
#   powershell -File Art\Blender\BatchW1_Firearms\run_r5.ps1 -Stages "build,bake,export,views,metrics"
#   powershell -File Art\Blender\BatchW1_Firearms\run_r5.ps1 -Stages "views" -Arguments "fp_aim,fp_aim_night"
#   powershell -File Art\Blender\BatchW1_Firearms\run_r5.ps1 -Script samples_r5.py -Stages "walnut,sheet"
param([string]$Stages = "build,bake,export,views,metrics", [string]$Arguments = "", [string]$Script = "pistol_r5.py")
$repo = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
$tmp = "$repo\Builds\tmp_r5"
New-Item -ItemType Directory -Force $tmp | Out-Null
Remove-Item -ErrorAction SilentlyContinue "$tmp\chain.done"
$parts = @()
foreach ($s in $Stages.Split(",")) {
    Remove-Item -ErrorAction SilentlyContinue "$tmp\$s.ok"
    $parts += "`"$blender`" --background --factory-startup --python-exit-code 1 --python `"$repo\Art\Blender\BatchW1_Firearms\$Script`" -- $s $Arguments > `"$tmp\$s.out`" 2>&1 && echo ok > `"$tmp\$s.ok`""
}
$cmd = ($parts -join " && ") + " & echo done > `"$tmp\chain.done`""
$p = Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"$cmd`"" -WindowStyle Hidden -PassThru
"pid: $($p.Id)"

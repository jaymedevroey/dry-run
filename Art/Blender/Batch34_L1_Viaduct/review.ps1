param([string]$Round = "5", [string]$OutBatch = "Batch34_L1_Viaduct", [string]$Day = "", [string]$Night = "",
      [switch]$Build, [int]$Samples = 32)
# Whole-level review (foreground): optional assembly build, then day and night views through review_level.py.
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
$py = Join-Path $PSScriptRoot "review_level.py"
$blend = Join-Path $repo "Builds\art-review\Batch34_L1_Viaduct\assembly\assembly.blend"
$log = Join-Path $repo "Builds\art-review\$OutBatch\review_round$Round.txt"
New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
Set-Location $repo
if ($Build) { & $blender --background --factory-startup --python $py -- --stage build *>> $log }
if ($Day) { & $blender --background $blend --python $py -- --stage render --outbatch $OutBatch --round $Round --samples $Samples --views $Day *>> $log }
if ($Night) { & $blender --background $blend --python $py -- --stage render --outbatch $OutBatch --round $Round --samples $Samples --views $Night --night *>> $log }
Select-String -Path $log -Pattern "^render |Traceback|Error:" | Select-Object -Last 30 | ForEach-Object { $_.Line }

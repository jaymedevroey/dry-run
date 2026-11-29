# Compiles the three assemblies with Unity's Roslyn, no editor or licence needed. Seconds, not minutes.
# Usage: powershell -File Tools\ci\compile-check.ps1 [-Project <checkout>] [-Assemblies <Library\ScriptAssemblies of any imported checkout>]
param(
    [string]$Project = (Resolve-Path "$PSScriptRoot\..\..").Path,
    [string]$Assemblies = 'C:\Users\jayme\source\repos\dry-run\Library\ScriptAssemblies',
    [string]$Unity = 'C:\Program Files\Unity\Hub\Editor\6000.4.8f1\Editor\Data'
)
$ErrorActionPreference = 'Stop'
$dotnet = "$Unity\NetCoreRuntime\dotnet.exe"
$csc = "$Unity\DotNetSdkRoslyn\csc.dll"
$api = "$Unity\UnityReferenceAssemblies\unity-4.8-api"
$nunit = Get-ChildItem 'C:\Users\jayme\source\repos\dry-run\Library\PackageCache' -Recurse -Filter nunit.framework.dll | Select-Object -First 1 -ExpandProperty FullName
$out = "$Project\Builds\compilecheck"
New-Item -ItemType Directory -Force -Path $out | Out-Null

$base = @("$api\mscorlib.dll", "$api\System.dll", "$api\System.Core.dll")
$base += Get-ChildItem "$api\Facades" -Filter *.dll | ForEach-Object FullName
$base += Get-ChildItem "$Unity\Managed\UnityEngine" -Filter *.dll | ForEach-Object FullName
$failed = 0

function Compile($name, $folder, $extra) {
    $rsp = "$out\$name.rsp"
    $lines = @('-nologo', '-target:library', '-nostdlib', '-langversion:9.0', '-nowarn:CS1701,CS1702',
               '-define:UNITY_EDITOR;UNITY_INCLUDE_TESTS;UNITY_6000_0_OR_NEWER', "-out:`"$out\$name.dll`"")
    foreach ($r in ($base + $extra)) { $lines += "-r:`"$r`"" }
    foreach ($f in (Get-ChildItem "$Project\Assets\_Project\$folder" -Recurse -Filter *.cs)) { $lines += "`"$($f.FullName)`"" }
    Set-Content -Path $rsp -Value $lines -Encoding UTF8
    $result = & $dotnet $csc "@$rsp" 2>&1
    "== $name : exit $LASTEXITCODE"
    if ($LASTEXITCODE -ne 0) { $script:failed++ }
    $result | Where-Object { $_ -match 'error|warning' } | ForEach-Object { ($_ -replace [regex]::Escape("$Project\Assets\_Project\"), '') }
}

$urp = @("$Assemblies\Unity.RenderPipelines.Universal.Runtime.dll", "$Assemblies\Unity.RenderPipelines.Core.Runtime.dll")   # DryRun.asmdef references both since M6.04
Compile 'DryRun' 'Scripts' (@("$Assemblies\Unity.InputSystem.dll") + $urp)
Compile 'DryRun.Editor' 'Editor' @("$out\DryRun.dll", "$Assemblies\Unity.RenderPipelines.Universal.Runtime.dll", "$Assemblies\Unity.RenderPipelines.Core.Runtime.dll")
Compile 'DryRun.Tests.PlayMode' 'Tests' (@("$out\DryRun.dll", "$out\DryRun.Editor.dll", "$Assemblies\UnityEngine.TestRunner.dll", "$Assemblies\UnityEditor.TestRunner.dll", $nunit) + $urp)
exit $failed

# Side-by-side review sheets: reference crop left, render right, in Builds\art-review\Batch22_L1_Roadworks\round<N>.
#   powershell -File Art\Blender\Batch22_L1_Roadworks\sbs.ps1 -Round 2
param([int]$Round = 1)
Add-Type -AssemblyName System.Drawing
$repo = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$out = "$repo\Builds\art-review\Batch22_L1_Roadworks\round$Round"
$concept = "$repo\docs\reference\tutorial-surroundings\concept_01.png"
$viewC = "C:\Users\jayme\source\repos\dry-run\Builds\l1-ref\view_C_1600.jpg"
$pairs = @(@("concept_crop_day", $concept, @(0, 250, 1000, 700)), @("concept_crop_night", $concept, @(0, 250, 1000, 700)),
           @("eye_shelter_day", $viewC, $null))
foreach ($p in $pairs) {
    $rp = "$out\$($p[0]).jpg"
    if (-not (Test-Path $rp)) { continue }
    $r = [System.Drawing.Image]::FromFile($rp)
    $src = [System.Drawing.Image]::FromFile($p[1])
    $b = $p[2]; if ($null -eq $b) { $b = @(0, 0, $src.Width, $src.Height) }
    $rw = [int]($b[2] * $r.Height / $b[3])
    $bmp = New-Object System.Drawing.Bitmap ($rw + $r.Width + 10), ($r.Height + 24)
    $g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear([System.Drawing.Color]::FromArgb(30, 30, 30))
    $g.InterpolationMode = 'HighQualityBicubic'
    $g.DrawImage($src, (New-Object System.Drawing.Rectangle 0, 24, $rw, $r.Height), (New-Object System.Drawing.Rectangle $b[0], $b[1], $b[2], $b[3]), [System.Drawing.GraphicsUnit]::Pixel)
    $g.DrawImage($r, ($rw + 10), 24, $r.Width, $r.Height)
    $f = New-Object System.Drawing.Font "Arial", 11
    $g.DrawString("reference", $f, [System.Drawing.Brushes]::White, 6, 4)
    $g.DrawString("render $($p[0])", $f, [System.Drawing.Brushes]::White, ($rw + 16), 4)
    $bmp.Save("$out\sbs_$($p[0]).jpg", [System.Drawing.Imaging.ImageFormat]::Jpeg)
    $g.Dispose(); $bmp.Dispose(); $r.Dispose(); $src.Dispose()
    "wrote sbs_$($p[0]).jpg"
}
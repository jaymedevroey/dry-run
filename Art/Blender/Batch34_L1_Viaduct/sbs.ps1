param([string[]]$Images, [string]$Out, [int]$Height = 540, [int]$Cols = 0, [int]$MaxWidth = 1600)
# Side by side (or a grid with -Cols): every image scaled to -Height, 6 px gaps, JPEG, at most -MaxWidth wide.
Add-Type -AssemblyName System.Drawing
$imgs = $Images | ForEach-Object { [System.Drawing.Image]::FromFile((Resolve-Path $_)) }
if ($Cols -le 0) { $Cols = $imgs.Count }
$rows = [math]::Ceiling($imgs.Count / $Cols)
$ws = $imgs | ForEach-Object { [int]($_.Width * $Height / $_.Height) }
$colW = @(); for ($c = 0; $c -lt $Cols; $c++) { $m = 0; for ($i = $c; $i -lt $imgs.Count; $i += $Cols) { $m = [math]::Max($m, $ws[$i]) }; $colW += $m }
$W = ($colW | Measure-Object -Sum).Sum + 6 * ($Cols - 1); $H = $rows * $Height + 6 * ($rows - 1)
$bmp = New-Object System.Drawing.Bitmap $W, $H
$g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear([System.Drawing.Color]::White)
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
for ($i = 0; $i -lt $imgs.Count; $i++) {
  $c = $i % $Cols; $r = [math]::Floor($i / $Cols); $x = 0; for ($k = 0; $k -lt $c; $k++) { $x += $colW[$k] + 6 }
  $g.DrawImage($imgs[$i], $x, $r * ($Height + 6), $ws[$i], $Height)
}
if ($W -gt $MaxWidth) { $s = $MaxWidth / $W; $b2 = New-Object System.Drawing.Bitmap ([int]($W * $s)), ([int]($H * $s)); $g2 = [System.Drawing.Graphics]::FromImage($b2); $g2.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic; $g2.DrawImage($bmp, 0, 0, $b2.Width, $b2.Height); $bmp = $b2 }
$enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$ep = New-Object System.Drawing.Imaging.EncoderParameters 1
$ep.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 88L
$bmp.Save($Out, $enc, $ep)
$imgs | ForEach-Object { $_.Dispose() }
"$Out ($($bmp.Width) x $($bmp.Height))"

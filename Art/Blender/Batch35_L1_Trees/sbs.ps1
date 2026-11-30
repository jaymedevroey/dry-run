param([string]$List, [string]$Out, [int]$Height = 560, [string]$LabelList = "")
$Images = $List.Split(";") | Where-Object { $_ }
$Labels = $LabelList.Split(";") | Where-Object { $_ }
Add-Type -AssemblyName System.Drawing
$imgs = $Images | ForEach-Object { [System.Drawing.Image]::FromFile($_) }
$widths = $imgs | ForEach-Object { [int]($_.Width * $Height / $_.Height) }
$W = 0; foreach ($w in $widths) { $W += $w }; $W += 6 * ($imgs.Count - 1)
$bmp = [System.Drawing.Bitmap]::new([int]$W, [int]($Height + 22))
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.Clear([System.Drawing.Color]::FromArgb(30, 30, 30))
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$font = New-Object System.Drawing.Font "Arial", 10
$x = 0
for ($i = 0; $i -lt $imgs.Count; $i++) {
  $g.DrawImage($imgs[$i], $x, 22, $widths[$i], $Height)
  $lab = if ($i -lt $Labels.Count) { $Labels[$i] } else { [IO.Path]::GetFileNameWithoutExtension($Images[$i]) }
  $g.DrawString($lab, $font, [System.Drawing.Brushes]::White, $x + 4, 3)
  $x += $widths[$i] + 6
}
$enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
$ep = New-Object System.Drawing.Imaging.EncoderParameters 1
$ep.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 88L
$bmp.Save($Out, $enc, $ep)
$g.Dispose(); $bmp.Dispose(); $imgs | ForEach-Object { $_.Dispose() }
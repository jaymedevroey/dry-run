param([string]$Dir, [string]$Out)
# Contact sheet of the interior proofs (int_<slot>.jpg rows: 3 x 3 m, 3 x 3 tiles, 0.5 m close), labelled, <= 1600 px.
Add-Type -AssemblyName System.Drawing
$slots = 'Plaster_Int_White','Plaster_Int_Staff','Floor_Terrazzo','Floor_Vinyl','Floor_Boards','Wood_Veneer',
         'Fabric_Linen','Fabric_Velvet_Navy','Fabric_Rug','Leather_Brown','Timber_Painted_Dark','Timber_Painted_Light'
$cw = 750; $lab = 18; $W = 1600; $rows = [Math]::Ceiling($slots.Count / 2)
$img0 = [System.Drawing.Image]::FromFile((Join-Path $Dir "int_$($slots[0]).jpg"))
$ch = [int]($cw * $img0.Height / $img0.Width); $img0.Dispose()
$H = $rows * ($ch + $lab) + 4
$bmp = New-Object System.Drawing.Bitmap $W, $H
$g = [System.Drawing.Graphics]::FromImage($bmp); $g.InterpolationMode = 'HighQualityBicubic'
$g.Clear([System.Drawing.Color]::FromArgb(24, 24, 24))
$font = New-Object System.Drawing.Font 'Segoe UI', 9
$brush = [System.Drawing.Brushes]::Gainsboro
for ($i = 0; $i -lt $slots.Count; $i++) {
    $p = Join-Path $Dir "int_$($slots[$i]).jpg"
    if (-not (Test-Path $p)) { continue }
    $x = 14 + ($i % 2) * ($cw + 12); $y = [Math]::Floor($i / 2) * ($ch + $lab)
    $im = [System.Drawing.Image]::FromFile($p)
    $g.DrawString("$($slots[$i])   (3 x 3 m | 3 x 3 tiles | 0.5 m)", $font, $brush, $x, $y + 1)
    $g.DrawImage($im, $x, $y + $lab, $cw, $ch); $im.Dispose()
}
$enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | ? { $_.MimeType -eq 'image/jpeg' }
$ep = New-Object System.Drawing.Imaging.EncoderParameters 1
$ep.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 88L
$bmp.Save($Out, $enc, $ep); $g.Dispose(); $bmp.Dispose(); "$W x $H -> $Out"

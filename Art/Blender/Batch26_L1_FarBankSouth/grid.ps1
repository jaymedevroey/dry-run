param([string[]]$Files,[string]$Out,[int]$Cols=2,[int]$W=800)
# Review helper: a grid of images (same aspect as the first), saved as a JPEG.
Add-Type -AssemblyName System.Drawing
$first=[System.Drawing.Image]::FromFile($Files[0]); $H=[int]($first.Height*$W/$first.Width); $first.Dispose()
$rows=[Math]::Ceiling($Files.Count/$Cols)
$bmp=New-Object System.Drawing.Bitmap ($Cols*($W+4)),($rows*($H+4))
$g=[System.Drawing.Graphics]::FromImage($bmp); $g.InterpolationMode='HighQualityBicubic'; $g.Clear([System.Drawing.Color]::White)
for($i=0;$i -lt $Files.Count;$i++){ $im=[System.Drawing.Image]::FromFile($Files[$i]); $g.DrawImage($im,($i%$Cols)*($W+4),[Math]::Floor($i/$Cols)*($H+4),$W,$H); $im.Dispose() }
$bmp.Save($Out,[System.Drawing.Imaging.ImageFormat]::Jpeg); $g.Dispose(); $bmp.Dispose(); $Out
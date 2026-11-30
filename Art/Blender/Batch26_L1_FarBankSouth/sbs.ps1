param([string]$A,[string]$B,[string]$Out,[int]$H=560)
# Review helper: render A beside reference B at the same height, saved as a JPEG.
Add-Type -AssemblyName System.Drawing
$ia=[System.Drawing.Image]::FromFile($A); $ib=[System.Drawing.Image]::FromFile($B)
$wa=[int]($ia.Width*$H/$ia.Height); $wb=[int]($ib.Width*$H/$ib.Height)
$bmp=New-Object System.Drawing.Bitmap ($wa+$wb+6),$H
$g=[System.Drawing.Graphics]::FromImage($bmp); $g.InterpolationMode='HighQualityBicubic'; $g.Clear([System.Drawing.Color]::White)
$g.DrawImage($ia,0,0,$wa,$H); $g.DrawImage($ib,$wa+6,0,$wb,$H)
$bmp.Save($Out,[System.Drawing.Imaging.ImageFormat]::Jpeg); $g.Dispose(); $bmp.Dispose(); $ia.Dispose(); $ib.Dispose(); $Out
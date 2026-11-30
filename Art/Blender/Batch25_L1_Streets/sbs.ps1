param([string]$Ref,[string]$Render,[string]$Out,[int]$X=0,[int]$Y=0,[int]$W=0,[int]$H=0,[int]$Width=1280)
# Side-by-side for the self-check (BRIEF 6): a crop of the reference (pixels of the source) above the render, both
# scaled to the same width, saved as a JPEG.
Add-Type -AssemblyName System.Drawing
$a=[System.Drawing.Image]::FromFile($Ref); $b=[System.Drawing.Image]::FromFile($Render)
if ($W -le 0) { $W=$a.Width-$X }; if ($H -le 0) { $H=$a.Height-$Y }
$ha=[int]($H*$Width/$W); $hb=[int]($b.Height*$Width/$b.Width)
$bmp=New-Object System.Drawing.Bitmap $Width,($ha+$hb+6)
$g=[System.Drawing.Graphics]::FromImage($bmp); $g.InterpolationMode='HighQualityBicubic'; $g.Clear([System.Drawing.Color]::Black)
$g.DrawImage($a,(New-Object System.Drawing.Rectangle 0,0,$Width,$ha),(New-Object System.Drawing.Rectangle $X,$Y,$W,$H),[System.Drawing.GraphicsUnit]::Pixel)
$g.DrawImage($b,(New-Object System.Drawing.Rectangle 0,($ha+6),$Width,$hb))
$bmp.Save($Out,[System.Drawing.Imaging.ImageFormat]::Jpeg); $g.Dispose(); $bmp.Dispose(); $a.Dispose(); $b.Dispose(); "-> $Out"
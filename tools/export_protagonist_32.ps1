param(
    [Parameter(Mandatory = $true)][string]$Source,
    [Parameter(Mandatory = $true)][string]$Destination,
    [ValidateRange(1, 4096)][int]$Size = 32
)

Add-Type -AssemblyName System.Drawing
$sourceBitmap = [System.Drawing.Bitmap]::FromFile($Source)
$cutout = New-Object System.Drawing.Bitmap $sourceBitmap.Width, $sourceBitmap.Height, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$left = $sourceBitmap.Width
$top = $sourceBitmap.Height
$right = -1
$bottom = -1

for ($y = 0; $y -lt $sourceBitmap.Height; $y++) {
    for ($x = 0; $x -lt $sourceBitmap.Width; $x++) {
        $color = $sourceBitmap.GetPixel($x, $y)
        $isChromaMagenta = ($color.R -ge 210) -and ($color.B -ge 180) -and ($color.G -le 70)
        if ($isChromaMagenta) {
            $cutout.SetPixel($x, $y, [System.Drawing.Color]::Transparent)
        } else {
            $cutout.SetPixel($x, $y, $color)
            $left = [Math]::Min($left, $x)
            $top = [Math]::Min($top, $y)
            $right = [Math]::Max($right, $x)
            $bottom = [Math]::Max($bottom, $y)
        }
    }
}

$sourceBitmap.Dispose()
if ($right -lt $left -or $bottom -lt $top) { throw 'No foreground pixels found.' }

$width = $right - $left + 1
$height = $bottom - $top + 1
$scale = [Math]::Min([double]$Size / $width, [double]$Size / $height)
$drawWidth = [Math]::Max(1, [int][Math]::Round($width * $scale))
$drawHeight = [Math]::Max(1, [int][Math]::Round($height * $scale))
$offsetX = [int][Math]::Floor(($Size - $drawWidth) / 2)
$offsetY = [int][Math]::Floor(($Size - $drawHeight) / 2)

$output = New-Object System.Drawing.Bitmap $Size, $Size, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$graphics = [System.Drawing.Graphics]::FromImage($output)
$graphics.Clear([System.Drawing.Color]::Transparent)
$graphics.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
$graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::NearestNeighbor
$graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::Half
$destinationRect = [System.Drawing.Rectangle]::new($offsetX, $offsetY, $drawWidth, $drawHeight)
$sourceRect = [System.Drawing.Rectangle]::new($left, $top, $width, $height)
$graphics.DrawImage($cutout, $destinationRect, $sourceRect, [System.Drawing.GraphicsUnit]::Pixel)
$graphics.Dispose()
$cutout.Dispose()

$destinationDirectory = Split-Path -Parent $Destination
New-Item -ItemType Directory -Force -Path $destinationDirectory | Out-Null
$output.Save($Destination, [System.Drawing.Imaging.ImageFormat]::Png)
$output.Dispose()

param([string]$Manifest = "$PSScriptRoot\generated-food-assets.json")
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$projectRoot = Split-Path $PSScriptRoot -Parent
$targetRoot = Join-Path $projectRoot 'frontend\public\images\dishes'
New-Item -ItemType Directory -Path $targetRoot -Force | Out-Null
$encoder = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
foreach ($asset in (Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json)) {
    if ($asset.error) { continue }
    if ($asset.slug -notmatch '^[a-z0-9-]+$') { throw 'Invalid asset slug' }
    $source = [System.Drawing.Image]::FromFile($asset.source)
    try {
        foreach ($size in @(240, 720)) {
            $suffix = if ($size -eq 240) { '-preview' } else { '' }
            $destination = Join-Path $targetRoot ($asset.slug + $suffix + '.jpg')
            if (Test-Path -LiteralPath $destination) { continue }
            $height = [int][Math]::Round($size * $source.Height / $source.Width)
            $bitmap = New-Object System.Drawing.Bitmap($size, $height)
            $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
            $parameters = New-Object System.Drawing.Imaging.EncoderParameters(1)
            try {
                $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
                $graphics.DrawImage($source, 0, 0, $size, $height)
                $parameters.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]86)
                $bitmap.Save($destination, $encoder, $parameters)
            } finally { $parameters.Dispose(); $graphics.Dispose(); $bitmap.Dispose() }
        }
    } finally { $source.Dispose() }
}
Get-ChildItem -LiteralPath $targetRoot -File | Measure-Object -Property Length -Sum | Select-Object Count, Sum

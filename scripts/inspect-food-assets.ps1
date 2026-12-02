$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$root = Split-Path $PSScriptRoot -Parent
$manifest = Get-Content (Join-Path $root 'frontend\src\lib\demoImageManifest.json') -Raw | ConvertFrom-Json
$output = Join-Path $root 'docs\image-audit'
$records = @()
$entries = @($manifest.dishes.PSObject.Properties | Sort-Object Name)
$font = New-Object System.Drawing.Font('Arial', 13)
for ($offset = 0; $offset -lt $entries.Count; $offset += 12) {
    $sheet = New-Object System.Drawing.Bitmap(1280, 1020)
    $canvas = [System.Drawing.Graphics]::FromImage($sheet)
    $canvas.Clear([System.Drawing.Color]::White)
    $canvas.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    for ($index = $offset; $index -lt [Math]::Min($offset + 12, $entries.Count); $index++) {
        $entry = $entries[$index]
        $file = Join-Path (Join-Path $root 'frontend\public') $entry.Value.image.TrimStart('/')
        $image = [System.Drawing.Image]::FromFile($file)
        $records += @{ name=$entry.Name; image=$entry.Value.image; width=$image.Width; height=$image.Height; bytes=(Get-Item $file).Length; decoded=$true }
        $slot = $index - $offset
        $x = ($slot % 4) * 320
        $y = [Math]::Floor($slot / 4) * 340
        $canvas.DrawImage($image, [int]$x, [int]$y, 310, 310)
        $canvas.DrawString($entry.Name, $font, [System.Drawing.Brushes]::Black, [single]($x+3), [single]($y+313))
        $image.Dispose()
    }
    $number = [int]($offset / 12) + 1
    $sheet.Save((Join-Path $output "contact-$number.jpg"), [System.Drawing.Imaging.ImageFormat]::Jpeg)
    $canvas.Dispose(); $sheet.Dispose()
}
$font.Dispose()
$records | ConvertTo-Json -Depth 4 | Set-Content (Join-Path $output 'asset-verification.json') -Encoding utf8
"Decoded $($records.Count) full-size dish assets."

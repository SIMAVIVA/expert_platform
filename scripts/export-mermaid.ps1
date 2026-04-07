param(
    [string]$InputDir = "pics",
    [string]$OutputRoot = "pics\exports",
    [int]$Width = 700,
    [int]$Height = 520,
    [int]$PngScale = 2,
    [string]$BackgroundColor = "white"
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command mmdc -ErrorAction SilentlyContinue)) {
    throw "mmdc not found. Please install mermaid-cli first."
}

if (-not (Test-Path $InputDir)) {
    throw "Input directory not found: $InputDir"
}

$svgDir = Join-Path $OutputRoot "svg"
$pngDir = Join-Path $OutputRoot "png"
New-Item -ItemType Directory -Force $svgDir | Out-Null
New-Item -ItemType Directory -Force $pngDir | Out-Null

$files = Get-ChildItem $InputDir -File -Filter *.mmd | Sort-Object Name
if (-not $files) {
    throw "No .mmd files found in $InputDir"
}

Write-Host ("Exporting {0} Mermaid files..." -f $files.Count)
Write-Host ("Word-friendly size: {0}x{1}px, PNG scale={2}" -f $Width, $Height, $PngScale)

foreach ($file in $files) {
    $baseName = [System.IO.Path]::GetFileNameWithoutExtension($file.Name)
    $svgOut = Join-Path $svgDir ($baseName + ".svg")
    $pngOut = Join-Path $pngDir ($baseName + ".png")

    Write-Host ("Export: {0}" -f $file.Name)

    & mmdc -i $file.FullName -o $svgOut -e svg -w $Width -H $Height -b $BackgroundColor -q
    & mmdc -i $file.FullName -o $pngOut -e png -w $Width -H $Height -s $PngScale -b $BackgroundColor -q
}

Write-Host ""
Write-Host "Export complete."
Write-Host ("SVG output: {0}" -f (Resolve-Path $svgDir))
Write-Host ("PNG output: {0}" -f (Resolve-Path $pngDir))
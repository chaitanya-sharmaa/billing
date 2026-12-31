param(
  [string]$DistDir = "dist\SaiYatraCargoBilling"
)

$ErrorActionPreference = "Stop"
$base = Join-Path $DistDir "_internal\PySide6"
if (-not (Test-Path $base)) {
  throw "PySide6 folder not found at: $base"
}

$remove = @(
  "Qt6Quick.dll",
  "Qt6Qml.dll",
  "Qt6QmlModels.dll",
  "Qt6QmlMeta.dll",
  "Qt6QmlWorkerScript.dll",
  "Qt6Pdf.dll",
  "Qt6OpenGL.dll",
  "Qt6Network.dll",
  "Qt6Svg.dll",
  "Qt6VirtualKeyboard.dll",
  "opengl32sw.dll",
  "plugins\platforms\qdirect2d.dll",
  "plugins\platforms\qoffscreen.dll",
  "plugins\platforms\qminimal.dll",
  "plugins\generic",
  "plugins\iconengines",
  "plugins\platforminputcontexts",
  "plugins\imageformats\qtiff.dll",
  "plugins\imageformats\qwebp.dll",
  "plugins\imageformats\qicns.dll",
  "plugins\imageformats\qsvg.dll",
  "plugins\imageformats\qgif.dll",
  "plugins\imageformats\qpdf.dll",
  "plugins\imageformats\qtga.dll",
  "plugins\imageformats\qwbmp.dll",
  "translations"
)

$before = (Get-ChildItem $DistDir -Recurse -File | Measure-Object Length -Sum).Sum / 1MB
foreach ($item in $remove) {
  $p = Join-Path $base $item
  if (Test-Path $p) {
    Remove-Item $p -Recurse -Force
  }
}
$after = (Get-ChildItem $DistDir -Recurse -File | Measure-Object Length -Sum).Sum / 1MB
Write-Output ("Trimmed dist: {0:N2} MB -> {1:N2} MB (Saved: {2:N2} MB)" -f $before, $after, ($before - $after))

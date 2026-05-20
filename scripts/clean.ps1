$ErrorActionPreference = "Stop"

$paths = @(
  "data/landing",
  "data/lakehouse",
  "warehouse",
  "artifacts",
  "logs"
)

foreach ($path in $paths) {
  if (Test-Path $path) {
    Get-ChildItem -Path $path -Force | Where-Object { $_.Name -ne ".gitkeep" } | Remove-Item -Recurse -Force
  }
}

Write-Host "Cleaned generated pipeline outputs."

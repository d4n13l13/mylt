$ErrorActionPreference = "Stop"

if (Get-Process mylt -ErrorAction SilentlyContinue) { Write-Host "Please close mylt first."; return }

$InstallDir = "$env:LOCALAPPDATA\mylt"
$DirsToRemove = @(
    $InstallDir,
    "$env:APPDATA\mylt",
    "$env:USERPROFILE\.mylt"
)

foreach ($Dir in $DirsToRemove) {
    if (Test-Path $Dir) {
        Remove-Item -Path $Dir -Recurse -Force
    }
}

$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($UserPath) {
    $NewPath = ($UserPath -split ';' | Where-Object { $_ -and $_ -ne $InstallDir }) -join ';'
    [Environment]::SetEnvironmentVariable("Path", $NewPath, "User")
}

Write-Host "mylt has been successfully uninstalled!"

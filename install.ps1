$ErrorActionPreference = "Stop"

if (Get-Process mylt -ErrorAction SilentlyContinue) { Write-Host "Please close mylt first."; return }

$InstallDir = "$env:LOCALAPPDATA\mylt"
$ZipPath = "$env:TEMP\mylt-windows.zip"
$Url = "https://github.com/d4n13l13/mylt/releases/latest/download/mylt-windows.zip"

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
Invoke-WebRequest -Uri $Url -OutFile $ZipPath
Expand-Archive -Path $ZipPath -DestinationPath $InstallDir -Force
Move-Item -Path "$InstallDir\mylt-windows.exe" -Destination "$InstallDir\mylt.exe" -Force
Remove-Item $ZipPath -Force

$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($UserPath -notlike "*$InstallDir*") {
    [Environment]::SetEnvironmentVariable("Path", "$UserPath;$InstallDir", "User")
    Write-Host "mylt installed! Please open a new terminal window to use 'mylt'."
} else {
    Write-Host "mylt has been successfully updated!"
}


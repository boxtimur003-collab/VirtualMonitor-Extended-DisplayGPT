# Installs the signed Virtual Display Driver for Windows 10/11 x64.
# Based on the install procedure published by VirtualDrivers in its Community Scripts.
$ErrorActionPreference = "Stop"

$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "Запустите установку с правами администратора."
}
if (-not [Environment]::Is64BitOperatingSystem) {
    throw "Поддерживается только Windows x64."
}

$base = Split-Path -Parent $MyInvocation.MyCommand.Path
$driverRoot = Join-Path $base "VirtualDisplayDriver"
$nefcon = Join-Path $base "NefCon\x64\nefconw.exe"
$inf = Join-Path $driverRoot "MttVDD.inf"
$cat = Join-Path $driverRoot "mttvdd.cat"

foreach ($required in @($nefcon, $inf, $cat)) {
    if (-not (Test-Path $required)) { throw "Не найден обязательный файл: $required" }
}

Write-Host ""
Write-Host "=== VirtualMonitor: установка виртуального дисплея ===" -ForegroundColor Cyan
Write-Host "Импорт подписанта каталога драйвера..."

$catalogBytes = [System.IO.File]::ReadAllBytes($cat)
$certCollection = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2Collection
$certCollection.Import($catalogBytes)

foreach ($cert in $certCollection) {
    $certPath = Join-Path $env:TEMP ($cert.Thumbprint + ".cer")
    [System.IO.File]::WriteAllBytes(
        $certPath,
        $cert.Export([System.Security.Cryptography.X509Certificates.X509ContentType]::Cert)
    )
    Import-Certificate -FilePath $certPath -CertStoreLocation "Cert:\LocalMachine\TrustedPublisher" | Out-Null
    Remove-Item $certPath -Force -ErrorAction SilentlyContinue
}

Write-Host "Регистрация драйвера MttVDD..." -ForegroundColor Cyan
Push-Location $base
try {
    & $nefcon install ".\VirtualDisplayDriver\MttVDD.inf" "Root\MttVDD"
    if ($LASTEXITCODE -ne 0) {
        throw "NefCon завершился с кодом $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}

Start-Sleep -Seconds 8
Write-Host "Включение режима расширенного рабочего стола..." -ForegroundColor Cyan
Start-Process -FilePath "$env:WINDIR\System32\DisplaySwitch.exe" -ArgumentList "/extend" -Wait
Start-Sleep -Seconds 3

Write-Host ""
Write-Host "Драйвер установлен. Откройте настройки экранов и проверьте наличие Virtual Display." -ForegroundColor Green
Write-Host "Затем вернитесь в VirtualMonitor.exe и нажмите «Обновить список»."
Write-Host ""
Read-Host "Нажмите Enter для закрытия"

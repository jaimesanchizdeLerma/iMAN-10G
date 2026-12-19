# ==============================================================================
#  iMAN 10G - INICIAR ECOSISTEMA: arranca Ollama (si es necesario), levanta el
#  backend y abre el panel web en el navegador.
# ==============================================================================
#Requires -Version 5.1
param([int]$Puerto = 8000)
$ErrorActionPreference = "Stop"
$IecHome = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $IecHome
$env:IEC_HOME = $IecHome

# Configuración
$cfg = @{}
$cfgPath = Join-Path $IecHome "config.json"
if (Test-Path $cfgPath) {
    try { $cfg = Get-Content $cfgPath -Raw | ConvertFrom-Json } catch {}
}
if ($cfg.puerto) { $Puerto = [int]$cfg.puerto }
$modelo = if ($cfg.modelo) { $cfg.modelo } else { "qwen2.5:3b" }

Write-Host "==================================================================" -ForegroundColor Magenta
Write-Host "     iMAN MOBILE ENTERPRISE 10G - ECOSISTEMA SAAS LOCAL" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Magenta

# --- Ollama ---
$ollama = Get-Command ollama -ErrorAction SilentlyContinue
if (-not $ollama) { $ollamaExe = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"; if (Test-Path $ollamaExe) { $ollama = Get-Command $ollamaExe } }
$ollamaActivo = Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue
if ($ollama -and -not $ollamaActivo) {
    if (-not (Get-Process -Name "ollama*" -ErrorAction SilentlyContinue)) {
        Write-Host "[+] Arrancando Ollama (IA local)... Por favor, deja la ventana abierta." -ForegroundColor Yellow
        Start-Process -FilePath $ollama.Source -WindowStyle Minimized | Out-Null
    }
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Seconds 1
        if (Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue) { break }
    }
}
if (Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue) {
    Write-Host "[+] Ollama activo en http://127.0.0.1:11434 (modelo: $modelo)" -ForegroundColor Green
} else {
    Write-Host "[!] Ollama no está activo: el chat funcionará en modo sin conexión." -ForegroundColor Yellow
}

# --- Backend ---
$ocupado = Get-NetTCPConnection -LocalPort $Puerto -State Listen -ErrorAction SilentlyContinue
if ($ocupado) {
    Write-Host "[i] Puerto $Puerto ya en uso: el backend parece estar ejecutándose." -ForegroundColor Yellow
} else {
    $py = (Get-Command python).Source
    Write-Host "[+] Arrancando backend iMAN 10G en http://127.0.0.1:$Puerto ..." -ForegroundColor Cyan
    Start-Process -FilePath $py -ArgumentList "-m","uvicorn","iec_backend:app","--host","127.0.0.1","--port","$Puerto" `
        -WorkingDirectory $IecHome -WindowStyle Hidden
    Start-Sleep -Seconds 6
}

Start-Process "http://127.0.0.1:$Puerto"
Write-Host "[+] Panel abierto en el navegador." -ForegroundColor Green
Write-Host "[i] Para detener el ecosistema: ejecuta detener_ecosistema.ps1" -ForegroundColor DarkGray

# ==============================================================================
#  iMAN 10G - DETENER ECOSISTEMA: detiene el backend (deja Ollama si quieres
#  mantener la IA local cargada en memoria).
#  Uso:  detener_ecosistema.ps1            (detiene backend)
#        detener_ecosistema.ps1 -ConOllama (detiene también Ollama)
# ==============================================================================
#Requires -Version 5.1
param([int]$Puerto = 8000, [switch]$ConOllama)
$ErrorActionPreference = "SilentlyContinue"

$IecHome = Split-Path -Parent $MyInvocation.MyCommand.Path
$cfgPath = Join-Path $IecHome "config.json"
if (Test-Path $cfgPath) { $cfg = Get-Content $cfgPath -Raw | ConvertFrom-Json; if ($cfg.puerto) { $Puerto = [int]$cfg.puerto } }

$conns = Get-NetTCPConnection -LocalPort $Puerto -State Listen
if ($conns) {
    $procesos = $conns | Select-Object -ExpandProperty OwningProcess -Unique
    foreach ($p in $procesos) {
        Stop-Process -Id $p -Force
        Write-Host "[+] Backend detenido (PID $p)." -ForegroundColor Green
    }
} else {
    Write-Host "[i] No hay backend activo en el puerto $Puerto." -ForegroundColor Yellow
}

if ($ConOllama) {
    Get-Process -Name "ollama*" -ErrorAction SilentlyContinue | Stop-Process -Force
    Write-Host "[+] Ollama detenido." -ForegroundColor Green
} else {
    Write-Host "[i] Ollama sigue activo (IA local caliente). Usa '-ConOllama' para detenerlo también." -ForegroundColor DarkGray
}

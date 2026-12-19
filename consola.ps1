# ==============================================================================
#  iMAN 10G - CONSOLA DE CONTROL: menú rápido para iniciar, detener, verificar
#  y abrir el panel del ecosistema.
# ==============================================================================
#Requires -Version 5.1
$ErrorActionPreference = "SilentlyContinue"
$IecHome = Split-Path -Parent $MyInvocation.MyCommand.Path

function Mostrar-Menu {
    Clear-Host
    Write-Host "==================================================================" -ForegroundColor Magenta
    Write-Host "     iMAN MOBILE ENTERPRISE 10G - CONSOLA DE CONTROL" -ForegroundColor Cyan
    Write-Host "==================================================================" -ForegroundColor Magenta
    Write-Host ""
    Write-Host "  1) Iniciar ecosistema (backend + IA + panel)" -ForegroundColor White
    Write-Host "  2) Detener ecosistema" -ForegroundColor White
    Write-Host "  3) Verificar ecosistema" -ForegroundColor White
    Write-Host "  4) Abrir panel web" -ForegroundColor White
    Write-Host "  5) Salir" -ForegroundColor White
    Write-Host ""
    Write-Host -NoNewline "  Opción: " -ForegroundColor Yellow
}

while ($true) {
    Mostrar-Menu
    $op = Read-Host
    switch ($op) {
        "1" { & powershell.exe -ExecutionPolicy Bypass -File (Join-Path $IecHome "iniciar_ecosistema.ps1") }
        "2" {
            $cerrar = Read-Host "  ¿Detener también Ollama? (s/n)"
            if ($cerrar -eq "s") { & powershell.exe -ExecutionPolicy Bypass -File (Join-Path $IecHome "detener_ecosistema.ps1") -ConOllama }
            else { & powershell.exe -ExecutionPolicy Bypass -File (Join-Path $IecHome "detener_ecosistema.ps1") }
        }
        "3" { & powershell.exe -ExecutionPolicy Bypass -File (Join-Path $IecHome "verificar.ps1") }
        "4" { Start-Process "http://127.0.0.1:8000" }
        "5" { Write-Host "  ¡Hasta pronto!" -ForegroundColor Cyan; break }
        default { Write-Host "  Opción no válida." -ForegroundColor Red }
    }
    Write-Host ""
    Write-Host -NoNewline "  Pulsa Enter para continuar..." -ForegroundColor DarkGray
    Read-Host | Out-Null
}

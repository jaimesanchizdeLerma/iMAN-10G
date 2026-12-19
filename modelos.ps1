# ==============================================================================
#  iMAN 10G - GESTIÓN DE MODELOS IA LOCALES (Ollama)
#  Lista modelos instalados, descarga los recomendados (chat + qwen2.5-coder),
#  descarga otro modelo concreto o elimina uno.
#  Uso interactivo:  powershell -ExecutionPolicy Bypass -File .\modelos.ps1
#  Uso directo:      .\modelos.ps1 -Accion listar | descargar | eliminar [-Modelo qwen2.5-coder:7b]
# ==============================================================================
#Requires -Version 5.1
param([string]$Accion = "", [string]$Modelo = "")
$ErrorActionPreference = "SilentlyContinue"

$ollama = Get-Command ollama -ErrorAction SilentlyContinue
if (-not $ollama) {
    $o = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
    if (Test-Path $o) { $ollama = Get-Command $o }
}
if (-not $ollama) {
    Write-Host "[X] Ollama no está instalado. Ejecuta primero install.ps1 (o descárgalo en https://ollama.com)." -ForegroundColor Red
    exit 1
}

function Listar {
    Write-Host "`n--- MODELOS INSTALADOS ---" -ForegroundColor Cyan
    & $ollama.Source list
    Write-Host "`n--- RECOMENDADOS (gratuitos y libres) ---" -ForegroundColor Cyan
    Write-Host "  qwen2.5:3b            Chat general          ~2,5 GB"
    Write-Host "  qwen2.5-coder:3b      Código y programación ~2,5 GB"
    Write-Host "  qwen2.5-coder:1.5b    Código ligero         ~1,5 GB"
    Write-Host "  qwen2.5-coder:0.5b    Código ultrarrápido   ~0,5 GB"
    Write-Host "  qwen2.5-coder:7b      Código potente        ~5,3 GB"
    Write-Host "  qwen2.5-coder:14b     Código muy potente    ~10 GB"
    Write-Host "  llama3:8b             Alternativa Meta      ~4,7 GB"
}

function Descargar { param([string]$m)
    if (-not $m) { $m = Read-Host "  Modelo a descargar (ej: qwen2.5-coder:7b)" }
    Write-Host "[*] Descargando $m (la primera vez tarda unos minutos)..." -ForegroundColor Yellow
    & $ollama.Source pull $m
    if ($LASTEXITCODE -eq 0) { Write-Host "[+] $m listo para usar." -ForegroundColor Green }
    else { Write-Host "[X] Fallo al descargar $m. Comprueba tu conexión." -ForegroundColor Red }
}

function Quitar { param([string]$m)
    if (-not $m) { $m = Read-Host "  Modelo a eliminar (ej: qwen2.5:3b)" }
    & $ollama.Source rm $m
    Write-Host "[+] Eliminado (si existía)." -ForegroundColor Green
}

switch ($Accion.ToLower()) {
    "listar"    { Listar }
    "descargar" { Descargar $Modelo }
    "eliminar"  { Quitar $Modelo }
    default {
        while ($true) {
            Clear-Host
            Write-Host "==============================================================" -ForegroundColor Magenta
            Write-Host "  GESTIÓN DE MODELOS IA LOCALES (Ollama)" -ForegroundColor Cyan
            Write-Host "==============================================================" -ForegroundColor Magenta
            Write-Host "  1) Listar modelos instalados"
            Write-Host "  2) Descargar recomendados (qwen2.5:3b + qwen2.5-coder:3b)"
            Write-Host "  3) Descargar otro modelo"
            Write-Host "  4) Eliminar un modelo"
            Write-Host "  5) Salir"
            $op = Read-Host "  Opción"
            switch ($op) {
                "1" { Listar }
                "2" { Descargar "qwen2.5:3b"; Descargar "qwen2.5-coder:3b" }
                "3" { Descargar "" }
                "4" { Quitar "" }
                "5" { break }
            }
            Write-Host ""
            Read-Host "  Pulsa Enter para continuar..."
            if ($op -eq "5") { break }
        }
    }
}

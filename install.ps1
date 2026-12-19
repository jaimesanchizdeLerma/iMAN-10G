# ==============================================================================
#  iMAN 10G ECOSYSTEM - INSTALADOR AUTOMÁTICO (WINDOWS 11 / PowerShell 5.1+)
#  Instala: Python 3.12 (si falta), dependencias Python, Ollama (IA local
#  gratuita) y el modelo ligero por defecto; crea accesos directos y verifica.
#  Uso:  powershell -ExecutionPolicy Bypass -File install.ps1
#        powershell -ExecutionPolicy Bypass -File install.ps1 -Modelo qwen2.5:1.5b
#        powershell -ExecutionPolicy Bypass -File install.ps1 -SinModelo
# ==============================================================================
#Requires -Version 5.1
param(
    [string]$Modelo = "qwen2.5:3b",
    [switch]$SinModelo,
    [switch]$SoloChat
)

$ErrorActionPreference = "Stop"
$IecHome = Split-Path -Parent $MyInvocation.MyCommand.Path
$LogFile = Join-Path $IecHome ("instalacion_" + (Get-Date -Format "yyyyMMdd_HHmmss") + ".log")

function Log-Info { param([string]$M) Write-Host "[+] $M" -ForegroundColor Green;  Add-Content -Path $LogFile -Value "[+] $M" }
function Log-Warn { param([string]$M) Write-Host "[!] $M" -ForegroundColor Yellow; Add-Content -Path $LogFile -Value "[!] $M" }
function Log-Err  { param([string]$M) Write-Host "[X] $M" -ForegroundColor Red;    Add-Content -Path $LogFile -Value "[X] $M" }

Add-Content -Path $LogFile -Value ("=== INICIO " + (Get-Date) + " ===")

# --- Elevación automática a administrador ---
$esAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $esAdmin) {
    Write-Host "Reiniciando el instalador como administrador..." -ForegroundColor Cyan
    $parametros = "-ExecutionPolicy Bypass -File `"$PSCommandPath`" -Modelo `"$Modelo`""
    if ($SinModelo) { $parametros += " -SinModelo" }
    if ($SoloChat) { $parametros += " -SoloChat" }
    Start-Process -FilePath "powershell.exe" -ArgumentList $parametros -Verb RunAs
    exit
}

# --- Comprobación del sistema ---
$os = Get-CimInstance Win32_OperatingSystem
if ($os.Version -lt "10.0.22000") { Log-Warn "Se recomienda Windows 11 (detectado: $($os.Caption))." }
else { Log-Info "Sistema: $($os.Caption) (build $($os.Version))." }

$winget = Get-Command winget -ErrorAction SilentlyContinue
if (-not $winget) { Log-Err "winget no está disponible. Instala 'App Installer' desde Microsoft Store y vuelve a ejecutar."; exit 1 }

# --- Python 3.12 ---
function Actualizar-Path {
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
}
Actualizar-Path
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Log-Info "Instalando Python 3.12 mediante winget..."
    winget install --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements
    Actualizar-Path
    $python = Get-Command python -ErrorAction SilentlyContinue
    if (-not $python) {
        foreach ($c in @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe", "$env:ProgramFiles\Python312\python.exe")) {
            if (Test-Path $c) { $python = Get-Command $c; break }
        }
    }
}
if (-not $python) { Log-Err "Python no localizado tras la instalación. Cierra y reabre la consola y vuelve a ejecutar."; exit 1 }
Log-Info "Python: $(& $python.Source --version)"

# --- Dependencias Python ---
Log-Info "Instalando dependencias Python (fastapi, uvicorn, httpx)..."
& $python.Source -m pip install --upgrade pip --quiet
& $python.Source -m pip install -r (Join-Path $IecHome "requisitos.txt") --quiet
if ($LASTEXITCODE -ne 0) { Log-Warn "Alguna dependencia no se instaló; el backend puede requerir 'pip install -r requisitos.txt' manual." }

# --- Ollama (IA local gratuita) ---
$ollama = Get-Command ollama -ErrorAction SilentlyContinue
$ollamaExe = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
if (-not $ollama -and -not (Test-Path $ollamaExe)) {
    Log-Info "Instalando Ollama (IA local gratuita y privada) mediante winget..."
    winget install --id Ollama.Ollama --silent --accept-package-agreements --accept-source-agreements
    Actualizar-Path
}
if (Test-Path $ollamaExe) { $ollama = Get-Command $ollamaExe -ErrorAction SilentlyContinue }
if (-not $ollama) { $ollama = Get-Command ollama -ErrorAction SilentlyContinue }
if (-not $ollama) {
    Log-Warn "Ollama no localizado: el chat funcionará en modo sin conexión hasta instalarlo manualmente desde https://ollama.com/download/windows"
} else {
    # Arrancar Ollama (servicio de Windows si existe, si no la aplicación)
    try { $svc = Get-Service -Name "Ollama" -ErrorAction SilentlyContinue; if ($svc -and $svc.Status -ne "Running") { Start-Service "Ollama" } } catch {}
    if (-not (Get-Process -Name "ollama*" -ErrorAction SilentlyContinue)) {
        Start-Process -FilePath $ollama.Source -WindowStyle Minimized | Out-Null
    }
    $apiOk = $false
    for ($i = 0; $i -lt 30; $i++) {
        try { $tags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 2; $apiOk = $true; break } catch { Start-Sleep -Seconds 2 }
    }
    if ($apiOk) {
        Log-Info "Servidor Ollama activo en http://127.0.0.1:11434"
        if (-not $SinModelo) {
            function Descargar-Modelo { param([string]$m)
                $tags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 3
                $presente = $tags.models | Where-Object { $_.name -like "$m*" }
                if (-not $presente) {
                    Log-Info "Descargando modelo gratuito '$m' (la primera vez tarda unos minutos)..."
                    & $ollama.Source pull $m
                    if ($LASTEXITCODE -ne 0) { Log-Warn "No se pudo descargar '$m'. Prueba manual: ollama pull $m" }
                    else { Log-Info "Modelo '$m' listo para usar." }
                } else { Log-Info "El modelo '$m' ya está en local." }
            }
            Descargar-Modelo $Modelo
            if (-not $SoloChat) { Descargar-Modelo "qwen2.5-coder:3b" }
        }
    } else {
        Log-Warn "Ollama aún no responde. Puedes arrancarlo después con iniciar_ecosistema.ps1 (o el acceso directo del Escritorio)."
    }
}

# --- Configuración del ecosistema ---
$cfg = @{ modelo = $Modelo; puerto = 8000; host = "127.0.0.1"; proveedor_activo = "ollama"; modelos_por_proveedor = @{}; claves = @{} } | ConvertTo-Json -Depth 4
Set-Content -Path (Join-Path $IecHome "config.json") -Value $cfg -Encoding UTF8
$envExample = @"
# iMAN 10G - claves API OPCIONALES para IA gratuita en la nube.
# Sin claves, el ecosistema funciona con Ollama local (100% gratis).
# Crea tus claves: Groq (console.groq.com), Google (aistudio.google.com/apikey),
# OpenRouter (openrouter.ai), HuggingFace (huggingface.co/settings/tokens),
# Together (api.together.ai), DeepSeek (platform.deepseek.com).
GROQ_API_KEY=
GEMINI_API_KEY=
OPENROUTER_API_KEY=
HF_TOKEN=
TOGETHER_API_KEY=
DEEPSEEK_API_KEY=
"@
$envPath = Join-Path $IecHome ".env"
if (-not (Test-Path $envPath)) { Set-Content -Path $envPath -Value $envExample -Encoding UTF8 }
Log-Info "Configuración guardada: proveedor=ollama, chat=$Modelo, coder=qwen2.5-coder:3b, puerto=8000."
Log-Info "Plantilla de claves creada: .env (opcional, para IA en la nube)."

# --- Accesos directos en el Escritorio ---
try {
    $ws = New-Object -ComObject WScript.Shell
    $escritorio = [Environment]::GetFolderPath("Desktop")
    $lnk = $ws.CreateShortcut((Join-Path $escritorio "iMAN 10G.lnk"))
    $lnk.TargetPath = "powershell.exe"
    $lnk.Arguments = "-ExecutionPolicy Bypass -File `"$(Join-Path $IecHome 'iniciar_ecosistema.ps1')`""
    $lnk.WorkingDirectory = $IecHome
    $lnk.IconLocation = "$env:SystemRoot\System32\shell32.dll,21"
    $lnk.Description = "Arranca el ecosistema SaaS local iMAN 10G (backend + IA + panel web)"
    $lnk.Save()
    $lnk2 = $ws.CreateShortcut((Join-Path $escritorio "iMAN 10G - Verificar.lnk"))
    $lnk2.TargetPath = "powershell.exe"
    $lnk2.Arguments = "-ExecutionPolicy Bypass -File `"$(Join-Path $IecHome 'verificar.ps1')`""
    $lnk2.WorkingDirectory = $IecHome
    $lnk2.IconLocation = "$env:SystemRoot\System32\shell32.dll,13"
    $lnk2.Save()
    Log-Info "Accesos directos creados en el Escritorio ('iMAN 10G' e 'iMAN 10G - Verificar')."
} catch { Log-Warn "No se pudieron crear los accesos directos: $($_.Exception.Message)" }

# --- IA en la nube: panel informativo ---
Log-Warn "Proveedores IA gratuitos en la nube (opcionales; añade la clave en .env y actívalo en el panel 'IA y Proveedores'):"
Log-Warn "  - Groq (gratis, sin tarjeta): console.groq.com"
Log-Warn "  - Google Gemini (gratis): aistudio.google.com/apikey"
Log-Warn "  - OpenRouter (modelos :free): openrouter.ai"
Log-Warn "  - HuggingFace Inference Providers (free tier): huggingface.co"
Log-Warn "  - Together AI (modelo Free): api.together.ai"
Log-Warn "  - DeepSeek (de pago, barato): platform.deepseek.com"

# --- Verificación final ---
Log-Info "Ejecutando comprobación del ecosistema..."
& powershell.exe -ExecutionPolicy Bypass -File (Join-Path $IecHome "verificar.ps1")
Log-Info "Instalación completada. Doble clic en 'iMAN 10G' del Escritorio (o ejecuta iniciar_ecosistema.ps1)."

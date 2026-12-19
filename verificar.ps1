# ==============================================================================
#  iMAN 10G - VERIFICAR ECOSISTEMA: comprobación de salud (Python, dependencias,
#  Ollama, backend, API y modelos locales). Formato PASS/WARN/FAIL.
# ==============================================================================
#Requires -Version 5.1
$ErrorActionPreference = "SilentlyContinue"
$IecHome = Split-Path -Parent $MyInvocation.MyCommand.Path
$puerto = 8000
$cfgPath = Join-Path $IecHome "config.json"
if (Test-Path $cfgPath) { $cfg = Get-Content $cfgPath -Raw | ConvertFrom-Json; if ($cfg.puerto) { $puerto = [int]$cfg.puerto } }

function Test-Puerto {
    param([int]$Port)
    try {
        $c = New-Object System.Net.Sockets.TcpClient
        $iar = $c.BeginConnect("127.0.0.1", $Port, $null, $null)
        $ok = $iar.AsyncWaitHandle.WaitOne(1500)
        if ($ok) { $c.EndConnect($iar) }
        $res = $c.Connected
        $c.Close()
        return $res
    } catch { return $false }
}

Write-Host "`n=== VERIFICACIÓN DEL ECOSISTEMA iMAN 10G ===" -ForegroundColor Cyan
$checks = @()

# 1. Python
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    foreach ($c in @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe", "$env:ProgramFiles\Python312\python.exe")) {
        if (Test-Path $c) { $python = Get-Command $c; break }
    }
}
$pyVer = if ($python) { & $python.Source --version 2>&1 } else { "no encontrado" }
$checks += [pscustomobject]@{ Nombre = "Python"; Estado = $(if ($python) { "PASS" } else { "FAIL" }); Detalle = "$pyVer" }

# 2. Dependencias
$deps = if ($python) { & $python.Source -c "import fastapi, uvicorn, httpx; print('OK')" 2>&1 } else { "sin python" }
$checks += [pscustomobject]@{ Nombre = "Dependencias Python"; Estado = $(if ($deps -match "OK") { "PASS" } else { "WARN" }); Detalle = "$deps" }

# 3. Ollama
$oll = Test-Puerto 11434
$checks += [pscustomobject]@{ Nombre = "Ollama (IA local)"; Estado = $(if ($oll) { "PASS" } else { "WARN" }); Detalle = $(if ($oll) { "puerto 11434 activo" } else { "sin servidor: modo fallback" }) }

# 4. Backend (lo arranca si no está activo)
$be = Test-Puerto $puerto
if (-not $be -and $python) {
    $env:IEC_HOME = $IecHome
    Start-Process -FilePath $python.Source -ArgumentList "-m","uvicorn","iec_backend:app","--host","127.0.0.1","--port","$puerto" -WorkingDirectory $IecHome -WindowStyle Hidden
    Start-Sleep -Seconds 6
    $be = Test-Puerto $puerto
}
$checks += [pscustomobject]@{ Nombre = "Backend iMAN"; Estado = $(if ($be) { "PASS" } else { "FAIL" }); Detalle = "http://127.0.0.1:$puerto" }

# 5. API health
$salud = $null
if ($be) { try { $salud = Invoke-RestMethod -Uri "http://127.0.0.1:$puerto/api/health" -TimeoutSec 5 } catch {} }
$checks += [pscustomobject]@{ Nombre = "API /api/health"; Estado = $(if ($salud) { "PASS" } else { "FAIL" }); Detalle = $(if ($salud) { "$($salud.estado) · v$($salud.version) · ia=$($salud.ia)" } else { "sin respuesta" }) }

# 6. Modelos locales
$modelos = ""
if ($oll) { try { $tags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 5; $modelos = ($tags.models.name -join ", ") } catch {} }
$checks += [pscustomobject]@{ Nombre = "Modelos IA locales"; Estado = $(if ($modelos) { "PASS" } else { "WARN" }); Detalle = $(if ($modelos) { $modelos } else { "ninguno descargado aún (instalar: ollama pull qwen2.5:3b)" }) }

$checks | Format-Table -AutoSize
$fracasos = @($checks | Where-Object { $_.Estado -eq "FAIL" }).Count
if ($fracasos -gt 0) {
    Write-Host "[X] $fracasos comprobaciones fallidas. Revisa los detalles anteriores." -ForegroundColor Red
    exit 1
}
Write-Host "[+] Ecosistema operativo. Panel: http://127.0.0.1:$puerto" -ForegroundColor Green
exit 0

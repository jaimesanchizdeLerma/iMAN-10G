# iMAN 10G — Prototipo local de gestión, IA y simulación (Windows 11)

## Inicio rápido

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requisitos.txt pytest
.venv/bin/python -m pytest -q
.venv/bin/python -m uvicorn iec_backend:app --host 127.0.0.1 --port 8000
```

Abre `http://127.0.0.1:8000`. En Windows, también puedes usar `install.ps1` e `iniciar_ecosistema.ps1`.

Prototipo local que reúne una API FastAPI, panel web, proveedor de IA local mediante Ollama,
experimentos de orquestación, RAG y un modelo de datos para registros de suscriptores.
La parte de telecomunicaciones es una **simulación de software**: no opera una red móvil,
no provisiona eSIM, no conecta con satélites, no genera facturas reales ni acredita
rendimiento 10 Gbps. Los indicadores de red y termodinámica son datos de demostración.

## Requisitos
- Windows 11 (funciona también en Windows 10/Server modernos)
- Conexión a internet SOLO para la primera instalación (descargas de Python, Ollama y el modelo)
- Memoria suficiente para el modelo local seleccionado (qwen2.5:3b requiere recursos adicionales; 4 GB libres es una referencia mínima, no una garantía de rendimiento)

## Instalación (un solo comando)
```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```
El instalador (se eleva solo a administrador):
1. Comprueba Windows 11 y winget.
2. Instala Python 3.12 si falta.
3. Instala dependencias (`requisitos.txt`).
4. Instala Ollama (IA local gratuita) y descarga el modelo `qwen2.5:3b` (aprox. 2,5 GB la primera vez).
5. Genera `config.json` y crea accesos directos en el Escritorio (`iMAN 10G`, `iMAN 10G - Verificar`).
6. Ejecuta `verificar.ps1` y muestra el resultado.

Opciones:
```powershell
# Modelo más ligero (PC modestos):
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Modelo qwen2.5:1.5b
# Sin descargar modelo (usar luego Ollama):
powershell -ExecutionPolicy Bypass -File .\install.ps1 -SinModelo
```

## Uso diario
```powershell
# Iniciar (Ollama + backend + abrir panel):
powershell -ExecutionPolicy Bypass -File .\iniciar_ecosistema.ps1
# Detener (deja Ollama caliente; -ConOllama lo cierra también):
powershell -ExecutionPolicy Bypass -File .\detener_ecosistema.ps1
# Comprobar salud:
powershell -ExecutionPolicy Bypass -File .\verificar.ps1
# Menú interactivo:
powershell -ExecutionPolicy Bypass -File .\consola.ps1
```
O simplemente doble clic en **iMAN 10G** del Escritorio.

Panel web: http://127.0.0.1:8000   ·   Documentación API: http://127.0.0.1:8000/docs

## Funcionalidades (pestañas del panel)
| Pestaña | Qué hace |
|---|---|
| Inicio | KPIs en tiempo real: líneas, facturación, modelos, RAG, auditoría |
| Chat IA | Conversación con LLM local gratuito (Ollama) + análisis de directivas |
| Registros de suscriptores | CRUD y datos de prueba; no hay alta eSIM real, ZK ni conexión NTN |
| Agentes | Enjambre Orquestador → Ejecutor → Auditor con registro forense |
| Catálogo XY-10 | Catálogo conceptual/roadmap; los elementos no deben presentarse como capacidades implementadas |
| Documentos RAG | Indexa tus documentos y busca semánticamente (privacidad total) |
| Sistema | Estado del proceso, modelos locales y métricas simuladas claramente etiquetadas |

Los documentos de trabajo y datos personales de origen no forman parte del repositorio público.

## Estructura
```
iMAN-10G/
├── install.ps1               Instalador automático (idempotente)
├── iniciar_ecosistema.ps1    Arranque diario
├── detener_ecosistema.ps1    Parada
├── verificar.ps1             Chequeo de salud
├── consola.ps1               Menú interactivo
├── iec_backend.py            Backend unificado (FastAPI)
├── requisitos.txt            Dependencias Python
├── config.json               Modelo IA y puerto
├── core/                     Módulos del ecosistema
│   ├── omv_core.py           Núcleo OMV (líneas, facturas, telemetría, capas)
│   ├── motor_ia.py           Cliente Ollama + fallback offline
│   ├── motor_agentes.py      Enjambre multi-agente
│   ├── gpt10_engine.py       Memoria GPT-10
│   ├── xy10_engine.py        Capacidades XY-10
│   └── rag_local.py          RAG vectorial local
├── web/index.html            Panel Liquid Glass
├── datos/                    Base de datos SQLite y memorias (se crea al arrancar)
```

## Preguntas frecuentes
- **¿Es gratis?** Sí: el modelo por defecto (qwen2.5:3b) y Ollama son software libre y
  gratuito; todo se ejecuta en local, sin cuota ni telemetría.
- **¿Puedo usar otro modelo?** Sí: `ollama pull llama3.2:3b`, `qwen2.5-coder:3b`, etc., y
  edita `config.json` (o cambia `-Modelo` al instalar).
- **¿Se puede usar sin Ollama?** Sí: el backend y el panel funcionan igual; el chat pasa a
  modo "sin conexión" con respuestas de supervisión integradas.
- **¿Y en Windows Server / empresas?** Los scripts usan solo componentes nativos (winget,
  PowerShell 5.1+); puedes ejecutarlos con una cuenta de administrador del equipo.

## IA gratuita: proveedores disponibles (pestaña «IA y Proveedores»)

| Proveedor | Tipo | Modelos | Notas |
|---|---|---|---|
| Ollama Local | Gratis/offline | qwen2.5 (0.5b-3b), **qwen2.5-coder (0.5b-32b)**, llama3 | 100% privado, sin nube. Descarga con `modelos.ps1` |
| Groq Cloud | Gratis | llama-3.1-8b-instant, llama-3.3-70b-versatile, llama-4-scout, kimi-k2, qwen3-32b, gpt-oss | sin tarjeta; ver límites en la pestaña |
| Google Gemini | Gratis | gemini-3.7-flash | clave en aistudio.google.com/apikey |
| OpenRouter | Gratis (:free) | nvidia nemotron, gemma-4, liquid lfm, thinkingmachines inkling… | catálogo de modelos :free |
| HuggingFace | Free tier | openai/gpt-oss-120b, FLUX.1-dev | token en huggingface.co |
| Together AI | Free | Prism-ML/Ternary-Bonsai-27B | modelo marcado Free |
| DeepSeek | De pago/barato | deepseek-v4-flash, deepseek-v4-pro | opcional |

Claves en `.env` (plantilla creada por el instalador). Sin claves, todo funciona con Ollama local.
\n\n## Límites funcionales y de demostración\n\n- Los registros de suscriptores, importes y eventos son datos locales de demostración; no hay operador móvil ni pasarela de pago conectados.\n- Los identificadores eSIM/NTN son marcadores ficticios no activables.\n- Las cifras de ancho de banda, latencia, sensores y termodinámica no proceden de hardware ni de una red real.\n- Las 140 capas son un catálogo conceptual, no 140 módulos implementados.\n- No introduzcas DNI ni datos personales reales en una demo pública.\n
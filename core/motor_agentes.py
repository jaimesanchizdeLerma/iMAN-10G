# -*- coding: utf-8 -*-
# =====================================================================
# ENJAMBRE MULTI-AGENTE (Roadmap XY10, módulo 05):
# 1) Orquestador (planifica) 2) Ejecutor (resuelve) 3) Auditor (verifica).
# =====================================================================
import asyncio
import time
import uuid

class SwarmAgentes:
    def __init__(self, motor_ia, omv):
        self.ia = motor_ia
        self.omv = omv

    async def _paso(self, nombre: str, tarea: str, sistema: str):
        inicio = time.time()
        res = self.ia.generar(tarea, sistema=sistema)
        duracion = round((time.time() - inicio) * 1000, 1)
        self.omv.registrar_evento(f"AGENTE_{nombre.upper()}", "localhost", str(uuid.uuid4())[:12])
        return {"agente": nombre, "duracion_ms": duracion, "modo": res["modo"], "contenido": res["respuesta"]}

    def ejecutar(self, tarea: str) -> dict:
        if not tarea or len(tarea.strip()) < 3:
            return {"error": "Indica una tarea o directiva de al menos 3 caracteres."}
        try:
            out = asyncio.run(self._ejecutar_async(tarea))
        except RuntimeError:
            # Reusar bucle existente si lo hay (p. ej. FastAPI en modo evento)
            loop = asyncio.new_event_loop()
            out = loop.run_until_complete(self._ejecutar_async(tarea))
            loop.close()
        return out

    async def _ejecutar_async(self, tarea: str) -> dict:
        inicio = time.time()
        orquestador = await self._paso(
            "Orquestador", tarea,
            "Eres el agente planificador. Divide la tarea en 3-5 pasos accionables y concisos. En español.")
        plan_texto = orquestador["contenido"]
        ejecutor = await self._paso(
            "Ejecutor",
            f"Tarea: {tarea}\nPlan del orquestador:\n{plan_texto}\n\n"
            "Produce el resultado concreto: instrucciones, comandos o datos resolutivos. En español.",
            "Eres el agente ejecutor. Resuelve la tarea de forma práctica y concreta.")
        auditor = await self._paso(
            "Auditor",
            f"Tarea: {tarea}\nResultado propuesto:\n{ejecutor['contenido']}\n\n"
            "Revisa riesgos, errores y coherencia. Da un veredicto: OK o ajustes necesarios. En español.",
            "Eres el agente auditor de ciberseguridad y calidad. Sé riguroso y conciso.")
        duracion_total = round(time.time() - inicio, 2)
        return {
            "tarea": tarea,
            "duracion_total_s": duracion_total,
            "pasos": [orquestador, ejecutor, auditor],
            "veredicto_auditor": auditor["contenido"],
        }

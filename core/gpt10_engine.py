# -*- coding: utf-8 -*-
# =====================================================================
# GPT-10 ENGINE (adaptación de gpt10_core.py): memoria persistente JSON
# con detección de intención y registro de conversaciones.
# =====================================================================
import json
import os
import datetime

class GPT10Engine:
    def __init__(self, data_dir: str, name="GPT-10 Core"):
        self.name = name
        self.version = "10.0.0-alpha"
        self.memory_file = os.path.join(data_dir, "gpt10_memory.json")
        os.makedirs(data_dir, exist_ok=True)
        self.history = []
        self.load_memory()

    def load_memory(self):
        try:
            if os.path.exists(self.memory_file):
                with open(self.memory_file, "r", encoding="utf-8") as f:
                    self.history = json.load(f)
        except Exception:
            self.history = []

    def save_memory(self):
        try:
            with open(self.memory_file, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def process_query(self, prompt: str, respuesta_ia: str = ""):
        ts = datetime.datetime.now().isoformat()
        intent = self._detect_intent(prompt)
        record = {
            "timestamp": ts,
            "engine": self.name,
            "version": self.version,
            "user_input": prompt,
            "detected_intent": intent,
            "output": respuesta_ia or (f"[{self.name}] Procesamiento completado para: '{prompt[:80]}'. "
                                       f"Intento: {intent}."),
        }
        self.history.append(record)
        if len(self.history) > 500:
            self.history = self.history[-500:]
        self.save_memory()
        return record

    def historial(self, n: int = 20):
        return self.history[-n:][::-1]

    def _detect_intent(self, prompt: str):
        low = prompt.lower()
        if any(k in low for k in ["código", "codigo", "python", "script", "programar", "api"]):
            return "CODE_GENERATION"
        if any(k in low for k in ["analiza", "explica", "por qué", "por que", "revisa"]):
            return "DEEP_REASONING"
        if any(k in low for k in ["alta", "línea", "linea", "tarifa", "mvno", "esim"]):
            return "TELECOM_OPERATIONS"
        if any(k in low for k in ["agente", "automatiza", "tarea", "enjambre"]):
            return "AGENT_ORCHESTRATION"
        return "GENERAL_CONVERSATION"

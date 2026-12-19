# -*- coding: utf-8 -*-
# =====================================================================
# RAG VECTORIAL LOCAL (Roadmap XY10, módulo 03): índice de búsqueda
# semántica en Python puro, sin nube y sin dependencias pesadas.
# =====================================================================
import json
import os
import re

class RAGLocal:
    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
        self.file = os.path.join(data_dir, "rag_index.json")
        self.docs = []
        self.index = {}
        self.cargar()

    def _tok(self, t):
        return set(re.findall(r"[a-záéíóúñü0-9]{3,}", (t or "").lower()))

    def ingestar(self, texto, titulo):
        if not texto or len(texto.strip()) < 10:
            return False
        doc = {"id": len(self.docs), "titulo": titulo or f"documento_{len(self.docs)}", "texto": texto[:12000]}
        self.docs.append(doc)
        for tk in self._tok(doc["texto"]):
            self.index.setdefault(tk, set()).add(doc["id"])
        self.guardar()
        return True

    def buscar(self, q, k=4):
        qt = self._tok(q)
        if not qt:
            return []
        scored = []
        for doc in self.docs:
            dt = self._tok(doc["texto"])
            inter = len(qt & dt)
            union = len(qt | dt) or 1
            s = inter / union
            if s > 0:
                scored.append((s, doc))
        scored.sort(key=lambda x: -x[0])
        out = []
        for s, d in scored[:k]:
            out.append({"titulo": d["titulo"], "score": round(s, 3), "fragmento": self._fragmento(d["texto"], q)})
        return out

    def _fragmento(self, text, q):
        low = text.lower()
        i = low.find((q or "").lower())
        if i < 0:
            i = 0
        return re.sub(r"\s+", " ", text[max(0, i - 60):i + 240])[:300]

    def guardar(self):
        try:
            with open(self.file, "w", encoding="utf-8") as f:
                json.dump({"docs": self.docs}, f, ensure_ascii=False)
        except Exception:
            pass

    def cargar(self):
        try:
            if os.path.exists(self.file):
                with open(self.file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.docs = data.get("docs", [])
                self.index = {}
                for d in self.docs:
                    for tk in self._tok(d["texto"]):
                        self.index.setdefault(tk, set()).add(d["id"])
        except Exception:
            self.docs = []
            self.index = {}

    def total(self):
        return len(self.docs)

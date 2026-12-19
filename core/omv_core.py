# -*- coding: utf-8 -*-
# =====================================================================
# NÚCLEO OMV I-MAN 10G: integra iman_core.py, iman_enterprise_10g.py,
# iman_startup_core.py e iman_enterprise_full.py (Singularity Core).
# =====================================================================
import sqlite3, uuid, hashlib, hmac, random, time, os, json, datetime

BASE_DIR = os.environ.get("IEC_HOME", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(BASE_DIR, "datos")
DB_FILE = os.path.join(DATA_DIR, "iman_singularity_core.db")
os.makedirs(DATA_DIR, exist_ok=True)

def _con():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    conn = _con()
    cur = conn.cursor()
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS suscriptores (
        id TEXT PRIMARY KEY,
        nombre TEXT NOT NULL,
        dni TEXT NOT NULL,
        telefono TEXT UNIQUE NOT NULL,
        tarifa TEXT NOT NULL,
        perfil_red TEXT DEFAULT 'PERFIL-DEMO',
        estado_legal TEXT DEFAULT 'NO_VERIFICADO_DEMO',
        estado_contrato TEXT DEFAULT 'DEMO_NO_CONTRATO',
        token_seguridad TEXT,
        datos_consumidos_gb REAL DEFAULT 0.0,
        espin_qr TEXT,
        certificado_did TEXT,
        nivel_confianza_zk REAL DEFAULT 0.0,
        fecha_alta TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS facturas (
        id_factura TEXT PRIMARY KEY,
        telefono TEXT NOT NULL,
        monto REAL NOT NULL,
        estado_pago TEXT DEFAULT 'PENDIENTE_DE_PAGO_DEMO',
        hash_transaccion TEXT,
        fecha_emision TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS telemetria_red (
        id_metrica TEXT PRIMARY KEY,
        nodo_id TEXT,
        latencia_ms REAL,
        ancho_banda_gbps REAL,
        entropia_termica REAL,
        estado_hivemind TEXT DEFAULT 'SIMULADO',
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS auditoria_forense (
        id_log TEXT PRIMARY KEY,
        evento TEXT,
        origen_ip TEXT,
        firma_criptografica TEXT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS conversaciones (
        id TEXT PRIMARY KEY,
        telefono TEXT DEFAULT 'LOCAL',
        mensaje TEXT,
        respuesta TEXT,
        modo TEXT DEFAULT 'ollama_local',
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    conn.commit()
    conn.close()

class OMVNucleo:
    """Capa de negocio OMV: alta, auditoría, facturación, telemetría y registro forense."""

    TARIFAS = {
        "iMAN 10G Infinite Corporate (Quantum)": 34.99,
        "iMAN 10G Holographic Mesh": 24.99,
        "iMAN Global NTN Satellite": 49.99,
        "iMAN Fucsia 50GB": 12.99,
    }

    # --- Utilidades heredadas del Singularity Engine ---
    @staticmethod
    def huella_demo(telefono: str, sub_id: str) -> str:
        """Huella determinista de demostración; NO es una prueba Zero-Knowledge."""
        return hashlib.sha256(("IMAN-DEMO|" + telefono + "|" + sub_id).encode()).hexdigest()

    @staticmethod
    def simular_enlace_ntn() -> str:
        """Identificador ficticio para la demo; no selecciona ni contacta satélites."""
        return "SIMULADO-NTN-" + uuid.uuid4().hex[:8].upper()

    @staticmethod
    def calcular_termodinamica() -> dict:
        """Valores de ejemplo claramente marcados; no son sensores reales."""
        return {
            "modo": "SIMULACION",
            "temperatura_rack_c": 25.0,
            "entropia": 0.25,
        }

    def alta(self, nombre: str, dni: str, telefono: str, tarifa: str) -> dict:
        nombre = str(nombre).strip()
        dni = str(dni).strip()
        telefono = str(telefono).strip()
        if not nombre or not dni or not telefono:
            raise ValueError("Nombre, documento y teléfono son obligatorios.")
        if tarifa not in self.TARIFAS:
            raise ValueError("Tarifa de demostración no válida.")
        conn = _con(); cur = conn.cursor()
        cur.execute("SELECT id FROM suscriptores WHERE telefono = ?", (telefono,))
        if cur.fetchone():
            conn.close()
            raise ValueError("El número ya está registrado en el núcleo de red 10G.")
        sub_id = str(uuid.uuid4())
        token_hash = hashlib.sha256((telefono + sub_id).encode()).hexdigest()
        huella = self.huella_demo(telefono, sub_id)
        sim = "DEMO-NO-ACTIVABLE-" + uuid.uuid4().hex[:12].upper()
        sat = self.simular_enlace_ntn()
        perfil = "PERFIL-DEMO-NO-OPERADOR"
        cur.execute(
            """INSERT INTO suscriptores
               (id, nombre, dni, telefono, tarifa, perfil_red, estado_legal, token_seguridad,
                datos_consumidos_gb, espin_qr, certificado_did, nivel_confianza_zk)
               VALUES (?,?,?,?,?,?, 'NO_VERIFICADO_DEMO', ?, 0.0, ?, ?, 0.0)""",
            (sub_id, nombre, dni, telefono, tarifa, perfil, token_hash, sim, huella),
        )
        monto = self.TARIFAS.get(tarifa, 24.99)
        id_fac = "FACT-" + str(uuid.uuid4())[:6].upper()
        cur.execute("INSERT INTO facturas (id_factura, telefono, monto, estado_pago, hash_transaccion) VALUES (?,?,?,?,?)",
                    (id_fac, telefono, monto, "PENDIENTE_DE_PAGO_DEMO", huella))
        cur.execute("INSERT INTO telemetria_red (id_metrica, nodo_id, latencia_ms, ancho_banda_gbps, entropia_termica) VALUES (?,?,?,?,?)",
                    (str(uuid.uuid4()), sat, 0.0, 0.0, 0.0))
        conn.commit(); conn.close()
        self.registrar_evento("ALTA_REGISTRO_DEMO", "127.0.0.1", huella[:16])
        return {
            "modo": "SIMULACION",
            "aviso": "Registro local de demostración. No crea una línea móvil, eSIM, factura real ni conexión satelital.",
            "id": sub_id, "nombre": nombre, "telefono": telefono, "tarifa": tarifa,
            "perfil_red": perfil, "enlace_ntn_simulado": sat, "identificador_demo": sim,
            "huella_demo": huella[:32] + "...", "id_factura_demo": id_fac,
            "importe_referencial_eur": monto, "estado_legal": "NO_VERIFICADO_DEMO",
        }

    def consultar(self, telefono: str) -> dict | None:
        conn = _con(); cur = conn.cursor()
        cur.execute("""SELECT id, nombre, dni, telefono, tarifa, perfil_red, estado_legal,
                       estado_contrato, datos_consumidos_gb, espin_qr, certificado_did,
                       nivel_confianza_zk, fecha_alta FROM suscriptores WHERE telefono = ?""", (telefono,))
        row = cur.fetchone()
        if not row:
            conn.close()
            return None
        cur.execute("SELECT id_factura, monto, estado_pago, hash_transaccion, fecha_emision FROM facturas WHERE telefono = ?", (telefono,))
        facs = [dict(r) for r in cur.fetchall()]
        conn.close()
        d = dict(row)
        return {"suscriptor": d, "facturas": facs}

    def listar(self) -> list[dict]:
        conn = _con(); cur = conn.cursor()
        cur.execute("""SELECT id,nombre,dni,telefono,tarifa,perfil_red,estado_legal,
                       estado_contrato,datos_consumidos_gb,espin_qr,certificado_did,
                       nivel_confianza_zk,fecha_alta
                       FROM suscriptores ORDER BY fecha_alta DESC""")
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    def stats(self) -> dict:
        conn = _con(); cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM suscriptores"); lineas = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM suscriptores WHERE estado_legal='VALIDADO_CNMC'"); ok = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(monto),0) FROM facturas WHERE estado_pago='PAGADO'"); ingresos = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM telemetria_red"); nodos = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM auditoria_forense"); logs = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM conversaciones"); chats = cur.fetchone()[0]
        conn.close()
        return {"lineas_activas": 0, "registros_demo": lineas, "lineas_validadas": 0,
                "facturacion_euros": round(ingresos, 2), "nodos_activos": 0,
                "registros_telemetria_demo": nodos, "eventos_auditoria": logs,
                "conversaciones_ia": chats, "termodinamica": self.calcular_termodinamica(),
                "modo": "SIMULACION"}

    def registrar_evento(self, evento: str, origen: str, firma: str = "") -> None:
        try:
            conn = _con(); cur = conn.cursor()
            cur.execute("INSERT INTO auditoria_forense (id_log, evento, origen_ip, firma_criptografica) VALUES (?,?,?,?)",
                        (str(uuid.uuid4()), evento, origen, firma or hashlib.sha256(evento.encode()).hexdigest()[:16]))
            conn.commit(); conn.close()
        except Exception:
            pass

    def ultimos_eventos(self, n: int = 20) -> list[dict]:
        conn = _con(); cur = conn.cursor()
        cur.execute("SELECT evento, origen_ip, firma_criptografica, timestamp FROM auditoria_forense ORDER BY timestamp DESC LIMIT ?", (n,))
        rows = [dict(r) for r in cur.fetchall()]; conn.close()
        return rows

    def guardar_conversacion(self, mensaje: str, respuesta: str, modo: str) -> None:
        try:
            conn = _con(); cur = conn.cursor()
            cur.execute("INSERT INTO conversaciones (id, mensaje, respuesta, modo) VALUES (?,?,?,?)",
                        (str(uuid.uuid4()), mensaje[:3000], respuesta[:4000], modo))
            conn.commit(); conn.close()
        except Exception:
            pass

    def historial_chat(self, n: int = 20) -> list[dict]:
        conn = _con(); cur = conn.cursor()
        cur.execute("SELECT telefono, mensaje, respuesta, modo, timestamp FROM conversaciones ORDER BY timestamp DESC LIMIT ?", (n,))
        rows = [dict(r) for r in cur.fetchall()]; conn.close()
        return rows

    # --- Las 140 capas del Singularity Core (plantilla basada en el documento original) ---
    def lista_capas(self, total: int = 140) -> list[dict]:
        bloques = [
            ("RED Y ACCESO", ["Segmentación de Red Dinámica por IA", "Control de Admisión PACF", "Sincronización PTP/IEEE 1588v2",
                              "Enrutamiento por Grafo de Riesgo", "Compresión Cuántica de Cabeceras", "Gestión Autónoma de Potencia",
                              "Despliegue Zero-Touch ZSM", "Aislamiento por Contenedores gVisor", "Kernel Guard en Caliente",
                              "Sincronización Multi-Master CRDTs", "Control Predictivo de Tráfico Radio", "Ancho de Banda Multi-Tenant",
                              "Aceleración eBPF del Plano de Usuario", "Mitigación Activa de Interferencias"]),
            ("IA Y AUTONOMÍA", ["Telco-LLM Edge de Señalización", "Predicción de Movilidad con Grafos", "Agentes de Negociación de Ancho de Banda",
                                "Detección de Anomalías Diameter/HTTP2", "Optimización de Cobertura PSO", "Auto-Corrección de Fugas de Memoria",
                                "Generador Sintético de Tráfico 10G", "Inspección Profunda Acelerada por GPU", "Asignación de Canales por Refuerzo",
                                "Monitoreo Metabólico de Servidores", "Orquestación Cognitiva de Enlaces Edge", "Balanceo Neuronal del Plano de Control",
                                "Auto-Recuperación de Microservicios", "Gestión Predictiva de Congestión"]),
            ("SEGURIDAD Y ZK", ["Autenticación ZK-AKA", "Cifrado Post-Cuántico NIST PQC", "Distribución de Claves vQKD",
                                "Firma DAG Ledger de Transacciones", "Borrado Seguro con Entropía Térmica", "Micro-Segmentación ZTNA",
                                "Detección de Escuchas por Análisis de Ruido", "Generador Hardware TRNG", "API Sentinel Anti-Inyección",
                                "Auto-Forensia de Trazas", "Validación Criptográfica Paquete a Paquete", "Rotación Automática de Tokens",
                                "Desinfección de Payloads en Sockets", "Cortafuegos Cuántico Perimetral"]),
            ("MONETIZACIÓN Y OCS", ["Liquidación de Roaming por Smart Contracts", "Tarificación por Contenedor OCS en Tiempo Real",
                                    "Micro-Pagos Automatizados", "Bonos Temporales por OTA", "Programas de Afiliación Tokenizados",
                                    "Control de Saldos por Aplicación", "Facturación con Firma Digital", "Pasarela de Pagos Integrada",
                                    "Cuadre Contable Automático", "Prevención de Fraude Billing", "Ofertas Dinámicas por IA",
                                    "Ciclo de Vida Comercial", "Anticipos y Saldos", "Conciliación Multi-Operador"]),
            ("EXPERIENCIA Y PRODUCTO", ["Emisión Instantánea eSIM por QR (LPA)", "Portal Cautivo Liquid Glass", "Asistente Conversacional de Soporte",
                                        "Panel NOC en Tiempo Real", "Gestor de Dispositivos Companion", "Push y SMS Transaccionales",
                                        "Speedtest 10G Integrado", "Historial de Facturación Firmado", "Control Parental a Nivel de Red",
                                        "Modo Emergencia SOS Satelital", "Gestión de Perfil de Usuario", "Duplicado Instantáneo eSIM",
                                        "Control de Ancho de Banda Web", "Notificaciones Omnicanal"]),
            ("ORQUESTACIÓN PLATAFORMA", ["Microservicios Inmutables Self-Compiling", "Simulación Termodinámica Disipativa",
                                         "Sincronización por Resonancia Distribuida", "Abstracción de Radio SDR", "Gobernanza por Enjambre",
                                         "Políticas en Lenguaje Natural", "Depuración Determinística Time-Travel", "Identidad por Ruido Cuántico",
                                         "Redes NTN Space Mesh", "Hiper-Objeto Autónomo", "Evolución Genética por Deriva Adaptativa",
                                         "Gestión Metabólica de Energía", "Consistencia por Entrelazamiento Lógico", "Singularidad del OMV"]),
            ("SERVICIOS SaaS", ["Portal de Clientes Self-Service", "Marketplace de Add-ons", "API Pública para Desarrolladores",
                                "Webhooks de Eventos", "Gestión Multi-Tenant Aislada", "Catálogo de Plantillas de Negocio",
                                "Automatización Comercial B2B", "Motor de Facturas Electrónicas", "Panel de Métricas y KPIs",
                                "Soporte Multi-Idioma", "Backups Automatizados", "Auditoría de Acceso Administrativo",
                                "Modo Demo/Pruebas Sandbox", "Sistema de Tickets"]),
            ("RENDIMIENTO 10G", ["Latencia de Plano de Usuario <1ms", "Colas de Paquetes QoS", "Fast Path por Hardware",
                                 "Balanceo de Carga Anycast", "Cache Distribuida", "Compresión de Plano de Control",
                                 "Priorización de Tráfico Crítico", "Observabilidad Distribuida", "Tracing E2E por Nodo",
                                 "Profiling de Núcleos CPU", "Afinidad NUMA", "Megathreading de Agentes",
                                 "Deduplicación de Paquetes", "Ventanas de Congestión Adaptativas"]),
            ("DATOS Y RAG", ["Memoria Contextual Local", "Índice Vectorial sin Nube", "Embeddings de Bajo Coste",
                             "Búsqueda Semántica sobre Documentos", "Almacén de Conversaciones", "Sincronización de Memoria",
                             "Indexado Automático de Proyectos", "Resúmenes de Documentos Largos", "Citas y Fuentes Verificables",
                             "Privacidad Total Zero-Telemetry", "Exportación de Índices", "Federación de Memorias",
                             "Sugerencias Contextuales", "Historial Versionado"]),
            ("GESTIÓN Y OPS", ["Consola de Administración", "Logs Estructurados", "Métricas de Hardware (CPU/RAM/VRAM)",
                               "Alertas Inteligentes", "Gestión de Configuración", "Actualizaciones Automáticas",
                               "Reloj de Precisión de Operaciones", "Planes de Contingencia", "Recuperación ante Fallos",
                               "Balanceo de Carga de Agentes", "Colas de Tareas Durable", "Gestión de Secretos Locales",
                               "Certificados Auto-Firmados", "Régimen de Cumplimiento CNMC"]),
        ]
        capas = []
        n = 0
        for nombre_bloque, items in bloques:
            for item in items:
                n += 1
                capas.append({"n": n, "nombre": item, "bloque": nombre_bloque,
                              "estado": "ROADMAP_NO_IMPLEMENTADO"})
        # Rellenar hasta el total exigido manteniendo coherencia
        extras = ["Capa Integral", "Capa de Resonancia", "Capa de Enjambre", "Capa de Borde", "Capa Soberana"]
        i = 0
        while n < total:
            n += 1
            b = bloques[i % len(bloques)][0]
            capas.append({"n": n, "nombre": f"{extras[i % len(extras)]} {b} #{n}",
                          "bloque": b, "estado": "ROADMAP_NO_IMPLEMENTADO"})
            i += 1
        return capas[:total]

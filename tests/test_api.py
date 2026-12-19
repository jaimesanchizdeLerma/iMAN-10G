from pathlib import Path

from fastapi.testclient import TestClient


def test_health_and_demo_crud(tmp_path, monkeypatch):
    monkeypatch.setenv("IEC_HOME", str(tmp_path))
    project_root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(project_root))
    import iec_backend

    with TestClient(iec_backend.app) as client:
        assert client.get("/api/health").json()["estado"] == "OK"
        created = client.post("/api/v1/suscriptores/alta", json={
            "nombre": "Usuario Demo",
            "dni": "DOC-TEST",
            "telefono": "000000001",
            "tarifa": "iMAN 10G Holographic Mesh",
        })
        assert created.status_code == 201
        assert created.json()["modo"] == "SIMULACION"
        assert client.get("/api/v1/suscriptores").json()["suscriptores"]
        duplicate = client.post("/api/v1/suscriptores/alta", json={
            "nombre": "Usuario Demo 2",
            "dni": "DOC-TEST-2",
            "telefono": "000000001",
            "tarifa": "iMAN 10G Holographic Mesh",
        })
        assert duplicate.status_code == 400


def test_rag_ingest_and_search(tmp_path, monkeypatch):
    monkeypatch.setenv("IEC_HOME", str(tmp_path))
    project_root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(project_root))
    import iec_backend

    with TestClient(iec_backend.app) as client:
        created = client.post("/api/rag/ingestar", json={
            "titulo": "Documento técnico",
            "texto": "FastAPI sirve para crear APIs locales y automatizar pruebas.",
        })
        assert created.status_code == 200
        found = client.get("/api/rag/buscar", params={"q": "FastAPI pruebas"})
        assert found.status_code == 200

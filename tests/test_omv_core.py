import importlib.util
import os
from pathlib import Path


def load_module(tmp_path, monkeypatch):
    monkeypatch.setenv("IEC_HOME", str(tmp_path))
    path = Path(__file__).resolve().parents[1] / "core" / "omv_core.py"
    spec = importlib.util.spec_from_file_location("iman_omv_core_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.init_database()
    return module


def test_new_record_is_explicitly_demo_and_not_paid(tmp_path, monkeypatch):
    module = load_module(tmp_path, monkeypatch)
    core = module.OMVNucleo()
    result = core.alta("Usuario Demo", "DOC-DEMO", "000000001", "iMAN 10G Holographic Mesh")
    assert result["modo"] == "SIMULACION"
    assert result["estado_legal"] == "NO_VERIFICADO_DEMO"
    assert result["identificador_demo"].startswith("DEMO-NO-ACTIVABLE-")
    assert core.stats()["facturacion_euros"] == 0
    assert core.stats()["registros_demo"] == 1


def test_unknown_tariff_is_rejected(tmp_path, monkeypatch):
    module = load_module(tmp_path, monkeypatch)
    core = module.OMVNucleo()
    try:
        core.alta("Usuario Demo", "DOC-DEMO", "000000002", "tarifa-inexistente")
    except ValueError:
        pass
    else:
        raise AssertionError("Unknown tariff was accepted")


def test_capability_catalog_is_roadmap_not_implemented(tmp_path, monkeypatch):
    module = load_module(tmp_path, monkeypatch)
    entries = module.OMVNucleo().lista_capas()
    assert len(entries) == 140
    assert all(item["estado"] == "ROADMAP_NO_IMPLEMENTADO" for item in entries)

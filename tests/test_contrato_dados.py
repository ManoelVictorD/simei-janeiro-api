import importlib.util
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def _modulo():
    spec = importlib.util.spec_from_file_location(
        "contrato_dados", RAIZ / "scripts" / "contrato_dados.py"
    )
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_contrato_passa_nos_versionados():
    assert _modulo().validar() == []


def test_contrato_pega_teto_quebrado(tmp_path: Path):
    (tmp_path / "data").mkdir()
    regra = json.loads((RAIZ / "data" / "regra-simei.json").read_text(encoding="utf-8"))
    regra["regra"]["teto_novo"] = "90000"
    (tmp_path / "data" / "regra-simei.json").write_text(json.dumps(regra), encoding="utf-8")
    (tmp_path / "data" / "frescor.json").write_text(
        (RAIZ / "data" / "frescor.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    assert any("110 mil" in p for p in _modulo().validar(tmp_path))

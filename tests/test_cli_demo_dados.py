import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def test_cli_consultar_por_argumentos():
    saida = subprocess.run(
        [sys.executable, "-m", "simei_janeiro_api", "consultar", "--faturamento-2026", "98000"],
        capture_output=True,
        text=True,
        cwd=RAIZ,
        env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"},
    )
    assert saida.returncode == 0, saida.stderr
    assert json.loads(saida.stdout)["faixa"] == "transicao"


def test_demo_cita_api_e_prazos():
    html = (RAIZ / "demo" / "index.html").read_text(encoding="utf-8")
    assert "/v1/faixa" in html and "29/01/2027" in html and "110 mil" in html


def test_dados_versionados_com_fonte():
    regra = json.loads((RAIZ / "data" / "regra-simei.json").read_text(encoding="utf-8"))
    assert regra["fontes"][0]["data_conferencia"] == "2026-12-31"

import io
import json
import runpy
import sys

import pytest

from simei_janeiro_api import cli
from simei_janeiro_api.config import Config


def test_consultar_por_argumento(capsys):
    assert cli.main(["consultar", "--faturamento-2026", "98000"]) == 0
    saida = json.loads(capsys.readouterr().out)
    assert saida["faixa"] == "transicao"
    assert "frescor" in saida


def test_consultar_por_arquivo_e_stdin(capsys, tmp_path, monkeypatch):
    arquivo = tmp_path / "entrada.json"
    arquivo.write_text(json.dumps({"faturamento_2026": 50000}), encoding="utf-8")
    assert cli.main(["consultar", "--entrada", str(arquivo)]) == 0
    assert json.loads(capsys.readouterr().out)["faixa"] == "dentro"
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"faturamento_2026": 200000})))
    assert cli.main(["consultar"]) == 0
    assert json.loads(capsys.readouterr().out)["faixa"] == "acima"


def test_entrada_invalida_retorna_2(capsys, monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("{quebrado"))
    assert cli.main(["consultar"]) == 2
    assert "entrada_invalida" in capsys.readouterr().err
    monkeypatch.setattr(sys, "stdin", io.StringIO("[1, 2]"))
    assert cli.main(["consultar"]) == 2
    assert cli.main(["consultar", "--faturamento-2026", "abc"]) == 2


def test_mudancas_regra_e_fontes(capsys):
    assert cli.main(["mudancas", "--desde", "2026.01.01"]) == 0
    assert json.loads(capsys.readouterr().out)["mudancas"]
    assert cli.main(["regra"]) == 0
    assert "regra" in json.loads(capsys.readouterr().out)
    assert cli.main(["fontes"]) == 0
    assert json.loads(capsys.readouterr().out)["fontes"]


def test_servir_usa_config_do_ambiente(monkeypatch):
    chamado = {}

    class UvicornFalso:
        @staticmethod
        def run(alvo, host, port):
            chamado.update(alvo=alvo, host=host, port=port)

    monkeypatch.setitem(sys.modules, "uvicorn", UvicornFalso)
    monkeypatch.setenv("SIMEI_JANEIRO_PORTA", "8123")
    assert cli.main(["servir"]) == 0
    assert chamado["port"] == 8123


def test_config_padrao_e_erros(monkeypatch):
    for nome in (
        "SIMEI_JANEIRO_HOST",
        "SIMEI_JANEIRO_PORTA",
        "SIMEI_JANEIRO_RATE_LIMIT",
        "SIMEI_JANEIRO_MAX_CORPO",
        "SIMEI_JANEIRO_AMBIENTE",
    ):
        monkeypatch.delenv(nome, raising=False)
    config = Config.do_ambiente()
    assert config.porta == 8000 and config.host == "127.0.0.1"
    monkeypatch.setenv("SIMEI_JANEIRO_PORTA", "abc")
    with pytest.raises(ValueError, match="inteiro"):
        Config.do_ambiente()
    monkeypatch.setenv("SIMEI_JANEIRO_PORTA", "70000")
    with pytest.raises(ValueError, match="intervalo"):
        Config.do_ambiente()


def test_main_como_modulo(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["simei-janeiro-api", "fontes"])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module("simei_janeiro_api", run_name="__main__")
    assert exc.value.code == 0
    assert "fontes" in capsys.readouterr().out

"""Carregamento e validacao da regra e do frescor."""

from __future__ import annotations

import json
import os
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from .simei import FAIXA_TRANSICAO_1, PRAZO_DAS_DEZEMBRO, PRAZO_OPCAO, TETO_NOVO


def diretorio_dados() -> Path:
    configurado = os.environ.get("SIMEI_JANEIRO_DADOS")
    if configurado:
        return Path(configurado)
    return Path(__file__).resolve().parents[3] / "data"


def _ler_json(nome: str) -> dict[str, Any]:
    with (diretorio_dados() / nome).open(encoding="utf-8") as arquivo:
        dados = json.load(arquivo)
    if not isinstance(dados, dict):
        raise ValueError(f"{nome}: objeto JSON obrigatorio")
    return dados


def carregar_regra() -> dict[str, Any]:
    dados = _ler_json("regra-simei.json")
    regra = dados.get("regra")
    if not isinstance(regra, dict):
        raise ValueError("regra-simei.json: bloco regra obrigatorio")
    if Decimal(str(regra.get("teto_novo"))) != TETO_NOVO:
        raise ValueError("teto diverge do nucleo")
    if Decimal(str(regra.get("limite_transicao_1"))) != FAIXA_TRANSICAO_1:
        raise ValueError("transicao diverge")
    if regra.get("prazo_das_dezembro") != PRAZO_DAS_DEZEMBRO.isoformat():
        raise ValueError("prazo DAS diverge")
    if regra.get("prazo_opcao") != PRAZO_OPCAO.isoformat():
        raise ValueError("prazo opcao diverge")
    fontes = dados.get("fontes")
    if not isinstance(fontes, list) or not fontes:
        raise ValueError("fontes obrigatorias")
    for fonte in fontes:
        for campo in ("id", "nome", "assunto", "fonte", "data_fonte", "data_conferencia"):
            if not fonte.get(campo):
                raise ValueError(f"fonte sem {campo}")
        date.fromisoformat(str(fonte["data_fonte"]))
        date.fromisoformat(str(fonte["data_conferencia"]))
    return dados


def carregar_frescor() -> dict[str, Any]:
    dados = _ler_json("frescor.json")
    atualizado = date.fromisoformat(str(dados["atualizado_em"]))
    validade = int(dados["validade_dias"])
    if validade <= 0:
        raise ValueError("validade_dias positiva obrigatoria")
    dados["valido_ate"] = (atualizado + timedelta(days=validade)).isoformat()
    return dados


def frescor_vencido(hoje: date | None = None) -> bool:
    return (hoje or date.today()) > date.fromisoformat(str(carregar_frescor()["valido_ate"]))

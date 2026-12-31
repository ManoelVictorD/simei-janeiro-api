"""Contrato de dados da regra do Simei."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def _data_iso(valor: object) -> bool:
    if not isinstance(valor, str):
        return False
    try:
        date.fromisoformat(valor)
    except ValueError:
        return False
    return True


def validar(raiz: Path = RAIZ) -> list[str]:
    problemas: list[str] = []
    regra = json.loads((raiz / "data" / "regra-simei.json").read_text(encoding="utf-8"))
    frescor = json.loads((raiz / "data" / "frescor.json").read_text(encoding="utf-8"))
    for campo in ("fontes", "regra", "metodologia_resumo"):
        if campo not in regra:
            problemas.append(f"regra-simei.json sem campo obrigatorio: {campo}")
    fontes = regra.get("fontes")
    if not isinstance(fontes, list) or not 1 <= len(fontes) <= 20:
        problemas.append("fontes fora do volume esperado (1 a 20)")
        fontes = []
    for fonte in fontes:
        if not isinstance(fonte, dict):
            problemas.append("fonte que nao e objeto")
            continue
        for campo in ("id", "nome", "fonte", "data_fonte", "data_conferencia"):
            if not fonte.get(campo):
                problemas.append(f"fonte {fonte.get('id', '?')} sem {campo}")
        for campo in ("data_fonte", "data_conferencia"):
            if fonte.get(campo) and not _data_iso(fonte[campo]):
                problemas.append(f"fonte {fonte.get('id', '?')}: {campo} nao e data ISO")
    bloco = regra.get("regra", {})
    try:
        teto = Decimal(str(bloco.get("teto_novo")))
        transicao = Decimal(str(bloco.get("limite_transicao_1")))
        if teto != Decimal("110000"):
            problemas.append("teto novo deveria ser R$ 110 mil")
        if transicao != Decimal("97200"):
            problemas.append("limite de transicao deveria ser R$ 97,2 mil")
        if transicao >= teto:
            problemas.append("transicao deveria ficar abaixo do teto")
    except InvalidOperation:
        problemas.append("teto e transicao deveriam ser numeros")
    for campo in ("prazo_das_dezembro", "prazo_opcao"):
        if not _data_iso(bloco.get(campo)):
            problemas.append(f"regra.{campo} nao e data ISO")
    if not _data_iso(frescor.get("atualizado_em")):
        problemas.append("frescor.json: atualizado_em nao e data ISO")
    validade = frescor.get("validade_dias")
    if not isinstance(validade, int) or not 1 <= validade <= 90:
        problemas.append("frescor.json: validade_dias entre 1 e 90")
    return problemas


if __name__ == "__main__":
    violacoes = validar()
    for v in violacoes:
        print("CONTRATO:", v)
    raise SystemExit(1 if violacoes else 0)

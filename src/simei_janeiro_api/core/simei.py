"""Nucleo Simei Janeiro: faixa, prazo e proximo passo.

Dor: janeiro concentra o DAS de dezembro ate 20/01 e a opcao ou
retorno ao Simei ate 29/01, com teto novo de R$ 110 mil e faixas de
transicao para quem faturou ate R$ 97,2 mil ou ate R$ 110 mil em 2026
(gov.br, dezembro de 2026). Recorte declarado: a API classifica a
faixa pelo faturamento informado e devolve prazo e proximo passo;
nao decide enquadramento, nao emite DAS e nao substitui contador.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

VERSAO_DADOS = "2026.12.31"
SITUACOES = ("mei_ativo", "fora_do_simei", "empresa_nova", "desenquadrado")
TETO_NOVO = Decimal("110000")
FAIXA_TRANSICAO_1 = Decimal("97200")
PRAZO_DAS_DEZEMBRO = date(2027, 1, 20)
PRAZO_OPCAO = date(2027, 1, 29)


class ErroDeEntrada(ValueError):
    pass


def _decimal(valor: Any, campo: str) -> Decimal:
    if isinstance(valor, bool) or valor is None:
        raise ErroDeEntrada(f"{campo}: numero obrigatorio")
    try:
        numero = Decimal(str(valor).replace(",", "."))
    except InvalidOperation as exc:
        raise ErroDeEntrada(f"{campo}: numero invalido") from exc
    if not numero.is_finite() or numero < 0 or numero > Decimal("100000000"):
        raise ErroDeEntrada(f"{campo}: fora da faixa aceita")
    return numero


def classificar(
    faturamento_2026: Any, situacao: str = "mei_ativo", hoje: date | None = None
) -> dict[str, Any]:
    if situacao not in SITUACOES:
        raise ErroDeEntrada(f"situacao: um de {', '.join(SITUACOES)}")
    valor = _decimal(faturamento_2026, "faturamento_2026")
    hoje = hoje or date.today()
    if valor <= FAIXA_TRANSICAO_1:
        faixa, rotulo = "dentro", "Dentro do teto, sem transicao"
        passo = (
            "Manter o Simei, pagar o DAS de dezembro ate 20/01/2027 "
            "e acompanhar o teto novo de R$ 110 mil."
        )
    elif valor <= TETO_NOVO:
        faixa, rotulo = "transicao", "Faixa de transicao ate R$ 110 mil"
        passo = (
            "Conferir a regra de transicao no Portal do Empreendedor e, se for o caso, "
            "formalizar opcao ou retorno ao Simei ate 29/01/2027."
        )
    else:
        faixa, rotulo = "acima", "Acima do teto novo de R$ 110 mil"
        passo = (
            "Procurar contador para desenquadramento e regime seguinte; a opcao ao Simei "
            "nao resolve faturamento acima do teto."
        )
    prazos = [
        {
            "nome": "DAS de dezembro de 2026",
            "data": PRAZO_DAS_DEZEMBRO.isoformat(),
            "dias_restantes": (PRAZO_DAS_DEZEMBRO - hoje).days,
        },
        {
            "nome": "Opcao ou retorno ao Simei",
            "data": PRAZO_OPCAO.isoformat(),
            "dias_restantes": (PRAZO_OPCAO - hoje).days,
        },
    ]
    return {
        "faturamento_2026": str(valor),
        "situacao": situacao,
        "faixa": faixa,
        "rotulo_faixa": rotulo,
        "teto_novo": str(TETO_NOVO),
        "limite_transicao_1": str(FAIXA_TRANSICAO_1),
        "margem_ate_teto": str(TETO_NOVO - valor),
        "prazos": prazos,
        "proximo_passo": passo,
        "fonte": "gov.br, orientacoes do Simei e do DAS, dezembro de 2026",
        "versao_dados": VERSAO_DADOS,
        "aviso": (
            "Classificacao pelo faturamento informado. Nao decide enquadramento "
            "nem substitui contador ou o Portal do Empreendedor."
        ),
    }


def entrada_de_dict(dados: dict[str, Any]) -> dict[str, Any]:
    return {
        "faturamento_2026": dados.get("faturamento_2026"),
        "situacao": dados.get("situacao", "mei_ativo"),
    }


def consultar(entrada: dict[str, Any]) -> dict[str, Any]:
    return classificar(entrada["faturamento_2026"], entrada.get("situacao", "mei_ativo"))


def mudancas_desde(desde: str | None) -> dict[str, Any]:
    mudancas = [
        {
            "versao": VERSAO_DADOS,
            "data": "2026-12-31",
            "resumo": (
                "Nascimento com teto de R$ 110 mil, transicao ate R$ 97,2 mil "
                "e prazos de janeiro de 2027."
            ),
        }
    ]
    if desde and desde >= VERSAO_DADOS:
        mudancas = []
    return {"desde": desde, "mudancas": mudancas, "versao_atual": VERSAO_DADOS}

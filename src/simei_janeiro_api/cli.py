"""Linha de comando: mesmo núcleo da API e da demo, saida JSON."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from .config import Config
from .core.simei import ErroDeEntrada, consultar, entrada_de_dict, mudancas_desde
from .core.dados import carregar_frescor, carregar_regra


def _imprimir(dados: Any) -> None:
    print(json.dumps(dados, ensure_ascii=False, indent=2))


def _ler_entrada(caminho: str | None) -> dict[str, Any]:
    texto = sys.stdin.read() if caminho in (None, "-") else open(caminho, encoding="utf-8").read()
    try:
        dados = json.loads(texto)
    except json.JSONDecodeError:
        raise ErroDeEntrada("entrada: JSON inválido") from None
    if not isinstance(dados, dict):
        raise ErroDeEntrada("entrada: objeto JSON obrigatório")
    return dados


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="simei-janeiro-api",
        description=(
            "Faixa do Simei, prazos de janeiro e proximo passo pelo "
            "faturamento de 2026. Nao substitui contador."
        ),
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p_consultar = sub.add_parser("consultar", help="consulta faixa e prazos")
    p_consultar.add_argument("--entrada", help="arquivo JSON; sem ele, le da entrada padrão")
    p_consultar.add_argument("--faturamento-2026")
    p_consultar.add_argument("--situacao", default="mei_ativo")

    p_mudancas = sub.add_parser("mudancas", help="lista mudanças de regra desde a versão")
    p_mudancas.add_argument("--desde", help="versão AAAA.MM.DD, por exemplo 2026.12.11")

    sub.add_parser("regra", help="mostra a regra com fonte e frescor")
    sub.add_parser("fontes", help="lista as fontes com data de conferência")
    sub.add_parser("servir", help="sobe a API HTTP (uvicorn)")

    args = parser.parse_args(argv)
    try:
        if args.comando == "consultar":
            if args.faturamento_2026:
                dados = {"faturamento_2026": args.faturamento_2026, "situacao": args.situacao}
            else:
                dados = _ler_entrada(args.entrada)
            resultado = consultar(entrada_de_dict(dados))
            resultado["frescor"] = carregar_frescor()
            _imprimir(resultado)
        elif args.comando == "mudancas":
            _imprimir(mudancas_desde(args.desde))
        elif args.comando == "regra":
            dados_regra = carregar_regra()
            _imprimir(
                {
                    "regra": dados_regra["regra"],
                    "fontes": dados_regra["fontes"],
                    "frescor": carregar_frescor(),
                }
            )
        elif args.comando == "fontes":
            _imprimir({"fontes": carregar_regra()["fontes"], "frescor": carregar_frescor()})
        elif args.comando == "servir":
            import uvicorn

            config = Config.do_ambiente()
            uvicorn.run("simei_janeiro_api.app:app", host=config.host, port=config.porta)
    except ErroDeEntrada as exc:
        print(
            json.dumps({"erro": {"codigo": "entrada_invalida", "mensagem": str(exc)}}),
            file=sys.stderr,
        )
        return 2
    except ValueError as exc:
        print(
            json.dumps({"erro": {"codigo": "entrada_invalida", "mensagem": str(exc)}}),
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

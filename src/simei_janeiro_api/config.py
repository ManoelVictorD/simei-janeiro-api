"""Configuracao por ambiente, com limites seguros por padrão."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    host: str = "127.0.0.1"
    porta: int = 8000
    limite_requisicoes_minuto: int = 120
    tamanho_maximo_corpo_bytes: int = 262_144
    ambiente: str = "local"

    @classmethod
    def do_ambiente(cls) -> Config:
        def inteiro(nome: str, padrao: int, minimo: int, maximo: int) -> int:
            bruto = os.environ.get(nome)
            if bruto is None:
                return padrao
            try:
                valor = int(bruto)
            except ValueError:
                raise ValueError(f"{nome}: inteiro obrigatório") from None
            if not minimo <= valor <= maximo:
                raise ValueError(f"{nome}: fora do intervalo {minimo} a {maximo}")
            return valor

        return cls(
            host=os.environ.get("SIMEI_JANEIRO_HOST", "127.0.0.1"),
            porta=inteiro("SIMEI_JANEIRO_PORTA", 8000, 1, 65535),
            limite_requisicoes_minuto=inteiro("SIMEI_JANEIRO_RATE_LIMIT", 120, 1, 100_000),
            tamanho_maximo_corpo_bytes=inteiro(
                "SIMEI_JANEIRO_MAX_CORPO", 262_144, 1024, 10_485_760
            ),
            ambiente=os.environ.get("SIMEI_JANEIRO_AMBIENTE", "local"),
        )

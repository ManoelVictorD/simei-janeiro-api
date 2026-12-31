"""API HTTP da simei-janeiro-api.

Superficie pequena e auditavel: consulta de alíquota e destaque, regra
com fonte, mudanças para polling, webhook assinado de mudança, cache
com ETag e auditoria so com contagens. Sem banco e sem dado pessoal
persistido. Não substitui orientação fiscal.
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
import uuid
from collections import Counter, defaultdict, deque
from typing import Any

from fastapi import FastAPI, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .config import Config
from .core.cache import CacheTTL
from .core.dados import carregar_frescor, carregar_regra
from .core.simei import (
    SITUACOES,
    VERSAO_DADOS,
    ErroDeEntrada,
    consultar,
    entrada_de_dict,
    mudancas_desde,
)
from .core.webhook import EVENTOS, RegistroWebhooks, entregar, montar_evento

logger = logging.getLogger("simei_janeiro_api.auditoria")

DESCRICAO = (
    "Recebe faturamento de 2026 e situacao e devolve faixa do Simei, teto novo "
    "de R$ 110 mil, transicao, prazos de janeiro de 2027 e proximo passo, com "
    "webhook de mudanca de regra, OpenAPI, cache com ETag e auditoria sem dado "
    "pessoal. Nao decide enquadramento nem substitui contador."
)


class ConsultaEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    faturamento_2026: float | str = Field(
        examples=[98000], description="Faturamento de 2026 em reais"
    )
    situacao: str = Field(
        default="mei_ativo", examples=["mei_ativo"], description=f"Um de: {', '.join(SITUACOES)}"
    )

    @field_validator("faturamento_2026", mode="before")
    @classmethod
    def _sem_booleano(cls, valor: object) -> object:
        if isinstance(valor, bool):
            raise ValueError("faturamento_2026: numero obrigatorio")
        return valor


class WebhookEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(examples=["https://exemplo.com.br/hooks/simei"])
    eventos: list[str] = Field(
        examples=[["regra.atualizada"]], description=f"Valores entre: {', '.join(EVENTOS)}"
    )
    segredo: str = Field(description="Segredo de 16 a 200 caracteres, nunca devolvido")


def _erro(status: int, codigo: str, mensagem: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"erro": {"codigo": codigo, "mensagem": mensagem}},
    )


def criar_app(config: Config | None = None) -> FastAPI:
    config = config or Config.do_ambiente()
    regra_dados = carregar_regra()
    frescor = carregar_frescor()
    cache = CacheTTL()
    webhooks = RegistroWebhooks()
    contagens: Counter[str] = Counter()

    app = FastAPI(
        title="simei-janeiro-api",
        description=DESCRICAO,
        version="1.0.0",
        docs_url="/docs",
        redoc_url=None,
    )
    historico: dict[str, deque[float]] = defaultdict(deque)

    @app.middleware("http")
    async def proteções(request: Request, call_next: Any) -> Any:
        início = time.monotonic()
        request_id = uuid.uuid4().hex
        cliente = request.client.host if request.client else "desconhecido"
        agora = time.monotonic()
        fila = historico[cliente]
        while fila and agora - fila[0] > 60:
            fila.popleft()
        if len(fila) >= config.limite_requisicoes_minuto:
            resposta = _erro(429, "limite_de_requisicoes", "Muitas requisições; tente em 1 minuto.")
            resposta.headers["Retry-After"] = "60"
            return resposta
        fila.append(agora)
        tamanho = request.headers.get("content-length")
        if tamanho and tamanho.isdigit() and int(tamanho) > config.tamanho_maximo_corpo_bytes:
            return _erro(413, "corpo_muito_grande", "Corpo acima do tamanho máximo aceito.")
        resposta = await call_next(request)
        resposta.headers["X-Request-Id"] = request_id
        resposta.headers["X-Content-Type-Options"] = "nosniff"
        resposta.headers["X-Frame-Options"] = "DENY"
        resposta.headers["Referrer-Policy"] = "no-referrer"
        if "cache-control" not in resposta.headers:
            resposta.headers["Cache-Control"] = "no-store"
        resposta.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        contagens[f"{request.method} {request.url.path} {resposta.status_code}"] += 1
        logger.info(
            "auditoria rota=%s método=%s status=%s duracao_ms=%.1f request_id=%s",
            request.url.path,
            request.method,
            resposta.status_code,
            (time.monotonic() - início) * 1000,
            request_id,
        )
        return resposta

    @app.exception_handler(ErroDeEntrada)
    async def tratar_erro_entrada(_request: Request, exc: ErroDeEntrada) -> JSONResponse:
        return _erro(422, "entrada_invalida", str(exc))

    @app.exception_handler(RequestValidationError)
    async def tratar_validacao(_request: Request, _exc: RequestValidationError) -> JSONResponse:
        return _erro(422, "entrada_invalida", "Parametros inválidos; confira a documentação.")

    @app.exception_handler(404)
    async def tratar_404(_request: Request, _exc: Exception) -> JSONResponse:
        return _erro(404, "nao_encontrado", "Rota não encontrada.")

    @app.exception_handler(405)
    async def tratar_405(_request: Request, _exc: Exception) -> JSONResponse:
        return _erro(405, "metodo_nao_permitido", "Método não permitido nesta rota.")

    def com_etag(request: Request, corpo: dict[str, Any]) -> JSONResponse:
        bruto = json.dumps(corpo, ensure_ascii=False, sort_keys=True).encode("utf-8")
        etag = '"' + hashlib.sha256(bruto).hexdigest()[:32] + '"'
        cabeçalhos = {"ETag": etag, "Cache-Control": "public, max-age=300"}
        if request.headers.get("if-none-match") == etag:
            return JSONResponse(status_code=304, content=None, headers=cabeçalhos)
        return JSONResponse(content=corpo, headers=cabeçalhos)

    @app.get("/health", tags=["operacao"])
    async def health() -> dict[str, Any]:
        return {"status": "ok", "servico": "simei-janeiro-api", "versao": "1.0.0"}

    @app.get("/v1/regra", tags=["regra"])
    async def regra(request: Request) -> JSONResponse:
        corpo = cache.obter_ou_calcular(
            "regra",
            lambda: {
                "regra": regra_dados["regra"],
                "metodologia_resumo": regra_dados["metodologia_resumo"],
                "versao_dados": VERSAO_DADOS,
                "frescor": frescor,
            },
        )
        return com_etag(request, corpo)

    @app.get("/v1/fontes", tags=["regra"])
    async def fontes(request: Request) -> JSONResponse:
        corpo = cache.obter_ou_calcular(
            "fontes", lambda: {"fontes": regra_dados["fontes"], "frescor": frescor}
        )
        return com_etag(request, corpo)

    @app.get("/v1/metodologia", tags=["regra"])
    async def metodologia() -> dict[str, Any]:
        return {
            "resumo": regra_dados["metodologia_resumo"],
            "modelo_declarado": [
                (
                    "Faixa pelo faturamento de 2026 informado: ate R$ 97,2 mil dentro, "
                    "ate R$ 110 mil transicao, acima fora do teto novo."
                ),
                (
                    "DAS de dezembro ate 20/01/2027 e opcao ou retorno ao Simei "
                    "ate 29/01/2027, com dias restantes."
                ),
                "A situacao informada nao muda a faixa; muda a leitura do proximo passo.",
            ],
            "limites": [
                (
                    "Nao decide enquadramento, nao emite DAS e nao substitui "
                    "contador ou Portal do Empreendedor."
                ),
                (
                    "Webhook local em memoria: reiniciar apaga assinaturas; "
                    "use o polling de /v1/mudancas."
                ),
            ],
            "frescor": frescor,
        }

    @app.get("/v1/mudancas", tags=["regra"])
    async def mudancas(
        request: Request,
        desde: str | None = Query(default=None, examples=["2026.12.11"]),
    ) -> JSONResponse:
        corpo = mudancas_desde(desde)
        corpo["frescor"] = frescor
        return com_etag(request, corpo)

    def _consultar(dados: dict[str, Any]) -> dict[str, Any]:
        resultado = consultar(entrada_de_dict(dados))
        resultado["frescor"] = frescor
        return resultado

    @app.post("/v1/faixa", tags=["consulta"])
    async def post_faixa(entrada: ConsultaEntrada) -> dict[str, Any]:
        return _consultar(entrada.model_dump(exclude_none=True))

    @app.get("/v1/faixa", tags=["consulta"])
    async def get_faixa(
        faturamento_2026: str = Query(examples=["98000"]),
        situacao: str = Query(default="mei_ativo", examples=["mei_ativo"]),
    ) -> dict[str, Any]:
        return _consultar({"faturamento_2026": faturamento_2026, "situacao": situacao})

    @app.post("/v1/webhooks", tags=["webhook"], status_code=201)
    async def registrar_webhook(entrada: WebhookEntrada) -> dict[str, Any]:
        assinatura = webhooks.registrar(entrada.url, entrada.eventos, entrada.segredo)
        return {
            "assinatura": assinatura.publica(),
            "assinatura_cabecalho": "X-Simei-Assinatura: sha256=<hmac do corpo com o seu segredo>",
            "observacao": "Assinatura local em memória; o segredo não e devolvido.",
        }

    @app.get("/v1/webhooks", tags=["webhook"])
    async def listar_webhooks() -> dict[str, Any]:
        return {"assinaturas": webhooks.listar()}

    @app.post("/v1/webhooks/{assinatura_id}/disparar-teste", tags=["webhook"])
    async def disparar_teste(assinatura_id: str) -> JSONResponse:
        assinatura = webhooks.obter(assinatura_id)
        if assinatura is None:
            return _erro(404, "nao_encontrado", "Assinatura não encontrada.")
        evento = montar_evento("regra.teste")
        # Entrega é rede síncrona com retry limitado: fora do event loop.
        resultado = await run_in_threadpool(entregar, assinatura, evento)
        return JSONResponse(content={"evento": evento["tipo"], **resultado})

    @app.post("/v1/webhooks/{assinatura_id}/disparar-mudancas", tags=["webhook"])
    async def disparar_mudancas(
        assinatura_id: str, desde: str | None = Query(default=None)
    ) -> JSONResponse:
        assinatura = webhooks.obter(assinatura_id)
        if assinatura is None:
            return _erro(404, "nao_encontrado", "Assinatura não encontrada.")
        evento = montar_evento("regra.atualizada", desde)
        # Entrega é rede síncrona com retry limitado: fora do event loop.
        resultado = await run_in_threadpool(entregar, assinatura, evento)
        return JSONResponse(content={"evento": evento["tipo"], **resultado})

    @app.get("/v1/auditoria/resumo", tags=["operacao"])
    async def auditoria_resumo() -> dict[str, Any]:
        return {
            "contagens": dict(sorted(contagens.items())),
            "cache": cache.resumo(),
            "observacao": "Somente contagens por rota e status; sem IP, sem corpo, sem segredo.",
        }

    return app


app = criar_app()

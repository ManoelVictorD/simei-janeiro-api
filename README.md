# Simei Janeiro API

API livre que recebe o faturamento de 2026 e a situação e devolve a faixa do Simei, o teto novo, os prazos de janeiro de 2027 e o próximo passo, com fonte e vigência.

## A dor

Janeiro concentra o DAS de dezembro até 20/01/2027 e a opção ou retorno ao Simei até 29/01/2027, com teto novo de R$ 110 mil e faixas de transição para quem faturou até R$ 97,2 mil ou até R$ 110 mil em 2026 (gov.br, dezembro de 2026).

## Endpoints

- `GET /v1/faixa?faturamento_2026=98000&situacao=mei_ativo` e `POST /v1/faixa`
- `GET /v1/regra`, `/v1/fontes`, `/v1/metodologia`, `/v1/mudancas`
- `POST /v1/webhooks` com assinatura HMAC quando a regra mudar
- OpenAPI em `/docs`, cache com ETag, auditoria só com contagens

Demo: https://manoelvictord.github.io/simei-janeiro-api/

## Como rodar

```bash
pip install -e .
simei-janeiro-api consultar --faturamento-2026 98000
simei-janeiro-api servir
```

- **Canary token (A49) plantado em 31/12/2026:** https://97y2hi4qzxetmwk9nxpctvvql.canarytokens.com/

Licença MIT. Autor: Manoel Victor Duarte.

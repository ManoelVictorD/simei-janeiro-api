# Matriz de testes (A65)

Cada camada com ferramenta real e comando, ou N/A por superfície
inexistente. O produto classifica o faturamento de 2026 na faixa do
Simei com teto novo de R$ 110 mil, transição até R$ 97,2 mil e prazos
de janeiro de 2027: DAS de dezembro até 20/01 e opção ou retorno até
29/01.

| Camada | Cobertura | Comando |
|---|---|---|
| Unidade | Faixas dentro, transição e acima, fronteiras de R$ 97,2 mil e R$ 110 mil, situação inválida, booleano recusado | `pytest tests/test_simei.py` |
| Integração HTTP | Rotas `/v1/faixa`, `/v1/regra`, `/v1/fontes`, ETag, cache, OpenAPI, erros sem eco, limites | `pytest tests/test_api.py` |
| Webhook e cache | URL recusada, HMAC sobre corpo bruto, entrega e falhas, TTL | `pytest tests/test_webhook_cache.py` |
| Adversário de API | Injeção, XSS sem eco, SSRF codificado, CRLF, corpo gigante e malformado, campo extra, limite de requisições | `pytest tests/test_adversario_api.py` |
| Falha de rede | Proxy TCP local com latência, corte e timeout; retry com limite e degradação visível | `pytest tests/test_falha_rede.py` |
| Contrato | Demo igual API igual CLI nos casos centrais, incluindo R$ 98 mil na transição | `pytest tests/test_cli_demo_dados.py` |
| Dados | Forma e domínio da regra, frescor com validade, configuração | `python scripts/contrato_dados.py` |
| Mutação | Mutantes da regra de faixa com quebra exigida | `python scripts/mutation_check.py` |
| Fuzz | Parser de entrada e URL de webhook com entradas arbitrárias | `python fuzz/fuzz_target.py` |
| Visual | Console zero, axe sem crítico nem sério, overflow nas larguras, estados e capturas da demo | `python scripts/qa_visual.py` |
| Performance | Demo em gzip e núcleo dentro do orçamento | `python scripts/perf_budget.py` |
| Carga | Cenário k6 da rota de consulta | `k6 run tests/carga.k6.js` |
| Segurança | CodeQL, Semgrep, gitleaks, TruffleHog, Socket, ZAP, SBOM e Scorecard | workflows do GitHub |
| Rollback | Drill exercitado com tempo de recuperação medido | `python scripts/drill_rollback.py` |

Camadas sem superfície: banco e migração, sem persistência;
autenticação e sessão, consulta pública e local; firmware e HIL, sem
dispositivo; aplicativo móvel nativo, demo responsiva é a interface de
celular. Lacuna aberta conhecida: nenhuma nesta matriz.

## Confirmacao e regressao apos correcao (ESP-14, 2026-12-23)

Toda correcao de defeito reexecuta o caso que falhou nas mesmas
condicoes e roda a regressao do entorno afetado; o caso fica guardado
na suite. Conferencia desta passada: nenhuma lacuna aberta real; cada
camada tem teste com comando ou N/A por superficie inexistente.

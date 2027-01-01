# Modelo de ameaças: Simei Janeiro API

## Ativos
A regra versionada com fonte, as assinaturas de webhook e a confiança de que faixa não vira decisão de enquadramento.

## Ameaças e controles
- **Entrada adversária:** validação fechada, booleano recusado, corpo limitado, limite de requisições, erro sem eco do payload.
- **SSRF por webhook:** URL validada, rede privada recusada, assinatura HMAC, segredo nunca devolvido.
- **Dado quebrado:** contrato de dados e carga validada contra o núcleo; API não sobe com teto divergente.
- **Falsa garantia:** aviso em toda resposta de que não decide enquadramento nem substitui contador.
- **Baseline A57 a A64:** entrada validada, saída codificada, segredo fora do código, dependência auditada, log sem dado pessoal, erro sem vazamento, limite de tamanho e taxa, recuperação documentada.
- **Canário:** URL abaixo nunca acessada pelo projeto.

## Matriz de testes por camada (A65)

Matriz completa em `docs/MATRIZ-TESTES.md`: unidade da classificação
por faixa, integração HTTP com ETag e OpenAPI, webhook com HMAC,
adversário de API, falha de rede, contrato entre API, CLI e demo,
contrato de dados com frescor, mutação da regra, fuzz, visual com axe,
performance, carga, segurança e drill de rollback. Banco e migração
são N/A sem persistência; autenticação e sessão são N/A porque a
consulta é pública e local; firmware e HIL são N/A sem dispositivo.

- **Canary token (A49) plantado em 31/12/2026:** https://97y2hi4qzxetmwk9nxpctvvql.canarytokens.com/

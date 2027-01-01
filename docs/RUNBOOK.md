# Operar a Simei Janeiro API

Janeiro é o mês em que esta API pode errar caro: o DAS de dezembro
vence em 20/01/2027 e a opção ou o retorno ao Simei fecha em
29/01/2027, com teto novo de R$ 110 mil e faixa de transição para quem
faturou até R$ 97,2 mil em 2026. Operar aqui é, antes de tudo, não
responder faixa com regra vencida nem prazo com data trocada.

## Subida do serviço

Local, com `pip install -e .` e `simei-janeiro-api servir`; em
contêiner, `docker compose up --build` a partir do `Dockerfile` da
raiz. A consulta rápida de conferência é
`simei-janeiro-api consultar --faturamento-2026 98000`, que precisa
devolver a faixa de transição e os dois prazos de janeiro. A regra
vigente mora em `data/regra-simei.json`, o frescor em
`data/frescor.json` e a configuração de ambiente está descrita em
`.env.example`. A demonstração pública publica pelo workflow de Pages
a partir de `demo/`, usando o mesmo núcleo da API e da CLI.

## Saúde e frescor da regra

`GET /health` diz que o processo responde; quem protege a resposta é o
frescor. Se `data/frescor.json` passa da validade, o workflow de
frescor reprova e a conduta é reconferir a regra nas fontes citadas em
`GET /v1/fontes`, atualizar dado, fonte e data juntos e só então
publicar. Esticar validade sem reler a fonte é proibido: faixa certa
com data nova sobre regra velha continua sendo resposta errada. Sinais
de saúde completa: `GET /v1/regra` com teto de R$ 110 mil e transição
de R$ 97,2 mil, `GET /v1/faixa` respondendo com ETag e cache, e a
auditoria de contagens sem dado pessoal de quem consultou.

## Diagnóstico: faixa contestada e webhook mudo

Faixa contestada se reproduz com o faturamento de 2026 e a situação
exatos da reclamação, virando teste em `tests/test_simei.py` que falha
antes da correção; correção de regra cita a fonte e entra em
`data/regra-simei.json` e no núcleo ao mesmo tempo, porque a API não
sobe com teto divergente entre dado e código. Entrada recusada com
booleano no lugar de número, campo extra ou corpo gigante é validação
funcionando, não incidente. Webhook que não entrega: confira se a URL
do receptor é https pública, se ele valida a assinatura HMAC sobre o
corpo bruto e se o serviço reiniciou, pois as assinaturas vivem em
memória e somem no restart, exigindo novo cadastro em
`POST /v1/webhooks`. URL de rede privada recusada é a proteção contra
SSRF agindo.

## Rollback da regra e do serviço

Sem banco nem migração, voltar é publicar a tag anterior: regra,
prazos e código retornam juntos porque estão versionados. O drill de
`scripts/drill_rollback.py` exercita esse retorno a cada push,
publicando o artefato, injetando versão defeituosa, detectando pelo
`GET /health` e medindo o tempo de recuperação. Depois do retorno,
rode a consulta de conferência dos R$ 98 mil, confira `GET /v1/regra`
e registre no CHANGELOG qual faixa ou prazo a versão defeituosa
respondia, para quem consultou naquele intervalo saber que deve
reconferir. Webhook cadastrado na versão defeituosa precisa de novo
cadastro após o retorno.

## Escalação e contatos

Erro de faixa ou prazo vai para issue com faturamento, situação,
resposta recebida e resposta esperada com a fonte; nunca com documento
pessoal de quem consultou. Falha de segurança, como segredo de webhook
devolvido em resposta ou SSRF aceito, segue o canal privado de
`SECURITY.md`. O mantenedor é o dono do repositório e decide mudança
de regra; contador continua sendo quem decide enquadramento, e toda
resposta da API declara esse limite. Incidente fechado vira registro
com impacto, linha do tempo e ação preventiva com dono e prazo, sem
apontar pessoa como causa.

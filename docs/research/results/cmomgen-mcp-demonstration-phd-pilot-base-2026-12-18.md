# Demonstração CMOMgen concepts + MCP no `phd-pilot-base`

**Data:** 18/12/2026
**Estudo:** `sasi-cmomgen-demonstration-v1`
**Run válido:** `20261218-run09` / Discovery Run `980190992`
**Estado:** demonstração técnica concluída; revisão semântica humana pendente.

## Âmbito e interpretação

Este é um caso demonstrativo descritivo, sem comparação antes/depois e sem inferência causal. A implementação do harness aplica conceitos do trabalho CMOMgen/CMOM-RS — pré-processamento de rótulos, seleção lexical de conjuntos de cobertura e recuperação de padrões — à proposta de alinhamento entre conceitos API observados e um vocabulário independente. A integração usa um sidecar MCP de leitura.

O run **não executou o repositório upstream como reprodução integral**. O workspace de reprodução upstream continua separado e os seus pré-requisitos/limites estão em `research/reproduction/cmomgen-original/`. Também não se deve chamar a execução de correspondência semântica validada: as saídas lexicais são hipóteses candidatas sujeitas a revisão.

## Configuração reproduzível

- **Alvo:** `phd-pilot-base`, num projeto Compose isolado `sasi-demo-target-20261218-run09`, HTTP `3007`, PostgreSQL `5440`.
- **Alvo upstream:** commit `7ee389d3ec8eb372c585cc9d30683c27312346d2`; árvore `473983dc68599eb7b950db6d5e55c209347b0643`; Compose SHA-256 `0b2dd027d03b5f3194d1a2ff1176923bd273497e2d373cb0b894a6c928905d1d`.
- **Reset:** contagens e hashes por modelo em [reset.json](../../../research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/reset.json); foram excluídos do fingerprint `created_at`, `updated_at` e `User.password_digest` (salt BCrypt não determinístico).
- **Harness:** branch `codex/sasi-mcp-development`, commit `7ee389d3ec8eb372c585cc9d30683c27312346d2`; working tree estava dirty. Hashes dos ficheiros críticos e imagens estão no [manifesto](../../../research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/manifest.json).
- **Modelo:** OpenAI `gpt-4o-mini`, temperatura `0`; seed não configurada. A chave não foi exportada para artefactos.
- **Tratamento:** `SASI_SEMANTIC_CONTEXT_MODE=mcp`, `SASI_ALIGNMENT_MODE=off`; configuração verificada dentro do worker. Composer/ICL desligado. O corpus montado foi W3C ORG v1.0.0, split `train`, SHA-256 `7e5a42338b19c2433ed1369dfbcdc7419a542639635cc08b6e064eefde3b1305`.
- **Protocolo/SDK:** MCP `2025-11-25`, SDK `mcp` 1.30.0; worker Python 3.12, Playwright 1.66.0; alvo Ruby 3.3.7.
- **Corpus:** dez termos ORG independentes do alvo; nenhum exemplo ICL foi usado. A proveniência upstream está em `sources/README.md`.

## Resultados observados

O worker guardou quatro observações do alvo e concluiu a inferência com o contexto semântico MCP aplicado. O manifesto regista o hash do Operational Model de origem e do contexto semântico. O alinhador submeteu 23 conceitos de origem (7 entidades e 16 operações) à recuperação e produziu 23 propostas: **21 `unresolved` e 2 propostas lexicais**. A métrica do run regista 28 chamadas MCP/recuperações no total.

As duas propostas não resolvidas como `unresolved` foram `Member` → `org:hasMember` e `Membership` → `org:Membership`. Ambas foram selecionadas pelo método `cmom-rs-lexical-full-coverage`; a saída marca `semantic_review_required=true`. Mesmo que o campo `confidence` seja 0,94, esse valor é do seletor lexical e **não é probabilidade de correção semântica nem aprovação**. Os detalhes e referências estão em [semantic-proposals.sanitized.json](../../../research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/semantic-proposals.sanitized.json).

Para a adjudicação posterior, foi preparada uma [folha de revisão CSV](../../../research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/semantic-review-worksheet.csv) e um [índice sanitizado de evidência de observação](../../../research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/observation-evidence-index.sanitized.json). Ambos omitem valores de linhas, credenciais, cookies e dados pessoais; as decisões e notas estão em branco.

A geração produziu oito operações de API, cobrindo listagem e detalhe de membros, memberships, sessões e logs de notificação. A API passou estes checks funcionais de leitura, sem mutações no alvo:

| Verificação | Resultado |
|---|---:|
| `GET /docs` | HTTP 200 |
| `GET /openapi.json` | HTTP 200 |
| `POST /v1/session` com credencial de seed | sucesso; token não registado |
| `GET /v1/members` com sessão | HTTP 200; 10 de 10 registos devolvidos |

Resultados sanitizados: [api-validation.sanitized.json](../../../research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/api-validation.sanitized.json). O OpenAPI 3.1 passou checks estruturais locais (9 paths e 9 operações, incluindo a rota de sessão); não havia validador formal OpenAPI instalado. O documento e runtime manifest sanitizados estão em `evidence/generated-api.sanitized.json`.

## Evidência e benefícios que este run sustenta

- **Fronteira de contexto MCP operante:** o worker consultou o sidecar e utilizou o contexto retornado na inferência; [mcp-transport.sanitized.log](../../../research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/mcp-transport.sanitized.log) preserva os pedidos sem IDs de sessão nem IPs internos.
- **Rastreabilidade de propostas:** cada proposta inclui corpus, IDs recuperados, método de seleção e referências de observação. As propostas sem cobertura permanecem visíveis como `unresolved`.
- **Ligação entre alinhamento e geração:** o run produziu contexto com hash, Operational Model, OpenAPI e runtime manifest associados ao mesmo Discovery Run.
- **Validação funcional limitada:** docs, OpenAPI, autenticação de sessão e uma operação GET foram exercitadas no alvo autorizado.

Os artefactos demonstram integração, rastreabilidade e funcionamento neste caso. Não mostram que a ontologia melhorou precisão, completude ou qualidade em relação a uma condição sem ontologia.

## Falhas de preparação preservadas

As tentativas não foram apagadas nem incluídas nos resultados válidos:

- `run06`: recuperação MCP ocorreu; inferência falhou. A falha inicial não guardou detalhe suficiente.
- `run07`: erro de forma nos dados do LLM (`KeyError: 'name'`); serviu para tornar a normalização defensiva e explícita.
- `run08`: completou geração, mas foi excluído porque a recriação do worker carregou `semantic_context=off` e `alignment=mcp`; não recebeu contexto MCP antes da inferência.
- `run05`: falhou durante a exploração por esquema de ferramentas sem parâmetros obrigatórios e despacho com `base_url` duplicado.

O run09 só foi enfileirado depois de verificar no container `context=mcp`, `alignment=off`, corpus, modelo e chave configurados. Consulte `attempt-status.json` por tentativa.

O encerramento normal da sessão MCP também emitiu `ClosedResourceError` no escritor SSE do sidecar, depois do pedido `DELETE /mcp`; a run concluiu e os pedidos de ferramenta receberam respostas HTTP 200. Convém acompanhar este ruído de encerramento, mas ele não foi confundido com erro de inferência.

## Limitações e próximos passos

1. Rever por especialista as 23 propostas, em especial as duas hipóteses lexicais; registar relação, evidência e decisão. Não assumir que `equivalent` significa correto.
2. Rever/aprovar exemplos públicos Schema.org↔ORG antes de qualquer ICL; o run atual não testou composição guiada por exemplos.
3. Validar as oito operações e workflows autorizados (incluindo comportamento, contratos e parâmetros), além do único GET exercitado.
4. Repetir o run com reset e configuração congelados para caracterizar reprodutibilidade operacional; o caso atual é um único run e não uma amostra estatística.
5. Preservar run01–run08 como histórico de preparação, excluído de resultados de tratamento.

Não foram criados ground truth independente nem julgamento semântico neste run. Não se declara correspondência semanticamente correta, benefício causal, nem reprodução integral do CMOMgen.

# Proposta experimental SASI: CMOMgen × MCP (versão anterior, supersedida)

> **Arquivo de desenho anterior.** Este documento regista uma proposta experimental precedente e não define o protocolo empírico atual. O estudo vigente é uma demonstração descritiva da aplicação adaptada de conceitos CMOMgen/CMOM-RS através de MCP, sem comparação antes/depois nem alegações causais. Consultar o [plano do estudo demonstrativo](cmomgen-demonstration-study.md) e o [relatório dos resultados](results/cmomgen-mcp-demonstration-phd-pilot-base-2026-12-18.md). A proposta de avaliação controlada permanece arquivada em [controlled-evaluation-plan.md](controlled-evaluation-plan.md); os resultados históricos de 16/12 permanecem preservados.

As secções comparativas abaixo são arquivo da proposta anterior. RQs, hipóteses, braços `off/mcp`, comparação entre runs e alegações de efeito nelas descritas **não são o protocolo vigente**.

**Tese:** *Autonomous API Generation from Authorized Web Systems Using AI-Driven
Agents* — Doutoramento em Engenharia Informática e de Computadores, Instituto
Superior Técnico.

## 1. Objectivo e delimitação

Esta documentação apresenta uma demonstração descritiva de uma camada de
alinhamento semântico baseada em conceitos do CMOMgen, exposta ao agente através
de Model Context Protocol (MCP), no fluxo de geração de APIs a partir de um
sistema Web **expressamente autorizado**. Não propõe comparação antes/depois nem
assume resultados ainda não observados.

O objecto da experiência é o artefacto já existente, não uma avaliação de
segurança ofensiva ou de engenharia inversa de APIs privadas. A exploração
continua limitada ao URL autorizado, às credenciais fornecidas pelo proprietário,
às políticas de `allowed_host`, e às mutações temporárias já sujeitas a
`allow_temp_record_probing`.

O desenho considera componentes metodológicos publicados no CMOMgen/CMOM-RS:
seleção de conjuntos de classes candidatas, recuperação de padrões e composição
guiada por exemplos. A adaptação aplica estes conceitos a entidades e operações
de APIs e expõe a recuperação através de MCP. A implementação upstream opera
sobre ontologias OWL biomédicas e não consome OperationalModel/OpenAPI; o
harness mantém uma implementação adaptada, sem incorporar código upstream. As
versões da publicação, do corpus e da configuração devem ser registadas por run.

## 2. Arquitectura observada

O harness implementa hoje a seguinte cadeia:

```text
Target Web autorizado
  -> Playwright + adaptadores UI + captura de rede
  -> Observations v2/evidência
  -> seed OperationalModel para consultas semânticas
  -> selecção/recuperação CMOMgen-based via MCP (opcional)
  -> infer_model (scripted | heuristic | llm | agent) com contexto recuperado
  -> OperationalModel JSON
  -> OpenAPI 3.1 + runtime manifest
  -> gateway FastAPI browser-backed
  -> API executável, logs e avaliação Rails
```

Os pontos concretos são:

| Camada | Implementação actual | Papel no estudo |
|---|---|---|
| Orquestração | Rails, PostgreSQL e Kafka/Redpanda (`discovery.requested`) | Cria e audita cada unidade experimental. |
| Observação | `services/agent/.../explorer/runner.py` | Produz páginas, tabelas, formulários, transições, capturas de rede e screenshots. |
| Inferência | `inference/model_builder.py` e `explorer/agent_loop.py` | Baseline e consumidor dos novos contextos/ferramentas MCP. |
| Modelo | `operational_models.model_json`, `schemas/operational_model.json` | Fonte para alinhamento e para síntese; deve preservar versão e proveniência. |
| Síntese/execução | `synthesis/openapi_builder.py`, gateway FastAPI | Mantém a compatibilidade OpenAPI e mede executabilidade sem mudar o comportamento actual. |
| Avaliação | `EvaluationService`, referência de revisão e validação funcional | Documenta propostas, evidência, revisão humana e execução da API neste caso. |
| Alinhamento experimental | `semantic_alignment/cmomgen_selection.py`, `engine.py` e sidecar MCP | Executa cobertura lexical completa CMOM-RS e recuperação de padrões por namespace; composição ICL usa exemplos recuperados se corpus e modelo forem configurados. |

Há uma fronteira natural entre `Observations -> OperationalModel` e
`OperationalModel -> OpenAPI`: o código já normaliza entidades, operações,
parâmetros, transições e evidência. O alinhamento experimental é armazenado como
metadado do modelo operacional; não altera por si só a OpenAPI gerada. O
`agent_loop` usa ferramentas locais LiteLLM, e `semantic_alignment/engine.py`
acede ao sidecar SASI através de um cliente MCP.

## 3. Integração e estado do caminho demonstrativo

Foi criado um serviço MCP opcional, isolado e read-only por
defeito. O worker continua responsável por browser, credenciais, autorização e
sintetização. MCP é a interface de contexto/ferramentas, não um bypass dessas
barreiras.

```text
worker/agent --MCP--> mcp-semantic-sidecar
                         |-- resources: vocabulários, padrões, exemplos aprovados
                         |-- tools: retrieve_candidates, propose_alignment,
                         |          validate_alignment, explain_provenance
                         `-- artefactos de alinhamento versionados
                                      |
seed OperationalModel + alignments --+--> contexto de inferência
                                       -> OperationalModel -> OpenAPI/manifest
```

### Contrato semântico mínimo

Definir um artefacto imutável por run, por exemplo `semantic_alignment.v1.json`,
fora do `OperationalModel` v1 inicialmente, com:

- `source`: entidade, operação, parâmetro ou transição observada;
- `target_expression`: expressão composta e tipada sobre o vocabulário de
  capacidade MCP (não apenas igualdade de nomes);
- `relation`: `equivalent`, `subsumed_by`, `composed_from` ou `unresolved`;
- `confidence`, `evidence_refs`, `retrieval_ids`, versão do corpus e modelo;
- resultado do validador e motivo de rejeição.

Exemplo conceptual: uma operação UI observada de cancelamento que produz uma
mudança de estado e uma notificação pode ser alinhada à composição
`cancel(resource) AND emits(notification)`, conservando os IDs das observações
que sustentam a afirmação. Isto é uma hipótese de modelação, não um resultado.

### Recursos e ferramentas MCP

Recursos versionados: (i) vocabulário de operações/capacidades, (ii) regras de
tipos e transições, (iii) exemplos de alinhamento aprovados, (iv) descrições de
adaptadores e (v) política de autorização do alvo. Ferramentas: recuperar apenas
os candidatos pertinentes; propor alinhamento estruturado; validar forma/tipos,
evidência e autorização; e devolver uma explicação compacta. Nenhuma ferramenta
recebe cookies, palavras-passe, chaves LLM ou acesso directo ao browser.

O desenho segue a noção de engenharia de contexto de Huyen e de Iusztin/Labonne:
contexto seleccionado, ferramentas de escopo mínimo, estado externo observável e
avaliação. MCP torna este contrato portável entre clientes; não é, por si, uma
garantia de qualidade nem de segurança.

### Compatibilidade e rollout

O caminho actual permanece default. O caminho demonstrativo usa
`SASI_SEMANTIC_CONTEXT_MODE=mcp` e o profile `sasi`; o modo `off` continua por
omissão. Neste caminho, as propostas são inseridas como hipóteses no prompt de
inferência antes da síntese e não são ground truth. Falha de recuperação bloqueia
o tratamento semântico em vez de ser tratada como uma aplicação bem-sucedida.
Este caso documentará o fluxo e os artefactos gerados, sem comparar com uma
condição anterior sem ontologia.

## 4. Questões, hipóteses e variáveis

**RQ1.** O tratamento CMOMgen+MCP melhora a fidelidade do modelo/API face aos
baselines existentes? **RQ2.** Melhora a precisão de alinhamentos compostos e a
proveniência sem degradar segurança, custo ou latência? **RQ3.** O efeito varia
com a superfície UI e a complexidade do workflow?

Hipóteses confirmatórias (direcção e métricas congeladas antes da recolha):

- H1: `cmom_mcp` obtém maior F1 de operações/transições e maior cobertura de
  parâmetros que o controlo, no mesmo alvo/configuração.
- H2: `cmom_mcp` obtém maior F1 de alinhamentos compostos anotados por humanos.
- H3: não excede os limites pré-definidos de chamadas não autorizadas, mutações
  persistentes, falhas, custo e latência.

As hipóteses nulas são ausência de diferença para H1/H2 e violação/ausência de
não-inferioridade operacional para H3. Resultados negativos e `unresolved` são
resultados válidos, não dados a filtrar.

| Papel | Variável |
|---|---|
| Tratamento principal | `off` (controlo), `mcp` (selecção lexical CMOM-RS e contexto via MCP). |
| Comparadores secundários | `scripted`, `heuristic`, `llm`, `agent`, sempre com o mesmo tratamento semântico quando aplicável. |
| Blocos | alvo, superfície (`rails_html`, `spa_next`, `legacy_embedded`), nível 1–5, e família de workflow. |
| Constantes | commit do harness/alvo, imagem Docker/digest, browser, seed, credenciais de ensaio, modelo/temperatura, orçamento de passos/tokens e corpus. |
| Unidade experimental | uma descoberta independente, desde reset do alvo até avaliação e smoke test. |

## 5. Desenho reproduzível

### 5.1 Alvos e ground truth

Começar pelo alvo-piloto autorizado e pelos demos locais `applet-demo` e
`spa-demo`; incluir alvo externo apenas com autorização documentada e ambiente de
staging. Criar ground truth cego e versionado por alvo, separado em entidades,
operações, parâmetros, transições, efeitos laterais e alinhamentos compostos.
O agente não pode ler ground truth nem exemplos derivados do mesmo caso de teste.

Dividir exemplos de alinhamento por família de workflow/alvo: treino/recuperação,
desenvolvimento e teste ficam disjuntos. Um alinhamento de referência só pode ser
recuperado se não pertencer ao caso avaliado. Dois anotadores independentes,
cegos ao tratamento, resolvem discordâncias por adjudicação; reportar acordo
inter-anotador (por exemplo, Cohen's kappa) antes da avaliação automática.

### 5.2 Execução

1. Congelar imagens, commits, corpus, ficheiros de configuração, prompts,
   modelos, temperatura `0`, limites e hashes do ground truth.
2. Restaurar uma snapshot/seed limpa do alvo antes de **cada** run; criar novos
   registos e ID de run, não reutilizar uma descoberta anterior.
3. Aleatorizar a ordem dos tratamentos dentro de cada bloco. Executar pelo menos
   10 repetições independentes por célula como piloto; dimensionar a amostra final
   a partir da variância do piloto e de um efeito mínimo relevante pré-registado.
4. Correr descoberta, alinhar (quando aplicável), sintetizar, smoke-testar a API
   e avaliar. Preservar também runs bloqueados/falhados.
5. Exportar um pacote por run e um manifesto do lote; calcular agregados apenas
   a partir de IDs distintos de `discovery_runs`.

O actual comando `harness:batch_evaluate[slug,10]` repete a avaliação do último
run, pelo que **não** é apropriado para gerar N repetições. Após aprovação será
necessário um executor de lote que crie, aguarde e avalie N discovery runs; até
lá, cada repetição deve ser criada explicitamente pela interface/API e registada.

### 5.3 Métricas e análise

Manter as métricas actuais: F1 de entidades/operações/transições, precisão e
recall de parâmetros, requiredness, tipos, paginação e efeitos laterais. Acrescentar:

- precisão/recall/F1 de alinhamentos simples e compostos;
- taxa de alinhamentos validados, `unresolved`, rejeitados e fallback;
- completude de proveniência (alinhamentos com evidência recuperável);
- taxa de OpenAPI válido e de operações que passam o smoke test;
- passos, chamadas MCP, tokens, custo estimado, duração e taxa de bloqueio/erro;
- violações de política: deve ser zero e auditável.

Reportar valores por run e distribuições, não só médias: média/desvio-padrão,
mediana/IQR, intervalos de confiança bootstrap de 95% e diferenças pareadas por
seed/bloco. Usar teste pareado apropriado à distribuição (ou permutação) e
correcção para comparações múltiplas. Separar análise confirmatória pré-registada
de exploração posterior. Não inferir causalidade para alvos externos não
controlados.

## 6. Riscos à validade e controlos

| Risco | Controlo |
|---|---|
| Fuga do catálogo do piloto | Baseline sem catálogo, corpus/teste disjuntos, e ablações `off`, `local`, `mcp`. |
| Não independência | Reset e nova descoberta por repetição; agregação por IDs distintos. |
| Deriva de modelo/serviço | Registar fornecedor/modelo/data; preferir endpoint/modelo fixado ou repetir por versão. |
| Efeito do prompt/contexto | Versionar prompts e orçamento; medir tamanho do contexto e retrieval. |
| Ground truth enviesado | Anotação cega dupla, adjudicação e publicação das regras. |
| Métrica sem execução | Exigir validação OpenAPI e smoke tests browser-backed separados da inferência. |
| Mutação/ética | Staging, contas de ensaio, dados sintéticos, allowlist, rate limit e revisão humana antes de expor API. |
| Generalização | Reportar por alvo/superfície; não extrapolar de demos para a Web em geral. |

## 7. Artefacto de replicação e critérios de aceitação

O pacote versionado de cada lote deve conter compose/images, commits/submódulos,
`.env` redigido, configuração por run, hashes de corpus/ground truth, seed,
registos Kafka, observações/evidência com dados sensíveis removidos, artefactos de
alinhamento, modelos operacionais, OpenAPI/manifests, resultados de smoke test,
métricas brutas e script de agregação. Credenciais, cookies e screenshots com
dados pessoais não são publicados.

Critérios para considerar o ambiente pronto para o estudo: esquema do artefacto
de alinhamento aprovado; política MCP e threat model revistos; corpus/licenças e
protocolo de anotação definidos; plano de amostragem/análise pré-registado; e
equivalência do caminho `off` demonstrada em CI. O servidor MCP não tem acesso
ao browser nem a segredos e o corpus é montado read-only.

### Estado da implementação experimental

O worker aplica uma adaptação de componentes CMOM-RS: pré-processa rótulos com
pesos por tipo e seleciona conjuntos 1:n que cobrem os tokens de origem sem
sobreposição, ordenados pelo produto dos pesos corrigidos. O sidecar MCP expõe
também a recuperação de padrões por multiconjunto de namespaces. Se houver
exemplos compatíveis e `SASI_COMPOSER_MODEL` estiver configurado, o worker pode
fornecer classes e exemplos ao modelo para composição ICL; a expressão gerada é
limitada aos IDs selecionados e validada pelo contrato. Sem exemplos ou modelo,
o alinhamento regista propostas lexicais ou casos `unresolved`; estes não são
tratados como correspondências semânticas aprovadas.

O repositório de CMOMgen fornece a implementação Java/Python e dados biomédicos,
mas o seu pipeline é centrado em ontologias OWL e não lê OperationalModel ou
OpenAPI. A adaptação executável no harness segue os passos metodológicos acima;
corpora e exemplos para o domínio do alvo continuam versionados e separados de
ground truth. As condições devem permanecer identificáveis:

Arranque local do sidecar (o perfil instala o SDK MCP opcional):

```bash
docker compose --profile sasi up --build -d semantic-mcp
curl -s http://localhost:8001/mcp
```

Para executar a condição B, configurar `SASI_ALIGNMENT_MODE=mcp` e iniciar o
worker e a stack; para o controlo A, usar `SASI_ALIGNMENT_MODE=off`. Criar uma
descoberta nova para cada condição, com alvo restaurado e configurações
equivalentes. O compose usa `off` por omissão.

Depois de registar os IDs reais dos discovery runs completos, avaliar/comparar:

```bash
cd platform
SLUG=pilot RUN_IDS=101,102 bin/rails harness:compare_runs
```

O comando recusa IDs repetidos, de outros alvos ou sem modelo. Não cria runs e
não substitui a aleatorização/reset do protocolo; serve para comparar runs já
produzidos e emitir métricas individuais.

| Condição | Tratamento | Interpretação |
|---|---|---|
| A: `off` | Inferência actual, sem semântica | Baseline do harness. |
| B: `mcp-retrieval` | Retrieval lexical simples e validação estrutural via MCP (runs históricas) | Efeito de disponibilizar contexto/ferramenta MCP. |
| C: `cmom-rs+mcp` | Selecção lexical 1:n de cobertura completa e recuperação de padrões via MCP | Efeito da estratégia lexical CMOM-RS no vocabulário operacional. |
| D: `cmomgen-icl+mcp` | Condição C mais exemplos de referência filtrados e composição ICL | Efeito incremental de padrões e composição guiada por exemplos. |

`research/fixtures/alignment-corpus-synthetic-v1.json` preserva a fixture
sintética usada para validar o transporte MCP. O corpus activo
`research/alignment-corpus.json` v2 acrescenta conceitos e acções provisórios
derivados dos nomes de modelos/rotas de `phd-pilot-base`, apenas para exercitar
cobertura lexical e composições 1:n. Como é derivado do mesmo alvo, há risco de
fuga e não deve ser usado como ground truth nem como evidência de precisão
semântica. Para avaliação de eficácia, substituir/estender esse corpus com
vocabulário independente, exemplos de referência anotados no domínio e divisão
treino/desenvolvimento/teste sem fuga de casos. Para a condição D, fixar também
o modelo e registar respostas/custo. A branch `mcp` identifica o método aplicado
em `semantic_alignment_run.engine` e, por proposta, em `selection_method` e
`composition_method`.

Para comparar antes/depois, executar A e tratamentos no mesmo alvo restaurado,
com discovery runs novos pareados por seed/bloco. Exportar modelo operacional,
OpenAPI, manifest, observações, configuração e relatórios por run. Comparar
OpenAPI/manifests ignorando somente metadados SASI, e reportar qualidade de API
e alinhamento separadamente. Os resultados exploratórios já recolhidos estão
em `docs/research/results/phd-pilot-base-comparison-2026-12-16.md`; não os
interpretar como confirmação das hipóteses nem como avaliação semântica do
corpus provisório.

## Estado do alvo e evidências recolhidas

O alvo Rails `phd-pilot-base` está agora incluído em `bases/phd-pilot-base/` na
branch `codex/sasi-mcp-development`; o commit `2bbbf43` fixa conjuntamente o
harness e o snapshot atual do alvo para futuras replicações. O alvo ainda não
estava rastreado quando as execuções históricas foram registadas e não foi
guardado um hash/revisionamento da árvore do alvo por run; não se pode provar
retrospetivamente que o snapshot atual seja byte a byte o mesmo usado então. O
histórico Git independente anterior do alvo não foi preservado na importação.

Os artefactos sanitizados já recolhidos — resumo JSON dos runs e excertos dos
logs do worker e servidor MCP — estão em
`docs/research/evidence/2026-12-16/`. Os logs mostram processamento MCP e
respostas HTTP 200; o resumo exportado dos modelos regista motor, versão de
corpus, contagem de chamadas e propostas. Não foram guardadas screenshots destas
execuções. Como o sidecar não regista nomes e argumentos individuais das
ferramentas, futuras recolhas devem adicionar logs estruturados por chamada,
com campos sensíveis removidos, além do snapshot/reset do alvo.

O plano vigente do caso demonstrativo está em
[`cmomgen-demonstration-study.md`](cmomgen-demonstration-study.md). O plano
fatorial anterior em [`controlled-evaluation-plan.md`](controlled-evaluation-plan.md)
fica apenas para consulta histórica e não define o próximo protocolo.

## Referências de enquadramento

- Silva, M. C.; Faria, D.; Pesquita, C. (2026). *CMOMgen: Complex Multi-Ontology
  Alignment via Pattern-Guided In-Context Learning*. Journal of Web Semantics,
  100884. Repositório: https://github.com/liseda-lab/CMOMgen.
- Huyen, C. *AI Engineering: Building Applications with Foundation Models*.
  O'Reilly, 2025; usar para contexto, ferramentas, observabilidade e avaliação
  de agentes.
- Iusztin, P.; Labonne, M. Trabalhos sobre engenharia de contexto/agentes:
  fixar as referências bibliográficas exactas seleccionadas no protocolo
  pré-registado, em vez de lhes atribuir uma formulação não verificada.
- Model Context Protocol. Especificação e versão congeladas no manifesto da
  replicação.

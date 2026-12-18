# Plano histórico de avaliação controlada SASI (superado)

> **Arquivo metodológico.** Este plano descreve uma proposta anterior de avaliação controlada e não rege o estudo demonstrativo atual. O protocolo vigente e os resultados observados estão em [cmomgen-demonstration-study.md](cmomgen-demonstration-study.md) e no relatório associado. Este documento e `research/experiments/sasi-controlled-v1/design.json` são preservados para contextualizar a evolução metodológica; as condições e hipóteses abaixo não se aplicam à recolha atual.

**Estado histórico:** a proposta foi desenvolvida para uma avaliação controlada; os gates de validade e os requisitos técnicos abaixo descrevem esse desenho anterior.
**Âmbito:** avaliar a contribuição do alinhamento semântico e do Model Context Protocol (MCP) para a descoberta e disponibilização de APIs geradas no harness.
**Preservação:** os resultados, logs e artefactos do piloto de 16/12/2026 permanecem preservados como registo histórico e não são usados como condição de referência do estudo demonstrativo atual.

## 1. Objetivo e decisão experimental

O piloto demonstrou que o pipeline lexical CMOM-RS do harness podia consultar o sidecar MCP, produzir expressões candidatas e validar o formato do contrato. Não demonstrou que as propostas fossem semanticamente corretas nem que melhorassem a API. O próximo estudo deve estimar separadamente:

1. o efeito do **conteúdo semântico** disponibilizado ao agente;
2. o efeito de o conteúdo ser entregue por **MCP** em vez de texto no contexto;
3. a interação entre conteúdo semântico e canal MCP;
4. o efeito operacional total relativamente ao harness sem contexto adicional.

O estudo controlado começa com `phd-pilot-base`. `phd-pilot-next-js` e `phd-pilot-java-applet` são blocos de replicação posteriores, depois de cada alvo ter um reset, uma interface de avaliação funcional e um ground truth semanticamente anotado. Não se agregam os alvos como se fossem réplicas intercambiáveis.

## 2. Limitações do piloto de 16/12/2026

O relatório e os dados completos estão em [`results/phd-pilot-base-comparison-2026-12-16.md`](results/phd-pilot-base-comparison-2026-12-16.md). As limitações que afetam a interpretação são:

- **Um run por condição, sequência fixa:** não há estimativa de variação entre execuções nem inferência causal.
- **Sem reset do alvo:** não se isolou a condição experimental de efeitos de estado e ordem.
- **Snapshot do alvo sem hash no run:** o alvo foi posteriormente incluído em `bases/phd-pilot-base`; não há prova retrospectiva de que o snapshot atual seja idêntico ao servido no piloto.
- **Corpus v2 contaminado pelo alvo:** conceitos e ações foram derivados dos nomes de modelos/rotas do próprio alvo testado. A cobertura lexical mede compatibilidade com esse vocabulário preparado, não generalização.
- **Sem referência semântica independente:** `ground_truth.semantic_alignments` estava vazio. Precisão/recall/F1 de alinhamento não foram calculados.
- **Validade estrutural confundida facilmente com correção:** `validation.valid` valida forma/referências de evidência, e mantém `semantic_review_required`; não verifica a verdade da relação proposta.
- **Sem ICL no run v2:** o corpus não tinha exemplos compatíveis e `SASI_COMPOSER_MODEL` estava vazio. As 17 propostas `composed_from` são combinações lexicais selecionadas, não composições geradas ou avaliadas pelo LLM.
- **Comparação do canal confundida com mudança de contexto:** o piloto não tinha controle textual equivalente para o conteúdo fornecido por MCP.
- **Métrica de alinhamento simples:** `EvaluationService` compara alinhamentos como chaves de expressão de topo; não implementa avaliação robusta de expressões booleanas aninhadas, equivalência semântica ou correspondência parcial.
- **Validação funcional incompleta para a pergunta:** `GeneratedApiSmoke` já exercita documentação, autenticação e ciclos CRUD, mas ainda não prova cobertura e equivalência de todas as operações, transições e efeitos laterais do ground truth.
- **Evidência técnica parcial:** logs atuais provam pedidos MCP genéricos e HTTP 200, mas não associam cada chamada ao nome, argumentos, resultado e run. A exportação histórica é sanitizada; não inclui screenshot nem gravação de sessão.

As saídas lexicais históricas devem continuar rotuladas como propostas/candidatos. Não as reclassificar como alinhamentos corretos, nem alterar os ficheiros históricos para incorporar anotações posteriores.

## 3. Reprodução da implementação original e adaptação

O [repositório original CMOMgen](https://github.com/liseda-lab/CMOMgen) descreve uma pipeline completa: seleção de classes por combinação lexical e de modelo de linguagem, filtragem de alinhamentos de referência por namespace e cardinalidade, composição final por ICL e avaliação de mapeamentos complexos com métricas baseadas em graph edit distance. O repositório fornece `main.java`, `run_prompts.py`, `evaluate.py` e alinhamentos de referência para três tarefas entre ontologias biomédicas. Isso é diferente do worker SASI, que converte conceitos de `OperationalModel` em consulta lexical adaptada, recupera exemplos por MCP e só tenta ICL se houver exemplos e modelo configurado.

O preflight do upstream está documentado em [`research/reproduction/cmomgen-original/`](../../research/reproduction/cmomgen-original/README.md): revisão `d406ded287b40b3ec110d83d51befb497a49e2eb`, árvore `8b3c3f77527a61becbbeb5fa854d70b8d0cb990f`. No snapshot inspecionado, não foi encontrado ficheiro de licença na raiz nem descritor de build Java; a classe usa `liseda.matcha.*`, e `main.java` referencia `llm_1to1.rdf`, `owl_doc.tsv` e `run_prompts_just-ours.py`, que não estão na árvore. O script de prompts chama `gpt-4o-mini` via API, fixa seed 42 e não explicita temperature. O upstream continua **inspecionado, não reproduzido**. A chamada ao modelo requer dependências/dados em falta e autorização explícita de uso do endpoint pago; o runner ainda não executou o modelo.

Manter duas linhas metodológicas com nomes e relatórios separados:

| Linha | O que executa | O que permite afirmar |
|---|---|---|
| **R — reprodução CMOMgen** | Checkout isolado do repositório upstream num commit fixo; ambiente e dependências originais; tarefas biomédicas, dados de referência, prompts e avaliador originais. Registar fornecedor/identificador de modelo, versão, parâmetros, respostas e custo. | Fidelidade da reprodução aos artefactos e resultados publicados na tarefa original, sob as condições efetivamente repetidas. Não mede geração de APIs nem MCP. |
| **A — adaptação SASI** | Componentes do método traduzidos para conceitos e operações de APIs, corpora de domínio e transporte escolhido (texto/MCP); esquema, prompt e avaliação próprios, explicitamente identificados como adaptação. | Desempenho da adaptação no benchmark Web/API preparado. Não é reprodução do CMOMgen. |

### Protocolo da linha R

1. Arquivar o URL, commit completo e hash da árvore upstream; não seguir `main` durante a recolha.
2. Confirmar dependências, versões Java/Python, endpoints e configuração necessários e se o serviço de modelo ainda está acessível.
3. Verificar a licença do commit upstream antes de copiar, redistribuir ou embutir código/dados. Se não houver licença explícita, executar o clone em ambiente isolado e documentar essa limitação; não vendorizar código.
4. Usar os datasets e alinhamentos de referência originais nas divisões publicadas. Não substituir os resultados esperados por dados do piloto SASI.
5. Reexecutar o avaliador original `evaluate.py` e preservar entradas/saídas permitidas, logs, versão/modelo e métricas. Se a versão do LLM já não estiver disponível, marcar a reprodução como parcial e não alegar réplica exata.
6. Só depois de obter a baseline original, congelar um branch/fork de adaptação. Guardar patches SASI isolados e reportar divergências por etapa: seleção, recuperação de padrões, composição, serialização e avaliação.

Não comparar diretamente uma pontuação graph-edit em ontologias biomédicas com F1 de operações ou smoke tests de APIs. As tarefas e métricas têm unidades diferentes.

## 4. Ground truth semântico independente

### 4.1 Ontologia/catálogo de referência

Construir o catálogo de capacidades de domínio **antes** de expor o alvo aos anotadores ou ao seletor. Usar fontes externas, documentadas e licenciadas apropriadas ao domínio de gestão de associações e eventos, e criar IDs estáveis para entidades, ações, estados, relações e efeitos laterais. Não derivar labels, sinónimos, candidatos, expressões compostas ou exemplos das rotas, classes, nomes de campo, UI ou ground truth do alvo de teste.

O corpus experimental deve ter campos separados para `train/retrieval`, `development` e `test`; registar fonte, licença, versão, data de consulta, transformação e hash. Particionar por família de conceito e workflow para impedir que uma expressão de referência ou o seu padrão estrutural apareça no contexto de um caso de teste equivalente. O conjunto `test` fica inacessível ao worker, servidor MCP, prompts e recuperação.

### 4.2 Anotação

1. Fixar esquema de rótulos e manual com exemplos antes da anotação: `equivalent`, `subsumed_by`, `composed_from` (expressão AND/OR tipada) e `unresolved`; distinguir identidade de conceito, equivalência de operação, subtipo, parâmetro, transição e efeito.
2. Fornecer a cada anotador apenas evidência observável autorizada e a referência de domínio independente. Não mostrar tratamento, saída do modelo, pontuação lexical nem resultado do outro anotador.
3. Dois especialistas anotam cada caso independentemente. Adjudicar divergências por um terceiro ou reunião cega, preservando rótulos originais e decisão final.
4. Reportar acordo antes da adjudicação (Kappa/Cohen para rótulos categóricos; medida de concordância apropriada para expressões estruturais), taxa de desacordo e categorias ambíguas.
5. Versionar e hashear dados brutos anonimizados, regras, adjudicação e export de avaliação. Nunca inserir o ficheiro de teste no caminho da aplicação.

O `bases/phd-pilot-base/docs/ground-truth.md` é documentação de domínio útil para desenhar os casos; não substitui o ground truth semântico cego nem deve ser exposto ao agente como catálogo de candidatos.

## 5. Desenho fatorial: semântica × canal

Congelar as condições e análise antes da recolha confirmatória. O núcleo é um **2 × 2** com fator `S` (conteúdo semântico útil: ausente vs presente) e fator `C` (canal: texto no contexto vs ferramentas/recursos MCP). Acrescentar um baseline sem contexto como referência total:

| Braço | S | C | Conteúdo fornecido |
|---|---|---|---|
| B0 — baseline | ausente | nenhum canal adicional | Harness atual, sem catálogo/recuperação semântica e sem MCP SASI. |
| B1 — placebo texto | placebo neutro | texto | Documentação neutra/tamanho controlado, sem correspondências de domínio. |
| B2 — placebo MCP | placebo neutro | MCP | As mesmas informações neutras, servidas pelas mesmas ferramentas MCP. |
| B3 — semântica texto | catálogo independente | texto | Mesma informação recuperada no B4, serializada para o prompt/contexto. |
| B4 — semântica MCP | catálogo independente | MCP | A mesma informação de B3 obtida pelas tools/resources MCP. |

O factorial é B1–B4. B0 mede o efeito total de qualquer enriquecimento sobre o pipeline habitual. B1/B2 isolam o custo/efeito do canal MCP sem conteúdo semântico útil; B3/B4 comparam canal mantendo o conteúdo útil igual; diferenças semântica–placebo dentro de cada canal estimam o efeito do conteúdo. Pré-definir comparações principais: `B3−B1` e `B4−B2` (conteúdo), `B2−B1` e `B4−B3` (canal) e interação `(B4−B2)−(B3−B1)`. B0 não substitui nenhum dos quatro braços fatoriais.

O placebo deve igualar estrutura, número de itens e orçamento aproximado de tokens/chamadas, sem incluir labels, sinónimos ou combinações que ajudem a resolver o caso. Fazer auditoria manual de que o controlo não codifica respostas. Congelar separadamente tamanho máximo do prompt e número máximo de chamadas MCP.

Em B3 e B4, o payload semântico recuperado, ranking de candidatos e exemplos disponíveis devem ser idênticos; muda apenas o meio de entrega. Se os resultados diferirem, guardar prova de equivalência do payload efetivamente apresentado. A descoberta browser/OperationalModel, modelo, prompt-base, temperatura, limites e credenciais devem ser iguais entre braços.

**Pré-condição crítica (resolvida no código, verificação pendente):** a implementação aprovada adiciona um caminho opcional em `consumer.py` que recupera contexto antes de `infer_model`, entrega propostas como hipóteses não autoritativas no prompt e mantém o default `off`. Texto e MCP chamam as mesmas funções de recuperação e usam um ficheiro read-only configurável; a configuração de braço é validada e o corpus histórico do piloto é rejeitado nos braços controlados. A prova de que os braços produzem payload idêntico e afetam corretamente a API gerada continua pendente de verificação end-to-end com corpus independente e alvo resetado. Até essa verificação, não alegar efeito semântico sobre geração da API.

## 6. ICL guiado por exemplos

Adicionar uma comparação pré-especificada ao estudo (subestudo ou fator adicional após validar o 2×2): seleção lexical/candidatos **sem composição por LLM** versus candidatos mais exemplos filtrados por padrão e composição ICL. No braço ICL:

- usar apenas exemplos de recuperação do conjunto de treino, filtrados por namespace e cardinalidade segundo o método; cada exemplo e família deve ter ID e partição;
- separar, em ablação, `seleção CMOM-RS` de `seleção + exemplos + ICL`; não classificar uma combinação lexical como saída ICL;
- congelar identificador de fornecedor/modelo e versão, prompt/system template, parâmetros, seed, número de exemplos, tokens, parser e política de fallback;
- registar hash do prompt completo sanitizado, IDs dos exemplos recuperados, resposta estruturada/redigida, tokens/custo/latência e erro de parsing/validação;
- usar o mesmo modelo de composição nos braços texto e MCP. O canal só muda a recuperação/contextualização MCP vs texto, não o modelo gerador;
- testar JSON inválido, IDs fora do conjunto selecionado, expressões inválidas, timeout e fallback. Fallback é um resultado contabilizado, nunca substituído silenciosamente.

O modelo só pode usar IDs dos candidatos recuperados; o validador estrutural atual mantém-se como gate técnico, mas a avaliação cega do ground truth decide correção. Incluir controle sem exemplos para estimar se ICL contribui além da seleção.

## 7. Reset, randomização e repetição

### Reset por execução

Implementar um reset idempotente e verificável para o alvo, com seed fixo e estado inicial conhecido. Para Rails, a documentação de `phd-pilot-base` descreve seeds idempotentes que recriam o conjunto; o fluxo proposto é criar um projeto Compose isolado por execução, apagar apenas o volume desse projeto, subir serviços, executar `db:prepare` e `db:seed`, e conferir um manifesto de contagens/hash do estado inicial. Não usar `docker compose down -v` no projeto raiz do harness. Não partilhar uma instância alvo mutável entre runs. O reset deve ainda reverter efeitos posteriores de smoke tests; preferir destruir o projeto/volume experimental inteiro no fim de cada run.

Para cada execução: reset alvo → health checks → verificar versão/hash de estado → criar DiscoveryRun novo → correr descoberta/alinhamento → gerar OpenAPI/API → validar → exportar → desligar/destruir somente o projeto efémero do alvo. Se reset ou hash falhar, não iniciar o run; marcar a unidade bloqueada com causa.

### Blocos, ordem e tamanho amostral

- Bloco por combinação de alvo, snapshot, workflow/família de tarefa e configuração/modelo.
- Em cada bloco, aleatorizar a ordem B0–B4 (e braços ICL quando previstos), usando uma lista de randomização gerada antes e um seed da experiência registado.
- Cada unidade experimental recebe um alvo limpo independente e um novo `discovery_run_id`; não reavaliar o último run como substituto de uma execução.
- Fazer piloto de dimensão suficiente para estimar variância e taxa de falha, separado da amostra confirmatória. Definir efeito mínimo relevante, alpha, potência, endpoint primário e número final por célula através de análise de potência; não promover automaticamente as dez execuções sugeridas no protocolo antigo a amostra confirmatória.
- Congelar/expor modelo e serviço. Se o fornecedor não garantir determinismo, fixar temperatura e seed quando suportado, repetir chamadas e registar identificadores de resposta e data; tratar deriva de modelo como fator/bloco ou limitação.
- Analisar por intenção de executar: incluir falhas, bloqueios, `unresolved` e fallbacks na condição atribuída. Pré-definir exclusões técnicas antes de consultar as métricas.

## 8. Proveniência e manifesto por run

Criar manifesto imutável `experiment-run.v1.json` com, no mínimo:

| Categoria | Campos requeridos |
|---|---|
| Identidade | experiment ID, braço, bloco, run ID, instante UTC, ordem randomizada, seed global e seed de aplicação/LLM. |
| Código | commit completo do harness, árvore de `bases/<target>` (`git rev-parse HEAD:bases/<target>` ou SHA-256 recursivo), estado dirty, commit upstream CMOMgen na linha R, hash de patches. |
| Ambiente | digest real de cada imagem/container, Compose/config versionada, OS/arquitetura, Python/Ruby/Java/Node, dependências/lockfiles, browser e versão, MCP SDK/protocolo. |
| Modelo | fornecedor, modelo e revisão/endpoint, temperatura, top-p, max tokens, seed, prompt-template hash, resposta ID, parâmetros de chamada. Nunca chaves/tokens secretos. |
| Dados | target snapshot/reset ID e seed, corpus version/hash/licença/partição, ground-truth version/hash, exemplos recuperados, hash de schemas e tool descriptions. |
| Saídas | hash do OperationalModel, alinhamentos propostos, OpenAPI, manifest/runtime, logs redigidos, relatório de avaliação e smoke test. |
| Execução | duração por fase, chamadas MCP e nomes de ferramentas, status/resultados, tokens/custo, browser actions, falhas, fallback, violações e notas. |

Hash em SHA-256 para os bytes efetivamente consumidos e exportados; guardar conteúdo e hash. Um hash não substitui o dado/licença necessário à reprodução. Excluir cookies, passwords, chaves, e-mails pessoais, tokens, payloads sensíveis e screenshots com informação identificável; falhas de sanitização bloqueiam a publicação do bundle.

## 9. Avaliação semântica e funcional

### Alinhamento

Estender o esquema atual para expressões recursivas tipadas e avaliar contra referência independente. Métricas: exact match estrutural normalizado, precision/recall/F1 de elementos e relações, graph-edit/partial credit adequado a correspondências complexas, cobertura, `unresolved`, falso positivo, validade e proveniência. Reportar score exato e parcial separadamente. Não converter score lexical/confidence do seletor em probabilidade calibrada sem estudo de calibração. A métrica deve considerar `equivalent`, `subsumed_by`, `composed_from` e abstenção.

O relatório atual só define uma chave simples de topo; desenhar testes de equivalência sintática de expressões comutativas e de expressões aninhadas, sem avaliar a implementação final contra os dados de teste. Validar o avaliador com exemplos artificiais conhecidos antes de pontuar os runs.

### API gerada e publicada

Reutilizar a avaliação Rails e `GeneratedApiSmoke`, ampliando critérios e criando snapshots/reset por run. Cada API gerada deve passar:

1. validação OpenAPI 3.1 e comparação de operações/parameters/schema com ground truth;
2. smoke HTTP com documentação/health, auth obrigatória e rejeição de acesso não autenticado;
3. casos positivos e negativos para cada operação amostrada, comparação do estado/resultado contra comportamento UI autorizado e tratamento de erros;
4. transições pré/pós para workflows como suspender/reativar/cancelar, e efeitos laterais simulados (por exemplo, logs de notificação), sem serviços externos;
5. contrato de resposta, requiredness, paginação e tipos; nenhuma operação fora do alvo/autorização;
6. cleanup e verificação do estado inicial após testes, ou descarte do alvo efémero.

Reportar validade de contrato, proporção de operações executáveis e fidelidade de resultado separadamente do F1 de descoberta e do score semântico. Manter a API gerada, cliente, contexto MCP e agente sem acesso direto ao ground truth.

## 10. Implementação incremental a aprovar

| Fase | Trabalho | Reutilização | Critério de aceitação antes da fase seguinte |
|---|---|---|---|
| 0. Congelar protocolo | Registrar RQs, endpoints primários, braços, exclusões, corpus/target sources, amostra e análise. Congelar relatório histórico. | `docs/research/results/...`, `docs/experiment-protocol.md`. | Protocolo versionado/hash antes de gerar dados confirmatórios; ids do piloto marcados como exploratórios. |
| 1. Reprodução upstream | Fixar commit/ambiente/licença CMOMgen; runner separado para tarefas e avaliador originais. | Repositório upstream isolado; artefactos e checksums. | Pipeline original executa ou limitações de reprodutibilidade documentadas; zero alteração silenciosa nos scripts upstream. |
| 2. Benchmark independente | Esquema de domínio, fontes licenciadas, partições, dois anotadores e adjudicação cega. | `bases/phd-pilot-base/docs/ground-truth.md` como referência de escopo, não como rótulo do agente. | Hash do test set e relatório de acordo guardados fora do container do agente; auditoria de leakage aprovada. |
| 3. Reset e manifesto | Implementar reset isolado, preflight, coleta de versões/hashes e export por run. | Compose dos alvos, Rails DiscoveryRun, PostgreSQL/Redpanda. | Duas repetições do mesmo braço começam com estado e manifests equivalentes; reset idempotente; failure não prossegue. |
| 4. Condições fatoriais | Implementar camada comum de contexto texto/MCP, placebo e condições B0–B4 com payload equivalente. | `semantic_alignment/engine.py`, MCP sidecar, JSON corpus read-only, config `.env`. | Teste de paridade de conteúdo texto/MCP, isolamento de placebo, tool logs com run ID, confirmação de `off` sem mudança no output anterior. |
| 5. ICL CMOMgen-inspired | Importar exemplos filtrados e composer configurável; manter seleção e composição distintas; capturar prompt/result IDs. | `retrieve_reference_patterns`, `SASI_COMPOSER_MODEL`, contrato de alinhamento. | Casos de composição controlados, parser/fallback determinísticos em mock, chamada real fixada e auditável, nenhuma referência de teste no prompt. |
| 6. Avaliador e API smoke | GT específico por alvo/versão; evaluator de expressões; teste funcional por operação e workflow. | `EvaluationService`, `harness:compare_runs`, `GeneratedApiSmoke`, gateway API. | Avaliador passa suite sintética; executa e valida ponta a ponta; discrimina inválido, semanticamente errado e correto. |
| 7. Piloto operacional | Aleatorização, runs independentes, observabilidade e export com amostra de treino. | Rails/Kafka, logs de worker/MCP, reports existentes. | Sem contaminação, drift de versão, segredo exportado ou reset parcial; custo/variância permite dimensionar o estudo final. |
| 8. Confirmatório | Amostra calculada, análise pareada/fatorial predefinida e relatório por alvo. | Todos os componentes anteriores. | Dados selados, script de agregação reproduz resultados a partir dos pacotes de run e inclui falhas. |

### Alterações de software previstas e estado

- esquema e serviço Rails para ground truth versionado **por target**, em vez de um único `platform/config/ground_truth.json` global;
- comando reset/isolation target Compose; falhar de modo seguro em caso de URL/slug/volume fora do namespace experimental;
- orquestrador batch que recebe manifesto, gera ordem aleatória, cria run único, espera estado terminal, executa avaliação e exporta, sem reusar `latest_discovery_run`;
- schema e diretório de contexto com payload text/MCP paritário, placebo versionado e splits sem leakage;
- logs estruturados por tool-call (tool, hash de args/results, status, duração, run ID; redigidos), em vez de apenas `CallToolRequest` (**implementado parcialmente**; chamadas locais e MCP guardam hashes e duração);
- captura/associação do output do composer e parâmetros fixos, erros e fallback (**implementado parcialmente**; seed, hash do prompt e IDs de exemplos são guardados nas propostas; chamadas/falhas reais ainda sem verificação);
- comparação semântica recursiva alinhada ao tipo de expressão, mais export CSV/JSON e checksums;
- expansão de smoke/contract tests de API e cleanup por execução;
- relatório de lote com diferenças, intervalos de confiança, falhas e métricas por alvo/bloco.

### Estado da implementação após aprovação

- Protocolo e condições B0–B4 registados em `research/experiments/sasi-controlled-v1/design.json`; recolha confirmatória permanece desligada.
- Esquemas iniciais de manifesto por run, corpus de domínio independente e anotação cega em `research/experiments/sasi-controlled-v1/`; não há ainda um corpus de teste real nem rótulos inventados.
- Preflight upstream em `research/reproduction/cmomgen-original/preflight.json`; commit/tree conferidos. A reprodução original não executou por falta de build/dependências/datasets listados, e a raiz do upstream não mostra licença explícita.
- Ferramentas de randomização, reset isolado e teardown preparadas em `scripts/research/`. A criação/destruição de alvos não foi executada nesta implementação, para não remover volumes/dados de ambientes atualmente ativos.
- Schedule helper e manifesto ainda não foram usados para criar uma amostra confirmatória; análise de potência e agreement de anotadores estão pendentes.
- O contexto semântico passou a ser entregue a `infer_model` antes da síntese quando `SASI_SEMANTIC_CONTEXT_MODE=text|mcp`; `off` preserva o fluxo anterior. A seleção e recuperação de exemplos usa as mesmas funções em ambos os canais. Isto implementa o caminho causal no prompt, mas ainda não demonstra efeito funcional.
- `SASI_EXPERIMENT_ARM` verifica a relação B0–B4/ICL com o modo configurado. Braços tratados exigem corpus com `experiment_id=sasi-controlled-v1`, `declared_independent=true` e split permitido; B3/B4 só expõem exemplos `train`. O corpus v2 histórico falha este gate.
- Docker Compose monta o mesmo corpus read-only para worker e sidecar via `SASI_ALIGNMENT_CORPUS_FILE`; registos de recuperação incluem hashes de argumentos/resultados, duração, contagem de chamadas e SHA-256 do corpus. ICL tem seed e hash do prompt registados; falhas de composição são marcadas nas propostas e agregadas.
- O corpus independente, placebo auditado, ground truth cego, acordo entre anotadores, tamanho amostral/potência, verificação da paridade de conteúdo, validação funcional e reprodução upstream continuam pendentes. Portanto, `confirmatory_collection_enabled` permanece `false`.
- Scripts de reset/teardown e randomização foram preparados, não executados. Não houve chamadas a LLM, recolha de resultados novos nem reinício de containers nesta implementação.

### Configuração técnica dos braços (após aprovação dos dados e gates)

O worker recebe `SASI_EXPERIMENT_ARM`, `SASI_SEMANTIC_CONTEXT_MODE`, `SASI_ALIGNMENT_MODE=off`, `SASI_ALIGNMENT_CORPUS_FILE` e `SASI_SEED` pelo ambiente/ficheiro `.env` local. B3 usa `text`; B4 usa `mcp` e requer o profile `sasi`. B1/B2 usam corpus `neutral_placebo`; B3/B4 usam corpus independente elegível. B3-ICL/B4-ICL exigem adicionalmente `SASI_COMPOSER_MODEL`; todos os outros braços controlados exigem esse valor vazio. O worker recusa combinações inválidas e corpora sem os metadados experimentais esperados.

Exemplo de configuração (não executar recolha ainda):

```dotenv
SASI_EXPERIMENT_ARM=B4
SASI_SEMANTIC_CONTEXT_MODE=mcp
SASI_ALIGNMENT_MODE=off
SASI_ALIGNMENT_CORPUS_FILE=./research/experiments/sasi-controlled-v1/corpus-train.json
SASI_SEED=42
SASI_COMPOSER_MODEL=
```

Depois de os gates estarem aprovados, B4 requer iniciar `agent-worker` e `semantic-mcp` com `docker compose --profile sasi up --build -d agent-worker semantic-mcp`. B3 usa a mesma configuração de corpus/modelo com `SASI_EXPERIMENT_ARM=B3` e `SASI_SEMANTIC_CONTEXT_MODE=text`, sem iniciar o sidecar. Estes comandos não foram executados; o caminho ainda não foi validado fim a fim.

## 11. Análise e relatório

Primário: F1 semântico exato ou métrica parcial pré-escolhida sobre o test set adjudicado (escolher uma como primária e limitar secundárias). Secundários: fidelidade de operações/parâmetros/transições, API funcional, execução end-to-end, cobertura/abstenção, falhas, duração, chamadas/tokens/custo e conformidade de autorização. Reportar por célula, alvo e workflow; diferenças fatoriais e interação com intervalos de confiança. Usar testes pareados/permutação ou modelo misto coerente com blocos; controlar comparações múltiplas. Publicar runs falhados e condições negativas.

O estudo deve declarar como falha qualquer evento de acesso a host não autorizado ou mutação externa; a contagem permitida é zero. Não misturar resultados exploratórios do piloto com dados confirmatórios nem apresentar a métrica de protocolo MCP como qualidade semântica.

## 12. Artefactos de saída e preservação

Por run: manifesto, estado inicial, modelo operacional, alinhamentos, OpenAPI/runtime, evaluation JSON, smoke/contract results, logs estruturados sanitizados e hashes. Por lote: protocolo, randomização, versões/licenças, split manifest, anotação/acordo, script/notebook de análise e agregado CSV/JSON. Screenshots são opcionais, só de estados sintéticos sem credenciais/dados pessoais e com referência ao run ID; não substituem logs nem saídas estruturadas.

Manter `docs/research/results/phd-pilot-base-comparison-2026-12-16.md` e `docs/research/evidence/2026-12-16/` intactos. Novas execuções ficam em diretórios com ID de experiência e timestamp próprios; correções de interpretação são acrescentadas como errata versionada, sem reescrever os números históricos.

## 13. Fonte metodológica externa

- Silva, Faria e Pesquita, CMOMgen (2026), [repositório upstream](https://github.com/liseda-lab/CMOMgen): código `main.java`, `run_prompts.py`, `evaluate.py`, tarefas de ontologias biomédicas, seleção lexical+LM, recuperação de padrões e composição ICL.
- Harness, documentação do alvo e corpus são versões do próprio experimento; não são fonte de validação independente para a adaptação.

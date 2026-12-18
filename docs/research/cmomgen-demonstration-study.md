# Estudo demonstrativo: aplicação de conceitos do CMOMgen no SASI

**Tese:** *Autonomous API Generation from Authorized Web Systems Using AI-Driven Agents* — Doutoramento em Engenharia Informática e de Computadores, Instituto Superior Técnico.

## 1. Objetivo e limites das afirmações

O relatório documenta a aplicação adaptada de conceitos metodológicos do CMOMgen/CMOM-RS ao fluxo de geração autónoma de APIs do `phd-discovery-harness`, com contexto semântico disponibilizado por MCP. Os conceitos foram operacionalizados para entidades e operações observadas em sistemas Web/API. Esta implementação não constitui reprodução integral do repositório upstream nem incorpora código original do CMOMgen.

O estudo é um **caso demonstrativo descritivo**. Não fará comparação antes/depois, ablação causal, nem teste de superioridade contra uma condição sem ontologia. O relatório mostrará o que foi ligado ao sistema, como o fluxo opera e que vantagens são sustentadas pelos artefactos observados. Não atribuirá à ontologia melhorias causais que este desenho não mede.

## 2. Perguntas orientadoras

1. Como o vocabulário semântico independente, a seleção de candidatos, a recuperação de padrões e a composição guiada por exemplos são aplicados ao modelo operacional do alvo?
2. Como MCP torna esse contexto recuperável e auditável dentro do fluxo do agente?
3. Que capacidades do projeto a aplicação demonstra, e que limites ou custos são visíveis nos runs e artefactos?

## 3. Alvo, corpus e referência

- Usar `phd-pilot-base` como caso demonstrativo, em ambiente autorizado e com estado inicial registado por reset.
- Criar um corpus de domínio independente das rotas, modelos, campos, UI e documentação específica do alvo. Cada fonte deve ter citação, licença, versão/data e hash. O schema está em `research/studies/sasi-cmomgen-demonstration-v1/domain-corpus.schema.json`.
- A W3C Organization Ontology (ORG) foi aprovada pelo investigador como fonte do vocabulário em 18/12/2026. O extracto, commit upstream, blob e proveniência estão em `research/studies/sasi-cmomgen-demonstration-v1/sources/`. Os dez rótulos são termos publicados na ontologia; são candidatos lexicais, não correspondências semânticas aprovadas.
- A fonte e os termos ORG foram aprovados pelo investigador. O commit upstream e o blob estão registados em `sources/README.md`; o SHA-256 local do extracto e do JSON final deve ser verificado antes de cada run. O hash do extracto curado não substitui o identificador do blob upstream.
- O corpus de treino inicial só cobre vocabulário. Os exemplos Schema.org↔ORG estão num ficheiro de revisão separado. Schema.org v30.1 (CC BY-SA 3.0) e ORG (PDDL 1.0) são citados e fixados; os crosswalks ficam fora do contexto ICL até aprovação semântica explícita. Não criar composição 1:n artificialmente nem escrever exemplos a partir do ground truth do alvo.
- Manter o corpus de recuperação separado do conjunto de referência para revisão. O agente recebe apenas vocabulário e exemplos aprovados para demonstração; a referência de revisão não é montada no worker nem no MCP.
- Selecionar workflows de forma **intencional**, para cobrir diferentes tipos de conceito e expressão (por exemplo, entidade, ação, estado, relação, transição e composição 1:n). A seleção demonstra capacidades; não representa uma amostra estatística do universo de aplicações.
- Fazer revisão semântica humana das propostas e revisão funcional da API contra comportamento autorizado do alvo. Registar desacordos e casos `unresolved`; não converter validação estrutural em prova de correção semântica.

O catálogo e os rótulos de referência têm papéis distintos. O catálogo independente oferece conceitos e padrões ao método; a referência de revisão ajuda especialistas a julgar as propostas e permanece fora do caminho de inferência.

## 4. Protocolo demonstrativo

1. Fixar commits do harness e do alvo, digest das imagens, modelo e parâmetros, versão/hash do corpus, configuração MCP, seed quando suportada e configuração do browser.
2. Criar um projeto Compose experimental isolado com `scripts/research/reset_sasi_demo_target.sh`; o alvo já ativo em 3000/5432 não é reiniciado nem partilha a base de dados do run. O fingerprint remove timestamps e `User.password_digest` (salt BCrypt não determinístico), mantendo contagens e hashes dos restantes atributos de seed.
3. Executar a descoberta com `SASI_SEMANTIC_CONTEXT_MODE=mcp`, corpus independente montado read-only e, quando a composição ICL fizer parte da demonstração, modelo e parâmetros de composição registados. A condição textual pode ser usada apenas para depuração/paridade interna; não será tratada como braço de comparação no relatório.
4. Guardar por run o OperationalModel, propostas de alinhamento, IDs de candidatos/exemplos, referências de evidência, hashes e logs sanitizados de tool-calls, OpenAPI/runtime manifest e resultados de validação.
5. Rever as propostas com um especialista, classificando a relação e a evidência como aceitável, incorreta, incompleta ou `unresolved`. Documentar casos representativos e divergências sem ocultar resultados negativos.
6. Validar a API gerada com checks de contrato OpenAPI e workflows funcionais autorizados. Reportar os resultados dessa validação como propriedades observadas da demonstração, sem afirmar que são melhores que uma API sem ontologia.

Configuração local prevista para o run demonstrativo:

```dotenv
SASI_SEMANTIC_CONTEXT_MODE=mcp
SASI_ALIGNMENT_MODE=off
SASI_ALIGNMENT_CORPUS_FILE=./research/studies/sasi-cmomgen-demonstration-v1/corpus-train.json
SASI_COMPOSER_MODEL=
```

O sidecar e worker podem ser iniciados com `docker compose --profile sasi up --build -d agent-worker semantic-mcp`. Subir os serviços não cria um run; a solicitação de descoberta posterior pode chamar o modelo configurado e gerar custos. Este fluxo ainda requer o corpus demonstrativo e a validação dos gates antes do uso.

Não há necessidade de cálculo de potência nem de aleatorização de condições para este objetivo descritivo. Número e escolha dos workflows devem ser justificados por cobertura de capacidades e limites práticos, sem os chamar de amostra representativa. Runs repetidos podem ser usados para verificar reprodutibilidade operacional; não serão usados como comparação antes/depois.

## 5. Benefícios a demonstrar e evidência correspondente

| Benefício potencial | Evidência aceitável no caso | Limite da afirmação |
|---|---|---|
| Expressar correspondências complexas | Exemplo revisado de composição 1:n, árvore da expressão e IDs dos conceitos recuperados | Demonstra expressividade no caso selecionado; não prova melhoria média de precisão |
| Tornar decisões rastreáveis | Relação proposta ligada a IDs de evidência, versão/hash do corpus, chamadas MCP e motivo de revisão | Demonstra rastreabilidade do pipeline; não garante que cada proposta esteja correta |
| Reutilizar conhecimento de domínio | Corpus externo versionado/licenciado e recuperado pelo sidecar MCP | Demonstra separação arquitetural e reutilização possível; generalização exige casos adicionais |
| Integrar contexto semântico à geração | Hash do contexto, registo da inferência e artefactos gerados no run | Demonstra que o caminho foi acionado; sem condição contrafactual, não quantifica seu efeito |
| Validar APIs geradas | OpenAPI e resultados dos workflows autorizados | Demonstra validade/desempenho observado da API neste alvo e configuração |

Usar formulações como “o sistema permitiu representar”, “o run registou” e “a revisão identificou”. Evitar “melhorou”, “aumentou” ou “reduziu” quando a frase implicar um contrafactual não observado.

## 6. Proveniência, privacidade e relatório

Cada demonstração deve ter ID e manifesto com código, alvo, configuração, modelo, corpus, seed, tool-calls, hashes dos outputs, revisão humana, API validation e falhas. Sanitizar logs e screenshots; remover credenciais, cookies, dados pessoais e payloads sensíveis.

Os números e evidências do piloto de 16/12/2026 continuam históricos. Podem contextualizar a motivação e explicar limitações, mas não devem ser usados como “antes” de uma medição “depois”.

Estrutura editorial proposta para um relatório de até 10 páginas: introdução e problema; enquadramento de CMOMgen e MCP; arquitetura e adaptação; protocolo do caso demonstrativo; resultados e evidências; benefícios observados; limitações e ameaças à validade; conclusão. A paginação e a formatação devem ser conferidas com o template de publicação selecionado.

## 7. Estado da execução e próximos passos

O run demonstrativo `20261218-run09` foi concluído em 18/12/2026. A configuração MCP efetiva foi verificada dentro do worker antes da execução. O resultado, manifesto, propostas lexicais e checks funcionais estão em [cmomgen-mcp-demonstration-phd-pilot-base-2026-12-18.md](results/cmomgen-mcp-demonstration-phd-pilot-base-2026-12-18.md) e no diretório versionado `research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/`.

Foram preservadas tentativas falhadas/de configuração em `run05`–`run08`; não entram como resultados do tratamento. O run válido registou 23 propostas, das quais 21 `unresolved` e duas candidatas lexicais sem revisão semântica. Nenhuma foi declarada correspondência correta. Não foi usado ICL.

Próximos passos:

1. Fazer revisão semântica humana das 23 propostas, em particular das duas candidatas lexicais, e guardar decisões/evidências.
2. Rever os três crosswalks candidatos em `sources/schema-org-icl-examples-review.json`; apenas exemplos aceites podem entrar em treino ICL.
3. Expandir validação funcional das oito operações geradas e workflows autorizados; o run atual exercitou apenas docs/OpenAPI, autenticação e uma operação GET de leitura.
4. Repetir com reset e configurações fixas para caracterizar reprodutibilidade operacional; não transformar repetição em comparação antes/depois.

O desenho fatorial anterior foi preservado como histórico em `docs/research/controlled-evaluation-plan.md` e `research/experiments/sasi-controlled-v1/`; não governa este estudo.

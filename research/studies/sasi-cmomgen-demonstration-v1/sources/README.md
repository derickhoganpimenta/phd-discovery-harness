# Fontes do corpus demonstrativo

Estado: **fonte aprovada pelo investigador; corpus congelado para o primeiro run sem ICL**.

## W3C Organization Ontology (ORG)

- Especificação: <https://www.w3.org/TR/vocab-org/>
- Fonte imutável: <https://github.com/w3c/ns/blob/4f7d7b4d497886a6209d31edc6f4869a5d0f1779/org.ttl>
- Commit upstream fixado em 2026-12-18: `4f7d7b4d497886a6209d31edc6f4869a5d0f1779`.
- Git blob SHA-1 upstream para `org.ttl`: `5677c010475a7754803c4da6bd3f021984b8b15d`.
- Namespace: `http://www.w3.org/ns/org#`.
- Termos no extracto `org-term-extract.ttl`: `Organization`, `Membership`,
  `Role`, `memberOf`, `hasMember`, `member`, `organization`, `role`,
  `hasMembership`, `reportsTo`.
- Licença declarada no vocabulário: Open Data Commons Public Domain Dedication
  and Licence (PDDL) 1.0: <http://www.opendatacommons.org/licenses/pddl/1.0/>.
- Atribuição: W3C Organization Ontology, Dave Reynolds et al.; manter ligação
  para especificação, commit e licença.
- Consulta: 2026-12-18. O investigador aprovou a fonte e os dez termos nessa
  data.

`org-term-extract.ttl` é uma transcrição curada, não uma cópia da distribuição
upstream. SHA-256 do extracto local:
`195c30e4c9792fb3c2a6074756f596270a78a04b97b2fbbdf8851146cf6f140d`.
Este hash não é o hash upstream. O commit e o blob SHA-1 ficam registados
separadamente para auditoria.

Não foram usados nomes de modelos, rotas, campos, interface ou documentação de
`phd-pilot-base` para escolher a fonte nem os termos. A coincidência lexical
não constitui correspondência semântica. O ground truth do alvo permanece fora
do worker e do MCP.

## Exemplos ICL em revisão

`schema-org-icl-examples-review.json` reúne crosswalks candidatos a partir de
Schema.org e ORG. Schema.org publica o vocabulário sob CC BY-SA 3.0; conservar
atribuição e avaliar os termos de redistribuição antes de incorporar conteúdo
derivado: <https://schema.org/docs/terms.html>. Estes exemplos não entram no
corpus de treino até revisão semântica explícita. Não há ainda padrão 1:n
aprovado; não criar composições artificiais para preencher essa lacuna.

Os termos de Schema.org estão fixados na release 30.1, publicada em
2026-09-16, com extracto local em `schema-org-v30.1-term-extract.json` e
SHA-256 `70802b333cf1698bd9146d239995b16b37ef0ea4bdf94cde64873d25f0e2aa04`.

## Limite da primeira execução

O corpus inicial contém vocabulário sem padrões ICL. Permite demonstrar
recuperação de termos e integração MCP; não permite alegar benefício de
composição guiada por exemplos. Cada candidato recuperado requer revisão; o
resultado `unresolved` continua válido.

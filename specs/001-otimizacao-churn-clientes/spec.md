# Feature Specification: Aula de Otimização – Classificação de Clientes (Novo, Recorrente, Perdido)

**Feature Branch**: `001-otimizacao-churn-clientes`

**Created**: 2026-11-30

**Status**: Draft

**Input**: User description: "Roteiro e material para vídeo de YouTube sobre um case real de otimização
de consulta: classificar clientes em novos, recorrentes e perdidos a partir de notas fiscais (nf) e
devoluções (nf_dev) com ~50 milhões de registros. Entregar stack, ambiente com dados, consulta lenta
(view), versão otimizada (procedures + tabela intermediária cliente×mês), desenho Excalidraw passo a
passo e roteiro no estilo de fala do autor."

**Revisão 2026-11-30**: sem atualização incremental (sem modo diário e sem reprocessamento por
intervalo de meses: tudo é recriado por completo) e sem view: o "antes" é uma consulta SQL pura,
executada diretamente pelo autor.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ambiente com dados massivos pronto para a aula (Priority: P1)

O autor do vídeo sobe o ambiente com um único comando e obtém uma base comercial fictícia com
cerca de 50 milhões de itens de nota fiscal, devoluções, clientes e produtos, cobrindo 36 meses.

**Why this priority**: Sem o volume de dados não existe o problema de performance a demonstrar.

**Independent Test**: Subir o ambiente do zero, executar a carga inicial e contar os registros.

**Acceptance Scenarios**:

1. **Given** uma máquina com Docker, **When** o autor executa o comando de subida e a carga
   inicial, **Then** a base contém ~50 milhões de itens de nota (±10%) e devoluções (~5%).
2. **Given** a mesma semente, **When** a carga é refeita, **Then** os totais são idênticos.

---

### User Story 2 - Consulta original lenta (SQL puro) (Priority: P1)

O autor abre um arquivo com a consulta "como era antes" (sem view, sem procedure), ajusta o mês de
análise em uma única linha e executa: as regras de classificação aplicadas direto sobre o nível
mais detalhado (itens de nota e devoluções), medindo o tempo.

**Why this priority**: É o "antes" do case; o vídeo depende do contraste.

**Independent Test**: Definir o mês de análise, executar a consulta lenta e registrar o tempo.

**Acceptance Scenarios**:

1. **Given** a base carregada e um mês de análise definido, **When** a consulta lenta é
   executada, **Then** retorna uma classificação por cliente e o tempo fica registrado.

---

### User Story 3 - Versão otimizada com tabela intermediária (Priority: P1)

O autor executa as rotinas otimizadas: (1) consolidar o faturamento líquido por cliente e mês em
uma tabela intermediária; (2) aplicar as mesmas regras sobre essa tabela e gravar o resultado.

**Why this priority**: É o "depois" do case e o principal ensinamento.

**Independent Test**: Executar as duas rotinas para um mês, comparar com a consulta lenta.

**Acceptance Scenarios**:

1. **Given** a base carregada, **When** a consolidação é executada, **Then** a tabela é recriada
   por completo com uma linha por cliente e mês (faturado, devolvido e líquido).
2. **Given** a consolidação pronta, **When** a classificação é executada para o mês de análise,
   **Then** o resultado é idêntico ao da consulta lenta (0 diferenças).
3. **Given** os dois tempos medidos, **When** o benchmark termina, **Then** o relatório mostra o
   tempo de cada abordagem e o ganho (vezes mais rápido).

---

### User Story 4 - Material da aula: desenho e roteiro (Priority: P2)

O autor abre um desenho Excalidraw com o passo a passo (o que é cada tipo de cliente, ferramentas,
processo antes × depois) e um roteiro de gravação no seu estilo de fala.

**Why this priority**: Material de apoio da gravação; depende das partes técnicas para ter números.

**Independent Test**: Abrir o `.excalidraw` em excalidraw.com e ler o roteiro do início ao fim.

**Acceptance Scenarios**:

1. **Given** o arquivo de desenho, **When** aberto no Excalidraw, **Then** mostra os passos
   numerados, as definições dos 3 tipos de cliente, a stack e o fluxo antes/depois.
2. **Given** o roteiro, **When** lido, **Then** começa no estilo "Fala galera…", segue os mesmos
   passos numerados do desenho e dos scripts, e indica os comandos a mostrar na tela.

### Edge Cases

- Cliente com devolução maior que o faturado no mês: líquido ≤ 0 ⇒ não conta como mês com compra.
- Devolução de nota emitida em mês anterior: a devolução conta no mês da data de devolução.
- Mês de análise sem 15 meses de histórico anterior: classificação usa o histórico disponível.
- Cliente sem nenhuma compra nos períodos avaliados: não aparece no resultado.
- Execução repetida das rotinas: a consolidação é recriada e a classificação do mês substituída.

## Requirements *(mandatory)*

### Functional Requirements

**Regras de negócio** (mês de análise = M; "comprou no mês" = faturamento líquido do cliente no
mês > 0, onde líquido = notas emitidas − devoluções do mês):

- **FR-001**: Trimestre de análise (TA) = meses M-2 a M; trimestre anterior (TP) = meses M-5 a M-3.
- **FR-002**: **PERDIDO** – comprou no TP e não comprou no TA.
- **FR-003**: **NOVO** – comprou no TA, não comprou no TP e não comprou nos 12 meses anteriores ao
  início do TA (cliente "do ano" sem histórico anterior).
- **FR-004**: **RECORRENTE** – comprou no TA e no TP e, na janela de 12 meses terminada em M,
  possui uma sequência de pelo menos 10 meses consecutivos com compra.
- **FR-005**: **REATIVADO** – comprou no TA, não comprou no TP, mas comprou em algum dos 12 meses
  anteriores ao TA. **ATIVO** – comprou no TA e no TP sem atingir a regra de recorrência.
  (Categorias complementares para que todo cliente com compra no TA ou TP tenha classificação.)

**Ambiente e dados**:

- **FR-006**: Ambiente MUST subir com um comando e conter banco de dados e simulador de dados.
- **FR-007**: Simulador MUST gerar carga inicial de volume configurável (padrão ~50 milhões de
  itens de nota em 36 meses) com perfis de clientes que produzam os cinco tipos de classificação.
- **FR-008**: O projeto MUST NOT ter atualização incremental: a base é gerada em carga completa e
  a tabela intermediária é sempre recriada inteira.
- **FR-009**: Geração MUST ser determinística a partir de uma semente.

**Consultas**:

- **FR-010**: MUST existir uma consulta "original" em SQL puro (arquivo executável diretamente, sem
  view) que aplica as regras direto no detalhe; o mês de análise é definido em uma única linha.
- **FR-011**: MUST existir rotina que recria por completo a consolidação do faturamento líquido
  por cliente×mês.
- **FR-012**: MUST existir rotina que classifica clientes de um mês a partir da tabela consolidada
  e grava o resultado com o mês de análise.
- **FR-013**: MUST existir verificação de equivalência entre as duas abordagens.
- **FR-014**: MUST existir benchmark que mede e registra o tempo de ambas as abordagens.

**Material**:

- **FR-015**: Desenho Excalidraw com passos numerados, tipos de cliente, ferramentas e processo.
- **FR-016**: Roteiro do vídeo em português, no estilo de fala do autor, alinhado aos passos.

### Key Entities

- **Cliente**: quem compra; código, nome fictício, UF, segmento, data de cadastro.
- **Produto**: item vendido; código, descrição, categoria, preço.
- **Nota Fiscal (nf)**: item de venda; nota, item, cliente, produto, data de emissão, quantidade, valor.
- **Devolução (nf_dev)**: retorno de um item de nota; nota/item de origem, cliente, data, valor.
- **Faturamento Cliente×Mês**: consolidação do líquido por cliente e mês (tabela intermediária).
- **Classificação de Cliente**: mês de análise, cliente, tipo (NOVO, RECORRENTE, PERDIDO,
  REATIVADO, ATIVO) e indicadores usados na decisão.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A partir de um clone limpo, o ambiente com a carga padrão fica pronto em até 30
  minutos em um notebook comum, seguindo apenas o passo a passo do README.
- **SC-002**: Na carga padrão, a classificação a partir da base consolidada é pelo menos 10× mais
  rápida que a consulta original; classificar 12 meses (consolidação completa uma vez + 12
  classificações) é pelo menos 5× mais rápido que 12 execuções da consulta original; o processo de
  um único mês (consolidação completa + classificação) não é mais lento que a consulta original.
- **SC-003**: A verificação de equivalência retorna 0 diferenças para qualquer mês de análise.
- **SC-004**: Os cinco tipos de classificação aparecem no resultado de um mês com histórico completo.
- **SC-005**: Roteiro cobre todos os passos do desenho e cabe em um vídeo de 20–35 minutos.

## Assumptions

- Interpretação de "novo" ("está no ano e não no anterior"): sem compra nos 12 meses antes do TA.
- Interpretação de "recorrente": ≥10 meses consecutivos com compra na janela de 12 meses até M.
- Devoluções reduzem o faturamento no mês da devolução.
- O tempo "mais de 1 hora" do case real não precisa ser reproduzido; basta o contraste de ordem
  de grandeza, que depende do hardware de quem grava.
- Dados são 100% fictícios; nomes de clientes são gerados.
- O estilo de fala do roteiro segue o exemplo fornecido no requisito.

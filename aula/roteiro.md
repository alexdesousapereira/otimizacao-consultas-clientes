# Roteiro – Otimização de Consulta: Clientes Novos, Recorrentes e Perdidos

> Duração estimada: 25–30 min · Material de apoio: `aula/aula-otimizacao.excalidraw` (seções 1 a 6)
> Marcações: **[TELA]** = o que mostrar · **[DESENHO n]** = seção do Excalidraw · *(pausa)* = respiro

---

## 0. Abertura (0:00 – 1:30)

**[TELA]** Você na câmera / tela inicial com o título do vídeo.

Fala galera, beleza? Hoje eu tô começando um projeto novo aqui no canal com vocês: uma série de vídeos
voltados principalmente pra **cases que eu vivi** no dia a dia trabalhando com dados.

E nesse primeiro vídeo eu quero trazer um case bem legal de um processo de **otimização** que eu fiz
numa análise de **churn e clientes novos**. Uma consulta que levava **mais de uma hora** pra rodar e que,
no final, ficou rodando em **segundos** — sem mudar nenhuma regra de negócio.

E o mais legal: eu montei um ambiente pra vocês reproduzirem tudo em casa. Docker, banco com uns
**50 milhões de registros**, simulador em Python, a query lenta e a versão otimizada. Tá tudo no
repositório, link na descrição.

Então bora, e vem comigo pra esse próximo vídeo!

---

## 1. O problema (1:30 – 4:00)

**[DESENHO 1]**

Então deixa eu contextualizar primeiro. A área comercial precisava de uma análise **trimestral** dos
clientes, sempre olhando a partir do **mês analisado**. Basicamente responder três perguntas:

- Quem são os clientes **novos**?
- Quem são os clientes **recorrentes**, aqueles que compram com a gente direto?
- E quem a gente **perdeu**, o famoso churn?

A base era de nota fiscal, então coisa de **milhões de registros**: cada item de cada nota, mais as
devoluções. E a consulta que existia fazia o quê? Aplicava todas as regras **direto no nível mais
detalhado da base**, item por item.

Resultado: **mais de 1 hora** pra rodar. *(pausa)* E isso numa análise que o pessoal queria rodar
todo mês, às vezes mais de uma vez pra conferir número. Ou seja, inviável.

---

## 2. As regras de negócio – os tipos de cliente (4:00 – 8:00)

**[DESENHO 2]** — mostrar a linha do tempo M-14 … M.

Antes de otimizar qualquer coisa, a gente precisa entender a regra. Isso aqui é o mais importante do
vídeo: **otimizar mudando a regra não é otimizar**, beleza?

Pensa no **M** como o mês que eu tô analisando. A partir dele eu tenho:

- o **TA**, trimestre de análise: M-2 até M;
- o **TP**, trimestre anterior: M-5 até M-3;
- os **12 meses antes** do trimestre de análise;
- e uma janela de 12 meses pra olhar **sequência de compra**.

E o que é "comprou no mês"? É o faturamento **líquido** do cliente: nota menos devolução. Se sobrou
valor positivo, ele comprou naquele mês.

Agora os tipos, olha que simples:

- **Perdido**: comprou no trimestre anterior e **não comprou** no trimestre de análise. Sumiu.
- **Novo**: comprou no trimestre de análise e **não tinha nada** nos 12 meses antes. Chegou agora.
- **Recorrente**: comprou nos dois trimestres e tem **pelo menos 10 meses seguidos** de compra.
- E pra ninguém ficar sem classificação: **reativado** (voltou depois de sumir um tempo) e **ativo**
  (compra, mas sem aquela constância de 10 meses).

A ordem de avaliação é essa aqui: perdido, novo, reativado, recorrente e ativo.

---

## 3. A stack do projeto (8:00 – 10:30)

**[DESENHO 3]** → depois **[TELA]** VS Code com a estrutura de pastas.

Pra simular o cenário eu montei uma stack bem simples:

- **Docker**: um `docker compose` que sobe o banco e o simulador. Você não precisa instalar nada além do
  Docker.
- **PostgreSQL**: onde ficam os dados e onde rodam a consulta e as procedures.
- **Python**: um simulador que gera os dados numa **carga completa** de mais ou menos
  **50 milhões** de itens de nota, com 36 meses de histórico.
- **SQL**: os scripts numerados, do 01 ao 05, que são exatamente os passos desse vídeo.

**[TELA]** Terminal:

```bash
docker compose up -d db
docker compose run --rm simulador carga-inicial
```

Essa carga demora alguns minutos, então eu já deixei rodada. *(corte)*

**[TELA]** `docker compose run --rm simulador status` — mostrar ~50 milhões em `nf`.

Olha aí: ~50 milhões (49.988.862) itens de nota, 2,4 milhões de devoluções, 200 mil clientes, 36 meses de dados.

---

## 4. ANTES – a consulta original (10:30 – 15:00)

**[DESENHO 4]** → **[TELA]** `sql/02_consulta_lenta.sql`

Agora vamos ver como era a consulta original. Eu reproduzi ela numa **consulta SQL pura**, sem view e
sem procedure: o `02_consulta_lenta.sql`. Lá em cima tem uma linha marcada com `<<<` onde eu coloco o
mês de análise, e pronto, é só rodar.

Repara numa coisa: pra cada regra ela vai **de novo** lá no detalhe. Uma leitura pra saber quem comprou
no trimestre de análise, outra pro trimestre anterior, outra pros 12 meses, outra pra calcular a
sequência de meses. Cada uma delas agregando **milhões de linhas** por cliente e mês.

E esse truque aqui embaixo, do `row_number` subtraindo do número do mês, é o famoso **gaps and
islands**: meses seguidos ficam no mesmo "grupo", aí é só contar o tamanho do maior grupo. Guarda ele
que a gente vai usar de novo.

**[TELA]** DBeaver: mês `DATE '2026-10-01'` na linha `<<<` → executar o arquivo inteiro.

*(deixar o cronômetro rodando)* … e foi: **1 min 04 s**. Na minha máquina, com dado sintético. No
caso real, com mais colunas, mais joins e um servidor concorrido, era mais de uma hora.

**[TELA]** `resultados/plano_consulta_lenta_2026-10.txt` — mostrar as várias leituras de `nf` no plano.

---

## 5. A virada – tabela intermediária (15:00 – 19:00)

**[DESENHO 5]**

E aí vem a sacada, galera. *(pausa)* Olha a regra de novo: ela é **mensal**. Eu só preciso saber se o
cliente comprou ou não **em cada mês**. Pra que eu vou ficar lendo item por item de nota fiscal toda
vez?

Então eu criei uma **tabela intermediária** com o faturamento consolidado **por cliente e por mês**:
a `fat_cliente_mes`. Faturado, devolvido e líquido.

**[TELA]** `sql/03_fat_cliente_mes.sql`

A procedure `sp_gera_fat_cliente_mes()` lê o detalhe **uma vez só** e recria a tabela **inteira**,
sem parâmetro nenhum. Simples assim.

E repara que eu uso `CREATE TABLE AS` e não `INSERT ... SELECT`. Por quê? No PostgreSQL o
`CREATE TABLE AS` consegue usar **paralelismo**, divide a leitura dos 50 milhões entre vários
workers. O `INSERT ... SELECT` não. E lá em cima eu libero o paralelismo e dou mais memória (`work_mem`)
só pra essa carga, com `set_config`, pra agregação não despejar em disco. Só isso derrubou a carga
de quase 3 minutos pra menos de 1.

```bash
docker compose run --rm simulador consolidar
```

**55,6 s** pra ler os 50 milhões e sair com **4,2 milhões** de linhas. É isso que faz a mágica.

E um detalhe que me pegou montando esse ambiente, e que vale ouro: repara no `ORDER BY ano_mes,
id_cliente` no final. Sem ele, as linhas iam pro disco embaralhadas, e ler "15 meses"
fazia o banco pular página por página: **1,8 milhão** de acessos a buffer. Gravando ordenado, os
dados de um mês ficam juntos e caiu pra **25 mil**. Mesma tabela, mesmo índice, só a ordem física.

---

## 6. Classificação com procedure (19:00 – 22:00)

**[TELA]** `sql/04_classificacao.sql`

Agora a `sp_classifica_clientes`. As **mesmas regras**, mas lendo só 15 meses da tabela consolidada,
numa passada só: com `bool_or` e filtro por janela eu já descubro se comprou no TA, no TP e nos 12
meses. E a sequência? Aquele mesmo gaps and islands, só que agora em cima de poucas linhas.

E o resultado fica **gravado** na `classificacao_cliente`, por mês de análise. O BI só lê.

```bash
docker compose run --rm simulador classificar --mes 2026-10
```

**4,1 s**. *(pausa)* Isso mesmo. E com a tabela pronta, dá pra classificar qualquer outro mês
com o mesmo custo, sem voltar no detalhe.

---

## 7. A prova – mesma regra, mesmo resultado (22:00 – 24:00)

**[DESENHO 6]** → **[TELA]** terminal

Agora, de nada adianta ser rápido se o número mudou. Por isso eu sempre faço a **prova**: o comando
`validar` roda aquela mesma consulta lenta do arquivo 02 e compara com o resultado da procedure, nos
dois sentidos, com `EXCEPT`.

```bash
docker compose run --rm simulador validar --mes 2026-10
```

Zero e zero. **Idêntico**. Mesma regra de negócio, mesmos clientes, mesma classificação.

---

## 8. Benchmark (24:00 – 27:00)

**[TELA]** `docker compose run --rm simulador benchmark --mes 2026-10` → abrir `resultados/benchmark_2026-10.md`

| Etapa | Tempo |
|-------|-------|
| ANTES – consulta lenta | 1 min 04 s |
| DEPOIS – consolidação completa | 55,6 s |
| DEPOIS – classificação | 4,1 s |
| DEPOIS – total (consolidação + classificação) | 59,7 s |

E aqui eu quero ser bem honesto com vocês. *(pausa)* Se eu olhar **um mês só**, recriando a tabela
intermediária inteira, todos os 36 meses, o processo completo praticamente **empata** com a consulta
original. O ganho de verdade aparece quando a tabela é **reaproveitada**:

| Classificar 12 meses | Tempo |
|----------------------|-------|
| ANTES – consulta lenta × 12 (estimado) | ~12 min 50 s |
| DEPOIS – monta a tabela 1 vez + 12 classificações | 1 min 34 s |

**8x mais rápido.** E na vida real ninguém roda um mês só: o comercial pede o mês, depois
o trimestre, depois "roda de novo que eu quero conferir". Com a tabela pronta, cada nova classificação
custa **4,1 s**, 16x mais rápido que a consulta original.

> Os tempos variam bastante entre execuções na mesma máquina (cache, outros programas). Grave com o
> resultado do seu benchmark e foque nas proporções.

---

## 9. Lições e encerramento (27:00 – 29:00)

**[TELA]** Você na câmera.

Então resumindo o que eu quero que vocês levem desse case:

1. **Entenda a regra antes de otimizar.** E prove no final que ela não mudou.
2. **Não aplique regra no grão mais fino se a regra é mensal.** Consolide primeiro, classifique depois.
3. **Leia o detalhe uma vez só.** Uma passada (paralela e gravada em ordem) no lugar de quatro.
4. **Meça.** Tempo e plano de execução, antes e depois.

Todo o projeto tá no repositório: Docker, simulador, SQL, esse desenho e até esse roteiro. Link na
descrição.

Se curtiu, deixa o like, se inscreve e comenta aí qual case vocês querem ver no próximo vídeo. Valeu
galera, até a próxima!

# Aula Otimização de Performance You tube
 Neste projeto você fara um roteiro para mim cpara uj video you tube focado em otimzaão de consultas de um caso tive na empresa que trabalhei. No caso você vai criar a stack do projeto, aula no arquivo excel draw explicando cada passo a passo, ambiente com dados, queryy de consulta e procedure. Os dados utilizados serao dados de nf, nf_dev para calcular clientes perdidos, clientes recorrentes e clientes novos de forma perfomautica

# Cenario
O caso trata-se de uma consulta SQL que classificava clientes em novos, recorrentes e perdidos (churn) a partir de uma base com milhões de registros comerciais. A análise era trimestral, com base no mês analisado, e comparava as compras entre períodos definidos pelo negócio.

A consulta original aplicava as regras diretamente no nível mais detalhado da base e levava mais de 1 hora. Criei uma tabela intermediária com o faturamento consolidado por cliente e mês e apliquei as regras de classificação sobre ela, preservando todos os critérios do negócio.



## Cliente Perdido
Para saber se um cliente é perdido eu comparo o treimestre de analise com trimestre anterior caso o cliente não esteja mais ele é respondido.

## Cliente Novo
Para saber se um cliente é novo eu comparo o treimestre de analise com trimestre anterior caso o cliente esteja no ano e não anterior ele é novo.

## Cliente Recorrente
O cliente recorrente é aquele m qque comparatado com trimestre passado comprou pelo menos em 10 meses seguidos


# Ferramentas

## Docker

Use um container docker para armazenar dados e o banco nesse proprio container vamos ter os dados gerados e 

## Python

Um simulador python para gerar os dados, que vai extrair dia a dia, o primeiro vai vim ja populado com mais ou menos 50 milhoes de registros.

## SQL

SQL vai ser o linguagem para tratamento e ai vamos ter as query de geração que demorava  uma views e otimizada dps com procedures que geram a tabela.


# Material da aula

# Excel Draw

Forneça um excel draw com passo a passo explique  que é cada cliente, as ferramentas utilizadas e o processo

# Roteiro Da aula you tube

Roteiro para gravação you tube no meu estilo de fala.

Exemplo:

Fala galera para iniciar um novo projeto com vcs de videos voltados a principalmente cases que vivi. No video quero trazer um case bem legal de um processo de otimização que fiz para uma analise de churn e clientes novo. Então bora e vem comigo pra esse proximo video ...

# Contrato: CLI do simulador e objetos SQL

Execução: `docker compose run --rm simulador <comando> [opções]`

| Comando | Opções | Efeito |
|---------|--------|--------|
| `carga-inicial` | `--linhas N` (50000000), `--clientes N` (200000), `--meses N` (36), `--fim AAAA-MM-DD` (2026-11-29), `--seed N` (42), `--forcar` | Trunca e gera clientes, produtos, nf, nf_dev (carga completa); cria índices; grava parâmetros |
| `consolidar` | — | `CALL sp_gera_fat_cliente_mes()` – recria a tabela intermediária inteira |
| `classificar` | `--mes AAAA-MM` | `CALL sp_classifica_clientes` |
| `validar` | `--mes AAAA-MM` | Roda `sql/02_consulta_lenta.sql` para o mês e compara com `classificacao_cliente` (EXCEPT nos dois sentidos); sai com código 1 se houver diferença |
| `benchmark` | `--mes AAAA-MM`, `--sem-lenta` | Mede consulta lenta, consolidação completa e classificação; grava `resultados/benchmark_<mes>.md` |
| `status` | — | Contagens por tabela e período |

Não existe atualização incremental (sem modo diário, sem reprocessamento por intervalo de meses).

## Objetos SQL

| Objeto | Assinatura |
|--------|-----------|
| consulta (arquivo, não é view) | `sql/02_consulta_lenta.sql` – mês de análise na linha marcada com `<<<` |
| procedure | `sp_gera_fat_cliente_mes()` |
| procedure | `sp_classifica_clientes(p_mes_analise date)` |

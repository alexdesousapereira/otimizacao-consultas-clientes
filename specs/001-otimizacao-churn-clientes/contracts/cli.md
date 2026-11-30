# Contrato: CLI do simulador e objetos SQL

Execução: `docker compose run --rm simulador <comando> [opções]`

| Comando | Opções | Efeito |
|---------|--------|--------|
| `carga-inicial` | `--linhas N` (50000000), `--clientes N` (200000), `--meses N` (36), `--fim AAAA-MM-DD` (2026-11-29), `--seed N` (42), `--forcar` | Trunca e gera clientes, produtos, nf, nf_dev; cria índices; grava parâmetros |
| `diario` | `--dias N` (1) | Gera os N dias seguintes ao último `dt_emissao` |
| `consolidar` | `--de AAAA-MM` `--ate AAAA-MM` (padrão: todo o período) | `CALL sp_gera_fat_cliente_mes` |
| `classificar` | `--mes AAAA-MM` | `CALL sp_classifica_clientes` |
| `validar` | `--mes AAAA-MM` | Executa `fn_valida_equivalencia`; sai com código 1 se houver diferença |
| `benchmark` | `--mes AAAA-MM`, `--sem-lenta` | Mede view lenta, consolidação (mês e completa) e classificação; grava `resultados/benchmark_<mes>.md` |
| `status` | — | Contagens por tabela e período |

## Objetos SQL

| Objeto | Assinatura |
|--------|-----------|
| view | `vw_classificacao_clientes_lenta` (lê `param_analise`) |
| procedure | `sp_gera_fat_cliente_mes(p_mes_ini date, p_mes_fim date)` |
| procedure | `sp_classifica_clientes(p_mes_analise date)` |
| function | `fn_valida_equivalencia(p_mes_analise date) returns table(lado text, qtd bigint)` |

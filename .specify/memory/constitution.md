<!--
Sync Impact Report
- Version change: template → 1.0.0
- Principles added: I. Regras de Negócio Preservadas; II. Reprodutibilidade Total em Container;
  III. Performance Medida, Não Presumida; IV. Didática Primeiro; V. Simplicidade
- Added sections: Restrições Técnicas; Fluxo de Trabalho e Qualidade
- Removed sections: nenhuma
- Follow-up TODOs: nenhum
-->

# Otimização de Consulta – Classificação de Clientes Constitution

## Core Principles

### I. Regras de Negócio Preservadas (INEGOCIÁVEL)

A versão otimizada da classificação de clientes (novo, recorrente, perdido) MUST produzir
exatamente o mesmo resultado que a versão original lenta para o mesmo mês de análise.
Toda otimização MUST ser acompanhada de uma verificação de equivalência (diferença simétrica
entre os dois resultados = 0 linhas). Otimizar mudando a regra não é otimizar.

### II. Reprodutibilidade Total em Container

Todo o ambiente (banco de dados, geração de dados, execução das consultas) MUST subir com
comandos documentados a partir de um clone limpo, usando Docker. Nenhuma dependência MUST ser
exigida na máquina host além de Docker e Git. A geração de dados MUST ser determinística
(semente fixa) para que os números mostrados no vídeo possam ser reproduzidos.

### III. Performance Medida, Não Presumida

Toda afirmação de ganho de performance MUST vir de medição real (tempo de execução e plano de
execução) registrada por script. O volume de dados MUST ser configurável, com padrão de ~50
milhões de linhas de itens de nota, para que o problema de performance seja visível.

### IV. Didática Primeiro

O projeto é material de aula. Código SQL e Python MUST ser legível, comentado em português e
organizado em passos numerados que acompanhem o roteiro do vídeo e o desenho (Excalidraw).
Cada artefato da aula (roteiro, desenho, scripts) MUST referenciar os mesmos passos e nomes.

### V. Simplicidade

Usar o mínimo de ferramentas: um banco relacional, um simulador Python e SQL puro (views,
tabelas e procedures). Sem orquestradores, ORMs ou frameworks adicionais sem justificativa
registrada no plano.

## Restrições Técnicas

- Banco e simulador executam em containers orquestrados por um único arquivo Docker Compose.
- Dados são fictícios; nenhum dado real de empresa ou de pessoa pode ser usado.
- Scripts SQL são idempotentes (podem ser executados mais de uma vez sem erro).

## Fluxo de Trabalho e Qualidade

- Desenvolvimento segue o fluxo Spec Kit: constitution → specify → plan → tasks → implement.
- Antes de considerar a entrega pronta: ambiente sobe do zero, carga inicial conclui,
  as duas versões da consulta rodam, a verificação de equivalência retorna 0 diferenças e o
  benchmark registra os tempos.

## Governance

Esta constitution prevalece sobre outras práticas do projeto. Alterações exigem atualização
deste arquivo com incremento de versão semântico (MAJOR: remoção/redefinição de princípio;
MINOR: princípio ou seção nova; PATCH: ajustes de texto) e revisão dos artefatos em `specs/`
afetados. Toda revisão de plano MUST incluir a checagem "Constitution Check".

**Version**: 1.0.0 | **Ratified**: 2026-11-30 | **Last Amended**: 2026-11-30

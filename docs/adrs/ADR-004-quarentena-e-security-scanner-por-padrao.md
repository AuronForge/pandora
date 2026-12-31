# ADR-004 — Quarentena Obrigatória e Security Scanner por Padrão para Itens Clonados

- **Status:** Aprovado
- **Data:** 2026-12-29

## Contexto
Clonar skills e agentes da internet (GitHub, Gist, URLs) expõe o ambiente do desenvolvedor a prompt injection oculto, comandos destrutivos (`curl | bash`, `rm -rf`), exfiltração de credenciais e scripts executáveis não auditados.

## Decisão
Todo item importado de origem externa entra obrigatoriamente em `quarantine/` com `status: quarantine`, passa pelo **Security Scanner** (9 regras + listagem de executáveis) e fica bloqueado para sincronização (`PermissionError`) até aprovação explícita (`pandora approve`). O mesmo mecanismo protege `pandora upgrade` e importação de pacotes `.zip`.

## Consequências
- **Positivas:** segurança por padrão contra ataques de supply chain em skills/agentes de terceiros.
- **Trade-offs:** adiciona uma etapa explícita de revisão humana antes de ativar itens externos.

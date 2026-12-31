# Documentação — Pandora *by AuronForge*

> **Crie uma vez. Equipe todas as IAs.**  
> Índice central da documentação técnica, arquitetural e operacional da **Pandora** (`v0.0.1-beta`).

---

## Documentação de Uso

| Documento | Conteúdo |
| :--- | :--- |
| **[Guia de Uso Completo](./usage/guia-de-uso.md)** | Tutorial prático de Web UI (`:4305`), CLI `pandora`, 9 Adaptadores, Packs, Adopt, Quarentena, Drift Bidirecional (Diff + Pull), Rollback SemVer, Export/Import `.zip`, Git Sync e Docker. |
| **[Guia MCP & Tokens (`pnd_...`)](./usage/guia-mcp.md)** | Configuração passo a passo de **`stdio`** e **`Streamable HTTP` (`POST /mcp`)** no Antigravity, Claude CLI, Codex, Ultron e Jarvis, gestão de tokens RBAC e catálogo completo das **19 Tools**, **3 Resources** e **2 Prompts**. |

## Documentação da Solução & Arquitetura

| Documento | Conteúdo |
| :--- | :--- |
| **[Discovery, MVP, Roadmap & Backlog](./discovery.md)** | Tese do produto, mapeamento de fronteiras no AuronForge AI Hub (Alexandria, Minerva, Ultron, Jarvis vs. Pandora), requisitos, roadmap em 4 ondas e backlog. |
| **[Arquitetura da Solução](./solution/arquitetura.md)** | Topologia poliglota, modelo de dados Local-First, Busca Híbrida RRF, Motor de 9 Adaptadores, Security Scanner, MCP Híbrido e SSO do Hub AuronForge. |
| **[Referência da API REST](./solution/referencia-api.md)** | Todos os endpoints HTTP da porta `4305`, parâmetros, exemplos de payloads e códigos de resposta. |
| **[Decisões Arquiteturais (ADRs)](./adrs/README.md)** | Registros `ADR-001` a `ADR-005` justificando as escolhas técnicas estruturais da Pandora. |

## Governança & Projeto

- **[README Principal](../README.md)** — Visão executiva e início rápido.
- **[Guia de Contribuição](../CONTRIBUTING.md)** — GitFlow, Conventional Commits, testes e padrões de código.
- **[Changelog](../CHANGELOG.md)** — Histórico consolidado das Ondas 1 a 4.
- **[Licença Apache 2.0](../LICENSE)** — Termos de uso e distribuição.

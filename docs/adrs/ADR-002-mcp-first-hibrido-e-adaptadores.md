# ADR-002 — Modelo Dual: MCP-First Híbrido (`stdio` + `Streamable HTTP`) + Adaptadores de Provedor

- **Status:** Aprovado
- **Data:** 2026-12-29

## Contexto
Provedores de IA consomem habilidades de duas maneiras: (1) arquivos físicos nos seus Vaults nativos (`.claude/`, `~/.agents/`, `.cursor/`, `AGENTS.md`) e (2) ferramentas em tempo de execução via protocolo MCP.

## Decisão
Adotar um **modelo dual complementar**:
1. **MCP-First Híbrido (`stdio` + `POST /mcp` Streamable HTTP):** para busca sob demanda (evitando inflar o system prompt com dezenas de skills), criação assistida pelo chat e consumo pelos módulos do AuronForge AI Hub (**Ultron** e **Jarvis**).
2. **Motor de 9 Adaptadores:** para materializar Skills e Agentes nos Vaults nativos quando o provedor exige arquivos locais (triggers automáticos, slash commands, subagentes nativos).

## Consequências
- **Positivas:** atende 100% dos provedores locais e remotos sem duplicação de manutenção.
- **Trade-offs:** requer manter mapeamentos de formato por provedor (`model_tier`, `tools`, frontmatter específico).

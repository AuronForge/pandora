# ADR-005 — Topologia Poliglota: Core Python (Stdlib-First), CLI/SDK TypeScript e Web React + Vite

- **Status:** Aprovado
- **Data:** 2026-12-29

## Contexto
O ecossistema AuronForge utiliza Python para motores de IA, RAG e servidores MCP, TypeScript/Node 22 para CLIs/SDKs e React + Vite para interfaces web ricas.

## Decisão
Adotar arquitetura poliglota com **dono único de domínio** em `services/pandora-core` (Python 3.11+ puro, zero dependências externas obrigatórias), expondo MCP (`stdio` + HTTP), API REST (`:4305`) e ponte JSON (`bridge.py`) para `packages/pandora-sdk` e `packages/pandora-cli` (TypeScript) e `apps/pandora-web` (React 19 + Vite).

## Consequências
- **Positivas:** alinhamento total com Alexandria e Ultron, preparo nativo para evoluções de IA/RAG em Python, CLI/Web modernas em TS/React e zero burocracia de `pip install` no MVP.
- **Trade-offs:** exige manter os contratos entre Python e TypeScript sincronizados (cobertos pelos testes de integração em `packages/pandora-sdk/tests/`).

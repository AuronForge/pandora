# ADR-003 — Cópia Gerenciada por Hash SHA-256 como Padrão de Sync e Drift Bidirecional

- **Status:** Aprovado
- **Data:** 2026-12-29

## Contexto
No Windows, criar symlinks frequentemente falha com `EPERM` sem privilégios de Administrador ou Modo de Desenvolvedor. Além disso, symlinks não permitem traduzir frontmatter/formato entre provedores distintos (Claude vs. Jarvis vs. Cursor).

## Decisão
Usar **Cópia Gerenciada com manifesto de hashes SHA-256** (`sync_records`) como modo padrão de sincronização, oferecendo `--symlink` como flag opcional com fallback automático para cópia. Em arquivos compartilhados (`AGENTS.md`, `GEMINI.md`), usar blocos delimitados (`<!-- pandora:start:... -->`). Quando o hash no provedor diverge, expor **Diff unificado** e **Pull bidirecional** de volta para a Pandora.

## Consequências
- **Positivas:** zero erro de permissão no Windows, compilação real por provedor, sync não-destrutivo e detecção confiável de drift.
- **Trade-offs:** requer rodar `pandora sync` após editar um item na Pandora para atualizar os destinos.

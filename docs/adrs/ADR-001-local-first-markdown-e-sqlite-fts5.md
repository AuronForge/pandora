# ADR-001 — Storage Local-First em Markdown + YAML com Índice SQLite FTS5 Reconstruível

- **Status:** Aprovado
- **Data:** 2026-12-29

## Contexto
Skills e Agentes precisam ser fáceis de versionar em Git, editar em qualquer IDE e auditar por humanos sem depender de banco proprietário ou nuvem externa.

## Decisão
Adotar arquivos legíveis em disco (`skills/<id>/SKILL.md` e `agents/<id>/AGENT.md`) com frontmatter YAML canônico como **Fonte Única de Verdade (SSOT)**, complementados por um índice **SQLite FTS5** (`.pandora/index.db`) 100% descartável e reconstruível via `reindex()`. No Windows, todas as conexões SQLite fecham explicitamente via `@contextmanager` (`finally: conn.close()`).

## Consequências
- **Positivas:** lock-in zero, 100% versionável em Git, compatível com o padrão aberto Agent Skills (`SKILL.md`), buscas locais `< 50ms`.
- **Trade-offs:** exige parser/serializer frontmatter consistente e rotina de reindexação quando arquivos são editados externamente.

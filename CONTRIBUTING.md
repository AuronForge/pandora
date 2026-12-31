# 🤝 Guia de Contribuição - Pandora by AuronForge

Bem-vindo à **Pandora *by AuronForge***! Este documento estabelece os padrões de arquitetura, qualidade, segurança e governança GitFlow para contribuições na biblioteca centralizada de **Skills e Agentes** do **AuronForge AI Hub**.

---

## 📋 Índice

- [🚀 Configuração do Ambiente](#-configuração-do-ambiente)
- [🔄 Fluxo de Trabalho (GitFlow)](#-fluxo-de-trabalho-gitflow)
- [📝 Padrões de Código e Arquitetura](#-padrões-de-código-e-arquitetura)
- [🧪 Testes e Validação](#-testes-e-validação)
- [📄 Commits e Pull Requests](#-commits-e-pull-requests)
- [🎨 Padrões de UI/UX e Brand Tokens](#-padrões-de-uiux-e-brand-tokens)
- [🔍 Code Review e Governança](#-code-review-e-governança)
- [📚 Documentação](#-documentação)

---

## 🚀 Configuração do Ambiente

### Pré-requisitos

- **Python**: versão `3.11+` (o Core `services/pandora-core` utiliza apenas biblioteca padrão)
- **Node.js**: versão `22.x+` (suporte nativo a `--experimental-strip-types` para CLI e SDK)
- **npm**: versão `10` ou superior
- **Git**: configurado com suas credenciais
- **VS Code**: recomendado com extensões para Python, TypeScript e Prettier

### Extensões VS Code Recomendadas

```json
{
  "recommendations": [
    "ms-python.python",
    "ms-vscode.vscode-typescript-next",
    "esbenp.prettier-vscode",
    "EditorConfig.EditorConfig"
  ]
}
```

### Configuração Inicial

```bash
# 1. Clone o repositório na branch develop
git clone -b develop https://github.com/AuronForge/pandora.git
cd pandora

# 2. Inicialize um Vault de desenvolvimento com dados demo
node --experimental-strip-types packages/pandora-cli/src/cli.ts init --vault ./.pandora-demo --seed-demo

# 3. Instale e compile a Web UI React + Vite
cd apps/pandora-web
npm install
npm run build
cd ../..

# 4. Execute as suítes de teste (Python + TypeScript)
PYTHONPATH=services/pandora-core/src python -m unittest discover -s services/pandora-core/tests -v
node --experimental-strip-types --test packages/pandora-sdk/tests/client.test.ts

# 5. Suba o servidor local na porta oficial 4305
python services/pandora-core/run_http.py --vault ./.pandora-demo --host 127.0.0.1 --port 4305
```

---

## 🔄 Fluxo de Trabalho (GitFlow)

O repositório adota **GitFlow** com separação clara entre desenvolvimento (`develop`), estabilização (`release/*`) e produção (`main`).

### 1. Criando uma Nova Entrega

Toda nova funcionalidade, adaptador, melhoria de documentação ou refatoração deve partir de `develop` em uma branch `feature/*`:

```bash
# 1. Atualize a branch develop local
git checkout develop
git pull origin develop

# 2. Crie sua branch de feature
git checkout -b feature/nome-da-entrega
```

### 2. Nomenclatura e Destinos de Branches

| Prefixo / Branch | Origem Recomendada | Destino (`base`)     | Uso                                                                 |
| ---------------- | ------------------ | -------------------- | ------------------------------------------------------------------- |
| `feature/*`      | `develop`          | `develop`            | Novas funcionalidades, adaptadores, tools MCP, melhorias de docs    |
| `fix/*`          | `release/*`        | `release/*`          | Correções pontuais durante a estabilização de uma Release Candidate |
| `bugfix/*`       | `release/*`        | `release/*`          | Sinônimo aceito para correções em branches `release/*`              |
| `release/vX.Y.Z` | `develop`          | `main`               | Preparação de release SemVer com atualização do `CHANGELOG.md`      |
| `hotfix/*`       | `main`             | `main` (+ `develop`) | Correções críticas em produção                                      |

**Exemplos válidos:**

```text
feature/cursor-adapter
feature/hybrid-rrf-search
fix/windows-sqlite-close
hotfix/scanner-path-traversal
```

### 3. Ciclo de Desenvolvimento e Envio

```bash
# Valide testes Python, SDK TS e build da Web UI
PYTHONPATH=services/pandora-core/src python -m unittest discover -s services/pandora-core/tests -v
node --experimental-strip-types --test packages/pandora-sdk/tests/client.test.ts
cd apps/pandora-web && npm run build && cd ../..

# Envie a branch para o repositório remoto
git push -u origin feature/nome-da-entrega
```

---

## 📝 Padrões de Código e Arquitetura

### Topologia Poliglota (Dono Único de Domínio)

- **`services/pandora-core` (Python 3.11+):** dono único das regras de negócio, storage Local-First (Markdown + SQLite FTS5), Busca Híbrida, Adaptadores, Security Scanner, Clonador, MCP (`stdio` + `Streamable HTTP`) e API REST (`:4305`).
  - **Regra Stdlib-First:** evite dependências externas obrigatórias no Core Python para manter a execução imediata em qualquer máquina.
  - **Regra SQLite no Windows:** toda conexão `sqlite3.connect()` deve usar `@contextmanager` com `finally: conn.close()` para evitar `WinError 32`.
- **`packages/pandora-sdk` & `packages/pandora-cli` (TypeScript / Node 22+):** consomem o Core exclusivamente via ponte JSON estruturada (`bridge.py`), mantendo tipagem estrita.
- **`apps/pandora-web` (React 19 + Vite + TypeScript):** consome a API REST local (`/api/*`), sem duplicar regras de domínio no frontend.
- **`contracts/schemas/`:** toda alteração estrutural em `Skill` ou `Agent` deve atualizar os JSON Schemas canônicos.

### Segurança por Padrão (Security-by-Default)

1. **Quarentena Obrigatória:** qualquer Skill ou Agente clonado da internet (`clone_into_quarantine`) entra em `status: quarantine` e **nunca** pode ser sincronizado para provedores antes de aprovação explícita.
2. **Prevenção de Path Traversal:** valide todos os caminhos relativos em `extra_files`, adaptadores e importação de pacotes `.zip`.
3. **Sync Não-Destrutivo:** adaptadores só modificam arquivos registrados no manifesto ou blocos delimitados por `<!-- pandora:start:... -->` / `<!-- pandora:end:... -->`.

---

## 🧪 Testes e Validação

### Camadas de Verificação

1. **Testes Unitários Python (`services/pandora-core/tests/`):** cobrem CRUD, SQLite FTS5, Busca Híbrida RRF, todos os 9 Adaptadores, Drift Bidirecional (Diff + Pull), Packs, Revisões SemVer + Rollback, Quarentena + Security Scanner, Upstream Upgrade, MCP JSON-RPC 2.0, Tokens RBAC, Export/Import `.zip` SHA-256 e Hub SSO.
2. **Testes de Integração SDK (`packages/pandora-sdk/tests/`):** validam a ponte TypeScript ↔ Python ponta a ponta.
3. **Build & Typecheck Web (`apps/pandora-web`):** `tsc -b && vite build` sem erros nem warnings de tipagem.

### Comandos de Teste

```powershell
# Python Core
$env:PYTHONPATH="services\pandora-core\src"
python -m unittest discover -s services\pandora-core\tests -v

# TypeScript SDK
node --experimental-strip-types --test packages\pandora-sdk\tests\client.test.ts

# Web UI Typecheck + Build
cd apps\pandora-web; npm.cmd run build
```

---

## 📄 Commits e Pull Requests

### Conventional Commits

Todos os commits e títulos de Pull Request devem seguir **[Conventional Commits](https://www.conventionalcommits.org/)**:

```text
<tipo>(<escopo opcional>): <descrição objetiva no imperativo ou infinitivo>
```

### Tipos Permitidos

- **`feat`**: nova funcionalidade, adaptador, tool MCP ou comando CLI _(incrementa `minor`)_
- **`fix`** / **`hotfix`**: correção de bug funcional, de segurança ou de tipagem _(incrementa `patch`)_
- **`docs`**: atualização de `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md` ou `docs/`
- **`style`**: ajustes de formatação sem alteração semântica
- **`refactor`**: refatoração interna mantendo contratos públicos
- **`perf`**: melhorias de performance (busca, indexação, sync)
- **`test`**: adição ou fortalecimento de testes automatizados
- **`build`** / **`ci`** / **`chore`**: Docker, scripts de build, workflows e manutenção
- **`!`** _(Breaking Change, ex.: `feat(contracts)!: ...`)_: mudança incompatível em schema, API ou MCP _(incrementa `major`)_

### Escopos Recomendados

- `core` · `adapters` · `mcp` · `scanner` · `cloner` · `search` · `packs` · `cli` · `sdk` · `web` · `brand` · `contracts` · `docker` · `docs`

### Exemplos

```bash
feat(adapters): adicionar suporte ao adaptador GitHub Copilot
fix(storage): fechar handle SQLite no Windows durante reindex
docs(readme): atualizar tabela de adaptadores e comandos CLI
test(security): validar bloqueio de escrita para tokens com escopo read
```

---

## 🎨 Padrões de UI/UX e Brand Tokens

### Pandora Vault Design System (`pandora-tokens.css`)

- Toda a interface Web em `apps/pandora-web` utiliza os tokens oficiais definidos em `brand/tokens/pandora-tokens.css` (`--pandora-bg`, `--pandora-surface`, `--pandora-accent`, `--pandora-kind-skill`, `--pandora-kind-agent`, `--pandora-status-quarantine`, etc.).
- **Dual Theme obrigatório:** toda nova tela ou componente deve funcionar perfeitamente em `data-theme="dark"` e `data-theme="light"`.
- **Nunca utilize cores hexadecimais hardcoded** quando houver token semântico correspondente.
- **CLI ANSI:** utilize os helpers oficiais de `packages/pandora-cli/src/banner.ts` (`renderPandoraBanner`, `formatArtifactKindBadge`, `formatVaultStatusBadge`).

---

## 🔍 Code Review e Governança

### Checklist do Revisor

#### ✅ Arquitetura & Contratos

- [ ] A regra de negócio ficou centralizada em `services/pandora-core` sem duplicação na CLI/Web?
- [ ] Contratos JSON (`contracts/schemas/`) e tipagens TypeScript (`packages/pandora-sdk` e `apps/pandora-web/src/api.ts`) estão sincronizados?
- [ ] A fronteira com os demais módulos do AuronForge AI Hub (Alexandria, Minerva, Ultron, Jarvis) foi preservada?

#### ✅ Segurança & Integridade

- [ ] Itens externos continuam entrando obrigatoriamente em Quarentena com relatório do Security Scanner?
- [ ] Caminhos de arquivos estão protegidos contra *path traversal*?
- [ ] Tokens `pnd_...` continuam sendo armazenados apenas como hash SHA-256?

#### ✅ Testes & Documentação

- [ ] Novas funcionalidades possuem testes em `services/pandora-core/tests/` e/ou `packages/pandora-sdk/tests/`?
- [ ] `README.md` e `CHANGELOG.md` refletem novos comandos, adaptadores, rotas ou tools MCP?

#### ✅ UI/UX

- [ ] A interface foi verificada nos temas Claro e Escuro com os tokens `--pandora-*`?

---

## 📚 Documentação

1. **`README.md`:** porta de entrada oficial com visão geral, tabela de adaptadores, instalação local/Docker, configuração MCP e referência rápida de CLI.
2. **`docs/discovery.md`:** documento vivo de Discovery, fronteiras no ecossistema AuronForge, arquitetura, roadmap e backlog.
3. **`CHANGELOG.md`:** atualizado a cada entrega relevante seguindo Keep a Changelog + SemVer.

---

**Dúvidas?** Entre em contato com a equipe de desenvolvimento! 🚀

**José Eduardo Trindade E Marques**  
_Arquiteto de Software & Tech Lead_  
Empresa: **AuronForge** 🚀  
Email: <edu.temarques@gmail.com>  
LinkedIn: [linkedin.com/in/edu-marques29](https://www.linkedin.com/in/edu-marques29/)

#!/usr/bin/env node
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { PandoraClient } from '../../pandora-sdk/src/client.ts';
import type { PandoraItemType, PandoraProvider, PandoraStatus } from '../../pandora-sdk/src/client.ts';
import { formatArtifactKindBadge, formatVaultStatusBadge, renderPandoraBanner } from './banner.ts';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '../../..');

function parseArgs(argv: string[]) {
  const positional: string[] = [];
  const flags: Record<string, string | boolean> = {};
  for (let i = 0; i < argv.length; i++) {
    const tok = argv[i];
    if (tok.startsWith('--')) {
      const key = tok.slice(2);
      const next = argv[i + 1];
      if (!next || next.startsWith('--')) {
        flags[key] = true;
      } else {
        flags[key] = next;
        i++;
      }
    } else {
      positional.push(tok);
    }
  }
  return { positional, flags };
}

function strFlag(flags: Record<string, string | boolean>, key: string): string | undefined {
  const v = flags[key];
  return typeof v === 'string' ? v : undefined;
}

function boolFlag(flags: Record<string, string | boolean>, key: string): boolean {
  return flags[key] === true || flags[key] === 'true';
}

function printHelp() {
  console.log(renderPandoraBanner());
  console.log(`  Uso:
    pandora <comando> [opções]

  Comandos:
    init          Inicializa o Vault local (--vault <dir> --seed-demo)
    list          Lista skills e agentes (--type skill|agent --status active|quarantine --tag <t>)
    search <q>    Busca full-text BM25 (--type skill|agent --full)
    show <id>     Exibe detalhes completos de uma skill ou agente
    create        Cria skill/agente (--type skill|agent --name "..." --desc "..." --body "..." | --body-file <f>)
    edit <id>     Atualiza metadados ou corpo (--name --desc --body --status)
    rm <id>       Remove uma skill ou agente da Pandora
    clone <url>   Clona de GitHub/Gist/URL/pasta para Quarentena + Security Scanner
    approve <id>  Aprova item da Quarentena (quarantine -> active)
    adopt         Importa skills/agentes dos Vaults locais existentes (--project <dir> --dry-run)
    compile <id>  Mostra preview compilado (--provider claude|codex|antigravity|gemini|jarvis|ultron|cursor|copilot|windsurf)
    sync          Sincroniza para provedores (--providers ... --scope global|project --project <dir> --symlink --dry-run)
    pack          Gerencia coleções: pack list | create --name "..." --skills a,b --agents c | apply <id> | rm <id>
    diff <id>     Mostra diff entre Pandora e o Vault do provedor (--provider <p>)
    pull <id>     Puxa edição manual do Vault do provedor de volta para a Pandora (--provider <p>)
    history <id>  Exibe histórico de revisões SemVer do item
    rollback <id> Restaura uma revisão anterior (--rev <id>)
    upgrade <id>  Verifica (--check) ou aplica atualização upstream com Security Scanner
    analytics     Exibe telemetria local (Top Skills/Agentes e acessos por canal)
    token         Gerencia tokens MCP HTTP: token list | create --name "..." --scope read|write|admin | revoke <id>
    export        Exporta Vault em pacote .zip verificado por SHA-256 (--out pandora-vault.zip)
    import <zip>  Importa pacote .zip com verificação SHA-256 e Security Scanner (--overwrite)
    git-sync      Sincroniza o Vault via Git (commit + pull --rebase + push) (--remote origin --branch main)
    status        Exibe provedores detectados, sincronizações e drift
    mcp-config    Gera snippet JSON pronto para configurar o MCP da Pandora
    doctor        Diagnóstico completo do Vault, índice e provedores
    ui            Sobe o servidor HTTP local do Core (porta 4305)
`);
}

function main() {
  const { positional, flags } = parseArgs(process.argv.slice(2));
  const cmd = positional[0];
  if (!cmd || cmd === 'help' || boolFlag(flags, 'help')) {
    printHelp();
    return;
  }

  const vault = strFlag(flags, 'vault');
  const asJson = boolFlag(flags, 'json');
  const client = new PandoraClient({ vault });

  switch (cmd) {
    case 'init': {
      const res = client.init(boolFlag(flags, 'seed-demo'));
      console.log(JSON.stringify(res, null, 2));
      return;
    }
    case 'list': {
      const res = client.list({
        type: strFlag(flags, 'type') as PandoraItemType | undefined,
        status: strFlag(flags, 'status') as PandoraStatus | undefined,
        tag: strFlag(flags, 'tag'),
      });
      if (asJson) {
        console.log(JSON.stringify(res, null, 2));
        return;
      }
      if (res.count === 0) {
        console.log('Nenhum item encontrado na Pandora.');
        return;
      }
      for (const item of res.items) {
        console.log(
          `${formatArtifactKindBadge(item.type)} ${item.id.padEnd(26)} ${formatVaultStatusBadge(item.status)} — ${item.description}`
        );
      }
      return;
    }
    case 'search': {
      const q = positional.slice(1).join(' ');
      const res = client.search(q, {
        type: strFlag(flags, 'type') as PandoraItemType | undefined,
        status: strFlag(flags, 'status') as PandoraStatus | undefined,
        full: boolFlag(flags, 'full'),
      });
      console.log(JSON.stringify(res, null, 2));
      return;
    }
    case 'show': {
      const id = positional[1];
      if (!id) throw new Error('Informe o <id> do item.');
      console.log(JSON.stringify(client.get(id), null, 2));
      return;
    }
    case 'create': {
      const name = strFlag(flags, 'name');
      const type = (strFlag(flags, 'type') || 'skill') as PandoraItemType;
      const description = strFlag(flags, 'desc') || '';
      const bodyFile = strFlag(flags, 'body-file');
      const body = bodyFile ? fs.readFileSync(bodyFile, 'utf-8') : strFlag(flags, 'body') || '';
      if (!name) throw new Error('Informe --name.');
      const tags = (strFlag(flags, 'tags') || '').split(',').map((s) => s.trim()).filter(Boolean);
      const triggers = (strFlag(flags, 'triggers') || '').split(',').map((s) => s.trim()).filter(Boolean);
      const res = client.create({
        id: strFlag(flags, 'id'),
        name,
        type,
        description,
        body,
        tags,
        triggers,
        status: (strFlag(flags, 'status') || 'active') as PandoraStatus,
        overwrite: boolFlag(flags, 'overwrite'),
      });
      console.log(JSON.stringify(res, null, 2));
      return;
    }
    case 'edit': {
      const id = positional[1];
      if (!id) throw new Error('Informe o <id> do item.');
      const updates: Record<string, unknown> = {};
      if (strFlag(flags, 'name')) updates.name = strFlag(flags, 'name');
      if (strFlag(flags, 'desc')) updates.description = strFlag(flags, 'desc');
      if (strFlag(flags, 'body')) updates.body = strFlag(flags, 'body');
      if (strFlag(flags, 'status')) updates.status = strFlag(flags, 'status');
      console.log(JSON.stringify(client.update(id, updates), null, 2));
      return;
    }
    case 'rm':
    case 'delete': {
      const id = positional[1];
      if (!id) throw new Error('Informe o <id> do item.');
      console.log(JSON.stringify(client.delete(id), null, 2));
      return;
    }
    case 'clone': {
      const src = positional[1];
      if (!src) throw new Error('Informe a URL ou caminho de origem.');
      const res = client.clone(src, {
        type: strFlag(flags, 'type') as PandoraItemType | undefined,
        id: strFlag(flags, 'id'),
        overwrite: boolFlag(flags, 'overwrite'),
      });
      console.log(JSON.stringify(res, null, 2));
      return;
    }
    case 'approve': {
      const id = positional[1];
      if (!id) throw new Error('Informe o <id> do item em quarentena.');
      console.log(JSON.stringify(client.approve(id), null, 2));
      return;
    }
    case 'adopt': {
      const res = client.adopt({
        projectDir: strFlag(flags, 'project'),
        dryRun: boolFlag(flags, 'dry-run'),
        overwrite: boolFlag(flags, 'overwrite'),
      });
      console.log(JSON.stringify(res, null, 2));
      return;
    }
    case 'compile': {
      const id = positional[1];
      const provider = (strFlag(flags, 'provider') || 'claude') as PandoraProvider;
      const scope = (strFlag(flags, 'scope') || 'global') as 'global' | 'project';
      if (!id) throw new Error('Informe o <id> do item.');
      console.log(JSON.stringify(client.compile(id, provider, scope), null, 2));
      return;
    }
    case 'sync': {
      const rawProv = strFlag(flags, 'providers') || strFlag(flags, 'provider') || 'claude,codex,antigravity';
      const providers = rawProv.split(',').map((s) => s.trim()).filter(Boolean) as PandoraProvider[];
      const rawItems = strFlag(flags, 'items');
      const itemIds = rawItems ? rawItems.split(',').map((s) => s.trim()).filter(Boolean) : undefined;
      const res = client.sync({
        providers,
        itemIds,
        scope: (strFlag(flags, 'scope') || 'global') as 'global' | 'project',
        projectDir: strFlag(flags, 'project'),
        useSymlink: boolFlag(flags, 'symlink'),
        dryRun: boolFlag(flags, 'dry-run'),
      });
      console.log(JSON.stringify(res, null, 2));
      return;
    }
    case 'pack': {
      const sub = positional[1] || 'list';
      if (sub === 'list') {
        console.log(JSON.stringify(client.listPacks(), null, 2));
        return;
      }
      if (sub === 'create') {
        const name = strFlag(flags, 'name');
        if (!name) throw new Error('Informe --name para criar o pack.');
        const skills = (strFlag(flags, 'skills') || '').split(',').map((s) => s.trim()).filter(Boolean);
        const agents = (strFlag(flags, 'agents') || '').split(',').map((s) => s.trim()).filter(Boolean);
        const providers = (strFlag(flags, 'providers') || 'claude,codex,antigravity')
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean) as PandoraProvider[];
        console.log(
          JSON.stringify(
            client.createPack({
              id: strFlag(flags, 'id'),
              name,
              description: strFlag(flags, 'desc') || '',
              skills,
              agents,
              providers,
            }),
            null,
            2
          )
        );
        return;
      }
      if (sub === 'apply') {
        const packId = positional[2];
        if (!packId) throw new Error('Informe o <packId> para aplicar.');
        const rawProv = strFlag(flags, 'providers');
        const providers = rawProv
          ? (rawProv.split(',').map((s) => s.trim()).filter(Boolean) as PandoraProvider[])
          : undefined;
        console.log(
          JSON.stringify(
            client.applyPack(packId, {
              providers,
              scope: (strFlag(flags, 'scope') || 'project') as 'global' | 'project',
              projectDir: strFlag(flags, 'project'),
              useSymlink: boolFlag(flags, 'symlink'),
              dryRun: boolFlag(flags, 'dry-run'),
            }),
            null,
            2
          )
        );
        return;
      }
      if (sub === 'rm' || sub === 'delete') {
        const packId = positional[2];
        if (!packId) throw new Error('Informe o <packId> para remover.');
        console.log(JSON.stringify(client.deletePack(packId), null, 2));
        return;
      }
      throw new Error(`Subcomando pack desconhecido: ${sub}`);
    }
    case 'diff': {
      const id = positional[1];
      const provider = (strFlag(flags, 'provider') || 'claude') as PandoraProvider;
      if (!id) throw new Error('Informe o <id> do item.');
      const res = client.diff(id, provider);
      console.log(asJson ? JSON.stringify(res, null, 2) : res.diff || 'Sem diferenças (sincronizado).');
      return;
    }
    case 'pull': {
      const id = positional[1];
      const provider = (strFlag(flags, 'provider') || 'claude') as PandoraProvider;
      if (!id) throw new Error('Informe o <id> do item.');
      console.log(JSON.stringify(client.pull(id, provider), null, 2));
      return;
    }
    case 'history': {
      const id = positional[1];
      if (!id) throw new Error('Informe o <id> do item.');
      console.log(JSON.stringify(client.history(id), null, 2));
      return;
    }
    case 'rollback': {
      const id = positional[1];
      const rev = Number(strFlag(flags, 'rev'));
      if (!id || !rev) throw new Error('Informe <id> e --rev <numero>.');
      console.log(JSON.stringify(client.rollback(id, rev), null, 2));
      return;
    }
    case 'upgrade': {
      const id = positional[1];
      if (!id) throw new Error('Informe o <id> do item clonado.');
      if (boolFlag(flags, 'check')) {
        console.log(JSON.stringify(client.checkUpdate(id), null, 2));
      } else {
        console.log(JSON.stringify(client.upgrade(id), null, 2));
      }
      return;
    }
    case 'analytics': {
      console.log(JSON.stringify(client.analytics(), null, 2));
      return;
    }
    case 'token': {
      const sub = positional[1] || 'list';
      if (sub === 'list') {
        console.log(JSON.stringify(client.listTokens(), null, 2));
        return;
      }
      if (sub === 'create') {
        const name = strFlag(flags, 'name') || 'mcp-client';
        const scope = (strFlag(flags, 'scope') || 'write') as 'read' | 'write';
        console.log(JSON.stringify(client.createToken(name, scope), null, 2));
        return;
      }
      if (sub === 'revoke' || sub === 'rm') {
        const tid = positional[2];
        if (!tid) throw new Error('Informe o <tokenId> para revogar.');
        console.log(JSON.stringify(client.revokeToken(tid), null, 2));
        return;
      }
      throw new Error(`Subcomando token desconhecido: ${sub}`);
    }
    case 'export': {
      const outPath = strFlag(flags, 'out') || 'pandora-vault.zip';
      console.log(JSON.stringify(client.exportBundle(outPath), null, 2));
      return;
    }
    case 'import': {
      const inPath = positional[1];
      if (!inPath) throw new Error('Informe o arquivo .zip para importar.');
      console.log(
        JSON.stringify(
          client.importBundle(inPath, {
            overwrite: boolFlag(flags, 'overwrite'),
            allowUnsafe: boolFlag(flags, 'allow-unsafe'),
          }),
          null,
          2
        )
      );
      return;
    }
    case 'git-sync': {
      console.log(
        JSON.stringify(
          client.gitSync({
            remote: strFlag(flags, 'remote'),
            branch: strFlag(flags, 'branch'),
            message: strFlag(flags, 'message'),
          }),
          null,
          2
        )
      );
      return;
    }
    case 'status': {
      console.log(JSON.stringify(client.status(strFlag(flags, 'provider') as PandoraProvider | undefined), null, 2));
      return;
    }
    case 'mcp-config': {
      console.log(JSON.stringify(client.mcpConfig(), null, 2));
      return;
    }
    case 'doctor': {
      console.log(JSON.stringify(client.doctor(), null, 2));
      return;
    }
    case 'ui': {
      const port = strFlag(flags, 'port') || '4305';
      const runHttp = path.join(REPO_ROOT, 'services', 'pandora-core', 'run_http.py');
      const pyArgs = [runHttp, '--port', port];
      if (vault) pyArgs.push('--vault', vault);
      if (boolFlag(flags, 'seed-demo')) pyArgs.push('--seed-demo');
      const child = spawn(process.platform === 'win32' ? 'python' : 'python3', pyArgs, { stdio: 'inherit' });
      child.on('exit', (code) => process.exit(code ?? 0));
      return;
    }
    default:
      throw new Error(`Comando desconhecido: '${cmd}'. Execute 'pandora help'.`);
  }
}

try {
  main();
} catch (err) {
  console.error(`Erro: ${err instanceof Error ? err.message : String(err)}`);
  process.exit(1);
}

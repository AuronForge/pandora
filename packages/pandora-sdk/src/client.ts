import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export type PandoraItemType = 'skill' | 'agent';
export type PandoraStatus = 'draft' | 'quarantine' | 'active' | 'archived';
export type PandoraProvider =
  | 'claude'
  | 'codex'
  | 'antigravity'
  | 'gemini'
  | 'jarvis'
  | 'ultron'
  | 'cursor'
  | 'copilot'
  | 'windsurf';

export interface PandoraPack {
  id: string;
  name: string;
  description: string;
  skills: string[];
  agents: string[];
  providers: string[];
  tags: string[];
  filePath: string;
  updatedAt: string;
}

export interface PandoraItem {
  id: string;
  name: string;
  type: PandoraItemType;
  status: PandoraStatus;
  version: string;
  description: string;
  body?: string;
  tags: string[];
  triggers: string[];
  compatibleProviders: string[];
  modelTier: 'fast' | 'balanced' | 'reasoning';
  readonly: boolean;
  tools: string[];
  skills: string[];
  area: string;
  stages: string[];
  filePath: string;
  updatedAt: string;
  quarantineReport?: ScanReport | null;
}

export interface ScanFinding {
  rule_id: string;
  severity: 'low' | 'medium' | 'high';
  message: string;
  file: string;
  line?: number | null;
  snippet?: string;
}

export interface ScanReport {
  safe: boolean;
  riskLevel: 'clean' | 'low' | 'medium' | 'high';
  findings: ScanFinding[];
  executableFiles: string[];
}

export interface PandoraClientOptions {
  vault?: string;
  pythonBin?: string;
  coreSrcPath?: string;
}

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_CORE_SRC = path.resolve(__dirname, '../../../services/pandora-core/src');

export class PandoraClient {
  private readonly vault?: string;
  private readonly pythonBin: string;
  private readonly coreSrcPath: string;

  constructor(options: PandoraClientOptions = {}) {
    this.vault = options.vault;
    this.pythonBin = options.pythonBin ?? (process.platform === 'win32' ? 'python' : 'python3');
    this.coreSrcPath = options.coreSrcPath ?? DEFAULT_CORE_SRC;
  }

  private callBridge<T = unknown>(action: string, payload: Record<string, unknown> = {}): T {
    const req = JSON.stringify({
      action,
      payload: {
        ...(this.vault ? { vault: this.vault } : {}),
        ...payload,
      },
    });

    const env = {
      ...process.env,
      PYTHONPATH: this.coreSrcPath,
      PYTHONIOENCODING: 'utf-8',
    };

    const proc = spawnSync(this.pythonBin, ['-m', 'pandora_core.bridge'], {
      input: req,
      encoding: 'utf-8',
      env,
      maxBuffer: 10 * 1024 * 1024,
    });

    const stdout = (proc.stdout || '').trim();
    if (!stdout) {
      throw new Error(proc.stderr || `Pandora bridge failed with exit code ${proc.status}`);
    }

    const parsed = JSON.parse(stdout) as { ok: boolean; data?: T; error?: string };
    if (!parsed.ok) {
      throw new Error(parsed.error || 'Erro desconhecido no Pandora Core.');
    }
    return parsed.data as T;
  }

  init(seedDemo = false) {
    return this.callBridge<{ vault: string; indexedCount: number; seeded: string[] }>('init', { seedDemo });
  }

  list(filters: { type?: PandoraItemType; status?: PandoraStatus; tag?: string; limit?: number } = {}) {
    return this.callBridge<{ count: number; items: PandoraItem[] }>('list', filters);
  }

  search(query: string, opts: { type?: PandoraItemType; status?: PandoraStatus; limit?: number; full?: boolean } = {}) {
    return this.callBridge<{ count: number; results: PandoraItem[] }>('search', { query, ...opts });
  }

  get(id: string) {
    return this.callBridge<PandoraItem>('get', { id });
  }

  create(input: {
    id?: string;
    name: string;
    type: PandoraItemType;
    description: string;
    body: string;
    status?: PandoraStatus;
    tags?: string[];
    triggers?: string[];
    modelTier?: 'fast' | 'balanced' | 'reasoning';
    readonly?: boolean;
    tools?: string[];
    skills?: string[];
    overwrite?: boolean;
  }) {
    return this.callBridge<PandoraItem>('create', input);
  }

  update(id: string, updates: Record<string, unknown>) {
    return this.callBridge<PandoraItem>('update', { id, updates });
  }

  delete(id: string) {
    return this.callBridge<{ deleted: string; type: string }>('delete', { id });
  }

  clone(source: string, opts: { type?: PandoraItemType; id?: string; overwrite?: boolean } = {}) {
    return this.callBridge<{ item: PandoraItem; scanReport: ScanReport }>('clone', { source, ...opts });
  }

  approve(id: string) {
    return this.callBridge<{ approved: boolean; item: PandoraItem }>('approve', { id });
  }

  compile(id: string, provider: PandoraProvider, scope: 'global' | 'project' = 'global') {
    return this.callBridge<{ itemId: string; provider: string; scope: string; files: Array<{ relativePath: string; content: string; mode: string }> }>('compile', {
      id,
      provider,
      scope,
    });
  }

  sync(opts: {
    providers: PandoraProvider[];
    itemIds?: string[];
    scope?: 'global' | 'project';
    projectDir?: string;
    useSymlink?: boolean;
    dryRun?: boolean;
  }) {
    return this.callBridge<{ dryRun: boolean; count: number; operations: Array<Record<string, unknown>> }>('sync', opts);
  }

  adopt(opts: { projectDir?: string; dryRun?: boolean; overwrite?: boolean } = {}) {
    return this.callBridge<{ dryRun: boolean; found: number; adoptedCount: number; skippedCount: number }>('adopt', opts);
  }

  status(provider?: PandoraProvider) {
    return this.callBridge<Record<string, unknown>>('status', { provider });
  }

  doctor() {
    return this.callBridge<Record<string, unknown>>('doctor');
  }

  mcpConfig() {
    return this.callBridge<Record<string, unknown>>('mcp-config');
  }

  listPacks() {
    return this.callBridge<{ count: number; packs: PandoraPack[] }>('pack-list');
  }

  createPack(input: {
    id?: string;
    name: string;
    description?: string;
    skills?: string[];
    agents?: string[];
    providers?: PandoraProvider[];
    tags?: string[];
    overwrite?: boolean;
  }) {
    return this.callBridge<PandoraPack>('pack-create', input);
  }

  applyPack(
    packId: string,
    opts: {
      providers?: PandoraProvider[];
      scope?: 'global' | 'project';
      projectDir?: string;
      useSymlink?: boolean;
      dryRun?: boolean;
    } = {}
  ) {
    return this.callBridge<{ dryRun: boolean; count: number; packId: string; operations: Array<Record<string, unknown>> }>(
      'pack-apply',
      { packId, ...opts }
    );
  }

  deletePack(packId: string) {
    return this.callBridge<{ deleted: string }>('pack-delete', { packId });
  }

  diff(id: string, provider: PandoraProvider) {
    return this.callBridge<{ itemId: string; provider: string; hasDiff: boolean; diff: string; targetPath: string }>(
      'diff',
      { id, provider }
    );
  }

  pull(id: string, provider: PandoraProvider) {
    return this.callBridge<{ pulled: boolean; item: PandoraItem; provider: string }>('pull', { id, provider });
  }

  history(id: string, limit = 25) {
    return this.callBridge<{ itemId: string; count: number; revisions: Array<Record<string, unknown>> }>('history', {
      id,
      limit,
    });
  }

  rollback(id: string, revisionId: number) {
    return this.callBridge<PandoraItem>('rollback', { id, revisionId });
  }

  checkUpdate(id: string) {
    return this.callBridge<{
      itemId: string;
      sourceUrl: string;
      hasUpdate: boolean;
      diff: string;
      scanReport: ScanReport;
    }>('check-update', { id });
  }

  upgrade(id: string) {
    return this.callBridge<{
      upgraded: boolean;
      quarantined?: boolean;
      item: PandoraItem | null;
      scanReport: ScanReport;
      diff?: string;
    }>('upgrade', { id });
  }

  analytics(limit = 15) {
    return this.callBridge<{
      totalEvents: number;
      topItems: Array<{ itemId: string; hits: number; lastUsed: string }>;
      byChannel: Record<string, number>;
      byEvent: Record<string, number>;
    }>('analytics', { limit });
  }

  listTokens() {
    return this.callBridge<{
      tokens: Array<{ id: string; name: string; prefix: string; scope: string; createdAt: string }>;
    }>('token-list');
  }

  createToken(name: string, scope: 'read' | 'write' = 'write') {
    return this.callBridge<{ id: string; name: string; prefix: string; scope: string; token: string }>(
      'token-create',
      { name, scope }
    );
  }

  revokeToken(tokenId: string) {
    return this.callBridge<{ revoked: string }>('token-revoke', { tokenId });
  }

  exportBundle(outPath: string, opts: { itemIds?: string[]; includePacks?: boolean } = {}) {
    return this.callBridge<{ outputPath: string; bytes: number; manifest: Record<string, unknown> }>('export', {
      outPath,
      ...opts,
    });
  }

  importBundle(inPath: string, opts: { overwrite?: boolean; allowUnsafe?: boolean } = {}) {
    return this.callBridge<{ importedItems: Array<Record<string, unknown>>; importedPacks: string[]; skipped: Array<Record<string, string>> }>(
      'import',
      { inPath, ...opts }
    );
  }

  gitSync(opts: { remote?: string; branch?: string; message?: string } = {}) {
    return this.callBridge<{ vault: string; committed: boolean; pull: string; push: string }>('git-sync', opts);
  }
}

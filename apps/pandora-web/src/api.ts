export type ItemType = 'skill' | 'agent';
export type ItemStatus = 'draft' | 'quarantine' | 'active' | 'archived';
export type ProviderId =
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
  providers: ProviderId[];
  tags: string[];
  filePath: string;
  updatedAt: string;
}

export interface ItemRevision {
  revisionId: number;
  itemId: string;
  version: string;
  name: string;
  description: string;
  reason: string;
  createdAt: string;
}

export interface SyncDiffData {
  itemId: string;
  provider: string;
  targetPath: string;
  hasDiff: boolean;
  diff: string;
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

export interface PandoraItem {
  id: string;
  name: string;
  type: ItemType;
  status: ItemStatus;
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
  origin?: { kind?: string; source_url?: string | null; source_ref?: string | null };
  quarantineReport?: ScanReport | null;
  score?: number;
  matchedVia?: string;
}

export interface AnalyticsData {
  totalEvents: number;
  topItems: Array<{ itemId: string; hits: number; lastUsed: string }>;
  byChannel: Record<string, number>;
  byEvent: Record<string, number>;
}

export interface TokenRecord {
  id: string;
  name: string;
  prefix: string;
  scope: 'read' | 'write';
  createdAt: string;
  token?: string;
}

export interface ProviderInfo {
  provider: ProviderId;
  displayName: string;
  supportsGlobal: boolean;
  supportsProject: boolean;
  globalRoot: string | null;
  detected: boolean;
}

export interface SyncStatusEntry {
  itemId: string;
  itemType: string;
  provider: string;
  scope: string;
  targetPath: string;
  syncMode: string;
  syncedAt: string;
  state: 'synced' | 'drifted' | 'missing';
}

export interface HealthData {
  status: string;
  version: string;
  vault: string;
  counts: { total: number; skills: number; agents: number; quarantine: number; packs?: number };
}

const API_BASE = (import.meta.env.VITE_PANDORA_API as string | undefined) || '';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers || {}),
    },
  });
  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.error || `Erro HTTP ${resp.status}`);
  }
  return data as T;
}

export const api = {
  health: () => request<HealthData>('/api/health'),
  listItems: (params: { q?: string; type?: string; status?: string } = {}) => {
    const qs = new URLSearchParams();
    if (params.q) qs.set('q', params.q);
    if (params.type) qs.set('type', params.type);
    if (params.status) qs.set('status', params.status);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<{ count: number; items: PandoraItem[] }>(`/api/items${suffix}`);
  },
  getItem: (id: string) => request<PandoraItem>(`/api/items/${encodeURIComponent(id)}`),
  createItem: (payload: Record<string, unknown>) =>
    request<{ item: PandoraItem; scanReport: ScanReport }>('/api/items', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateItem: (id: string, payload: Record<string, unknown>) =>
    request<{ item: PandoraItem }>(`/api/items/${encodeURIComponent(id)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  deleteItem: (id: string) =>
    request<{ deleted: string }>(`/api/items/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  compileItem: (id: string, provider: ProviderId, scope: 'global' | 'project') =>
    request<{ files: Array<{ relativePath: string; content: string; mode: string }> }>(
      `/api/items/${encodeURIComponent(id)}/compile?provider=${provider}&scope=${scope}`
    ),
  cloneItem: (source: string, type?: ItemType) =>
    request<{ item: PandoraItem; scanReport: ScanReport }>('/api/clone', {
      method: 'POST',
      body: JSON.stringify({ source, type: type || undefined }),
    }),
  approveItem: (id: string) =>
    request<{ approved: boolean; item: PandoraItem }>(`/api/items/${encodeURIComponent(id)}/approve`, {
      method: 'POST',
    }),
  providers: () => request<{ providers: ProviderInfo[] }>('/api/providers'),
  syncStatus: () => request<{ total: number; drifted: number; missing: number; entries: SyncStatusEntry[] }>('/api/sync/status'),
  sync: (payload: {
    providers: ProviderId[];
    itemIds?: string[];
    scope: 'global' | 'project';
    projectDir?: string;
    useSymlink?: boolean;
    dryRun?: boolean;
  }) =>
    request<{ count: number; operations: Array<Record<string, unknown>> }>('/api/sync', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  adopt: (projectDir?: string) =>
    request<{ found: number; adoptedCount: number; skippedCount: number }>('/api/adopt', {
      method: 'POST',
      body: JSON.stringify({ projectDir: projectDir || undefined }),
    }),
  mcpConfig: () =>
    request<{
      vault: string;
      runMcp: string;
      snippet: Record<string, unknown>;
      httpSnippet?: Record<string, unknown>;
    }>('/api/mcp/config'),
  analytics: () => request<AnalyticsData>('/api/analytics'),
  listTokens: () => request<{ tokens: TokenRecord[] }>('/api/tokens'),
  createToken: (name: string, scope: 'read' | 'write') =>
    request<TokenRecord>('/api/tokens', {
      method: 'POST',
      body: JSON.stringify({ name, scope }),
    }),
  revokeToken: (tokenId: string) =>
    request<{ revoked: string }>(`/api/tokens/${encodeURIComponent(tokenId)}`, { method: 'DELETE' }),
  checkUpdate: (id: string) =>
    request<{ itemId: string; sourceUrl: string; hasUpdate: boolean; diff: string; scanReport: ScanReport }>(
      `/api/items/${encodeURIComponent(id)}/check-update`
    ),
  upgradeItem: (id: string) =>
    request<{ upgraded: boolean; quarantined?: boolean; item: PandoraItem; scanReport: ScanReport }>(
      `/api/items/${encodeURIComponent(id)}/upgrade`,
      { method: 'POST' }
    ),
  listPacks: () => request<{ count: number; packs: PandoraPack[] }>('/api/packs'),
  createPack: (payload: {
    id?: string;
    name: string;
    description: string;
    skills: string[];
    agents: string[];
    providers: ProviderId[];
  }) =>
    request<{ pack: PandoraPack }>('/api/packs', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  deletePack: (packId: string) =>
    request<{ deleted: string }>(`/api/packs/${encodeURIComponent(packId)}`, { method: 'DELETE' }),
  applyPack: (
    packId: string,
    payload: { providers?: ProviderId[]; scope: 'global' | 'project'; projectDir?: string; dryRun?: boolean }
  ) =>
    request<{ count: number; packId: string; operations: Array<Record<string, unknown>> }>(
      `/api/packs/${encodeURIComponent(packId)}/apply`,
      { method: 'POST', body: JSON.stringify(payload) }
    ),
  syncDiff: (itemId: string, provider: string) =>
    request<SyncDiffData>(
      `/api/sync/diff?itemId=${encodeURIComponent(itemId)}&provider=${encodeURIComponent(provider)}`
    ),
  syncPull: (itemId: string, provider: string) =>
    request<{ pulled: boolean; item: PandoraItem }>('/api/sync/pull', {
      method: 'POST',
      body: JSON.stringify({ itemId, provider }),
    }),
  listRevisions: (itemId: string) =>
    request<{ count: number; revisions: ItemRevision[] }>(`/api/items/${encodeURIComponent(itemId)}/revisions`),
  rollbackRevision: (itemId: string, revisionId: number) =>
    request<{ item: PandoraItem; rolledBackTo: number }>(`/api/items/${encodeURIComponent(itemId)}/rollback`, {
      method: 'POST',
      body: JSON.stringify({ revisionId }),
    }),
};

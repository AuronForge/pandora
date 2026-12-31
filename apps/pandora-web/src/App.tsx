import { useEffect, useState } from 'react';
import {
  Activity,
  ArrowDownToLine,
  Box,
  CheckCircle2,
  Copy,
  DownloadCloud,
  FileDiff,
  FolderSync,
  History,
  KeyRound,
  Layers,
  Moon,
  Plus,
  RefreshCw,
  RotateCcw,
  Search,
  ShieldAlert,
  Sun,
  Terminal,
  Trash2,
} from 'lucide-react';
import {
  api,
  type AnalyticsData,
  type HealthData,
  type ItemRevision,
  type ItemType,
  type PandoraItem,
  type PandoraPack,
  type ProviderId,
  type ProviderInfo,
  type SyncDiffData,
  type SyncStatusEntry,
  type TokenRecord,
} from './api';

type TabId = 'catalog' | 'packs' | 'sync' | 'quarantine' | 'mcp';

const ALL_PROVIDERS: ProviderId[] = [
  'claude',
  'codex',
  'antigravity',
  'gemini',
  'jarvis',
  'ultron',
  'cursor',
  'copilot',
  'windsurf',
];

export function App() {
  const [theme, setTheme] = useState<'dark' | 'light'>(() => {
    const saved = localStorage.getItem('pandora-theme');
    return saved === 'light' ? 'light' : 'dark';
  });
  const [tab, setTab] = useState<TabId>('catalog');

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('pandora-theme', theme);
  }, [theme]);
  const [health, setHealth] = useState<HealthData | null>(null);
  const [items, setItems] = useState<PandoraItem[]>([]);
  const [query, setQuery] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [editing, setEditing] = useState<PandoraItem | null>(null);
  const [isNew, setIsNew] = useState(false);

  // Preview compile & revisions
  const [previewProvider, setPreviewProvider] = useState<ProviderId>('claude');
  const [compiledFiles, setCompiledFiles] = useState<Array<{ relativePath: string; content: string; mode: string }>>([]);
  const [revisions, setRevisions] = useState<ItemRevision[]>([]);

  // Packs
  const [packs, setPacks] = useState<PandoraPack[]>([]);
  const [newPackName, setNewPackName] = useState('');
  const [newPackDesc, setNewPackDesc] = useState('');
  const [newPackSkills, setNewPackSkills] = useState('');
  const [newPackAgents, setNewPackAgents] = useState('');

  // Providers & sync
  const [providers, setProviders] = useState<ProviderInfo[]>([]);
  const [selectedProviders, setSelectedProviders] = useState<ProviderId[]>(['claude', 'codex', 'antigravity']);
  const [syncScope, setSyncScope] = useState<'global' | 'project'>('project');
  const [projectDir, setProjectDir] = useState('');
  const [useSymlink, setUseSymlink] = useState(false);
  const [syncEntries, setSyncEntries] = useState<SyncStatusEntry[]>([]);
  const [activeDiff, setActiveDiff] = useState<SyncDiffData | null>(null);

  // Clone & quarantine
  const [cloneSource, setCloneSource] = useState('');
  const [cloneType, setCloneType] = useState<'' | ItemType>('');
  const [quarantineItems, setQuarantineItems] = useState<PandoraItem[]>([]);

  // MCP, Tokens & Analytics
  const [mcpData, setMcpData] = useState<{
    vault: string;
    runMcp: string;
    snippet: Record<string, unknown>;
    httpSnippet?: Record<string, unknown>;
  } | null>(null);
  const [tokens, setTokens] = useState<TokenRecord[]>([]);
  const [newTokenName, setNewTokenName] = useState('');
  const [newTokenScope, setNewTokenScope] = useState<'write' | 'read'>('write');
  const [createdToken, setCreatedToken] = useState<string | null>(null);
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(null);
  const [upstreamCheck, setUpstreamCheck] = useState<{
    itemId: string;
    hasUpdate: boolean;
    diff: string;
    riskLevel: string;
  } | null>(null);

  // Feedback
  const [toast, setToast] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  function notify(kind: 'ok' | 'err', text: string) {
    setToast({ kind, text });
  }

  async function refreshAll() {
    try {
      const [h, listRes, qRes, provRes, syncRes, mcpRes, packsRes, tokRes, anaRes] = await Promise.all([
        api.health(),
        api.listItems({ q: query, type: typeFilter || undefined }),
        api.listItems({ status: 'quarantine' }),
        api.providers(),
        api.syncStatus(),
        api.mcpConfig(),
        api.listPacks(),
        api.listTokens(),
        api.analytics(),
      ]);
      setHealth(h);
      setItems(listRes.items);
      setQuarantineItems(qRes.items);
      setProviders(provRes.providers);
      setSyncEntries(syncRes.entries);
      setMcpData(mcpRes);
      setPacks(packsRes.packs);
      setTokens(tokRes.tokens);
      setAnalytics(anaRes);
    } catch (err) {
      notify('err', err instanceof Error ? err.message : 'Falha ao conectar ao Pandora Core (:4305).');
    }
  }

  useEffect(() => {
    void refreshAll();
  }, [query, typeFilter]);

  async function openItem(id: string) {
    try {
      const [full, comp, revRes] = await Promise.all([
        api.getItem(id),
        api.compileItem(id, previewProvider, 'project'),
        api.listRevisions(id),
      ]);
      setSelectedId(id);
      setEditing(full);
      setIsNew(false);
      setCompiledFiles(comp.files);
      setRevisions(revRes.revisions);
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    }
  }

  async function handleRollback(itemId: string, revisionId: number) {
    setBusy(true);
    try {
      await api.rollbackRevision(itemId, revisionId);
      notify('ok', `Item '${itemId}' restaurado para a revisão #${revisionId}.`);
      await refreshAll();
      await openItem(itemId);
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleCreatePack() {
    if (!newPackName.trim()) return;
    setBusy(true);
    try {
      const res = await api.createPack({
        name: newPackName.trim(),
        description: newPackDesc.trim(),
        skills: newPackSkills.split(',').map((s) => s.trim()).filter(Boolean),
        agents: newPackAgents.split(',').map((s) => s.trim()).filter(Boolean),
        providers: selectedProviders,
      });
      notify('ok', `Pack '${res.pack.id}' criado com sucesso.`);
      setNewPackName('');
      setNewPackDesc('');
      setNewPackSkills('');
      setNewPackAgents('');
      await refreshAll();
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleApplyPack(packId: string, dryRun = false) {
    setBusy(true);
    try {
      const res = await api.applyPack(packId, {
        scope: syncScope,
        projectDir: syncScope === 'project' && projectDir.trim() ? projectDir.trim() : undefined,
        dryRun,
      });
      notify(
        'ok',
        dryRun
          ? `Dry-run do Pack '${packId}': ${res.count} arquivo(s) seriam sincronizados.`
          : `Pack '${packId}' aplicado: ${res.count} arquivo(s) sincronizados.`
      );
      await refreshAll();
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleDeletePack(packId: string) {
    setBusy(true);
    try {
      await api.deletePack(packId);
      notify('ok', `Pack '${packId}' removido.`);
      await refreshAll();
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleShowDiff(itemId: string, provider: string) {
    setBusy(true);
    try {
      const d = await api.syncDiff(itemId, provider);
      setActiveDiff(d);
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handlePull(itemId: string, provider: string) {
    setBusy(true);
    try {
      const res = await api.syncPull(itemId, provider);
      notify('ok', `Alterações de '${itemId}' puxadas de '${provider}' para a Pandora (v${res.item.version}).`);
      setActiveDiff(null);
      await refreshAll();
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleCheckUpdate(itemId: string) {
    setBusy(true);
    try {
      const res = await api.checkUpdate(itemId);
      setUpstreamCheck({
        itemId,
        hasUpdate: res.hasUpdate,
        diff: res.diff,
        riskLevel: res.scanReport.riskLevel,
      });
      notify(
        'ok',
        res.hasUpdate
          ? `Atualização upstream encontrada para '${itemId}' (risco: ${res.scanReport.riskLevel.toUpperCase()}).`
          : `'${itemId}' já está atualizado com a origem.`
      );
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleUpgrade(itemId: string) {
    setBusy(true);
    try {
      const res = await api.upgradeItem(itemId);
      notify(
        'ok',
        res.quarantined
          ? `Upgrade aplicado em QUARENTENA (risco detectado pelo Scanner).`
          : `Upgrade aplicado com sucesso para '${itemId}'!`
      );
      setUpstreamCheck(null);
      await refreshAll();
      await openItem(itemId);
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleCreateToken() {
    setBusy(true);
    try {
      const tok = await api.createToken(newTokenName.trim() || 'mcp-client', newTokenScope);
      setCreatedToken(tok.token || null);
      setNewTokenName('');
      notify('ok', `Token '${tok.name}' criado! Copie o valor exibido agora.`);
      await refreshAll();
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleRevokeToken(tokenId: string) {
    setBusy(true);
    try {
      await api.revokeToken(tokenId);
      notify('ok', `Token '${tokenId}' revogado.`);
      await refreshAll();
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    if (selectedId && !isNew) {
      api
        .compileItem(selectedId, previewProvider, 'project')
        .then((r) => setCompiledFiles(r.files))
        .catch(() => setCompiledFiles([]));
    }
  }, [previewProvider, selectedId, isNew]);

  function startCreate(type: ItemType) {
    setIsNew(true);
    setSelectedId(null);
    setCompiledFiles([]);
    setEditing({
      id: '',
      name: '',
      type,
      status: 'active',
      version: '1.0.0',
      description: '',
      body: type === 'skill' ? '# Nova Skill\n\n## Passos\n1. ...\n' : 'Você é um agente especialista em...\n',
      tags: [],
      triggers: [],
      compatibleProviders: ['all'],
      modelTier: 'balanced',
      readonly: false,
      tools: type === 'agent' ? ['read', 'search'] : [],
      skills: [],
      area: 'custom',
      stages: ['architect'],
      filePath: '',
      updatedAt: '',
    });
  }

  async function handleSave() {
    if (!editing) return;
    setBusy(true);
    try {
      if (isNew) {
        const res = await api.createItem({
          id: editing.id || undefined,
          name: editing.name,
          type: editing.type,
          description: editing.description,
          body: editing.body || '',
          status: editing.status,
          tags: editing.tags,
          triggers: editing.triggers,
          modelTier: editing.modelTier,
          readonly: editing.readonly,
          tools: editing.tools,
          skills: editing.skills,
          area: editing.area,
          stages: editing.stages,
        });
        notify('ok', `Item '${res.item.id}' criado com sucesso.`);
        await refreshAll();
        await openItem(res.item.id);
      } else {
        const res = await api.updateItem(editing.id, {
          name: editing.name,
          description: editing.description,
          body: editing.body || '',
          status: editing.status,
          tags: editing.tags,
          triggers: editing.triggers,
          modelTier: editing.modelTier,
          readonly: editing.readonly,
          tools: editing.tools,
          skills: editing.skills,
          area: editing.area,
          stages: editing.stages,
        });
        notify('ok', `Item '${res.item.id}' atualizado.`);
        await refreshAll();
        await openItem(res.item.id);
      }
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(id: string) {
    setBusy(true);
    try {
      await api.deleteItem(id);
      notify('ok', `Item '${id}' removido.`);
      if (selectedId === id) {
        setSelectedId(null);
        setEditing(null);
      }
      await refreshAll();
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleClone() {
    if (!cloneSource.trim()) return;
    setBusy(true);
    try {
      const res = await api.cloneItem(cloneSource.trim(), cloneType || undefined);
      notify(
        'ok',
        `Clonado '${res.item.id}' em Quarentena (risco: ${res.scanReport.riskLevel.toUpperCase()}). Revise antes de aprovar.`
      );
      setCloneSource('');
      await refreshAll();
      await openItem(res.item.id);
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleApprove(id: string) {
    setBusy(true);
    try {
      await api.approveItem(id);
      notify('ok', `Item '${id}' aprovado e liberado para MCP e Sync.`);
      await refreshAll();
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleSync(dryRun = false) {
    setBusy(true);
    try {
      const res = await api.sync({
        providers: selectedProviders,
        scope: syncScope,
        projectDir: syncScope === 'project' && projectDir.trim() ? projectDir.trim() : undefined,
        useSymlink,
        dryRun,
      });
      notify(
        'ok',
        dryRun
          ? `Dry-run concluído: ${res.count} arquivo(s) seriam sincronizados.`
          : `Sync concluído: ${res.count} arquivo(s) sincronizados com sucesso.`
      );
      await refreshAll();
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleAdopt() {
    setBusy(true);
    try {
      const res = await api.adopt(projectDir.trim() || undefined);
      notify('ok', `Adopt concluído: ${res.adoptedCount} importados, ${res.skippedCount} já existiam.`);
      await refreshAll();
    } catch (err) {
      notify('err', err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  function toggleProvider(p: ProviderId) {
    setSelectedProviders((prev) => (prev.includes(p) ? prev.filter((x) => x !== p) : [...prev, p]));
  }

  return (
    <div className="app-bg">
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <img
            src={theme === 'dark' ? '/brand/pandora-horizontal-dark.svg' : '/brand/pandora-horizontal-light.svg'}
            alt="Pandora by AuronForge"
            className="brand-logo"
          />
          <p className="brand-tagline">Crie uma vez. Equipe todas as IAs.</p>
        </div>
        <div className="stats-row">
          <span className="stat-pill">
            Skills: <strong>{health?.counts.skills ?? 0}</strong>
          </span>
          <span className="stat-pill">
            Agentes: <strong>{health?.counts.agents ?? 0}</strong>
          </span>
          <span className={`stat-pill ${(health?.counts.quarantine ?? 0) > 0 ? 'warn' : ''}`}>
            Quarentena: <strong>{health?.counts.quarantine ?? 0}</strong>
          </span>
          <a className="btn" href="/api/bundle/export" download="pandora-vault.zip" title="Exportar Vault (.zip)">
            <DownloadCloud size={14} /> Exportar .zip
          </a>
          <button
            className="btn"
            onClick={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
            title="Alternar tema Claro / Escuro"
          >
            {theme === 'dark' ? <Sun size={14} /> : <Moon size={14} />}
          </button>
          <button className="btn" onClick={() => void refreshAll()} title="Atualizar">
            <RefreshCw size={14} /> Atualizar
          </button>
        </div>
      </header>

      {toast && <div className={`toast ${toast.kind}`}>{toast.text}</div>}

      <nav className="nav-tabs">
        <button className={`tab-btn ${tab === 'catalog' ? 'active' : ''}`} onClick={() => setTab('catalog')}>
          <Box size={16} /> Catálogo & Editor
        </button>
        <button className={`tab-btn ${tab === 'packs' ? 'active' : ''}`} onClick={() => setTab('packs')}>
          <Layers size={16} /> Packs ({packs.length})
        </button>
        <button className={`tab-btn ${tab === 'sync' ? 'active' : ''}`} onClick={() => setTab('sync')}>
          <FolderSync size={16} /> Provedores & Sync
        </button>
        <button className={`tab-btn ${tab === 'quarantine' ? 'active' : ''}`} onClick={() => setTab('quarantine')}>
          <ShieldAlert size={16} /> Clonar & Quarentena ({quarantineItems.length})
        </button>
        <button className={`tab-btn ${tab === 'mcp' ? 'active' : ''}`} onClick={() => setTab('mcp')}>
          <Terminal size={16} /> MCP Setup
        </button>
      </nav>

      {tab === 'catalog' && (
        <div className="grid-2">
          <section className="card">
            <div className="toolbar">
              <div style={{ flex: 1, position: 'relative' }}>
                <input
                  placeholder="Buscar skills e agentes..."
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
              </div>
              <select style={{ width: 115 }} value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
                <option value="">Todos</option>
                <option value="skill">Skills</option>
                <option value="agent">Agentes</option>
              </select>
            </div>

            <div className="toolbar">
              <button className="btn primary" style={{ flex: 1 }} onClick={() => startCreate('skill')}>
                <Plus size={14} /> Nova Skill
              </button>
              <button className="btn" style={{ flex: 1 }} onClick={() => startCreate('agent')}>
                <Plus size={14} /> Novo Agente
              </button>
            </div>

            <div className="item-list">
              {items.map((item) => (
                <button
                  key={item.id}
                  className={`item-row ${selectedId === item.id ? 'selected' : ''}`}
                  onClick={() => void openItem(item.id)}
                >
                  <div className="item-row-top">
                    <strong>{item.name}</strong>
                    <span className={`badge ${item.type}`}>{item.type}</span>
                  </div>
                  <p className="desc">{item.description || item.id}</p>
                  <div style={{ marginTop: 6, display: 'flex', gap: 6, alignItems: 'center' }}>
                    <span className={`badge ${item.status}`}>{item.status}</span>
                    <span className="desc mono">{item.id}</span>
                  </div>
                </button>
              ))}
              {items.length === 0 && (
                <p className="desc">
                  <Search size={14} /> Nenhum item encontrado.
                </p>
              )}
            </div>
          </section>

          <section className="card">
            {!editing ? (
              <p className="desc">Selecione uma Skill ou Agente à esquerda ou crie um novo item.</p>
            ) : (
              <div>
                <div className="item-row-top" style={{ marginBottom: 14 }}>
                  <h2 style={{ margin: 0 }}>
                    {isNew ? `Novo ${editing.type === 'skill' ? 'Skill' : 'Agente'}` : `${editing.name} `}
                    {!isNew && <span className="badge draft">v{editing.version}</span>}
                  </h2>
                  <div style={{ display: 'flex', gap: 8 }}>
                    {!isNew && editing.origin?.source_url && (
                      <button
                        className="btn"
                        disabled={busy}
                        onClick={() => void handleCheckUpdate(editing.id)}
                      >
                        <DownloadCloud size={14} /> Check Update
                      </button>
                    )}
                    {!isNew && (
                      <button className="btn danger" disabled={busy} onClick={() => void handleDelete(editing.id)}>
                        <Trash2 size={14} /> Remover
                      </button>
                    )}
                    <button className="btn primary" disabled={busy} onClick={() => void handleSave()}>
                      Salvar
                    </button>
                  </div>
                </div>

                {upstreamCheck && upstreamCheck.itemId === editing.id && (
                  <div className="toast ok" style={{ marginBottom: 14 }}>
                    <div className="item-row-top">
                      <strong>
                        Upstream Check ({upstreamCheck.hasUpdate ? 'Update disponível' : 'Atualizado'} · Risco:{' '}
                        {upstreamCheck.riskLevel.toUpperCase()})
                      </strong>
                      <div style={{ display: 'flex', gap: 8 }}>
                        {upstreamCheck.hasUpdate && (
                          <button
                            className="btn gold"
                            disabled={busy}
                            onClick={() => void handleUpgrade(editing.id)}
                          >
                            Aplicar Upgrade
                          </button>
                        )}
                        <button className="btn" onClick={() => setUpstreamCheck(null)}>
                          Fechar
                        </button>
                      </div>
                    </div>
                    {upstreamCheck.diff && <pre className="code-box">{upstreamCheck.diff}</pre>}
                  </div>
                )}

                <div className="field-row">
                  <div className="field">
                    <label>Nome</label>
                    <input
                      value={editing.name}
                      onChange={(e) => setEditing({ ...editing, name: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label>Status</label>
                    <select
                      value={editing.status}
                      onChange={(e) => setEditing({ ...editing, status: e.target.value as PandoraItem['status'] })}
                    >
                      <option value="active">active</option>
                      <option value="draft">draft</option>
                      <option value="quarantine">quarantine</option>
                      <option value="archived">archived</option>
                    </select>
                  </div>
                </div>

                <div className="field">
                  <label>Descrição</label>
                  <input
                    value={editing.description}
                    onChange={(e) => setEditing({ ...editing, description: e.target.value })}
                  />
                </div>

                <div className="field-row">
                  <div className="field">
                    <label>Tags (separadas por vírgula)</label>
                    <input
                      value={editing.tags.join(', ')}
                      onChange={(e) =>
                        setEditing({
                          ...editing,
                          tags: e.target.value.split(',').map((s) => s.trim()).filter(Boolean),
                        })
                      }
                    />
                  </div>
                  <div className="field">
                    <label>Triggers (separados por vírgula)</label>
                    <input
                      value={editing.triggers.join(', ')}
                      onChange={(e) =>
                        setEditing({
                          ...editing,
                          triggers: e.target.value.split(',').map((s) => s.trim()).filter(Boolean),
                        })
                      }
                    />
                  </div>
                </div>

                {editing.type === 'agent' && (
                  <div className="field-row">
                    <div className="field">
                      <label>Model Tier</label>
                      <select
                        value={editing.modelTier}
                        onChange={(e) =>
                          setEditing({ ...editing, modelTier: e.target.value as PandoraItem['modelTier'] })
                        }
                      >
                        <option value="fast">fast (haiku / flash)</option>
                        <option value="balanced">balanced (sonnet / pro)</option>
                        <option value="reasoning">reasoning (opus / pro)</option>
                      </select>
                    </div>
                    <div className="field">
                      <label>Tools (read, search, edit, terminal)</label>
                      <input
                        value={editing.tools.join(', ')}
                        onChange={(e) =>
                          setEditing({
                            ...editing,
                            tools: e.target.value.split(',').map((s) => s.trim()).filter(Boolean),
                          })
                        }
                      />
                    </div>
                  </div>
                )}

                <div className="field">
                  <label>Instruções / System Prompt (Markdown)</label>
                  <textarea
                    value={editing.body || ''}
                    onChange={(e) => setEditing({ ...editing, body: e.target.value })}
                  />
                </div>

                {!isNew && (
                  <div style={{ marginTop: 18, borderTop: '1px solid var(--border)', paddingTop: 14 }}>
                    <div className="item-row-top">
                      <h3 style={{ margin: 0 }}>Preview Compilado por Provedor</h3>
                      <select
                        style={{ width: 190 }}
                        value={previewProvider}
                        onChange={(e) => setPreviewProvider(e.target.value as ProviderId)}
                      >
                        {ALL_PROVIDERS.map((p) => (
                          <option key={p} value={p}>
                            {p}
                          </option>
                        ))}
                      </select>
                    </div>
                    {compiledFiles.map((cf) => (
                      <div key={cf.relativePath} style={{ marginTop: 10 }}>
                        <div className="desc mono" style={{ marginBottom: 4 }}>
                          {cf.relativePath} ({cf.mode})
                        </div>
                        <pre className="code-box">{cf.content}</pre>
                      </div>
                    ))}

                    <div style={{ marginTop: 20, borderTop: '1px solid var(--pandora-border)', paddingTop: 14 }}>
                      <h3 style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                        <History size={15} /> Histórico de Revisões SemVer ({revisions.length})
                      </h3>
                      {revisions.length === 0 ? (
                        <p className="desc">Nenhuma revisão anterior registrada ainda (cada edição cria um snapshot).</p>
                      ) : (
                        <table className="data-table">
                          <thead>
                            <tr>
                              <th>Rev</th>
                              <th>Versão</th>
                              <th>Motivo</th>
                              <th>Data</th>
                              <th>Ação</th>
                            </tr>
                          </thead>
                          <tbody>
                            {revisions.map((r) => (
                              <tr key={r.revisionId}>
                                <td className="mono">#{r.revisionId}</td>
                                <td className="mono">v{r.version}</td>
                                <td>{r.reason}</td>
                                <td className="mono">{r.createdAt.slice(0, 19).replace('T', ' ')}</td>
                                <td>
                                  <button
                                    className="btn"
                                    disabled={busy}
                                    onClick={() => void handleRollback(editing.id, r.revisionId)}
                                  >
                                    <RotateCcw size={13} /> Restaurar
                                  </button>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      )}
                    </div>
                  </div>
                )}
              </div>
            )}
          </section>
        </div>
      )}

      {tab === 'packs' && (
        <div className="card">
          <h2>Packs (Coleções de Skills & Agentes por Projeto)</h2>
          <p className="desc" style={{ marginBottom: 14 }}>
            Agrupe Skills, Agentes e Provedores em perfis reutilizáveis para equipar novos projetos em 1 clique.
          </p>

          <div className="field-row">
            <div className="field">
              <label>Nome do Novo Pack</label>
              <input
                placeholder="Ex.: Fullstack TypeScript + AppSec"
                value={newPackName}
                onChange={(e) => setNewPackName(e.target.value)}
              />
            </div>
            <div className="field">
              <label>Descrição</label>
              <input
                placeholder="Pacote padrão para projetos web..."
                value={newPackDesc}
                onChange={(e) => setNewPackDesc(e.target.value)}
              />
            </div>
          </div>

          <div className="field-row">
            <div className="field">
              <label>Skills (IDs separados por vírgula)</label>
              <input
                placeholder="appsec-pr-review, clean-api-designer"
                value={newPackSkills}
                onChange={(e) => setNewPackSkills(e.target.value)}
              />
            </div>
            <div className="field">
              <label>Agentes (IDs separados por vírgula)</label>
              <input
                placeholder="auronforge-architect"
                value={newPackAgents}
                onChange={(e) => setNewPackAgents(e.target.value)}
              />
            </div>
          </div>

          <div className="toolbar" style={{ marginBottom: 18 }}>
            <button className="btn primary" disabled={busy} onClick={() => void handleCreatePack()}>
              <Plus size={14} /> Criar Pack
            </button>
            <input
              style={{ flex: 1 }}
              placeholder="Pasta do projeto alvo para aplicar Packs (opcional)"
              value={projectDir}
              onChange={(e) => setProjectDir(e.target.value)}
            />
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {packs.map((pk) => (
              <div key={pk.id} className="item-row" style={{ cursor: 'default' }}>
                <div className="item-row-top">
                  <div>
                    <strong>{pk.name}</strong> <span className="desc mono">({pk.id})</span>
                  </div>
                  <div style={{ display: 'flex', gap: 8 }}>
                    <button className="btn" disabled={busy} onClick={() => void handleApplyPack(pk.id, true)}>
                      Simular
                    </button>
                    <button className="btn primary" disabled={busy} onClick={() => void handleApplyPack(pk.id, false)}>
                      <FolderSync size={14} /> Aplicar Pack
                    </button>
                    <button className="btn danger" disabled={busy} onClick={() => void handleDeletePack(pk.id)}>
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
                <p className="desc" style={{ marginBottom: 6 }}>{pk.description}</p>
                <div className="desc mono">
                  Skills: [{pk.skills.join(', ')}] · Agentes: [{pk.agents.join(', ')}] · Provedores: [{pk.providers.join(', ')}]
                </div>
              </div>
            ))}
            {packs.length === 0 && <p className="desc">Nenhum Pack cadastrado ainda.</p>}
          </div>
        </div>
      )}

      {tab === 'sync' && (
        <div className="card">
          <h2>Adaptadores & Sincronização Multi-Provedor</h2>
          <p className="desc" style={{ marginBottom: 14 }}>
            Selecione os provedores de destino. Por padrão a Pandora usa <strong>Cópia Gerenciada (SHA-256)</strong>{' '}
            para adaptar o formato exato de cada provedor e detectar drift sem exigir permissão de symlink no Windows.
          </p>

          <div className="providers-grid">
            {providers.map((p) => {
              const checked = selectedProviders.includes(p.provider);
              return (
                <div
                  key={p.provider}
                  className={`provider-card ${checked ? 'checked' : ''}`}
                  onClick={() => toggleProvider(p.provider)}
                >
                  <div className="item-row-top">
                    <strong>{p.displayName}</strong>
                    <span className={`badge ${p.detected ? 'active' : 'draft'}`}>
                      {p.detected ? 'Detectado' : 'Projeto'}
                    </span>
                  </div>
                  <p className="desc mono">{p.globalRoot || 'Escopo de projeto'}</p>
                </div>
              );
            })}
          </div>

          <div className="field-row">
            <div className="field">
              <label>Escopo de Sincronização</label>
              <select value={syncScope} onChange={(e) => setSyncScope(e.target.value as 'global' | 'project')}>
                <option value="project">Projeto (pasta específica)</option>
                <option value="global">Global (Vault do usuário)</option>
              </select>
            </div>
            <div className="field">
              <label>Pasta do Projeto (para escopo Projeto ou Adopt)</label>
              <input
                placeholder="Ex.: C:\Users\...\meu-projeto"
                value={projectDir}
                onChange={(e) => setProjectDir(e.target.value)}
              />
            </div>
          </div>

          <div className="toolbar" style={{ alignItems: 'center', marginBottom: 18 }}>
            <label style={{ display: 'inline-flex', alignItems: 'center', gap: 8, margin: 0, cursor: 'pointer' }}>
              <input
                type="checkbox"
                style={{ width: 'auto' }}
                checked={useSymlink}
                onChange={(e) => setUseSymlink(e.target.checked)}
              />
              Usar Symlink quando possível (--symlink)
            </label>
            <div style={{ flex: 1 }} />
            <button className="btn" disabled={busy} onClick={() => void handleAdopt()}>
              <DownloadCloud size={14} /> Adopt Vaults Locais
            </button>
            <button className="btn" disabled={busy} onClick={() => void handleSync(true)}>
              Simular (Dry-Run)
            </button>
            <button className="btn primary" disabled={busy} onClick={() => void handleSync(false)}>
              <FolderSync size={14} /> Sincronizar Agora
            </button>
          </div>

          <h3>Status & Drift de Sincronização</h3>
          {syncEntries.length === 0 ? (
            <p className="desc">Nenhuma sincronização registrada ainda neste Vault.</p>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Item</th>
                  <th>Provedor</th>
                  <th>Modo</th>
                  <th>Status</th>
                  <th>Destino</th>
                  <th>Ações</th>
                </tr>
              </thead>
              <tbody>
                {syncEntries.map((e, idx) => (
                  <tr key={`${e.itemId}-${e.provider}-${idx}`}>
                    <td className="mono">{e.itemId}</td>
                    <td>{e.provider}</td>
                    <td>{e.syncMode}</td>
                    <td>
                      <span className={`badge ${e.state}`}>{e.state}</span>
                    </td>
                    <td className="mono">{e.targetPath}</td>
                    <td>
                      <div style={{ display: 'flex', gap: 6 }}>
                        <button
                          className="btn"
                          disabled={busy}
                          onClick={() => void handleShowDiff(e.itemId, e.provider)}
                        >
                          <FileDiff size={13} /> Diff
                        </button>
                        {e.state === 'drifted' && (
                          <button
                            className="btn gold"
                            disabled={busy}
                            onClick={() => void handlePull(e.itemId, e.provider)}
                          >
                            <ArrowDownToLine size={13} /> Pull
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {activeDiff && (
            <div style={{ marginTop: 16, borderTop: '1px solid var(--pandora-border)', paddingTop: 14 }}>
              <div className="item-row-top">
                <h3 style={{ margin: 0 }}>
                  Diff: {activeDiff.itemId} ↔ {activeDiff.provider}
                </h3>
                <div style={{ display: 'flex', gap: 8 }}>
                  {activeDiff.hasDiff && (
                    <button
                      className="btn gold"
                      disabled={busy}
                      onClick={() => void handlePull(activeDiff.itemId, activeDiff.provider)}
                    >
                      <ArrowDownToLine size={14} /> Puxar p/ Pandora (Pull)
                    </button>
                  )}
                  <button className="btn" onClick={() => setActiveDiff(null)}>
                    Fechar
                  </button>
                </div>
              </div>
              <pre className="code-box">{activeDiff.diff || 'Sem diferenças (arquivo sincronizado).'}</pre>
            </div>
          )}
        </div>
      )}

      {tab === 'quarantine' && (
        <div className="card">
          <h2>Clonar da Internet & Quarentena de Segurança</h2>
          <p className="desc" style={{ marginBottom: 14 }}>
            Cole uma URL do GitHub (repositório, subpasta `/tree/...` ou arquivo `/blob/...`), GitHub Gist, URL raw ou
            caminho local. Todo item clonado passa pelo <strong>Security Scanner</strong> e fica em Quarentena até sua
            aprovação explícita.
          </p>

          <div className="toolbar">
            <input
              style={{ flex: 1 }}
              placeholder="https://github.com/owner/repo/tree/main/skills/minha-skill"
              value={cloneSource}
              onChange={(e) => setCloneSource(e.target.value)}
            />
            <select
              style={{ width: 130 }}
              value={cloneType}
              onChange={(e) => setCloneType(e.target.value as '' | ItemType)}
            >
              <option value="">Auto-detectar</option>
              <option value="skill">Skill</option>
              <option value="agent">Agente</option>
            </select>
            <button className="btn primary" disabled={busy} onClick={() => void handleClone()}>
              <DownloadCloud size={14} /> Clonar p/ Quarentena
            </button>
          </div>

          <h3 style={{ marginTop: 18 }}>Itens em Quarentena ({quarantineItems.length})</h3>
          {quarantineItems.length === 0 ? (
            <p className="desc">Nenhum item aguardando revisão de segurança.</p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {quarantineItems.map((q) => (
                <div key={q.id} className="item-row" style={{ cursor: 'default' }}>
                  <div className="item-row-top">
                    <div>
                      <strong>{q.name}</strong> <span className="desc mono">({q.id})</span>
                    </div>
                    <div style={{ display: 'flex', gap: 8 }}>
                      <button className="btn success" disabled={busy} onClick={() => void handleApprove(q.id)}>
                        <CheckCircle2 size={14} /> Aprovar
                      </button>
                      <button className="btn danger" disabled={busy} onClick={() => void handleDelete(q.id)}>
                        <Trash2 size={14} /> Rejeitar
                      </button>
                    </div>
                  </div>
                  <p className="desc">{q.description}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {tab === 'mcp' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          <div className="card">
            <div className="item-row-top">
              <h2>MCP Local (`stdio`) — Antigravity, Claude CLI, Codex & Ultron</h2>
              <button
                className="btn primary"
                onClick={() => {
                  if (mcpData) {
                    void navigator.clipboard.writeText(JSON.stringify(mcpData.snippet, null, 2));
                    notify('ok', 'Snippet MCP stdio copiado.');
                  }
                }}
              >
                <Copy size={14} /> Copiar stdio
              </button>
            </div>
            <p className="desc mono" style={{ marginBottom: 10 }}>
              Vault ativo: {mcpData?.vault || '—'} · 19 Tools MCP disponíveis
            </p>
            <pre className="code-box">{mcpData ? JSON.stringify(mcpData.snippet, null, 2) : 'Carregando...'}</pre>
          </div>

          <div className="card">
            <div className="item-row-top">
              <h2>MCP Remoto (`Streamable HTTP` · `POST /mcp`) & Tokens `pnd_...`</h2>
              <button
                className="btn"
                onClick={() => {
                  if (mcpData?.httpSnippet) {
                    void navigator.clipboard.writeText(JSON.stringify(mcpData.httpSnippet, null, 2));
                    notify('ok', 'Snippet MCP HTTP copiado.');
                  }
                }}
              >
                <Copy size={14} /> Copiar HTTP
              </button>
            </div>
            <pre className="code-box">
              {mcpData?.httpSnippet ? JSON.stringify(mcpData.httpSnippet, null, 2) : 'Carregando...'}
            </pre>

            <h3 style={{ marginTop: 16, display: 'flex', alignItems: 'center', gap: 6 }}>
              <KeyRound size={15} /> Gerenciar Tokens Bearer (`pnd_...`)
            </h3>
            <div className="toolbar">
              <input
                style={{ flex: 1 }}
                placeholder="Nome do cliente (ex.: Claude HTTP / Colega)"
                value={newTokenName}
                onChange={(e) => setNewTokenName(e.target.value)}
              />
              <select
                style={{ width: 150 }}
                value={newTokenScope}
                onChange={(e) => setNewTokenScope(e.target.value as 'write' | 'read')}
              >
                <option value="write">write (completo)</option>
                <option value="read">read (somente leitura)</option>
              </select>
              <button className="btn primary" disabled={busy} onClick={() => void handleCreateToken()}>
                <Plus size={14} /> Gerar Token
              </button>
            </div>

            {createdToken && (
              <div className="toast ok">
                <strong>Token gerado (copie agora, não será exibido novamente):</strong>{' '}
                <span className="mono">{createdToken}</span>
              </div>
            )}

            {tokens.length > 0 && (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Nome</th>
                    <th>Prefixo</th>
                    <th>Escopo</th>
                    <th>Criado em</th>
                    <th>Ação</th>
                  </tr>
                </thead>
                <tbody>
                  {tokens.map((t) => (
                    <tr key={t.id}>
                      <td>{t.name}</td>
                      <td className="mono">{t.prefix}...</td>
                      <td>
                        <span className="badge draft">{t.scope}</span>
                      </td>
                      <td className="mono">{t.createdAt.slice(0, 19).replace('T', ' ')}</td>
                      <td>
                        <button className="btn danger" disabled={busy} onClick={() => void handleRevokeToken(t.id)}>
                          Revogar
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          <div className="card">
            <h2 style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <Activity size={16} /> Telemetria Local (Top Skills & Agentes)
            </h2>
            <p className="desc" style={{ marginBottom: 12 }}>
              Total de acessos registrados: <strong>{analytics?.totalEvents ?? 0}</strong> · Canais:{' '}
              <span className="mono">{JSON.stringify(analytics?.byChannel ?? {})}</span>
            </p>
            {analytics && analytics.topItems.length > 0 ? (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Item</th>
                    <th>Hits</th>
                    <th>Último Uso</th>
                  </tr>
                </thead>
                <tbody>
                  {analytics.topItems.map((row) => (
                    <tr key={row.itemId}>
                      <td className="mono">{row.itemId}</td>
                      <td>
                        <strong>{row.hits}</strong>
                      </td>
                      <td className="mono">{row.lastUsed.slice(0, 19).replace('T', ' ')}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p className="desc">Nenhum acesso registrado ainda — abra itens ou consulte via MCP para ver métricas.</p>
            )}
          </div>
        </div>
      )}
    </div>
    </div>
  );
}

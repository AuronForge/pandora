import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { PandoraClient } from '../src/client.ts';

test('PandoraClient SDK: init, CRUD, search, compile, sync and doctor', () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'pandora-sdk-test-'));
  const vaultDir = path.join(tmpDir, 'vault');
  const projectDir = path.join(tmpDir, 'project');
  fs.mkdirSync(projectDir, { recursive: true });

  try {
    const client = new PandoraClient({ vault: vaultDir });
    const initRes = client.init(true);
    assert.ok(initRes.indexedCount >= 3);

    const created = client.create({
      name: 'SQL Tuning Expert',
      type: 'skill',
      description: 'Otimiza queries SQL e índices compostos.',
      body: '# SQL Tuning\nAnalise planos EXPLAIN ANALYZE antes de criar índices.',
      tags: ['sql', 'postgres'],
    });
    assert.equal(created.id, 'sql-tuning-expert');

    const hits = client.search('EXPLAIN');
    assert.ok(hits.results.some((r) => r.id === 'sql-tuning-expert'));

    const compiled = client.compile('auronforge-architect', 'claude', 'project');
    assert.equal(compiled.provider, 'claude');
    assert.ok(compiled.files.length >= 1);

    const syncRes = client.sync({
      providers: ['claude', 'codex', 'antigravity', 'jarvis', 'ultron'],
      scope: 'project',
      projectDir,
    });
    assert.ok(syncRes.count >= 5);

    const doc = client.doctor();
    assert.equal(doc.ok, true);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { REPO_ROOT, createBrowserContext, MockEvent } from './dom_harness.mjs';

function buildPatchedCoreJs() {
  // Generate the exact runtime CORE_JS including apply_recents_cache_patch from Python
  return execFileSync(
    'python3',
    ['-c', 'from app.ui.scripts.core import CORE_JS; from app.ui.scripts.recents_cache import apply_recents_cache_patch; print(apply_recents_cache_patch(CORE_JS))'],
    { cwd: REPO_ROOT, encoding: 'utf8', maxBuffer: 4 * 1024 * 1024 }
  );
}

test('recents_cache: hydrates sidebar from localStorage cache without refetching /api/history', async () => {
  const patchedCore = buildPatchedCoreJs();
  const env = createBrowserContext();
  const { document, localStorage, fetchCalls } = env;

  const sbList = document.createElement('ul');
  sbList.id = 'sbRecentsList';
  const sbViewAll = document.createElement('a');
  sbViewAll.id = 'sbViewAll';
  document.body.append(sbList, sbViewAll);

  // Pre-seed persistent recents cache (v2)
  localStorage.setItem('kyoko-sb-recents-v2', JSON.stringify({
    ts: Date.now(),
    jobs: [],
    hist: [
      { id: 'h1', name: 'Cached Linux Mint ISO', info_hash: 'cccc3333cccc3333cccc3333cccc3333cccc3333', _hist: true },
    ],
  }));

  env.runCode(patchedCore, 'web/core_patched.js');
  env.window.renderSidebarRecents([]);

  // Cached item is rendered immediately
  assert.ok(sbList.innerHTML.includes('Cached Linux Mint ISO'));
  // No /api/history network call was needed because cache is fresh
  const histCalls = fetchCalls.filter((c) => c.url.includes('/api/history'));
  assert.equal(histCalls.length, 0);
});

test('recents_cache: cross-tab storage event updates sidebar recents immediately', () => {
  const patchedCore = buildPatchedCoreJs();
  const env = createBrowserContext();
  const { document, localStorage } = env;

  const sbList = document.createElement('ul');
  sbList.id = 'sbRecentsList';
  document.body.append(sbList);

  env.runCode(patchedCore, 'web/core_patched.js');
  env.window.renderSidebarRecents([]);

  const updatedPayload = JSON.stringify({
    ts: Date.now(),
    jobs: [],
    hist: [
      { id: 'h2', name: 'Synced From Tab 2', info_hash: 'dddd4444dddd4444dddd4444dddd4444dddd4444', _hist: true },
    ],
  });
  localStorage.setItem('kyoko-sb-recents-v2', updatedPayload);
  env.window.dispatchEvent(new MockEvent('storage', {
    key: 'kyoko-sb-recents-v2',
    newValue: updatedPayload,
  }));

  assert.ok(sbList.innerHTML.includes('Synced From Tab 2'));
});

test('settings_guards: exposes backend and platform capability guard functions cleanly', () => {
  const env = createBrowserContext();
  const coreCode =
    fs.readFileSync(path.join(REPO_ROOT, 'app/ui/scripts/assets/core_part1.js'), 'utf8') +
    fs.readFileSync(path.join(REPO_ROOT, 'app/ui/scripts/assets/core_part2.js'), 'utf8') +
    fs.readFileSync(path.join(REPO_ROOT, 'app/ui/scripts/assets/core_part3.js'), 'utf8');
  env.runCode(coreCode, 'web/core.js');
  env.runFile('app/ui/scripts/assets/settings_guards.js');

  assert.equal(typeof env.window.kyApplyEngineBackendGuards, 'function');
  assert.equal(typeof env.window.kyApplyPlatformCapabilityGuards, 'function');
  assert.equal(typeof env.window.kyUpdateNotifBadge, 'function');
  // Calling with empty config should not throw
  env.window.kyApplyEngineBackendGuards({});
  env.window.kyApplyPlatformCapabilityGuards({});
});

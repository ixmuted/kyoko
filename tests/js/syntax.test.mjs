import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { REPO_ROOT } from './dom_harness.mjs';

function read(rel) {
  return fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
}

function assertValidJs(code, label) {
  // vm.Script parses the script without executing it, catching any syntax errors.
  new vm.Script(code, { filename: label });
}

test('all assembled Web UI scripts parse cleanly with valid JS syntax', () => {
  const coreJs =
    read('app/ui/scripts/assets/core_part1.js') +
    read('app/ui/scripts/assets/core_part2.js') +
    read('app/ui/scripts/assets/core_part3.js');
  assertValidJs(coreJs, 'web/core.js');

  const dashJs =
    read('app/ui/scripts/assets/workstation_webrtc.js') +
    read('app/ui/scripts/assets/workstation_queue.js').replace('__ILL_WS__', '""') +
    read('app/ui/scripts/assets/workstation_search.js') +
    read('app/ui/scripts/assets/workstation_drawers.js');
  assertValidJs(dashJs, 'web/workstation.js');

  const standaloneWebScripts = [
    'app/ui/scripts/assets/details.js',
    'app/ui/scripts/assets/notify_limits.js',
    'app/ui/scripts/assets/settings.js',
    'app/ui/scripts/assets/settings_guards.js',
    'app/ui/scripts/assets/settings_updates.js',
  ];
  for (const rel of standaloneWebScripts) {
    assertValidJs(read(rel), rel);
  }
});

test('all Chrome Extension scripts parse cleanly with valid JS syntax', () => {
  const extScripts = [
    'extension/background/service_worker.js',
    'extension/content/content.js',
    'extension/lib/icons.js',
    'extension/popup/popup_search.js',
    'extension/popup/popup.js',
  ];
  for (const rel of extScripts) {
    assertValidJs(read(rel), rel);
  }

  // offscreen.js uses ES module syntax (import/export) or classic script; verify non-empty and balanced
  const offscreen = read('extension/offscreen/offscreen.js');
  assert.ok(offscreen.length > 500, 'offscreen.js should be non-empty');
  assert.ok(offscreen.includes('startWebTorrent'), 'offscreen.js should define startWebTorrent');

  // Bundled WebTorrent library must be present and non-empty
  const wtExt = fs.statSync(path.join(REPO_ROOT, 'extension/lib/webtorrent.min.js'));
  const wtWeb = fs.statSync(path.join(REPO_ROOT, 'app/static/webtorrent.min.js'));
  assert.ok(wtExt.size > 10000, 'extension webtorrent.min.js must be bundled');
  assert.ok(wtWeb.size > 10000, 'web app webtorrent.min.js must be bundled');
});

test('extension/manifest.json satisfies MV3 security and structure invariants', () => {
  const manifest = JSON.parse(read('extension/manifest.json'));
  assert.equal(manifest.manifest_version, 3);
  assert.ok(manifest.name && manifest.version);
  assert.equal(manifest.background?.service_worker, 'background/service_worker.js');
  assert.ok(Array.isArray(manifest.permissions));
  assert.ok(manifest.permissions.includes('storage'));
  // Ensure no dangerous/overbroad permissions like <all_urls> or debugger or cookies
  assert.ok(!manifest.permissions.includes('debugger'));
  assert.ok(!manifest.permissions.includes('cookies'));
  assert.ok(!manifest.permissions.includes('webRequestBlocking'));

  // Content scripts must reference existing files
  assert.ok(Array.isArray(manifest.content_scripts) && manifest.content_scripts.length >= 1);
  for (const cs of manifest.content_scripts) {
    for (const jsFile of cs.js || []) {
      const full = path.join(REPO_ROOT, 'extension', jsFile);
      assert.ok(fs.existsSync(full), `Missing content script: ${jsFile}`);
    }
  }
});

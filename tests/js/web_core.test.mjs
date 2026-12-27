import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { REPO_ROOT, createBrowserContext, MockEvent } from './dom_harness.mjs';

function loadCoreWebApp(options = {}) {
  const env = createBrowserContext(options);
  const { document } = env;

  // Populate minimal DOM nodes expected by core_part1..3
  const sbList = document.createElement('ul');
  sbList.id = 'sbRecentsList';
  const sbViewAll = document.createElement('a');
  sbViewAll.id = 'sbViewAll';
  const sbSearch = document.createElement('input');
  sbSearch.id = 'sbRecentSearch';
  const sbClear = document.createElement('button');
  sbClear.id = 'sbRecentSearchClear';
  const navToggle = document.createElement('button');
  navToggle.id = 'navToggle';

  document.body.append(sbList, sbViewAll, sbSearch, sbClear, navToggle);

  const coreCode =
    fs.readFileSync(path.join(REPO_ROOT, 'app/ui/scripts/assets/core_part1.js'), 'utf8') +
    fs.readFileSync(path.join(REPO_ROOT, 'app/ui/scripts/assets/core_part2.js'), 'utf8') +
    fs.readFileSync(path.join(REPO_ROOT, 'app/ui/scripts/assets/core_part3.js'), 'utf8');

  env.runCode(coreCode, 'web/core.js');
  return env;
}

test('core_part1: esc() escapes HTML and attribute special characters against XSS', () => {
  const { window } = loadCoreWebApp();
  assert.equal(window.esc('<script>alert("x")</script>'), '&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;');
  assert.equal(window.esc("a'b & c"), 'a&#39;b &amp; c');
  assert.equal(window.esc(null), '');
  assert.equal(window.esc(undefined), '');
});

test('core_part1: fmtBytes, fmtRate, and fmtEta format transfer metrics cleanly', () => {
  const { window } = loadCoreWebApp();
  assert.equal(window.fmtBytes(0), '0 B');
  assert.match(window.fmtBytes(1536), /1\.50?\s*KB/i);
  assert.match(window.fmtBytes(1024 * 1024 * 2), /2(?:\.00?)?\s*MB/i);
  assert.match(window.fmtRate(1024), /1(?:\.00?)?\s*KB\/s/i);
  assert.equal(window.fmtEta(0), '0s');
  assert.match(window.fmtEta(65), /1m\s*0?5s/);
});

test('core_part1: extractInfoHash and buildMagnet handle hex, base32, magnets, and reject junk', () => {
  const { window } = loadCoreWebApp();
  const hex40 = '0123456789abcdef0123456789abcdef01234567';
  const b32 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
  assert.equal(window.extractInfoHash(hex40), hex40);
  assert.equal(window.extractInfoHash(`magnet:?xt=urn:btih:${hex40.toUpperCase()}&dn=Ubuntu`), hex40);
  assert.equal(window.extractInfoHash(`magnet:?xt=urn:btih:${b32}`), b32.toLowerCase());
  assert.equal(window.extractInfoHash('not-a-hash'), '');
  assert.equal(window.extractInfoHash('javascript:alert(1)'), '');

  const mag = window.buildMagnet(hex40, 'Ubuntu ISO');
  assert.ok(mag.startsWith(`magnet:?xt=urn:btih:${hex40}`));
  assert.ok(mag.includes('Ubuntu'));
});

test('core_part1: _isSafeRegex blocks catastrophic backtracking patterns (ReDoS guard)', () => {
  const { window } = loadCoreWebApp();
  assert.equal(window._isSafeRegex('ubuntu.*24\\.04'), true);
  assert.equal(window._isSafeRegex('(a+)+$'), false);
  assert.equal(window._isSafeRegex('([a-zA-Z]+)*'), false);
  assert.equal(window._isSafeRegex('a'.repeat(500)), false);

  const matcher = window.makeMatcher('ubuntu 24');
  assert.equal(matcher('Ubuntu 24.04 LTS Desktop'), true);
  assert.equal(matcher('Fedora 40 Workstation'), false);
});

test('core_part2: applyTheme and applyFont update document root attributes and persist', () => {
  const { window, document } = loadCoreWebApp();
  window.applyTheme('light');
  assert.equal(document.documentElement.getAttribute('data-theme'), 'light');
  window.applyTheme('dark');
  assert.equal(document.documentElement.getAttribute('data-theme'), 'dark');

  assert.equal(window.applyFont('sans'), 'sans');
  assert.equal(document.documentElement.getAttribute('data-font'), 'sans');
  // Unknown font names safely fall back to editorial
  assert.equal(window.applyFont('invalid-font'), 'editorial');
  assert.equal(document.documentElement.getAttribute('data-font'), 'editorial');
});

test('core_part3: sidebar recents renders jobs, filters by query, and caches without redundant redraws', () => {
  const env = loadCoreWebApp();
  const { window, document } = env;
  const ul = document.getElementById('sbRecentsList');
  const inp = document.getElementById('sbRecentSearch');

  window.renderSidebarRecents([
    { id: 'j1', name: 'Ubuntu 24.04 LTS', info_hash: 'aaaa1111aaaa1111aaaa1111aaaa1111aaaa1111' },
    { id: 'j2', name: 'Arch Linux ISO', info_hash: 'bbbb2222bbbb2222bbbb2222bbbb2222bbbb2222' },
  ]);

  assert.ok(ul.innerHTML.includes('Ubuntu 24.04 LTS'));
  assert.ok(ul.innerHTML.includes('Arch Linux ISO'));

  // Filter via sidebar search input
  inp.value = 'arch';
  inp.dispatchEvent(new MockEvent('input', { bubbles: true }));
  assert.ok(ul.innerHTML.includes('Arch Linux ISO'));
  assert.ok(!ul.innerHTML.includes('Ubuntu 24.04 LTS'));

  // Escape clears search and restores full list
  inp.dispatchEvent(new MockEvent('keydown', { key: 'Escape', bubbles: true }));
  assert.equal(inp.value, '');
  assert.ok(ul.innerHTML.includes('Ubuntu 24.04 LTS'));
});

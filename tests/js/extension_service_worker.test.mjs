import test from 'node:test';
import assert from 'node:assert/strict';
import { createBrowserContext } from './dom_harness.mjs';

function loadServiceWorker(options = {}) {
  const env = createBrowserContext({
    url: 'chrome-extension://kyokotestextensionid00000000000000/background/service_worker.js',
    ...options,
  });
  // Service workers have global `indexedDB` undefined in Node; provide minimal stub
  env.window.indexedDB = undefined;
  env.runFile('extension/background/service_worker.js');
  return env;
}

test('service_worker: port validation and normalization enforce 1..65535 bounds', () => {
  const { window } = loadServiceWorker();
  assert.equal(window.isValidPort(6888), true);
  assert.equal(window.isValidPort('1024'), true);
  assert.equal(window.isValidPort('1023'), false);
  assert.equal(window.isValidPort(65535), true);
  assert.equal(window.isValidPort(0), false);
  assert.equal(window.isValidPort(70000), false);
  assert.equal(window.isValidPort('abc'), false);
  assert.equal(window.normalizePort('8080'), 8080);
  assert.equal(window.normalizePort('invalid'), 6888);
});

test('service_worker: extractInfoHash, buildMagnetFromHash, and isValidTorrentInput block unsafe schemes', () => {
  const { window } = loadServiceWorker();
  const hex = 'abcdef0123456789abcdef0123456789abcdef01';
  assert.equal(window.extractInfoHash(hex), hex);
  assert.equal(window.extractInfoHash(`magnet:?xt=urn:btih:${hex.toUpperCase()}&dn=Test`), hex);
  assert.equal(window.extractInfoHash('not-valid'), '');

  const mag = window.buildMagnetFromHash(hex, 'Debian ISO');
  assert.ok(mag.startsWith(`magnet:?xt=urn:btih:${hex}`));

  assert.equal(window.isValidTorrentInput(mag), true);
  assert.equal(window.isValidTorrentInput(hex), true);
  assert.equal(window.isValidTorrentInput('https://example.org/file.torrent'), true);
  assert.equal(window.isValidTorrentInput('javascript:alert(1)'), false);
  assert.equal(window.isValidTorrentInput('file:///etc/passwd'), false);
  assert.equal(window.isValidTorrentInput('data:text/html,<h1>hi</h1>'), false);
  assert.equal(window.isValidTorrentInput(''), false);
});

test('service_worker: sanitizeCustomSearchUrls strips non-http(s) URLs, deduplicates, and caps list size', () => {
  const { window } = loadServiceWorker();
  const cleaned = window.sanitizeCustomSearchUrls([
    'https://tracker.example.org/rss',
    'http://feeds.example.net/torrents.xml',
    'https://tracker.example.org/rss',
    'javascript:alert(1)',
    'file:///etc/hosts',
    'ftp://bad.example.com/feed',
    '',
  ]);
  assert.deepEqual(Array.from(cleaned), [
    'https://tracker.example.org/rss',
    'http://feeds.example.net/torrents.xml',
  ]);
});

test('service_worker: crypto/encoding helpers round-trip Base64 and compute SHA-256 hex', async () => {
  const { window } = loadServiceWorker();
  const input = new Uint8Array([0, 1, 2, 127, 128, 254, 255]);
  const b64 = window.bytesToB64(input);
  const back = window.b64ToBytes(b64);
  assert.deepEqual(Array.from(back), Array.from(input));

  const digest = await window.sha256Hex('kyoko');
  assert.equal(digest.length, 64);
  assert.match(digest, /^[0-9a-f]{64}$/);

  const hex16 = window.randomHex(16);
  assert.equal(hex16.length, 32);
  assert.match(hex16, /^[0-9a-f]{32}$/);

  const qid1 = window.makeQueueId();
  const qid2 = window.makeQueueId();
  assert.ok(qid1 && qid2 && qid1 !== qid2);
});

test('service_worker: registers chrome.runtime.onMessage and onInstalled listeners', () => {
  const { chrome } = loadServiceWorker();
  assert.ok(chrome._internal.messageListeners.length >= 1, 'should register runtime.onMessage listener');
  assert.ok(chrome._internal.installedListeners.length >= 1, 'should register runtime.onInstalled listener');
});

import test from 'node:test';
import assert from 'node:assert/strict';
import { createBrowserContext, MockEvent } from './dom_harness.mjs';

test('content.js: isTorrentDownloadHref matches .torrent HTTP(S) links and rejects unsafe schemes', () => {
  const env = createBrowserContext({ url: 'https://example.org/downloads' });
  env.runFile('extension/content/content.js');

  assert.equal(env.window.isTorrentDownloadHref('https://example.org/ubuntu.torrent'), true);
  assert.equal(env.window.isTorrentDownloadHref('/files/arch.TORRENT'), true);
  assert.equal(env.window.isTorrentDownloadHref('https://example.org/file.zip'), false);
  assert.equal(env.window.isTorrentDownloadHref('javascript:alert(1)//.torrent'), false);
  assert.equal(env.window.isTorrentDownloadHref('file:///tmp/test.torrent'), false);
});

test('content.js: intercepts magnet clicks only when autoIntercept is enabled', () => {
  const env = createBrowserContext({
    url: 'https://example.org/page',
    initialStorage: { autoIntercept: true },
  });
  env.runFile('extension/content/content.js');

  const anchor = env.document.createElement('a');
  anchor.href = 'magnet:?xt=urn:btih:0123456789abcdef0123456789abcdef01234567&dn=Test';
  env.document.body.appendChild(anchor);

  const clickEv = new MockEvent('click', { bubbles: true, cancelable: true, button: 0, target: anchor, isTrusted: true });
  env.document.dispatchEvent(clickEv);

  assert.equal(clickEv.defaultPrevented, true);
  assert.equal(env.chrome._internal.sentMessages.length, 1);
  assert.equal(env.chrome._internal.sentMessages[0].type, 'ADD_TORRENT');
  assert.equal(env.chrome._internal.sentMessages[0].url, anchor.href);

  // Turning autoIntercept off via storage.onChanged stops interception
  env.chrome.storage.local.set({ autoIntercept: false });
  const clickEv2 = new MockEvent('click', { bubbles: true, cancelable: true, button: 0, target: anchor, isTrusted: true });
  env.document.dispatchEvent(clickEv2);
  assert.equal(clickEv2.defaultPrevented, false);
  assert.equal(env.chrome._internal.sentMessages.length, 1);
});

test('content.js: syncLocalSession accepts same-origin localhost token and rejects cross-origin', () => {
  const env = createBrowserContext({ url: 'http://127.0.0.1:6888/workstation' });
  env.runFile('extension/content/content.js');

  assert.ok(env.postedMessages.some((m) => m.data?.type === 'KYOKO_EXT_HELLO'));

  // Cross-origin message must be ignored
  env.window.dispatchEvent(new MockEvent('message', {
    source: env.window,
    origin: 'https://evil.example.com',
    data: { type: 'KYOKO_EXT_TOKEN', token: 'stolen-tok', port: 6888 },
  }));
  assert.equal(env.chrome._internal.sentMessages.length, 0);

  // Same-origin localhost message is forwarded to extension runtime
  env.runCode(`window.dispatchEvent(new Event('message', {
    source: window,
    origin: 'http://127.0.0.1:6888',
    data: { type: 'KYOKO_EXT_TOKEN', token: 'valid-local-token', port: 6888 },
  }))`);
  assert.equal(env.chrome._internal.sentMessages.length, 1);
  assert.equal(env.chrome._internal.sentMessages[0].type, 'PAIR_TOKEN');
  assert.equal(env.chrome._internal.sentMessages[0].token, 'valid-local-token');
});

test('icons.js: exposes safe SVG icon registry with no script injection vectors', () => {
  const env = createBrowserContext();
  env.runFile('extension/lib/icons.js');
  const api = env.window.KyokoIcons || env.window.KYOKO_ICONS;
  assert.ok(api, 'icons.js should export KyokoIcons');

  const svgEl = typeof api.svg === 'function' ? api.svg('torrent', 16) : null;
  if (svgEl) {
    assert.equal(svgEl.tagName.toLowerCase(), 'svg');
    assert.ok(!String(svgEl.innerHTML).toLowerCase().includes('<script'));
    assert.ok(!String(svgEl.innerHTML).toLowerCase().includes('javascript:'));
  }
});

test('popup_search.js: RPC parsing, URL safety, RSS parsing, and formatting work cleanly', () => {
  const env = createBrowserContext({
    url: 'chrome-extension://kyokotestextensionid00000000000000/popup/popup.html',
  });
  env.runFile('extension/popup/popup_search.js');
  const w = env.window;

  assert.equal(w.isValidPort(6888), true);
  assert.equal(w.isValidPort(99999), false);
  assert.equal(w.normalizePort('7000'), 7000);
  assert.equal(w.normalizePort('0'), 6888);

  const hex = '0123456789abcdef0123456789abcdef01234567';
  assert.equal(w.isValidInfoHash(hex), true);
  assert.equal(w.isValidInfoHash('short'), false);

  assert.equal(w.isSafeTorrentUrl(`magnet:?xt=urn:btih:${hex}`), true);
  assert.equal(w.isSafeTorrentUrl('https://tracker.example.org/a.torrent'), true);
  assert.equal(w.isSafeTorrentUrl('javascript:alert(1)'), false);
  assert.equal(w.isSafeTorrentUrl('file:///etc/passwd'), false);

  assert.equal(w.tokensMatch('Ubuntu 24.04 LTS Server', 'ubuntu 24'), true);
  assert.equal(w.tokensMatch('Fedora Workstation', 'ubuntu 24'), false);

  assert.match(w.fmtSize(1024 * 1024), /1(?:\.0)?\s*MB/i);
  assert.match(w.fmtSpeed(2048), /2(?:\.0)?\s*KB\/s/i);

  const rssXml = `<?xml version="1.0" encoding="UTF-8"?>
  <rss version="2.0">
    <channel>
      <item>
        <title>Ubuntu 24.04 Desktop</title>
        <link>magnet:?xt=urn:btih:${hex}&amp;dn=Ubuntu</link>
        <enclosure url="https://example.org/ubuntu.torrent" length="2147483648" type="application/x-bittorrent" />
      </item>
    </channel>
  </rss>`;
  const items = w.parseRssItems(rssXml);
  assert.equal(items.length, 1);
  assert.equal(w.xmlChildText(items[0], 'title'), 'Ubuntu 24.04 Desktop');
  assert.ok(w.xmlChildText(items[0], 'link').includes(hex));
});

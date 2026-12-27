import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { webcrypto } from 'node:crypto';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
export const REPO_ROOT = path.resolve(__dirname, '..', '..');

export class MockStorage {
  constructor() {
    this._map = new Map();
  }
  get length() {
    return this._map.size;
  }
  key(index) {
    return Array.from(this._map.keys())[index] ?? null;
  }
  getItem(k) {
    const key = String(k);
    return this._map.has(key) ? this._map.get(key) : null;
  }
  setItem(k, v) {
    this._map.set(String(k), String(v));
  }
  removeItem(k) {
    this._map.delete(String(k));
  }
  clear() {
    this._map.clear();
  }
}

class MockClassList {
  constructor(el) {
    this._el = el;
    this._set = new Set();
  }
  _syncFromString(str) {
    this._set = new Set(String(str || '').trim().split(/\s+/).filter(Boolean));
  }
  add(...tokens) {
    for (const t of tokens) {
      if (t) this._set.add(String(t));
    }
    this._el._attrs.set('class', this.toString());
  }
  remove(...tokens) {
    for (const t of tokens) this._set.delete(String(t));
    this._el._attrs.set('class', this.toString());
  }
  contains(token) {
    return this._set.has(String(token));
  }
  toggle(token, force) {
    const t = String(token);
    if (force === true) {
      this._set.add(t);
    } else if (force === false) {
      this._set.delete(t);
    } else if (this._set.has(t)) {
      this._set.delete(t);
    } else {
      this._set.add(t);
    }
    this._el._attrs.set('class', this.toString());
    return this._set.has(t);
  }
  toString() {
    return Array.from(this._set).join(' ');
  }
}

export class MockEvent {
  constructor(type, init = {}) {
    this.type = String(type);
    this.bubbles = Boolean(init.bubbles);
    this.cancelable = Boolean(init.cancelable);
    this.detail = init.detail;
    this.defaultPrevented = false;
    this.propagationStopped = false;
    this.isTrusted = init.isTrusted ?? true;
    this.target = init.target ?? null;
    this.currentTarget = null;
    Object.assign(this, init);
  }
  preventDefault() {
    this.defaultPrevented = true;
  }
  stopPropagation() {
    this.propagationStopped = true;
  }
}

function matchesSimpleSelector(el, sel) {
  if (!el || el.nodeType !== 1) return false;
  let rest = sel.trim();
  if (!rest) return false;
  if (rest === '*') return true;

  // Attribute selectors [name] or [name="val"]
  const attrRe = /\[([^\]=]+)(?:=(?:"([^"]*)"|'([^']*)'|([^\]]*)))?\]/g;
  let m;
  while ((m = attrRe.exec(rest)) !== null) {
    const attrName = m[1].trim();
    const expected = m[2] ?? m[3] ?? m[4];
    if (!el.hasAttribute(attrName)) return false;
    if (expected !== undefined && String(el.getAttribute(attrName)) !== expected) {
      return false;
    }
  }
  rest = rest.replace(attrRe, '');

  // Strip pseudo-classes like :not(...) minimally
  rest = rest.replace(/:[a-zA-Z-]+(\([^)]*\))?/g, '');

  // ID selector
  const idMatch = rest.match(/#([A-Za-z0-9_-]+)/);
  if (idMatch) {
    if (el.id !== idMatch[1]) return false;
    rest = rest.replace(idMatch[0], '');
  }

  // Class selectors
  const classRe = /\.([A-Za-z0-9_-]+)/g;
  while ((m = classRe.exec(rest)) !== null) {
    if (!el.classList.contains(m[1])) return false;
  }
  rest = rest.replace(classRe, '').trim();

  // Tag selector
  if (rest) {
    if (el.tagName.toLowerCase() !== rest.toLowerCase()) return false;
  }
  return true;
}

function matchesSelector(el, selector) {
  const parts = String(selector || '').split(',').map((s) => s.trim()).filter(Boolean);
  for (const part of parts) {
    const tokens = part.split(/\s+/).filter(Boolean);
    if (!tokens.length) continue;
    if (!matchesSimpleSelector(el, tokens[tokens.length - 1])) continue;
    if (tokens.length === 1) return true;
    let cur = el.parentNode;
    let idx = tokens.length - 2;
    while (cur && idx >= 0) {
      if (matchesSimpleSelector(cur, tokens[idx])) idx -= 1;
      cur = cur.parentNode;
    }
    if (idx < 0) return true;
  }
  return false;
}

export class MockElement {
  constructor(tagName, ownerDocument = null) {
    this.nodeType = 1;
    this.tagName = String(tagName || 'div').toUpperCase();
    this.ownerDocument = ownerDocument;
    this._attrs = new Map();
    this._listeners = new Map();
    this.children = [];
    this.parentNode = null;
    this.style = {
      setProperty: (k, v) => { this.style[k] = v; },
      removeProperty: (k) => { delete this.style[k]; },
    };
    this.classList = new MockClassList(this);
    this._innerHTML = '';
    this._textContent = '';
    this.value = '';
    this.checked = false;
    this.disabled = false;
    this.hidden = false;
    this.offsetWidth = 100;
    this.dataset = new Proxy({}, {
      get: (_t, prop) => {
        const attr = 'data-' + String(prop).replace(/[A-Z]/g, (c) => '-' + c.toLowerCase());
        return this._attrs.get(attr);
      },
      set: (_t, prop, val) => {
        const attr = 'data-' + String(prop).replace(/[A-Z]/g, (c) => '-' + c.toLowerCase());
        this._attrs.set(attr, String(val));
        return true;
      },
      deleteProperty: (_t, prop) => {
        const attr = 'data-' + String(prop).replace(/[A-Z]/g, (c) => '-' + c.toLowerCase());
        this._attrs.delete(attr);
        return true;
      },
    });
  }
  get id() {
    return this._attrs.get('id') || '';
  }
  set id(v) {
    this._attrs.set('id', String(v));
  }
  get className() {
    return this.classList.toString();
  }
  set className(v) {
    this.classList._syncFromString(v);
    this._attrs.set('class', this.classList.toString());
  }
  get href() {
    return this._attrs.get('href') || '';
  }
  set href(v) {
    this._attrs.set('href', String(v));
  }
  get title() {
    return this._attrs.get('title') || '';
  }
  set title(v) {
    this._attrs.set('title', String(v));
  }
  get type() {
    return this._attrs.get('type') || '';
  }
  set type(v) {
    this._attrs.set('type', String(v));
  }
  get textContent() {
    if (this.children.length) {
      return this.children.map((c) => c.textContent || '').join('');
    }
    return this._textContent;
  }
  set textContent(v) {
    this.children = [];
    this._textContent = String(v ?? '');
    this._innerHTML = this._textContent;
  }
  get innerHTML() {
    return this._innerHTML;
  }
  set innerHTML(v) {
    this._innerHTML = String(v ?? '');
    this._textContent = this._innerHTML.replace(/<[^>]+>/g, '');
  }
  get childNodes() {
    return this.children;
  }
  get firstChild() {
    return this.children[0] || null;
  }
  get firstElementChild() {
    return this.children.find((c) => c.nodeType === 1) || null;
  }
  setAttribute(name, value) {
    const k = String(name);
    const v = String(value);
    this._attrs.set(k, v);
    if (k === 'class') this.classList._syncFromString(v);
    if (k === 'hidden') this.hidden = true;
    if (k === 'disabled') this.disabled = true;
  }
  getAttribute(name) {
    const k = String(name);
    return this._attrs.has(k) ? this._attrs.get(k) : null;
  }
  removeAttribute(name) {
    const k = String(name);
    this._attrs.delete(k);
    if (k === 'class') this.classList._syncFromString('');
    if (k === 'hidden') this.hidden = false;
    if (k === 'disabled') this.disabled = false;
  }
  hasAttribute(name) {
    return this._attrs.has(String(name));
  }
  appendChild(child) {
    if (!child) return child;
    if (child.nodeType === 11) {
      for (const c of [...child.children]) this.appendChild(c);
      child.children = [];
      return child;
    }
    if (child.parentNode && child.parentNode !== this) {
      child.parentNode.removeChild(child);
    }
    child.parentNode = this;
    this.children.push(child);
    return child;
  }
  append(...nodes) {
    for (const n of nodes) {
      if (typeof n === 'string') {
        const t = new MockElement('#text', this.ownerDocument);
        t.nodeType = 3;
        t._textContent = n;
        this.appendChild(t);
      } else if (n) {
        this.appendChild(n);
      }
    }
  }
  removeChild(child) {
    const idx = this.children.indexOf(child);
    if (idx >= 0) {
      this.children.splice(idx, 1);
      child.parentNode = null;
    }
    return child;
  }
  insertBefore(newNode, refNode) {
    if (!refNode) return this.appendChild(newNode);
    const idx = this.children.indexOf(refNode);
    if (idx < 0) return this.appendChild(newNode);
    newNode.parentNode = this;
    this.children.splice(idx, 0, newNode);
    return newNode;
  }
  replaceChildren(...nodes) {
    for (const c of this.children) c.parentNode = null;
    this.children = [];
    this.append(...nodes);
  }
  remove() {
    if (this.parentNode) this.parentNode.removeChild(this);
  }
  addEventListener(type, fn) {
    if (!this._listeners.has(type)) this._listeners.set(type, []);
    this._listeners.get(type).push(fn);
  }
  removeEventListener(type, fn) {
    const list = this._listeners.get(type);
    if (!list) return;
    const idx = list.indexOf(fn);
    if (idx >= 0) list.splice(idx, 1);
  }
  dispatchEvent(ev) {
    const event = ev instanceof MockEvent ? ev : new MockEvent(ev?.type || 'event', ev || {});
    if (!event.target) event.target = this;
    let cur = this;
    while (cur && !event.propagationStopped) {
      event.currentTarget = cur;
      const list = cur._listeners?.get(event.type) || [];
      for (const fn of [...list]) {
        fn.call(cur, event);
        if (event.propagationStopped) break;
      }
      if (!event.bubbles) break;
      cur = cur.parentNode;
    }
    return !event.defaultPrevented;
  }
  click() {
    return this.dispatchEvent(new MockEvent('click', { bubbles: true, cancelable: true, button: 0 }));
  }
  focus() {
    if (this.ownerDocument) this.ownerDocument.activeElement = this;
  }
  blur() {
    if (this.ownerDocument && this.ownerDocument.activeElement === this) {
      this.ownerDocument.activeElement = this.ownerDocument.body;
    }
  }
  getBoundingClientRect() {
    return { top: 0, left: 0, right: 100, bottom: 32, width: 100, height: 32 };
  }
  matches(selector) {
    return matchesSelector(this, selector);
  }
  closest(selector) {
    let cur = this;
    while (cur && cur.nodeType === 1) {
      if (matchesSelector(cur, selector)) return cur;
      cur = cur.parentNode;
    }
    return null;
  }
  querySelectorAll(selector) {
    const out = [];
    const walk = (node) => {
      for (const child of node.children || []) {
        if (child.nodeType === 1) {
          if (matchesSelector(child, selector)) out.push(child);
          walk(child);
        }
      }
    };
    walk(this);
    return out;
  }
  querySelector(selector) {
    return this.querySelectorAll(selector)[0] || null;
  }
}

export class MockDocument {
  constructor() {
    this.nodeType = 9;
    this.readyState = 'complete';
    this.documentElement = new MockElement('html', this);
    this.head = new MockElement('head', this);
    this.body = new MockElement('body', this);
    this.documentElement.appendChild(this.head);
    this.documentElement.appendChild(this.body);
    this.activeElement = this.body;
    this._listeners = new Map();
    this.cookie = '';
  }
  createElement(tag) {
    return new MockElement(tag, this);
  }
  createElementNS(_ns, tag) {
    return new MockElement(tag, this);
  }
  createTextNode(text) {
    const el = new MockElement('#text', this);
    el.nodeType = 3;
    el._textContent = String(text ?? '');
    return el;
  }
  createDocumentFragment() {
    const frag = new MockElement('#fragment', this);
    frag.nodeType = 11;
    return frag;
  }
  getElementById(id) {
    return this.documentElement.querySelector('#' + id);
  }
  querySelector(sel) {
    return this.documentElement.querySelector(sel);
  }
  querySelectorAll(sel) {
    return this.documentElement.querySelectorAll(sel);
  }
  addEventListener(type, fn) {
    if (!this._listeners.has(type)) this._listeners.set(type, []);
    this._listeners.get(type).push(fn);
  }
  removeEventListener(type, fn) {
    const list = this._listeners.get(type);
    if (!list) return;
    const idx = list.indexOf(fn);
    if (idx >= 0) list.splice(idx, 1);
  }
  dispatchEvent(ev) {
    const event = ev instanceof MockEvent ? ev : new MockEvent(ev?.type || 'event', ev || {});
    const list = this._listeners.get(event.type) || [];
    for (const fn of [...list]) fn.call(this, event);
    return !event.defaultPrevented;
  }
}

// Lightweight XML parser sufficient for RSS/Atom feed testing in popup_search.js
class MockXmlNode {
  constructor(tagName, attrs = {}, text = '', children = []) {
    this.tagName = tagName;
    this.localName = tagName.includes(':') ? tagName.split(':')[1] : tagName;
    this.nodeName = tagName;
    this._attrs = attrs;
    this._text = text;
    this.children = children;
    this.childNodes = children;
  }
  get textContent() {
    if (this._text) return this._text;
    return this.children.map((c) => c.textContent).join('');
  }
  getAttribute(name) {
    return Object.prototype.hasOwnProperty.call(this._attrs, name) ? this._attrs[name] : null;
  }
  querySelectorAll(sel) {
    const names = sel.split(',').map((s) => s.trim().toLowerCase());
    const out = [];
    const walk = (n) => {
      for (const c of n.children) {
        const tn = (c.tagName || '').toLowerCase();
        const ln = (c.localName || '').toLowerCase();
        if (names.includes(tn) || names.includes(ln)) out.push(c);
        walk(c);
      }
    };
    walk(this);
    return out;
  }
  querySelector(sel) {
    return this.querySelectorAll(sel)[0] || null;
  }
  getElementsByTagName(name) {
    return this.querySelectorAll(name);
  }
}

function decodeXmlEntities(s) {
  return String(s || '')
    .replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1')
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'");
}

function parseSimpleXml(xmlText) {
  const root = new MockXmlNode('#document');
  const stack = [root];
  const tokenRe = /<!\[CDATA\[[\s\S]*?\]\]>|<!--[\s\S]*?-->|<\?[\s\S]*?\?>|<\/([A-Za-z0-9_:-]+)\s*>|<([A-Za-z0-9_:-]+)([^>]*?)(\/?)>|([^<]+)/g;
  let m;
  while ((m = tokenRe.exec(String(xmlText || ''))) !== null) {
    const raw = m[0];
    if (raw.startsWith('<!--') || raw.startsWith('<?')) continue;
    if (raw.startsWith('<![CDATA[')) {
      stack[stack.length - 1]._text += raw.slice(9, -3);
      continue;
    }
    if (m[1]) {
      if (stack.length > 1) stack.pop();
      continue;
    }
    if (m[2]) {
      const tagName = m[2];
      const attrStr = m[3] || '';
      const selfClosing = m[4] === '/';
      const attrs = {};
      const aRe = /([A-Za-z0-9_:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')/g;
      let am;
      while ((am = aRe.exec(attrStr)) !== null) {
        attrs[am[1]] = decodeXmlEntities(am[2] ?? am[3] ?? '');
      }
      const node = new MockXmlNode(tagName, attrs);
      stack[stack.length - 1].children.push(node);
      if (!selfClosing) stack.push(node);
      continue;
    }
    if (m[5]) {
      const txt = decodeXmlEntities(m[5]);
      if (txt.trim()) stack[stack.length - 1]._text += txt;
    }
  }
  return root;
}

export class MockDOMParser {
  parseFromString(text) {
    return parseSimpleXml(text);
  }
}

export function createChromeMock(initialStorage = {}) {
  const localStore = { ...initialStorage };
  const sessionStore = {};
  const sentMessages = [];
  const messageListeners = [];
  const storageListeners = [];
  const installedListeners = [];
  const alarmListeners = [];
  const contextMenuListeners = [];

  function makeArea(store, areaName) {
    return {
      get(keys, cb) {
        let res = {};
        if (keys == null) {
          res = { ...store };
        } else if (typeof keys === 'string') {
          if (keys in store) res[keys] = store[keys];
        } else if (Array.isArray(keys)) {
          for (const k of keys) if (k in store) res[k] = store[k];
        } else if (typeof keys === 'object') {
          for (const [k, defVal] of Object.entries(keys)) {
            res[k] = k in store ? store[k] : defVal;
          }
        }
        if (typeof cb === 'function') {
          cb(res);
          return undefined;
        }
        return Promise.resolve(res);
      },
      set(items, cb) {
        const changes = {};
        for (const [k, v] of Object.entries(items || {})) {
          changes[k] = { oldValue: store[k], newValue: v };
          store[k] = v;
        }
        for (const fn of storageListeners) fn(changes, areaName);
        if (typeof cb === 'function') {
          cb();
          return undefined;
        }
        return Promise.resolve();
      },
      remove(keys, cb) {
        const arr = Array.isArray(keys) ? keys : [keys];
        for (const k of arr) delete store[k];
        if (typeof cb === 'function') {
          cb();
          return undefined;
        }
        return Promise.resolve();
      },
      clear(cb) {
        for (const k of Object.keys(store)) delete store[k];
        if (typeof cb === 'function') {
          cb();
          return undefined;
        }
        return Promise.resolve();
      },
    };
  }

  const chrome = {
    runtime: {
      id: 'kyokotestextensionid00000000000000',
      lastError: null,
      getURL: (p) => 'chrome-extension://kyokotestextensionid00000000000000/' + String(p || '').replace(/^\/+/, ''),
      getManifest: () => ({ version: '1.4.0' }),
      sendMessage: (msg) => {
        sentMessages.push(msg);
        return Promise.resolve({ ok: true });
      },
      onMessage: {
        addListener: (fn) => messageListeners.push(fn),
      },
      onInstalled: {
        addListener: (fn) => installedListeners.push(fn),
      },
      onStartup: {
        addListener: () => {},
      },
    },
    storage: {
      local: makeArea(localStore, 'local'),
      session: makeArea(sessionStore, 'session'),
      onChanged: {
        addListener: (fn) => storageListeners.push(fn),
      },
    },
    tabs: {
      query: async () => [],
      create: async (opts) => ({ id: 1, ...opts }),
      sendMessage: async () => ({}),
    },
    contextMenus: {
      removeAll: (cb) => { if (cb) cb(); },
      create: () => {},
      onClicked: { addListener: (fn) => contextMenuListeners.push(fn) },
    },
    alarms: {
      create: () => {},
      clear: async () => true,
      onAlarm: { addListener: (fn) => alarmListeners.push(fn) },
    },
    offscreen: {
      createDocument: async () => {},
      closeDocument: async () => {},
      hasDocument: async () => false,
    },
    notifications: {
      create: () => {},
    },
    action: {
      setBadgeText: async () => {},
      setBadgeBackgroundColor: async () => {},
    },
    downloads: {
      download: async () => 1,
    },
    _internal: {
      localStore,
      sessionStore,
      sentMessages,
      messageListeners,
      storageListeners,
      installedListeners,
    },
  };

  return chrome;
}

export function createBrowserContext(options = {}) {
  const url = options.url || 'http://127.0.0.1:6888/workstation';
  const parsedUrl = new URL(url);
  const document = new MockDocument();
  const localStorage = new MockStorage();
  const sessionStorage = new MockStorage();
  const winListeners = new Map();
  const postedMessages = [];
  const fetchCalls = [];
  const chrome = options.chrome || createChromeMock(options.initialStorage || {});

  const fetchImpl = options.fetch || (async (reqUrl, init) => {
    fetchCalls.push({ url: String(reqUrl), init: init || {} });
    return {
      ok: true,
      status: 200,
      headers: new Map([['content-type', 'application/json']]),
      json: async () => ({ ok: true, items: [], jobs: [] }),
      text: async () => '{}',
    };
  });

  const location = {
    href: parsedUrl.href,
    origin: parsedUrl.origin,
    protocol: parsedUrl.protocol,
    host: parsedUrl.host,
    hostname: parsedUrl.hostname,
    port: parsedUrl.port,
    pathname: parsedUrl.pathname,
    search: parsedUrl.search,
    hash: parsedUrl.hash,
    reload: () => {},
  };

  const sandbox = {
    console,
    document,
    location,
    localStorage,
    sessionStorage,
    chrome,
    navigator: {
      userAgent: 'Mozilla/5.0 KyokoTest/1.4',
      clipboard: {
        _text: '',
        writeText: async (t) => { sandbox.navigator.clipboard._text = String(t); },
      },
      maxTouchPoints: 0,
    },
    crypto: webcrypto,
    URL,
    URLSearchParams,
    TextEncoder,
    TextDecoder,
    AbortController,
    AbortSignal,
    atob: (s) => Buffer.from(String(s), 'base64').toString('binary'),
    btoa: (s) => Buffer.from(String(s), 'binary').toString('base64'),
    DOMParser: MockDOMParser,
    Event: MockEvent,
    CustomEvent: MockEvent,
    Element: MockElement,
    HTMLElement: MockElement,
    HTMLSelectElement: MockElement,
    HTMLInputElement: MockElement,
    HTMLTextAreaElement: MockElement,
    HTMLButtonElement: MockElement,
    HTMLAnchorElement: MockElement,
    MutationObserver: class { observe() {} disconnect() {} },
    ResizeObserver: class { observe() {} disconnect() {} },
    IntersectionObserver: class { observe() {} disconnect() {} },
    Node: { ELEMENT_NODE: 1, TEXT_NODE: 3 },
    innerWidth: 1280,
    innerHeight: 800,
    scrollY: 0,
    scrollTo: () => {},
    matchMedia: () => ({ matches: false, addEventListener: () => {}, addListener: () => {} }),
    requestAnimationFrame: (fn) => setTimeout(fn, 0),
    cancelAnimationFrame: (id) => clearTimeout(id),
    setTimeout,
    clearTimeout,
    setInterval: () => 0,
    clearInterval: () => {},
    fetch: fetchImpl,
    postMessage: (data, origin) => {
      postedMessages.push({ data, origin });
    },
    addEventListener: (type, fn) => {
      if (!winListeners.has(type)) winListeners.set(type, []);
      winListeners.get(type).push(fn);
    },
    removeEventListener: (type, fn) => {
      const list = winListeners.get(type);
      if (!list) return;
      const idx = list.indexOf(fn);
      if (idx >= 0) list.splice(idx, 1);
    },
    dispatchEvent: (ev) => {
      const event = ev instanceof MockEvent ? ev : new MockEvent(ev?.type || 'event', ev || {});
      const list = winListeners.get(event.type) || [];
      for (const fn of [...list]) fn.call(sandbox, event);
      return !event.defaultPrevented;
    },
  };

  sandbox.window = sandbox;
  sandbox.self = sandbox;
  sandbox.globalThis = sandbox;

  const ctx = vm.createContext(sandbox);

  function runCode(code, filename = 'inline.js') {
    return vm.runInContext(code, ctx, { filename });
  }

  function runFile(relPath) {
    const abs = path.join(REPO_ROOT, relPath);
    const code = fs.readFileSync(abs, 'utf8');
    return runCode(code, relPath);
  }

  return {
    ctx,
    window: sandbox,
    document,
    chrome,
    localStorage,
    sessionStorage,
    fetchCalls,
    postedMessages,
    runCode,
    runFile,
  };
}

// KYOKO — Chrome-Native Workspace Controller (Browser-Only / WebTorrent + Daemon Detection)
(() => {
  const modePill = document.getElementById('mode-pill');
  const modeText = document.getElementById('mode-text');
  const openLocal = document.getElementById('btn-open-local');
  const chkWt = document.getElementById('chk-wt');
  const wtInput = document.getElementById('wt-magnet');
  const wtList = document.getElementById('wt-list');
  const toastEl = document.getElementById('toast');

  let daemonOnline = false;
  let daemonPort = 6888;
  let wtQueue = [];
  let toastTimer = null;

  function showToast(msg, isErr) {
    toastEl.textContent = msg;
    toastEl.className = 'toast show' + (isErr ? ' err' : '');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 4000);
  }

  function storageGet(keys, cb) {
    if (typeof chrome !== 'undefined' && chrome.storage && chrome.storage.local) {
      chrome.storage.local.get(keys, cb);
    } else {
      const out = {};
      keys.forEach((k) => {
        try { out[k] = JSON.parse(localStorage.getItem('kyoko_ext_' + k)); } catch (e) {}
      });
      cb(out);
    }
  }

  function storageSet(obj) {
    if (typeof chrome !== 'undefined' && chrome.storage && chrome.storage.local) {
      chrome.storage.local.set(obj);
    } else {
      Object.keys(obj).forEach((k) => {
        try { localStorage.setItem('kyoko_ext_' + k, JSON.stringify(obj[k])); } catch (e) {}
      });
    }
  }

  async function checkDaemon() {
    modePill.className = 'pill warn';
    modeText.textContent = 'Checking local daemon...';
    try {
      const ctrl = new AbortController();
      const t = setTimeout(() => ctrl.abort(), 1600);
      const res = await fetch(`http://127.0.0.1:${daemonPort}/health`, { signal: ctrl.signal });
      clearTimeout(t);
      const data = res.ok ? await res.json().catch(() => null) : null;
      if (res.ok && data && data.ok === true && data.app === 'KYOKO') {
        daemonOnline = true;
        modePill.className = 'pill ok';
        modeText.textContent = `Local Daemon Online (127.0.0.1:${daemonPort})`;
        openLocal.href = `http://127.0.0.1:${daemonPort}/`;
        openLocal.style.display = 'inline-flex';
        document.querySelectorAll('[data-term-only]').forEach((b) => {
          b.classList.remove('disabled');
          b.textContent = 'Available in Local UI';
        });
        return;
      }
    } catch (e) {}
    daemonOnline = false;
    modePill.className = 'pill warn';
    modeText.textContent = 'Browser-Only Mode (Terminal Offline)';
    openLocal.style.display = 'none';
    document.querySelectorAll('[data-term-only]').forEach((b) => {
      b.classList.add('disabled');
      b.textContent = 'Terminal Required';
    });
  }

  function renderWtQueue() {
    if (!wtQueue.length) {
      wtList.innerHTML = '<div style="color:var(--fg3);font-size:13px">No browser WebTorrent magnets queued yet.</div>';
      return;
    }
    wtList.innerHTML = wtQueue.map((item, idx) => `
      <div class="feat">
        <div style="min-width:0;overflow:hidden">
          <div style="font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${item.name}</div>
          <div style="font-size:11.5px;color:var(--fg3);font-family:var(--mono)">${item.hasWss ? 'WebRTC WSS tracker detected' : 'UDP-only magnet (needs terminal daemon)'}</div>
        </div>
        <button class="btn" type="button" data-del="${idx}">Remove</button>
      </div>`).join('');
    wtList.querySelectorAll('[data-del]').forEach((btn) => {
      btn.addEventListener('click', () => {
        wtQueue.splice(Number(btn.getAttribute('data-del')), 1);
        storageSet({ wtQueue });
        renderWtQueue();
        showToast('Removed from browser queue');
      });
    });
  }

  document.getElementById('btn-recheck').addEventListener('click', checkDaemon);

  document.querySelectorAll('[data-term-only]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const feat = btn.getAttribute('data-term-only') || 'This feature';
      if (daemonOnline) {
        window.open(`http://127.0.0.1:${daemonPort}/`, '_blank', 'noopener');
      } else {
        showToast(`Not possible in Browser-Only Mode: "${feat}" requires the KYOKO terminal daemon (python3 kyoko.py --daemon).`, true);
      }
    });
  });

  chkWt.addEventListener('change', () => {
    storageSet({ webtorrentEnabled: chkWt.checked });
    showToast(chkWt.checked ? 'WebTorrent (WebRTC) enabled in browser' : 'WebTorrent disabled');
  });

  document.getElementById('btn-wt-add').addEventListener('click', () => {
    if (!chkWt.checked) {
      showToast('Enable WebTorrent (WebRTC) above first, or start the terminal daemon for classic BitTorrent.', true);
      return;
    }
    const mag = (wtInput.value || '').trim();
    if (!mag.startsWith('magnet:?')) {
      showToast('Enter a valid magnet:? URI.', true);
      return;
    }
    const hasWss = /tr=wss(%3A|:)/i.test(mag);
    if (!hasWss) {
      showToast('Warning: This magnet has no wss:// WebRTC tracker. Pure UDP/TCP torrents require the KYOKO terminal daemon.', true);
    }
    const dnMatch = mag.match(/[?&]dn=([^&]+)/i);
    const name = dnMatch ? decodeURIComponent(dnMatch[1].replace(/\+/g, ' ')) : mag.slice(0, 48);
    wtQueue.unshift({ magnet: mag, name, hasWss, addedAt: Date.now() });
    wtQueue = wtQueue.slice(0, 50);
    storageSet({ wtQueue });
    wtInput.value = '';
    renderWtQueue();
    if (hasWss) showToast('Queued WebTorrent magnet in Chrome storage');
  });

  storageGet(['port', 'webtorrentEnabled', 'wtQueue'], (res) => {
    if (res && res.port) daemonPort = Number(res.port) || 6888;
    chkWt.checked = !!(res && res.webtorrentEnabled);
    wtQueue = Array.isArray(res && res.wtQueue) ? res.wtQueue : [];
    renderWtQueue();
    checkDaemon();
    setInterval(checkDaemon, 4000);
  });
})();

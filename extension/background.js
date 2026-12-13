const DEFAULT_PORT = 6888;
const PROBE_PORTS = [6888, 8080, 8000, 8090];

async function getConfig() {
  const data = await chrome.storage.local.get(["port", "token", "autoIntercept"]);
  return {
    port: Number(data.port) || DEFAULT_PORT,
    token: String(data.token || "").trim(),
    autoIntercept: Boolean(data.autoIntercept),
  };
}

async function autoPair(preferredPort) {
  const ports = [];
  if (preferredPort) ports.push(Number(preferredPort));
  for (const p of PROBE_PORTS) {
    if (!ports.includes(p)) ports.push(p);
  }
  for (const port of ports) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}/api/ext_pair`, {
        method: "GET",
        cache: "no-store",
      });
      if (!res.ok) continue;
      const data = await res.json();
      if (data && data.ok && data.app === "kyoko" && data.token) {
        const finalPort = Number(data.port) || port;
        const token = String(data.token).trim();
        await chrome.storage.local.set({ port: finalPort, token });
        return { ok: true, port: finalPort, token };
      }
    } catch (_e) {
      // port not listening
    }
  }
  return { ok: false };
}

async function ensurePaired() {
  let cfg = await getConfig();
  if (cfg.token) return cfg;
  const paired = await autoPair(cfg.port);
  if (paired.ok) {
    return { ...cfg, port: paired.port, token: paired.token };
  }
  return cfg;
}

function notify(title, message) {
  chrome.notifications.create({
    type: "basic",
    iconUrl: "icons/icon128.png",
    title,
    message,
  });
}

async function sendToKyoko(uriText) {
  let { port, token } = await ensurePaired();
  if (!token) {
    notify("KYOKO Offline", "Start local KYOKO or open Hub to pair automatically.");
    return { ok: false, error: "Local KYOKO engine not detected." };
  }
  try {
    let res = await fetch(`http://127.0.0.1:${port}/api/add`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Kyoko-Token": token,
      },
      body: JSON.stringify({ text: uriText, files: [] }),
    });
    if (res.status === 401 || res.status === 403) {
      const re = await autoPair(port);
      if (re.ok) {
        token = re.token;
        port = re.port;
        res = await fetch(`http://127.0.0.1:${port}/api/add`, {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Kyoko-Token": token },
          body: JSON.stringify({ text: uriText, files: [] }),
        });
      }
    }
    const data = await res.json();
    if (data.ok) {
      notify("Queued in KYOKO", `Added ${data.added || 1} transfer(s) to Hub.`);
    } else {
      notify("KYOKO Error", data.error || "Could not add link.");
    }
    return data;
  } catch (_err) {
    notify("KYOKO Offline", `Could not reach 127.0.0.1:${port}.`);
    return { ok: false, error: `Cannot connect to 127.0.0.1:${port}` };
  }
}

async function refreshBadge() {
  const { port, token } = await ensurePaired();
  if (!token) {
    chrome.action.setBadgeText({ text: "" });
    return;
  }
  try {
    const res = await fetch(`http://127.0.0.1:${port}/api/poll`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Kyoko-Token": token },
      body: "{}",
    });
    if (res.status === 401 || res.status === 403) {
      await autoPair(port);
      return;
    }
    if (!res.ok) return;
    const st = await res.json();
    const active = Number(st.active_cnt || 0);
    chrome.action.setBadgeText({ text: active > 0 ? String(active) : "" });
    chrome.action.setBadgeBackgroundColor({ color: "#d97757" });
  } catch (_e) {
    chrome.action.setBadgeText({ text: "" });
  }
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({
      id: "kyoko-download-link",
      title: "Download with KYOKO",
      contexts: ["link"],
    });
  });
  ensurePaired().then(refreshBadge);
});

chrome.runtime.onStartup.addListener(() => {
  ensurePaired().then(refreshBadge);
});

chrome.contextMenus.onClicked.addListener((info) => {
  if (info.menuItemId === "kyoko-download-link" && info.linkUrl) {
    sendToKyoko(info.linkUrl).then(refreshBadge);
  }
});

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (!msg || !msg.type) return;
  if (msg.type === "ADD_TORRENT" && msg.url) {
    sendToKyoko(msg.url).then((res) => {
      refreshBadge();
      sendResponse(res);
    });
    return true;
  }
  if (msg.type === "REFRESH_BADGE") {
    refreshBadge().then(() => sendResponse({ ok: true }));
    return true;
  }
  if (msg.type === "AUTO_PAIR") {
    autoPair(msg.port).then((res) => {
      if (res.ok) refreshBadge();
      sendResponse(res);
    });
    return true;
  }
  if (msg.type === "PAIR_TOKEN" && msg.token) {
    const port = Number(msg.port) || DEFAULT_PORT;
    const token = String(msg.token).trim();
    chrome.storage.local.set({ port, token }).then(() => {
      refreshBadge();
      sendResponse({ ok: true, port, token });
    });
    return true;
  }
});

const DEFAULT_PORT = 6888;

async function getConfig() {
  const data = await chrome.storage.local.get(["port", "token", "autoIntercept"]);
  return {
    port: Number(data.port) || DEFAULT_PORT,
    token: String(data.token || "").trim(),
    autoIntercept: Boolean(data.autoIntercept),
  };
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
  const { port, token } = await getConfig();
  if (!token) {
    notify("KYOKO Not Paired", "Open the KYOKO extension popup, go to Settings, and paste your API Token.");
    return { ok: false, error: "Missing API token in extension Settings." };
  }
  try {
    const res = await fetch(`http://127.0.0.1:${port}/api/add?token=${encodeURIComponent(token)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: uriText, files: [] }),
    });
    const data = await res.json();
    if (data.ok) {
      notify("Queued in KYOKO", `Added ${data.added} item(s) to your KYOKO queue.`);
    } else {
      notify("KYOKO Error", data.error || "Could not add link.");
    }
    return data;
  } catch (_err) {
    notify("KYOKO Offline", `Could not reach 127.0.0.1:${port}. Run: python3 kyoko.py --daemon`);
    return { ok: false, error: `Cannot connect to 127.0.0.1:${port}` };
  }
}

async function refreshBadge() {
  const { port, token } = await getConfig();
  if (!token) {
    chrome.action.setBadgeText({ text: "" });
    return;
  }
  try {
    const res = await fetch(`http://127.0.0.1:${port}/api/poll?token=${encodeURIComponent(token)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: "{}",
    });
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
  chrome.contextMenus.create({
    id: "kyoko-download-link",
    title: "Download with KYOKO",
    contexts: ["link"],
  });
  refreshBadge();
});

chrome.contextMenus.onClicked.addListener((info) => {
  if (info.menuItemId === "kyoko-download-link" && info.linkUrl) {
    sendToKyoko(info.linkUrl).then(refreshBadge);
  }
});

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg && msg.type === "ADD_TORRENT" && msg.url) {
    sendToKyoko(msg.url).then((res) => {
      refreshBadge();
      sendResponse(res);
    });
    return true;
  }
  if (msg && msg.type === "REFRESH_BADGE") {
    refreshBadge().then(() => sendResponse({ ok: true }));
    return true;
  }
});

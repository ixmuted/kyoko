// extension/content.js — Synchronous magnet click interception & automatic token/mode sync.

let cachedIntercept = false;
chrome.storage.local.get(["autoIntercept"], (cfg) => {
  cachedIntercept = Boolean(cfg && cfg.autoIntercept);
});
chrome.storage.onChanged.addListener((changes, area) => {
  if (area === "local" && changes.autoIntercept) {
    cachedIntercept = Boolean(changes.autoIntercept.newValue);
  }
});

// Intercept magnet clicks synchronously so e.preventDefault() always works.
document.addEventListener("click", (e) => {
  if (!cachedIntercept) return;
  const anchor = e.target && e.target.closest ? e.target.closest('a[href^="magnet:" i]') : null;
  if (!anchor) return;
  e.preventDefault();
  e.stopPropagation();
  chrome.runtime.sendMessage({ type: "ADD_TORRENT", url: anchor.href });
}, true);

// Always sync token, port, engineMode, and customSearchUrls with local Kyoko pages.
(function syncWithLocalKyoko() {
  if (location.hostname !== "127.0.0.1" && location.hostname !== "localhost") return;
  window.addEventListener("message", (ev) => {
    if (ev.source !== window || !ev.data || ev.data.type !== "KYOKO_EXT_TOKEN") return;
    if (!ev.data.token) return;
    chrome.runtime.sendMessage({
      type: "PAIR_TOKEN",
      token: ev.data.token,
      port: ev.data.port || Number(location.port || 6888),
      engineMode: ev.data.engineMode || "auto",
      customSearchUrls: ev.data.customSearchUrls || [],
    });
  });
  window.postMessage({ type: "KYOKO_EXT_HELLO" }, location.origin);
})();

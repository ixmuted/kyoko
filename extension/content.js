// Intercept magnet clicks when enabled in extension settings.
document.addEventListener("click", (e) => {
  const anchor = e.target && e.target.closest ? e.target.closest('a[href^="magnet:"]') : null;
  if (!anchor) return;
  chrome.storage.local.get(["autoIntercept"], (cfg) => {
    if (!cfg || !cfg.autoIntercept) return;
    e.preventDefault();
    e.stopPropagation();
    chrome.runtime.sendMessage({ type: "ADD_TORRENT", url: anchor.href });
  });
}, true);

// Auto-pair with a local Kyoko web UI tab when no API token is stored.
(function autoPairFromLocalPage() {
  if (location.hostname !== "127.0.0.1" && location.hostname !== "localhost") return;
  window.addEventListener("message", (ev) => {
    if (ev.source !== window || !ev.data || ev.data.type !== "KYOKO_EXT_TOKEN") return;
    if (!ev.data.token) return;
    chrome.runtime.sendMessage({
      type: "PAIR_TOKEN",
      token: ev.data.token,
      port: ev.data.port || Number(location.port || 6888),
    });
  });
  chrome.storage.local.get(["token"], (cfg) => {
    if (!cfg || !cfg.token) {
      window.postMessage({ type: "KYOKO_EXT_HELLO" }, location.origin);
    }
  });
})();

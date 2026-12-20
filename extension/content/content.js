let interceptEnabled = false;

function refreshInterceptFlag() {
  chrome.storage.local.get(["autoIntercept"], (cfg) => {
    interceptEnabled = Boolean(cfg && cfg.autoIntercept);
  });
}

function handleMagnetClick(event) {
  if (!interceptEnabled) return;
  const anchor = event.target && event.target.closest ? event.target.closest('a[href^="magnet:" i]') : null;
  if (!anchor) return;
  event.preventDefault();
  event.stopPropagation();
  chrome.runtime.sendMessage({ type: "ADD_TORRENT", url: anchor.href });
}

function syncLocalSession() {
  if (location.hostname !== "127.0.0.1" && location.hostname !== "localhost") return;
  window.addEventListener("message", (event) => {
    if (event.source !== window || !event.data || event.data.type !== "KYOKO_EXT_TOKEN") return;
    if (!event.data.token) return;
    chrome.runtime.sendMessage({
      type: "PAIR_TOKEN",
      token: event.data.token,
      port: event.data.port || Number(location.port || 6888),
      engineMode: event.data.engineMode || "auto",
      customSearchUrls: event.data.customSearchUrls || [],
    });
  });
  window.postMessage({ type: "KYOKO_EXT_HELLO" }, location.origin);
}

refreshInterceptFlag();
chrome.storage.onChanged.addListener((changes, area) => {
  if (area === "local" && changes.autoIntercept) {
    interceptEnabled = Boolean(changes.autoIntercept.newValue);
  }
});
document.addEventListener("click", handleMagnetClick, true);
syncLocalSession();

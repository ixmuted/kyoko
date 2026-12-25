let interceptEnabled = false;

function refreshInterceptFlag() {
  chrome.storage.local.get(["autoIntercept"], (cfg) => {
    interceptEnabled = Boolean(cfg && cfg.autoIntercept);
  });
}

function handleMagnetClick(event) {
  if (!interceptEnabled) return;
  if (!event || !event.isTrusted || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  if (!(event.target instanceof Element)) return;
  const anchor = event.target.closest('a[href^="magnet:" i]');
  if (!anchor) return;
  const href = String(anchor.href || "");
  if (!/^magnet:\?/i.test(href) || href.length > 16384) return;
  event.preventDefault();
  event.stopPropagation();
  chrome.runtime.sendMessage({ type: "ADD_TORRENT", url: href }).catch(() => {});
}

function syncLocalSession() {
  if (location.hostname !== "127.0.0.1" && location.hostname !== "localhost") return;
  if (!location.origin || location.origin === "null") return;
  window.addEventListener("message", (event) => {
    if (event.source !== window || event.origin !== location.origin) return;
    if (!event.data || event.data.type !== "KYOKO_EXT_TOKEN") return;
    const tok = String(event.data.token || "").trim();
    if (!tok) return;
    chrome.runtime.sendMessage({
      type: "PAIR_TOKEN",
      token: tok,
      port: Number(event.data.port) || Number(location.port || 6888),
      engineMode: event.data.engineMode || "auto",
      customSearchUrls: Array.isArray(event.data.customSearchUrls) ? event.data.customSearchUrls.slice(0, 50) : [],
    }).catch(() => {});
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

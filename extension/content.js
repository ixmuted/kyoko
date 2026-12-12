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

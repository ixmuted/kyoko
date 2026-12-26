(function (global) {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";

  const FILLED_PATHS = {
    "torrent": '<path d="M12.0002.0014C5.3735.0004.001 5.3718 0 11.9984a11.9986 11.9986 0 0 0 1.7006 6.1593.132.132 0 0 0 .1128.0384c.0288 0 .048-.0696.048-.1104a.739.739 0 0 0-.0336-.1296 22.14 22.14 0 0 1-.4224-2.2941 9.8389 9.8389 0 0 1 .4272-3.866c1.1014-3.3956 3.3332-5.6993 6.664-6.9376a10.302 10.302 0 0 1 3.398-.5951.7823.7823 0 0 1 .8567.763c0 .4488-.3431.7368-.8495.7656a12.853 12.853 0 0 0-1.6078.1656 8.6918 8.6918 0 0 0-4.8642 2.6397C3.3468 10.8169 2.55 13.4566 3.03 16.4539a8.6846 8.6846 0 0 0 2.4454 4.785 8.9414 8.9414 0 0 0 6.3688 2.7597h.156a11.9507 11.9507 0 0 0 5.613-1.3918h-5.5938a8.3988 8.3988 0 0 1-1.4086-.1296c-4.1387-.7467-6.915-4.673-6.2393-8.8238.5627-3.5271 3.4722-6.2073 7.0336-6.4793a7.6407 7.6407 0 0 1 2.1597.1368.7487.7487 0 0 1 .6168.876.7847.7847 0 0 1-.96.6023 6.0836 6.0836 0 0 0-.8014-.1152 6.328 6.328 0 0 0-2.899.504c-2.5052 1.0803-4.0095 3.6719-3.705 6.3832.3566 3.1366 3.0056 5.5091 6.1624 5.5194h6.9904c.6791 0 .84.0144 1.1375-.24.382-.3525.742-.7284 1.0775-1.1255h-9.3302a4.3483 4.3483 0 0 1-2.0733-.516c-2.4037-1.1787-3.3968-4.0828-2.218-6.4865s4.0828-3.3968 6.4866-2.218c.1195.0586.2365.122.3508.1903a.7511.7511 0 0 1 .3168 1.044.7655.7655 0 0 1-1.0655.2711c-1.5988-.9125-3.6346-.356-4.547 1.2428a3.3332 3.3332 0 0 0-.3964 2.1792c.2433 1.6186 1.6388 2.8127 3.2756 2.8029 3.3596.0336 6.7193 0 10.0789 0a.4224.4224 0 0 0 .2807-.144c3.3584-5.7126 1.45-13.0661-4.2626-16.4245a11.9986 11.9986 0 0 0-6.0802-1.655z"/>',
  };

  const PATHS = {
    "download": '<path d="M12 15V3m9 12v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><path d="m7 10 5 5 5-5" />',
    "upload": '<path d="M12 3v12m5-7-5-5-5 5m14 7v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />',
    "arrow-down": '<path d="M12 5v14m7-7-7 7-7-7" />',
    "arrow-up": '<path d="m5 12 7-7 7 7m-7 7V5" />',
    "search": '<path d="m21 21-4.34-4.34" /><circle cx="11" cy="11" r="8" />',
    "sliders": '<path d="M10 5H3m9 14H3M14 3v4m2 10v4m5-9h-9m9 7h-5m5-14h-7m-6 5v4m0-2H3" />',
    "play": '<path d="M5 5a2 2 0 0 1 3.008-1.728l11.997 6.998a2 2 0 0 1 .003 3.458l-12 7A2 2 0 0 1 5 19z" />',
    "pause": '<rect x="14" y="3" width="5" height="18" rx="1" /><rect x="5" y="3" width="5" height="18" rx="1" />',
    "trash": '<path d="M10 11v6m4-6v6m5-11v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6M3 6h18M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />',
    "plus": '<path d="M5 12h14m-7-7v14" />',
    "check": '<path d="M20 6 9 17l-5-5" />',
    "check-circle": '<circle cx="12" cy="12" r="10" /><path d="m9 12 2 2 4-4" />',
    "alert-circle": '<circle cx="12" cy="12" r="10" /><path d="M12 8v4m0 4h.01" />',
    "copy": '<rect x="8" y="8" width="14" height="14" rx="2" /><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" />',
    "more-vertical": '<circle cx="12" cy="5" r="1.5" fill="currentColor" stroke="none" /><circle cx="12" cy="12" r="1.5" fill="currentColor" stroke="none" /><circle cx="12" cy="19" r="1.5" fill="currentColor" stroke="none" />',
    "globe": '<circle cx="12" cy="12" r="10" /><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20M2 12h20" />',
    "external-link": '<path d="M15 3h6v6m-11 5L21 3m-3 10v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />',
    "clock": '<path d="M12 6v6l4 2" /><circle cx="12" cy="12" r="10" />',
    "eye": '<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0" /><circle cx="12" cy="12" r="3" />',
    "eye-off": '<path d="M10.733 5.076a10.744 10.744 0 0 1 11.205 6.575 1 1 0 0 1 0 .696 10.747 10.747 0 0 1-1.444 2.49m-6.408-.679a3 3 0 0 1-4.242-4.242" /><path d="M17.479 17.499a10.75 10.75 0 0 1-15.417-5.151 1 1 0 0 1 0-.696 10.75 10.75 0 0 1 4.446-5.143M2 2l20 20" />',
    "paperclip": '<path d="m16 6-8.414 8.586a2 2 0 0 0 2.829 2.829l8.414-8.586a4 4 0 1 0-5.657-5.657l-8.379 8.551a6 6 0 1 0 8.485 8.485l8.379-8.551" />',
    "wifi-off": '<path d="M12 20h.01" /><path d="M8.5 16.429a5 5 0 0 1 7 0" /><path d="M5 12.859a10 10 0 0 1 5.17-2.69" /><path d="M19 12.859a10 10 0 0 0-2.007-1.523" /><path d="M2 8.82a15 15 0 0 1 4.177-2.643" /><path d="M22 8.82a15 15 0 0 0-11.288-3.764" /><path d="m2 2 20 20" />',
    "refresh-cw": '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" /><path d="M21 3v5h-5" /><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16" /><path d="M8 16H3v5" />',
    "key": '<circle cx="7.5" cy="15.5" r="5.5" /><path d="m21 2-9.6 9.6" /><path d="m15.5 7.5 3 3L22 7l-3-3" />',
  };

  const ILLUSTRATIONS = {
    queue:
      '<path class="l" d="M22 98h116"/>' +
      '<rect class="f" x="34" y="18" width="92" height="62" rx="9"/>' +
      '<path class="l" d="M80 80v12M62 92h36"/>' +
      '<rect class="a" x="46" y="30" width="9" height="9" rx="3"/><rect class="t" x="61" y="32.5" width="52" height="4" rx="2"/><rect class="a" x="61" y="32.5" width="32" height="4" rx="2"/>' +
      '<rect class="t" x="46" y="46" width="9" height="9" rx="3"/><rect class="t" x="61" y="48.5" width="44" height="4" rx="2"/>' +
      '<rect class="t" x="46" y="62" width="9" height="9" rx="3"/><rect class="t" x="61" y="64.5" width="36" height="4" rx="2"/>',
    search:
      '<path class="l" d="M24 98h112"/>' +
      '<circle class="f" cx="72" cy="48" r="24"/>' +
      '<path class="l" d="M90 66l20 20"/>' +
      '<circle class="a" cx="72" cy="48" r="7"/>' +
      '<path class="l" d="M72 34v4m0 20v4M58 48h4m20 0h4"/>',
    offline:
      '<path class="l" d="M24 98h112"/>' +
      '<rect class="f" x="42" y="24" width="76" height="54" rx="9"/>' +
      '<path class="l" d="M62 51h36M80 78v14"/>' +
      '<circle class="a" cx="118" cy="28" r="8"/>' +
      '<path class="l" d="M115 25l6 6m0-6-6 6"/>',
  };

  function parseSvg(svgString) {
    const doc = new DOMParser().parseFromString(svgString, "image/svg+xml");
    const node = doc.documentElement;
    if (!node || node.nodeName.toLowerCase() !== "svg") {
      return document.createElementNS(SVG_NS, "svg");
    }
    return document.importNode(node, true);
  }

  function hasOwn(obj, key) {
    return typeof key === "string" && Object.prototype.hasOwnProperty.call(obj, key);
  }

  function iconEl(name, size, extraCls) {
    const sz = Number(size) || 16;
    const cls = extraCls ? `ico ${extraCls}` : "ico";
    if (hasOwn(FILLED_PATHS, name)) {
      const markup =
        `<svg xmlns="${SVG_NS}" class="${cls}" width="${sz}" height="${sz}" ` +
        `viewBox="0 0 24 24" fill="currentColor" stroke="none" aria-hidden="true">${FILLED_PATHS[name]}</svg>`;
      return parseSvg(markup);
    }
    const inner = hasOwn(PATHS, name) ? PATHS[name] : PATHS["download"];
    const markup =
      `<svg xmlns="${SVG_NS}" class="${cls}" width="${sz}" height="${sz}" ` +
      `viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" ` +
      `stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${inner}</svg>`;
    return parseSvg(markup);
  }

  function mountIcon(container, name, size, extraCls) {
    if (!container) return null;
    container.textContent = "";
    const svg = iconEl(name, size, extraCls);
    container.appendChild(svg);
    return svg;
  }

  function illustrationEl(name) {
    const inner = hasOwn(ILLUSTRATIONS, name) ? ILLUSTRATIONS[name] : ILLUSTRATIONS.queue;
    const markup =
      `<svg xmlns="${SVG_NS}" class="il" viewBox="0 0 160 112" width="136" height="95" ` +
      `fill="none" aria-hidden="true">${inner}</svg>`;
    return parseSvg(markup);
  }

  function themePreviewEl(mode) {
    let markup;
    if (mode === "light") {
      markup =
        `<svg xmlns="${SVG_NS}" class="theme-svg" viewBox="0 0 64 44" width="64" height="44" aria-hidden="true">` +
        '<rect x="1" y="1" width="62" height="42" rx="8" fill="#faf9f5" stroke="rgba(20,20,19,0.14)" stroke-width="1.5"/>' +
        '<rect x="9" y="10" width="26" height="3.5" rx="1.75" fill="#5e5d57"/>' +
        '<rect x="9" y="17" width="18" height="3" rx="1.5" fill="#b4b2a9"/>' +
        '<circle cx="49" cy="31" r="4.5" fill="#c6613f"/>' +
        "</svg>";
    } else if (mode === "dark") {
      markup =
        `<svg xmlns="${SVG_NS}" class="theme-svg" viewBox="0 0 64 44" width="64" height="44" aria-hidden="true">` +
        '<rect x="1" y="1" width="62" height="42" rx="8" fill="#141413" stroke="rgba(255,255,255,0.12)" stroke-width="1.5"/>' +
        '<rect x="9" y="10" width="26" height="3.5" rx="1.75" fill="#a3a198"/>' +
        '<rect x="9" y="17" width="18" height="3" rx="1.5" fill="#55534d"/>' +
        '<circle cx="49" cy="31" r="4.5" fill="#d97757"/>' +
        "</svg>";
    } else {
      markup =
        `<svg xmlns="${SVG_NS}" class="theme-svg" viewBox="0 0 64 44" width="64" height="44" aria-hidden="true">` +
        '<defs><clipPath id="extSysHalf"><rect x="32" y="0" width="32" height="44"/></clipPath></defs>' +
        '<rect x="1" y="1" width="62" height="42" rx="8" fill="#faf9f5" stroke="rgba(20,20,19,0.14)" stroke-width="1.5"/>' +
        '<g clip-path="url(#extSysHalf)"><rect x="1" y="1" width="62" height="42" rx="8" fill="#141413"/></g>' +
        '<rect x="9" y="11" width="18" height="3.5" rx="1.75" fill="#5e5d57"/>' +
        '<rect x="37" y="11" width="18" height="3.5" rx="1.75" fill="#a3a198"/>' +
        '<circle cx="49" cy="31" r="4.5" fill="#d97757"/>' +
        "</svg>";
    }
    return parseSvg(markup);
  }

  function hydrateAll(root) {
    const scope = root || document;
    scope.querySelectorAll("[data-ico]").forEach((slot) => {
      const name = slot.getAttribute("data-ico");
      const sz = Number(slot.getAttribute("data-ico-size")) || 15;
      mountIcon(slot, name, sz);
    });
    scope.querySelectorAll("[data-theme-preview]").forEach((slot) => {
      const mode = slot.getAttribute("data-theme-preview");
      slot.textContent = "";
      slot.appendChild(themePreviewEl(mode));
    });
  }

  global.KyokoIcons = { iconEl, mountIcon, illustrationEl, themePreviewEl, hydrateAll };
})(window);

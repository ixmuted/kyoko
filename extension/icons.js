// extension/icons.js — MV3 CSP-safe SVG Icon & Two-Tone Illustration Registry
// Matches kyoko/ui_icons.py 1-to-1 (1.5px stroke monochrome Lucide paths + warm theme previews).

(function (global) {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";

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
    "magnet": '<path d="m12 15 4 4M2.352 10.648a1.205 1.205 0 0 0 0 1.704l2.296 2.296a1.205 1.205 0 0 0 1.704 0l6.029-6.029a1 1 0 1 1 3 3l-6.029 6.029a1.205 1.205 0 0 0 0 1.704l2.296 2.296a1.205 1.205 0 0 0 1.704 0l6.365-6.367A1 1 0 0 0 8.716 4.282zM5 8l4 4" />',
    "copy": '<rect x="8" y="8" width="14" height="14" rx="2" /><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" />',
    "globe": '<circle cx="12" cy="12" r="10" /><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20M2 12h20" />',
    "external-link": '<path d="M15 3h6v6m-11 5L21 3m-3 10v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />',
    "refresh": '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" /><path d="M21 3v5h-5m5 4a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16" /><path d="M8 16H3v5" />',
    "zap": '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z" />',
    "clock": '<path d="M12 6v6l4 2" /><circle cx="12" cy="12" r="10" />',
    "x": '<path d="M18 6 6 18M6 6l12 12" />',
    "chevron-down": '<path d="m6 9 6 6 6-6" />',
    "eye": '<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0" /><circle cx="12" cy="12" r="3" />',
    "eye-off": '<path d="M10.733 5.076a10.744 10.744 0 0 1 11.205 6.575 1 1 0 0 1 0 .696 10.747 10.747 0 0 1-1.444 2.49m-6.408-.679a3 3 0 0 1-4.242-4.242" /><path d="M17.479 17.499a10.75 10.75 0 0 1-15.417-5.151 1 1 0 0 1 0-.696 10.75 10.75 0 0 1 4.446-5.143M2 2l20 20" />',
    "link": '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71" /><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71" />',
    "folder": '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z" />',
    "wifi-off": '<path d="M12 20h.01M8.5 16.429a5 5 0 0 1 7 0M5 12.859a10 10 0 0 1 5.17-2.69M19 12.859a10 10 0 0 0-2.007-1.523M2 8.82a15 15 0 0 1 4.177-2.643M22 8.82a15 15 0 0 0-11.288-3.764M2 2l20 20" />',
    "paperclip": '<path d="m16 6-8.414 8.586a2 2 0 0 0 2.829 2.829l8.414-8.586a4 4 0 1 0-5.657-5.657l-8.379 8.551a6 6 0 1 0 8.485 8.485l8.379-8.551" />',
    "sparkles": '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z" />',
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

  function iconEl(name, size, extraCls) {
    const sz = Number(size) || 16;
    const inner = PATHS[name] || PATHS["download"];
    const cls = extraCls ? `ico ${extraCls}` : "ico";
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
    const inner = ILLUSTRATIONS[name] || ILLUSTRATIONS.queue;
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
        '<rect x="1" y="1" width="62" height="42" rx="8" fill="#F7F2E9" stroke="rgba(43,33,24,0.16)" stroke-width="1.5"/>' +
        '<rect x="9" y="10" width="26" height="3.5" rx="1.75" fill="#5F5247"/>' +
        '<rect x="9" y="17" width="18" height="3" rx="1.5" fill="#B5A798"/>' +
        '<circle cx="49" cy="31" r="4.5" fill="#C45832"/>' +
        "</svg>";
    } else if (mode === "dark") {
      markup =
        `<svg xmlns="${SVG_NS}" class="theme-svg" viewBox="0 0 64 44" width="64" height="44" aria-hidden="true">` +
        '<rect x="1" y="1" width="62" height="42" rx="8" fill="#221F1C" stroke="rgba(255,243,228,0.14)" stroke-width="1.5"/>' +
        '<rect x="9" y="10" width="26" height="3.5" rx="1.75" fill="#CBBFB1"/>' +
        '<rect x="9" y="17" width="18" height="3" rx="1.5" fill="#6B6156"/>' +
        '<circle cx="49" cy="31" r="4.5" fill="#E07A52"/>' +
        "</svg>";
    } else {
      markup =
        `<svg xmlns="${SVG_NS}" class="theme-svg" viewBox="0 0 64 44" width="64" height="44" aria-hidden="true">` +
        '<defs><clipPath id="extSysHalf"><rect x="32" y="0" width="32" height="44"/></clipPath></defs>' +
        '<rect x="1" y="1" width="62" height="42" rx="8" fill="#F7F2E9" stroke="rgba(43,33,24,0.16)" stroke-width="1.5"/>' +
        '<g clip-path="url(#extSysHalf)"><rect x="1" y="1" width="62" height="42" rx="8" fill="#221F1C"/></g>' +
        '<rect x="9" y="11" width="18" height="3.5" rx="1.75" fill="#5F5247"/>' +
        '<rect x="37" y="11" width="18" height="3.5" rx="1.75" fill="#CBBFB1"/>' +
        '<circle cx="49" cy="31" r="4.5" fill="#E07A52"/>' +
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

  global.KyokoIcons = {
    iconEl,
    mountIcon,
    illustrationEl,
    themePreviewEl,
    hydrateAll,
  };
})(window);

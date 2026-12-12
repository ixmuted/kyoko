# kyoko/ui_tokens.py — Krix-matched design system, modern Lucide 24x24 SVGs, custom dropdowns, shell, and shared runtime

import html as _html
from kyoko.assets import KYOKO_LOGO_DATA_URI

FONT_LINKS = ""

FAVICON_TAG = f'<link rel="icon" type="image/png" href="{KYOKO_LOGO_DATA_URI}">'

# Modern Lucide-style 24x24 SVGs (stroke-width="1.75")
ICONS = {
    "home": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>',
    "history": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/></svg>',
    "settings": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/></svg>',
    "help": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><path d="M12 17h.01"/></svg>',
    "menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><line x1="4" x2="20" y1="6" y2="6"/><line x1="4" x2="20" y1="12" y2="12"/><line x1="4" x2="20" y1="18" y2="18"/></svg>',
    "sidebar": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="14" x="3" y="5" rx="3"/><path d="M7.5 10v4"/></svg>',
    "more_vertical": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="1" fill="currentColor"/><circle cx="12" cy="5" r="1" fill="currentColor"/><circle cx="12" cy="19" r="1" fill="currentColor"/></svg>',
    "arrow_up": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="m12 19V5"/><path d="m5 12 7-7 7 7"/></svg>',
    "arrow_down": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14"/><path d="m19 12-7 7-7-7"/></svg>',
    "bell": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/></svg>',
    "volume": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>',
    "save_device": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/></svg>',
    "archive": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect width="20" height="5" x="2" y="3" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/></svg>',
    "fingerprint": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12 10a2 2 0 0 0-2 2c0 1.02-.1 2.51-.26 4"/><path d="M14 13.12c0 2.38 0 6.38-1 8.88"/><path d="M17.29 21.02c.12-.6.43-2.3.5-3.02"/><path d="M2 12a10 10 0 0 1 18-6"/><path d="M2 16h.01"/><path d="M21.8 16c.2-2 .131-5.354 0-6"/><path d="M5 19.5C5.5 18 6 15 6 12a6 6 0 0 1 .34-2"/><path d="M8.65 22c.21-.66.45-1.32.57-2"/><path d="M9 6.8a6 6 0 0 1 9 5.2v2"/></svg>',
    "command": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M15 6v12a3 3 0 1 0 3-3H6a3 3 0 1 0 3 3V6a3 3 0 1 0-3 3h12a3 3 0 1 0-3-3"/></svg>',
    "scan_shield": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/></svg>',
    "shield_check": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/></svg>',
    "external_link": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/></svg>',
    "torrent": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M16.2 8.8a5.5 5.5 0 0 0-8.7 4.4A5.5 5.5 0 0 0 13 18.7h7.5"/><path d="M14.5 11.2a2.8 2.8 0 0 0-4.5 2.2 2.8 2.8 0 0 0 2.8 2.8h5.7"/></svg>',
    "activity": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/></svg>',
    "cpu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect width="16" height="16" x="4" y="4" rx="2"/><rect width="6" height="6" x="9" y="9" rx="1"/><path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/></svg>',
    "server": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect width="20" height="8" x="2" y="2" rx="2" ry="2"/><rect width="20" height="8" x="2" y="14" rx="2" ry="2"/><line x1="6" x2="6.01" y1="6" y2="6"/><line x1="6" x2="6.01" y1="18" y2="18"/></svg>',
    "upload_cloud": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12 13v8"/><path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/><path d="m8 17 4-4 4 4"/></svg>',
    "file_plus": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M9 15h6"/><path d="M12 18v-6"/></svg>',
    "files": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/></svg>',
    "eye": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/></svg>',
    "folder_open": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2"/></svg>',
    "calendar": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/></svg>',
    "wifi": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h.01"/><path d="M2 8.82a15 15 0 0 1 20 0"/><path d="M5 12.859a10 10 0 0 1 14 0"/><path d="M8.5 16.429a5 5 0 0 1 7 0"/></svg>',
    "cookie": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a10 10 0 1 0 10 10 4 4 0 0 1-5-5 4 4 0 0 1-5-5"/><path d="M8.5 8.5v.01"/><path d="M16 15.5v.01"/><path d="M12 12v.01"/><path d="M11 17v.01"/><path d="M7 14v.01"/></svg>',
    "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>',
    "sun": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>',
    "moon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>',
    "gauge": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg>',
    "plus": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/><path d="M12 5v14"/></svg>',
    "minus": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/></svg>',
    "upload": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" x2="12" y1="3" y2="15"/></svg>',
    "download": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/></svg>',
    "clipboard": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect width="8" height="4" x="8" y="2" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/></svg>',
    "pause": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="14" y="4" width="4" height="16" rx="1"/><rect x="6" y="4" width="4" height="16" rx="1"/></svg>',
    "play": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><polygon points="6 3 20 12 6 21 6 3"/></svg>',
    "trash": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/><line x1="10" x2="10" y1="11" y2="17"/><line x1="14" x2="14" y1="11" y2="17"/></svg>',
    "folder": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/></svg>',
    "folder_plus": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12 10v6"/><path d="M9 13h6"/><path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/></svg>',
    "sliders": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><line x1="4" x2="4" y1="21" y2="14"/><line x1="4" x2="4" y1="10" y2="3"/><line x1="12" x2="12" y1="21" y2="12"/><line x1="12" x2="12" y1="8" y2="3"/><line x1="20" x2="20" y1="21" y2="16"/><line x1="20" x2="20" y1="12" y2="3"/><line x1="2" x2="6" y1="14" y2="14"/><line x1="10" x2="14" y1="8" y2="8"/><line x1="18" x2="22" y1="16" y2="16"/></svg>',
    "rss": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11a9 9 0 0 1 9 9"/><path d="M4 4a16 16 0 0 1 16 16"/><circle cx="5" cy="19" r="1"/></svg>',
    "terminal": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><polyline points="4 17 10 11 4 5"/><line x1="12" x2="20" y1="19" y2="19"/></svg>',
    "refresh": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/></svg>',
    "rotate_ccw": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/></svg>',
    "external": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/></svg>',
    "copy": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>',
    "check": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>',
    "check_circle": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>',
    "x": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>',
    "chevron_down": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>',
    "chevron_up": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="m18 15-6-6-6 6"/></svg>',
    "chevron_left": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="m15 18-6-6 6-6"/></svg>',
    "chevron_right": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>',
    "info": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/></svg>',
    "shield": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/></svg>',
    "lock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>',
    "key": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="m21 2-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0 3 3L22 7l-3-3m-3.5 3.5L19 4"/></svg>',
    "code": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>',
    "sort": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><path d="m21 8-4-4-4 4"/><path d="M17 4v16"/></svg>',
    "tag": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"/><circle cx="7.5" cy="7.5" r=".5" fill="currentColor"/></svg>',
    "zap": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/></svg>',
    "globe": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/></svg>',
    "hard_drive": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><line x1="22" x2="2" y1="12" y2="12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/><line x1="6" x2="6.01" y1="16" y2="16"/><line x1="10" x2="10.01" y1="16" y2="16"/></svg>',
    "file_text": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/></svg>',
    "layers": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/></svg>',
    "sparkle": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/></svg>',
    "alert": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" x2="12" y1="8" y2="12"/><line x1="12" x2="12.01" y1="16" y2="16"/></svg>',
    "check_square": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="m9 12 2 2 4-4"/></svg>',
    "save": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M15.2 3a2 2 0 0 1 1.4.6l3.8 3.8a2 2 0 0 1 .6 1.4V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M17 21v-7a1 1 0 0 0-1-1H8a1 1 0 0 0-1 1v7"/><path d="M7 3v4a1 1 0 0 0 1 1h7"/></svg>',
    "link": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    "edit": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.375 2.625a1 1 0 0 1 3 3l-9.013 9.014a2 2 0 0 1-.853.505l-2.873.84a.5.5 0 0 1-.62-.62l.84-2.873a2 2 0 0 1 .506-.852z"/></svg>',
    "colab": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M16.9414 4.9757a7.033 7.033 0 0 0-4.9308 2.0646 7.033 7.033 0 0 0-.1232 9.8068l2.395-2.395a3.6455 3.6455 0 0 1 5.1497-5.1478l2.397-2.3989a7.033 7.033 0 0 0-4.8877-1.9297zM7.07 4.9855a7.033 7.033 0 0 0-4.8878 1.9316l2.3911 2.3911a3.6434 3.6434 0 0 1 5.0227.1271l1.7341-2.9737-.0997-.0802A7.033 7.033 0 0 0 7.07 4.9855zm15.0093 2.1721l-2.3892 2.3911a3.6455 3.6455 0 0 1-5.1497 5.1497l-2.4067 2.4068a7.0362 7.0362 0 0 0 9.9456-9.9476zM1.932 7.1674a7.033 7.033 0 0 0-.002 9.6816l2.397-2.397a3.6434 3.6434 0 0 1-.004-4.8916zm7.664 7.4235c-1.38 1.3816-3.5863 1.411-5.0168.1134l-2.397 2.395c2.4693 2.3328 6.263 2.5753 9.0072.5455l.1368-.1115z"/></svg>',
    "github": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"/></svg>',
}


def icon(name, cls="ico"):
    svg = ICONS.get(name, ICONS["info"])
    return svg.replace("<svg ", f'<svg class="{cls}" aria-hidden="true" focusable="false" ', 1)


def render_custom_dropdown(
    id_str,
    options,
    selected_value=None,
    onchange="",
    aria_label="",
    class_name="",
    style="",
):
    """Krix-exact custom dropdown (.krix-custom-dropdown) backed by a hidden native select."""
    opts = []
    for item in options:
        if isinstance(item, (tuple, list)):
            val, lbl = str(item[0]), str(item[1])
        else:
            val = str(item.get("value", ""))
            lbl = str(item.get("label", val))
        opts.append((val, lbl))

    active_val, active_lbl = (opts[0] if opts else ("", "Select..."))
    if selected_value is not None:
        sv = str(selected_value)
        for v, l in opts:
            if v == sv:
                active_val, active_lbl = v, l
                break

    safe_id = _html.escape(str(id_str))
    safe_aria = _html.escape(str(aria_label or active_lbl))
    safe_cls = _html.escape(str(class_name or ""))
    safe_style = f' style="{_html.escape(style)}"' if style else ""
    safe_onchange = f' onchange="{_html.escape(onchange)}"' if onchange else ""

    pop_items = []
    native_opts = []
    for v, l in opts:
        is_sel = v == active_val
        ev = _html.escape(v)
        el = _html.escape(l)
        js_v = v.replace("\\", "\\\\").replace("'", "\\'")
        js_l = l.replace("\\", "\\\\").replace("'", "\\'")
        pop_items.append(
            f'<div class="krix-dropdown-option{" selected" if is_sel else ""}" '
            f'role="option" aria-selected="{"true" if is_sel else "false"}" '
            f'data-value="{ev}" '
            f'onclick="window.selectCustomDropdownOption(\'{safe_id}\', \'{_html.escape(js_v)}\', \'{_html.escape(js_l)}\')">'
            f'<span class="krix-dropdown-option-label">{el}</span>'
            f'{icon("check", "ico-sm krix-dropdown-check")}'
            f"</div>"
        )
        native_opts.append(
            f'<option value="{ev}"{" selected" if is_sel else ""}>{el}</option>'
        )

    return (
        f'<div class="krix-custom-dropdown {safe_cls}" id="{safe_id}_wrapper"{safe_style}>'
        f'<button type="button" class="krix-dropdown-trigger" id="{safe_id}_trigger" '
        f'onclick="window.toggleCustomDropdown(\'{safe_id}\')" aria-haspopup="listbox" '
        f'aria-expanded="false" aria-label="{safe_aria}">'
        f'<span class="krix-dropdown-label" id="{safe_id}_label">{_html.escape(active_lbl)}</span>'
        f'<span class="krix-dropdown-chevron" aria-hidden="true">{icon("chevron_down", "ico-sm")}</span>'
        f"</button>"
        f'<div class="krix-dropdown-popover" id="{safe_id}_popover" role="listbox" hidden>'
        f'{"".join(pop_items)}'
        f"</div>"
        f'<select id="{safe_id}" class="krix-dropdown-native" aria-hidden="true" tabindex="-1"{safe_onchange}>'
        f'{"".join(native_opts)}'
        f"</select>"
        f"</div>"
    )


BASE_CSS = """
:root,
[data-theme="light"] {
  --font-sans: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --font-serif: ui-serif, "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, Cambria, "Times New Roman", serif;
  --font-mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;

  --bg: #faf9f5;
  --bg-side: #f5f4ed;
  --fg: #141413;
  --fg-2: #3d3d3a;
  --fg-3: #73726c;
  --surface-0: #ffffff;
  --surface-1: #faf9f5;
  --surface-2: #f0eee6;
  --surface-3: #e8e6dc;
  --bg-surface-0: #ffffff;
  --bg-surface-1: #faf9f5;
  --bg-surface-2: #f0eee6;
  --bg-surface-3: #e8e6dc;
  --hover: rgba(31, 30, 29, 0.05);
  --active: rgba(31, 30, 29, 0.08);
  --border-subtle: rgba(31, 30, 29, 0.1);
  --border-medium: rgba(31, 30, 29, 0.18);
  --border-strong: rgba(31, 30, 29, 0.28);
  --border-focus: #c6613f;

  --accent: #c6613f;
  --accent-hover: #b4553a;
  --accent-fg: #ffffff;
  --accent-soft: rgba(198, 97, 63, 0.1);
  --accent-tint: rgba(198, 97, 63, 0.1);
  --accent-border: rgba(198, 97, 63, 0.36);

  --success: #166534;
  --success-subtle: rgba(22, 101, 52, 0.14);
  --success-tint: rgba(22, 101, 52, 0.12);
  --warn: #9a6a12;
  --warning: #9a6a12;
  --warn-tint: rgba(154, 106, 18, 0.12);
  --error: #991b1b;
  --error-subtle: rgba(153, 27, 27, 0.14);
  --error-tint: rgba(153, 27, 27, 0.12);
  --info: #2563eb;
  --info-tint: rgba(37, 99, 235, 0.1);

  --shadow-sm: 0 1px 2px rgba(20, 20, 19, 0.04);
  --shadow-md: 0 4px 20px rgba(20, 20, 19, 0.05);
  --shadow-lg: 0 8px 32px rgba(20, 20, 19, 0.1);
  --shadow-popover: 0 4px 24px rgba(20, 20, 19, 0.1), 0 0 0 1px rgba(31, 30, 29, 0.08);
  --scrim: rgba(20, 20, 19, 0.4);

  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-xl: 16px;
  --radius-full: 9999px;

  --t-clay: #b4553a; --t-clay-bg: rgba(198, 97, 63, 0.13);
  --t-olive: #5b6f43; --t-olive-bg: rgba(120, 140, 93, 0.18);
  --t-sky: #3b73a3; --t-sky-bg: rgba(106, 155, 204, 0.18);
  --t-kraft: #8f6234; --t-kraft-bg: rgba(212, 162, 127, 0.26);
  --t-fig: #7a4768; --t-fig-bg: rgba(150, 90, 130, 0.14);
  --t-cactus: #2f7260; --t-cactus-bg: rgba(61, 122, 106, 0.15);
  --t-slate: #4f4e49; --t-slate-bg: rgba(85, 84, 79, 0.12);

  --z-sticky: 100;
  --z-dropdown: 200;
  --z-drawer: 600;
  --z-modal: 620;
  --z-toast: 700;
  color-scheme: light;
}

[data-theme="dark"],
html.dark {
  --bg: #262624;
  --bg-side: #1f1e1d;
  --fg: #faf9f5;
  --fg-2: #dedcd1;
  --fg-3: #9c9a92;
  --surface-0: #30302e;
  --surface-1: #2b2b29;
  --surface-2: #3a3938;
  --surface-3: #454443;
  --bg-surface-0: #30302e;
  --bg-surface-1: #2b2b29;
  --bg-surface-2: #3a3938;
  --bg-surface-3: #454443;
  --hover: rgba(250, 249, 245, 0.05);
  --active: rgba(250, 249, 245, 0.09);
  --border-subtle: rgba(222, 220, 209, 0.1);
  --border-medium: rgba(222, 220, 209, 0.2);
  --border-strong: rgba(222, 220, 209, 0.32);
  --border-focus: #d97757;

  --accent: #d97757;
  --accent-hover: #e58a6b;
  --accent-fg: #1f1e1d;
  --accent-soft: rgba(217, 119, 87, 0.14);
  --accent-tint: rgba(217, 119, 87, 0.14);
  --accent-border: rgba(217, 119, 87, 0.42);

  --success: #4ade80;
  --success-subtle: rgba(22, 101, 52, 0.3);
  --success-tint: rgba(74, 222, 128, 0.12);
  --warn: #d8a64a;
  --warning: #d8a64a;
  --warn-tint: rgba(216, 166, 74, 0.14);
  --error: #f87171;
  --error-subtle: rgba(153, 27, 27, 0.32);
  --error-tint: rgba(248, 113, 113, 0.12);
  --info: #60a5fa;
  --info-tint: rgba(96, 165, 250, 0.12);

  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3);
  --shadow-md: 0 4px 20px rgba(0, 0, 0, 0.25);
  --shadow-lg: 0 8px 32px rgba(0, 0, 0, 0.4);
  --shadow-popover: 0 4px 24px rgba(0, 0, 0, 0.4), 0 0 0 1px rgba(222, 220, 209, 0.12);
  --scrim: rgba(0, 0, 0, 0.55);

  --t-clay: #e8957a; --t-clay-bg: rgba(217, 119, 87, 0.18);
  --t-olive: #a9bf8b; --t-olive-bg: rgba(120, 140, 93, 0.24);
  --t-sky: #8fbbe3; --t-sky-bg: rgba(106, 155, 204, 0.22);
  --t-kraft: #e6bc98; --t-kraft-bg: rgba(212, 162, 127, 0.2);
  --t-fig: #cfa3c1; --t-fig-bg: rgba(150, 90, 130, 0.26);
  --t-cactus: #82c9b5; --t-cactus-bg: rgba(61, 122, 106, 0.28);
  --t-slate: #c9c7bd; --t-slate-bg: rgba(222, 220, 209, 0.1);

  color-scheme: dark;
}

[data-tint="clay"] { --t: var(--t-clay); --tb: var(--t-clay-bg); }
[data-tint="olive"] { --t: var(--t-olive); --tb: var(--t-olive-bg); }
[data-tint="sky"] { --t: var(--t-sky); --tb: var(--t-sky-bg); }
[data-tint="kraft"] { --t: var(--t-kraft); --tb: var(--t-kraft-bg); }
[data-tint="fig"] { --t: var(--t-fig); --tb: var(--t-fig-bg); }
[data-tint="cactus"] { --t: var(--t-cactus); --tb: var(--t-cactus-bg); }
[data-tint="slate"] { --t: var(--t-slate); --tb: var(--t-slate-bg); }

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
* { scrollbar-width: thin; scrollbar-color: var(--border-medium) transparent; }
html {
  font-family: var(--font-sans); font-size: 15px; line-height: 1.5;
  background: var(--bg); color: var(--fg);
  -webkit-font-smoothing: antialiased; -webkit-text-size-adjust: 100%; overflow-x: clip;
}
body {
  min-height: 100vh; min-height: 100dvh;
  background: var(--bg); color: var(--fg);
  display: flex; flex-direction: column; overflow-x: clip; width: 100%;
}
a { color: inherit; text-decoration: none; }
button, input, select, textarea { font: inherit; color: inherit; }
button { background: none; border: 0; cursor: pointer; }
button:disabled { cursor: not-allowed; opacity: 0.45; }
h1, h2, h3 { font-weight: 500; line-height: 1.25; }
code, kbd, pre, samp, .mono { font-family: var(--font-mono); }
.serif { font-family: var(--font-serif); }
pre { white-space: pre-wrap; overflow-wrap: anywhere; }
::selection { background: var(--accent-soft); }
:focus:not(:focus-visible) { outline: none; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
input:focus-visible, textarea:focus-visible, select:focus-visible { outline: none; }
[hidden], .hidden { display: none !important; }
.text-muted { color: var(--fg-3); }
.ico { width: 16px; height: 16px; flex-shrink: 0; display: inline-block; vertical-align: middle; }
.ico-sm { width: 14px; height: 14px; flex-shrink: 0; display: inline-block; vertical-align: middle; }
.ico-lg { width: 18px; height: 18px; flex-shrink: 0; display: inline-block; vertical-align: middle; }
.ico-xl { width: 22px; height: 22px; flex-shrink: 0; display: inline-block; vertical-align: middle; }
.ico-hero { width: 32px; height: 32px; flex-shrink: 0; display: inline-block; vertical-align: middle; }

/* ---------- Krix App Frame (Topbar + Compact Floating Sidebar) ---------- */
.topbar {
  display: flex; position: fixed; top: 0; left: 0; right: 0; z-index: var(--z-sticky);
  height: 54px; align-items: center; justify-content: space-between; padding: 0 16px;
  background: var(--bg); border-bottom: 1px solid var(--border-subtle);
}
.tb-left, .tb-right { display: flex; align-items: center; gap: 6px; min-width: 40px; }
.tb-right { justify-content: flex-end; }
.tb-center { display: flex; align-items: center; justify-content: center; }
.topbar-spacer { width: 34px; height: 34px; display: inline-block; flex-shrink: 0; }
.brand, .sb-brand {
  display: inline-flex; align-items: center; gap: 10px;
  font-family: var(--font-serif); font-size: 20px; font-weight: 500; letter-spacing: -0.01em; color: var(--fg); min-width: 0;
}
.brand-avatar, .sb-brand img { width: 24px; height: 24px; border-radius: 6px; flex-shrink: 0; object-fit: cover; }

.krix-sidebar {
  position: fixed; top: 60px; left: 14px; right: auto; bottom: auto;
  width: min(264px, calc(100vw - 28px));
  max-height: calc(100dvh - 76px);
  background: var(--bg-side);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-lg);
  display: flex; flex-direction: column;
  z-index: calc(var(--z-sticky) + 2);
  opacity: 0; transform: translateY(-8px) scale(0.98);
  pointer-events: none;
  transition: opacity .16s ease, transform .16s ease;
  overflow: hidden;
}
.nav-open .krix-sidebar { opacity: 1; transform: none; pointer-events: auto; }
.krix-scrim {
  position: fixed; inset: 0; background: var(--scrim);
  z-index: calc(var(--z-sticky) - 1);
  opacity: 0; pointer-events: none; transition: opacity .18s;
}
.nav-open .krix-scrim { opacity: 1; pointer-events: auto; }
.sb-nav { display: flex; flex-direction: column; gap: 2px; padding: 8px; overflow-y: auto; flex: 1; }
.sb-link {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  height: 38px; padding: 0 10px; border-radius: var(--radius-md);
  color: var(--fg-2); font-size: 14px; white-space: nowrap; transition: background .12s, color .12s;
}
.sb-link-l { display: inline-flex; align-items: center; gap: 10px; }
.sb-link svg { flex-shrink: 0; color: var(--fg-3); }
.sb-link:hover { background: var(--hover); color: var(--fg); }
.sb-link.active { background: var(--active); color: var(--fg); font-weight: 500; }
.sb-link.active svg { color: var(--fg); }

.topbar-menu-btn .icon-menu { display: inline-flex; }
.topbar-menu-btn .icon-close { display: none; }
.nav-open .topbar-menu-btn .icon-menu { display: none; }
.nav-open .topbar-menu-btn .icon-close { display: inline-flex; }

.icon-btn {
  width: 34px; height: 34px; display: inline-flex; align-items: center; justify-content: center;
  border-radius: var(--radius-md); color: var(--fg-3); flex-shrink: 0;
  transition: background .12s, color .12s;
}
.icon-btn:hover { background: var(--hover); color: var(--fg); }
.icon-btn.active { background: var(--accent-soft); color: var(--accent); }
.icon-btn.sm { width: 30px; height: 30px; }

/* ---------- Page Layout ---------- */
.page { width: 100%; max-width: 1040px; margin: 0 auto; padding: 84px 24px 36px; flex: 1; }
.page.narrow { max-width: 760px; }
.page-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; flex-wrap: wrap; margin-bottom: 24px; }
.page-title { font-family: var(--font-serif); font-size: 32px; font-weight: 400; letter-spacing: -0.015em; display: inline-flex; align-items: center; gap: 10px; }
.page-sub { margin-top: 6px; color: var(--fg-3); font-size: 14.5px; max-width: 62ch; }
.head-actions, .page-actions { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.stack { display: flex; flex-direction: column; gap: 16px; }
.cluster { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.grow { flex: 1; min-width: 0; }

/* Centered Minimal Footer (Privacy, Terms, Help only) */
.page-foot {
  padding: 22px 24px 30px;
  text-align: center;
  font-size: 13px;
  color: var(--fg-3);
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  align-items: center;
  gap: 8px 22px;
  border-top: 1px solid var(--border-subtle);
  margin-top: auto;
}
.page-foot a { color: var(--fg-3); transition: color .12s; }
.page-foot a:hover { color: var(--fg); text-decoration: underline; text-underline-offset: 3px; }

/* ---------- Surfaces ---------- */
.panel, .card, .s-section {
  background: var(--bg-surface-0);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-xl);
  padding: 20px;
}
.panel + .panel, .s-section + .s-section { margin-top: 16px; }
.panel.flush { padding: 0; overflow: hidden; }
.panel-head, .s-sec-head {
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  margin-bottom: 14px; padding-bottom: 12px; border-bottom: 1px solid var(--border-subtle);
}
.panel-title, .s-sec-title { font-size: 16px; font-weight: 500; display: inline-flex; align-items: center; gap: 8px; }
.panel-sub { font-size: 13px; color: var(--fg-3); margin-top: 2px; }
.panel.danger { border-color: rgba(181, 51, 51, 0.35); }
.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; }
.stat { background: var(--bg-surface-1); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); padding: 12px 14px; min-width: 0; }
.stat-label { font-size: 12px; color: var(--fg-3); }
.stat-value { font-family: var(--font-serif); font-size: 24px; margin-top: 2px; overflow-wrap: anywhere; }
.stat-value.sm { font-family: var(--font-sans); font-size: 15px; font-weight: 500; margin-top: 4px; }
.empty { text-align: center; padding: 36px 16px; color: var(--fg-3); font-size: 14px; }

/* ---------- Buttons ---------- */
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 7px;
  height: 36px; padding: 0 14px; border-radius: var(--radius-md);
  border: 1px solid var(--border-medium); background: var(--bg-surface-0);
  color: var(--fg); font-size: 13.5px; font-weight: 500; white-space: nowrap; cursor: pointer;
  transition: background .12s, border-color .12s, color .12s;
}
.btn:hover:not(:disabled) { background: var(--hover); border-color: var(--border-strong); }
.btn:active:not(:disabled) { background: var(--active); }
.btn.primary, .btn-primary { background: var(--fg); color: var(--bg); border-color: var(--fg); }
.btn.primary:hover:not(:disabled), .btn-primary:hover:not(:disabled) { background: var(--fg-2); border-color: var(--fg-2); }
.btn.accent { background: var(--accent); color: var(--accent-fg); border-color: var(--accent); }
.btn.accent:hover:not(:disabled) { background: var(--accent-hover); border-color: var(--accent-hover); }
.btn.danger, .btn-danger { color: var(--error); border-color: rgba(181, 51, 51, 0.35); background: transparent; }
.btn.danger:hover:not(:disabled), .btn-danger:hover:not(:disabled) { background: var(--error-subtle); }
.btn.ghost, .btn-ghost { background: transparent; border-color: transparent; color: var(--fg-2); }
.btn.ghost:hover:not(:disabled), .btn-ghost:hover:not(:disabled) { background: var(--hover); color: var(--fg); }
.btn.secondary { background: transparent; border-color: var(--border-medium); }
.btn.sm, .btn-sm { height: 30px; padding: 0 10px; font-size: 12.5px; }
.btn.icon { width: 32px; height: 32px; padding: 0; }
.btn.block { width: 100%; }
.btn-active { background: var(--accent-soft); color: var(--accent); border-color: var(--accent-border); }

.badge, .pill {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 2px 9px; border-radius: var(--radius-full);
  background: var(--bg-surface-2); color: var(--fg-2);
  font-size: 12px; font-weight: 500; white-space: nowrap;
}
.badge.success, .pill-success { background: var(--success-subtle); color: var(--success); }
.badge.warn, .pill-warn { background: var(--warning-subtle, var(--warn-tint)); color: var(--warn); }
.badge.bad, .pill-error { background: var(--error-subtle); color: var(--error); }
.pill-accent { background: var(--accent-soft); color: var(--accent); }

/* ---------- Inputs & Search ---------- */
.input, .textarea, textarea.input {
  width: 100%; height: 36px; padding: 0 12px;
  background: var(--bg-surface-0); border: 1px solid var(--border-medium);
  border-radius: var(--radius-md); font-size: 13.5px; color: var(--fg);
  transition: border-color .12s, box-shadow .12s;
}
.textarea, textarea.input { height: auto; padding: 10px 12px; line-height: 1.5; resize: vertical; font-family: var(--font-mono); font-size: 13px; }
.input:focus, .textarea:focus, textarea.input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.input.mono { font-family: var(--font-mono); font-size: 13px; }
.input::placeholder, .textarea::placeholder { color: var(--fg-3); }
.field { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.field.full { grid-column: 1 / -1; }
.field > label, .field-label { font-size: 13px; font-weight: 500; color: var(--fg-2); display: inline-flex; align-items: center; gap: 6px; }
.field-hint { font-size: 12px; color: var(--fg-3); line-height: 1.45; }
.input-row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.input-row .input { flex: 1; min-width: 180px; }

.search, .search-field {
  position: relative; display: flex; align-items: center; gap: 8px;
  height: 36px; padding: 0 12px;
  background: var(--bg-surface-0); border: 1px solid var(--border-medium);
  border-radius: var(--radius-lg); color: var(--fg-3); min-width: 0; width: 100%; max-width: 340px;
  transition: border-color .12s, box-shadow .12s;
}
.search:focus-within, .search-field:focus-within { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.search input, .search-field input {
  flex: 1; min-width: 0; border: 0; background: transparent; outline: none;
  font-size: 13.5px; color: var(--fg); height: 100%; padding: 0; box-shadow: none !important;
}
.search-field .s-ico { color: var(--fg-3); flex-shrink: 0; pointer-events: none; }

/* ---------- Krix Custom Dropdown (replaces all native selects) ---------- */
.krix-custom-dropdown { position: relative; display: inline-block; min-width: 150px; }
.krix-custom-dropdown.block { width: 100%; display: block; }
.krix-dropdown-trigger {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  width: 100%; height: 36px; padding: 0 10px 0 12px;
  border: 1px solid var(--border-medium); border-radius: var(--radius-md);
  background: var(--bg-surface-0); color: var(--fg);
  font-size: 13.5px; font-weight: 450; text-align: left; cursor: pointer;
  transition: border-color .14s ease, background-color .14s ease, box-shadow .14s ease;
}
.krix-dropdown-trigger:hover:not(:disabled) { border-color: var(--fg-3); background: var(--bg-surface-1); }
.krix-dropdown-trigger:focus-visible, .krix-custom-dropdown.open .krix-dropdown-trigger {
  outline: none; border-color: var(--border-focus); box-shadow: 0 0 0 3px var(--accent-soft);
}
.krix-dropdown-label { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.krix-dropdown-chevron {
  display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0;
  width: 16px; height: 16px; color: var(--fg-3);
  transition: transform .18s cubic-bezier(0.16, 1, 0.3, 1), color .14s ease;
}
.krix-custom-dropdown.open .krix-dropdown-chevron { transform: rotate(180deg); color: var(--fg); }
.krix-dropdown-popover {
  position: absolute; top: calc(100% + 6px); left: 0; min-width: 100%;
  max-width: min(340px, calc(100vw - 32px)); max-height: 280px; overflow-y: auto;
  padding: 5px; background: var(--bg-surface-0); border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg); box-shadow: var(--shadow-popover); z-index: var(--z-dropdown);
  animation: pop .12s ease-out; display: flex; flex-direction: column; gap: 2px;
}
.krix-dropdown-option {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 8px 10px; border-radius: var(--radius-md); font-size: 13.5px; color: var(--fg-2);
  cursor: pointer; white-space: nowrap; transition: background-color .1s ease, color .1s ease;
}
.krix-dropdown-option:hover { background: var(--hover); color: var(--fg); }
.krix-dropdown-option.selected { background: var(--accent-soft); color: var(--fg); font-weight: 500; }
.krix-dropdown-option-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.krix-dropdown-check { opacity: 0; color: var(--accent); flex-shrink: 0; transition: opacity .12s ease; }
.krix-dropdown-option.selected .krix-dropdown-check { opacity: 1; }
.krix-dropdown-native { position: absolute; width: 1px; height: 1px; opacity: 0; pointer-events: none; }

/* ---------- Switch ---------- */
.switch { display: inline-flex; align-items: center; gap: 10px; cursor: pointer; font-size: 13.5px; color: var(--fg-2); user-select: none; }
.switch input { position: absolute; opacity: 0; width: 1px; height: 1px; }
.switch-track {
  position: relative; width: 38px; height: 22px; flex-shrink: 0;
  border-radius: 999px; background: var(--bg-surface-3); border: 1px solid var(--border-medium);
  transition: background .15s, border-color .15s;
}
.switch-track::after {
  content: ""; position: absolute; top: 2px; left: 2px; width: 16px; height: 16px;
  border-radius: 50%; background: var(--bg-surface-0); box-shadow: 0 1px 2px rgba(0,0,0,0.2);
  transition: transform .15s;
}
.switch input:checked + .switch-track { background: var(--accent); border-color: var(--accent); }
.switch input:checked + .switch-track::after { transform: translateX(16px); background: #fff; }

/* ---------- Kebab & Popover Menus ---------- */
.kebab-wrap { position: relative; display: inline-flex; }
.kebab-menu {
  position: absolute; top: calc(100% + 6px); right: 0; z-index: 300;
  min-width: 196px; padding: 5px;
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg); box-shadow: var(--shadow-popover);
  display: none; flex-direction: column; gap: 2px; animation: pop .12s ease-out;
}
.kebab-menu.open { display: flex; }
.kebab-item {
  display: flex; align-items: center; gap: 10px; width: 100%; padding: 8px 10px;
  border-radius: var(--radius-md); font-size: 13px; color: var(--fg-2); text-align: left;
  transition: background .1s, color .1s;
}
.kebab-item:hover { background: var(--hover); color: var(--fg); }
.kebab-item.danger { color: var(--error); }
.kebab-item.danger:hover { background: var(--error-subtle); }
.kebab-div { height: 1px; background: var(--border-subtle); margin: 4px 2px; }

/* ---------- Modals, Drawers, Toasts ---------- */
.modal-backdrop {
  display: none; position: fixed; inset: 0; background: var(--scrim);
  backdrop-filter: blur(5px); -webkit-backdrop-filter: blur(5px);
  z-index: var(--z-modal); align-items: center; justify-content: center; padding: 16px;
}
.modal-backdrop.open { display: flex; }
.modal-card, .modal-box {
  width: 100%; max-width: 480px; max-height: calc(100dvh - 32px); overflow-y: auto;
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle);
  border-radius: 20px; padding: 22px 24px; box-shadow: var(--shadow-lg); animation: pop .14s ease-out;
}
.modal-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 14px; }
.modal-title { font-family: var(--font-serif); font-size: 20px; font-weight: 400; display: inline-flex; align-items: center; gap: 9px; }
.modal-body { display: flex; flex-direction: column; gap: 12px; }
.modal-foot, .modal-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 18px; }

.drawer-backdrop {
  position: fixed; inset: 0; z-index: calc(var(--z-drawer) - 5);
  background: var(--scrim); backdrop-filter: blur(4px);
  opacity: 0; pointer-events: none; transition: opacity .18s ease;
}
.drawer-backdrop.open { opacity: 1; pointer-events: auto; }
.drawer {
  position: fixed; top: 0; right: 0; bottom: 0; z-index: var(--z-drawer);
  width: min(560px, 100vw); background: var(--bg-surface-0);
  border-left: 1px solid var(--border-subtle); box-shadow: var(--shadow-lg);
  display: flex; flex-direction: column;
  transform: translateX(105%); transition: transform .2s ease;
}
.drawer.open { transform: translateX(0); }
.drawer-head {
  padding: 16px 20px; border-bottom: 1px solid var(--border-subtle);
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-shrink: 0;
}
.drawer-title { font-family: var(--font-serif); font-size: 21px; font-weight: 400; display: inline-flex; align-items: center; gap: 9px; }
.drawer-body { padding: 16px 20px 24px; overflow-y: auto; flex: 1; display: flex; flex-direction: column; gap: 12px; }

.toast {
  position: fixed; left: 50%; bottom: 22px; transform: translateX(-50%) translateY(10px);
  z-index: var(--z-toast); pointer-events: none; opacity: 0;
  display: inline-flex; align-items: center; gap: 9px;
  padding: 10px 14px; border-radius: 12px;
  background: var(--bg-surface-0); color: var(--fg);
  border: 1px solid var(--border-medium); box-shadow: var(--shadow-popover);
  font-size: 13.5px; font-weight: 500;
  transition: opacity .16s ease, transform .16s ease;
}
.toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }
.toast.err { border-color: rgba(153, 27, 27, 0.45); color: var(--error); }

/* ---------- Cookie Banner ---------- */
.cookie-banner {
  position: fixed; right: 18px; bottom: 18px; z-index: var(--z-modal);
  width: min(360px, calc(100vw - 32px));
  background: var(--bg-surface-0); border: 1px solid var(--border-medium);
  border-radius: 16px; padding: 16px; box-shadow: var(--shadow-lg);
  display: none; flex-direction: column; gap: 10px;
}
.cookie-banner.show { display: flex; }
.cookie-head { display: flex; align-items: center; justify-content: space-between; font-size: 13.5px; font-weight: 600; }
.cookie-body { font-size: 12.5px; color: var(--fg-3); line-height: 1.5; }
.cookie-foot { display: flex; justify-content: flex-end; gap: 8px; }

/* ---------- Offline Banner, Pagination, Loader, Thumb ---------- */
.offline-banner {
  display: none; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  padding: 12px 16px; border-radius: var(--radius-lg); margin-bottom: 16px;
  background: var(--error-subtle); border: 1px solid rgba(153, 27, 27, 0.35); color: var(--error); font-size: 13px;
}
.offline-banner.show { display: flex; }
.offline-banner-l { display: flex; align-items: center; gap: 9px; }

.pagination { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-top: 14px; font-size: 13px; color: var(--fg-3); }
.page-btns { display: flex; align-items: center; gap: 6px; }
.search-loader { display: inline-flex; align-items: center; gap: 10px; padding: 14px 4px; color: var(--fg-3); font-size: 13px; }
.search-dots { display: inline-flex; align-items: center; gap: 5px; }
.search-dots span { width: 6px; height: 6px; border-radius: 50%; background: var(--accent); display: inline-block; animation: kyokoBounce 0.9s infinite ease-in-out; }
.search-dots span:nth-child(2) { animation-delay: 0.14s; }
.search-dots span:nth-child(3) { animation-delay: 0.28s; }
@keyframes kyokoBounce { 0%, 80%, 100% { transform: translateY(0); opacity: 0.45; } 40% { transform: translateY(-5px); opacity: 1; } }
@keyframes pop { from { opacity: 0; transform: scale(.98) translateY(-2px); } to { opacity: 1; transform: none; } }

.save-path-hint { font-family: var(--font-mono); font-size: 11.5px; color: var(--fg-3); margin-top: 4px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
body[data-show-path="0"] .save-path-hint { display: none; }
body[data-density="minimal"] .meta-extra { display: none; }
.k-thumb { width: 42px; height: 42px; border-radius: 10px; background: var(--bg-surface-2); border: 1px solid var(--border-subtle); display: flex; align-items: center; justify-content: center; flex-shrink: 0; overflow: hidden; color: var(--fg-3); }
.k-thumb img { width: 100%; height: 100%; object-fit: cover; }

/* ---------- Bulk Float ---------- */
.bulk-float {
  position: fixed; left: 50%; bottom: 20px; z-index: 250;
  transform: translateX(-50%) translateY(90px);
  background: var(--bg-surface-0); border: 1px solid var(--border-medium);
  border-radius: 14px; padding: 9px 14px; box-shadow: var(--shadow-lg);
  display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
  opacity: 0; pointer-events: none; transition: transform .18s ease, opacity .16s ease;
}
.bulk-float.show { transform: translateX(-50%) translateY(0); opacity: 1; pointer-events: auto; }
.bulk-cnt { font-size: 13px; font-weight: 600; padding: 0 6px; }

/* ---------- Docs / Help / Legal (Krix-matched) ---------- */
.docs-crumbs { display: flex; align-items: center; gap: 6px; font-size: 13px; color: var(--fg-3); margin-bottom: 18px; }
.docs-crumbs a:hover { color: var(--fg); }
.docs-head {
  display: flex; align-items: flex-start; gap: 18px; padding: 26px 28px;
  border-radius: 20px; background: var(--bg-surface-0); border: 1px solid var(--border-subtle); margin-bottom: 24px;
}
.docs-logo-badge {
  width: 46px; height: 46px; border-radius: 13px; display: inline-flex; align-items: center; justify-content: center;
  background: #141413; border: 1px solid rgba(250,249,245,0.14); flex-shrink: 0; padding: 7px;
}
.docs-logo-badge img { width: 100%; height: 100%; border-radius: 6px; object-fit: cover; }
.docs-head-body { flex: 1; min-width: 0; }
.docs-head h1 { font-family: var(--font-serif); font-size: clamp(26px, 4vw, 36px); font-weight: 400; letter-spacing: -0.02em; }
.docs-head-sub { margin-top: 6px; font-size: 15px; color: var(--fg-2); max-width: 62ch; }
.docs-head-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 16px; margin-top: 12px; font-size: 13px; color: var(--fg-3); }
.docs-pill { display: inline-flex; align-items: center; padding: 3px 11px; border-radius: var(--radius-full); font-size: 12px; font-weight: 500; background: var(--tb, var(--bg-surface-2)); color: var(--t, var(--fg-2)); }

.legal-tabs { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; }
.legal-tabs a {
  display: inline-flex; align-items: center; gap: 7px; height: 34px; padding: 0 13px;
  border-radius: var(--radius-md); border: 1px solid var(--border-medium); background: var(--bg-surface-1);
  font-size: 13px; font-weight: 500; color: var(--fg-2); transition: background .12s, color .12s, border-color .12s;
}
.legal-tabs a:hover { background: var(--hover); color: var(--fg); }
.legal-tabs a[aria-current="page"] { background: var(--fg); color: var(--bg); border-color: var(--fg); }

.legal-facts-title { font-size: 13px; font-weight: 600; color: var(--fg-3); text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 10px; }
.legal-facts { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-bottom: 28px; }
.legal-fact {
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-xl);
  padding: 18px; display: flex; flex-direction: column; gap: 8px;
}
.tile { width: 38px; height: 38px; border-radius: 11px; display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; color: var(--t, var(--fg)); background: var(--tb, var(--bg-surface-2)); }
.legal-fact h3 { font-size: 15px; font-weight: 600; }
.legal-fact p { font-size: 13.5px; color: var(--fg-3); line-height: 1.5; }

.docs-grid.legal { display: grid; grid-template-columns: 220px minmax(0, 1fr); gap: 28px; align-items: start; }
.docs-toc { position: sticky; top: 76px; display: flex; flex-direction: column; gap: 4px; }
.docs-toc-label { font-size: 11.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--fg-3); padding: 0 10px 6px; }
.docs-toc a { font-size: 13px; color: var(--fg-3); padding: 6px 10px; border-radius: var(--radius-md); transition: background .12s, color .12s; }
.docs-toc a:hover { background: var(--hover); color: var(--fg); }
.legal-body { display: flex; flex-direction: column; gap: 16px; min-width: 0; }
.legal-sec {
  display: flex; gap: 16px; align-items: flex-start; padding: 20px 22px;
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-xl);
}
.legal-num {
  width: 28px; height: 28px; border-radius: 999px; flex-shrink: 0;
  background: var(--bg-surface-2); color: var(--fg-2); font-family: var(--font-mono); font-size: 12.5px; font-weight: 600;
  display: inline-flex; align-items: center; justify-content: center; margin-top: 2px;
}
.legal-text { flex: 1; min-width: 0; }
.legal-text h2 { font-family: var(--font-serif); font-size: 20px; font-weight: 500; margin-bottom: 6px; }
.legal-text p { font-size: 14px; color: var(--fg-2); line-height: 1.62; }
.legal-text p + p { margin-top: 8px; }
.doc-pager { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin-top: 12px; }
.doc-pager-card {
  display: flex; flex-direction: column; gap: 4px; padding: 16px 18px;
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-xl);
  transition: border-color .14s, background .14s;
}
.doc-pager-card:hover { border-color: var(--border-medium); background: var(--hover); }
.doc-pager-next { text-align: right; align-items: flex-end; }
.doc-pager-dir { font-size: 12px; color: var(--fg-3); display: inline-flex; align-items: center; gap: 4px; }
.doc-pager-title { font-family: var(--font-serif); font-size: 17px; color: var(--fg); }

@media (max-width: 860px) {
  .page { padding: 72px 16px 28px; }
  .legal-facts { grid-template-columns: 1fr; }
  .docs-grid.legal { grid-template-columns: 1fr; }
  .docs-toc { position: static; flex-direction: row; flex-wrap: wrap; }
  .doc-pager { grid-template-columns: 1fr; }
}
"""

THEME_INIT_SCRIPT = """
(function() {
  try {
    var saved = localStorage.getItem('kyoko-theme');
    var theme = (saved === 'light' || saved === 'dark') ? saved : (document.documentElement.getAttribute('data-theme') || 'dark');
    document.documentElement.setAttribute('data-theme', theme);
    document.documentElement.classList.toggle('dark', theme === 'dark');
  } catch (e) {}
})();
"""

THEME_TOGGLE_SCRIPT = """
(function() {
  window.kyokoSetTheme = function(theme) {
    var t = (theme === 'light') ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', t);
    document.documentElement.classList.toggle('dark', t === 'dark');
    try { localStorage.setItem('kyoko-theme', t); } catch (e) {}
  };

  window.kyokoMakeRegex = function(raw) {
    if (!raw) return null;
    try { return new RegExp(raw, 'i'); }
    catch (e) {
      return new RegExp(String(raw).replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&'), 'i');
    }
  };

  window.kyokoMatch = function(text, query) {
    var q = String(query || '').trim();
    if (!q) return true;
    var rx = window.kyokoMakeRegex(q);
    return rx ? rx.test(String(text || '')) : true;
  };

  window.toggleNav = function(open) {
    var root = document.documentElement;
    var next = (open === undefined) ? !root.classList.contains('nav-open') : !!open;
    root.classList.toggle('nav-open', next);
    var btn = document.getElementById('topbarNavToggle');
    if (btn) {
      btn.setAttribute('aria-expanded', next ? 'true' : 'false');
      btn.setAttribute('aria-label', next ? 'Close menu' : 'Open menu');
    }
  };

  window.closeAllPopovers = function(exceptEl) {
    document.querySelectorAll('.kebab-menu.open').forEach(function(m) {
      if (m !== exceptEl) m.classList.remove('open');
    });
  };

  window.toggleKebabMenu = function(e, menuId) {
    if (e) e.stopPropagation();
    var m = document.getElementById(menuId);
    if (!m) return;
    var wasOpen = m.classList.contains('open');
    window.closeAllPopovers(null);
    if (!wasOpen) m.classList.add('open');
  };

  function closeSelects(except) {
    document.querySelectorAll('.krix-custom-dropdown.open').forEach(function(d) {
      if (d === except) return;
      d.classList.remove('open');
      var p = d.querySelector('.krix-dropdown-popover'); if (p) p.hidden = true;
      var t = d.querySelector('.krix-dropdown-trigger'); if (t) t.setAttribute('aria-expanded', 'false');
    });
  }

  window.toggleCustomDropdown = function(id) {
    var wrapper = document.getElementById(id + '_wrapper');
    var popover = document.getElementById(id + '_popover');
    var trigger = document.getElementById(id + '_trigger');
    if (!wrapper || !popover) return;
    var wasOpen = wrapper.classList.contains('open');
    closeSelects(wrapper);
    wrapper.classList.toggle('open', !wasOpen);
    popover.hidden = wasOpen;
    if (trigger) trigger.setAttribute('aria-expanded', wasOpen ? 'false' : 'true');
  };

  window.selectCustomDropdownOption = function(id, value, label) {
    var wrapper = document.getElementById(id + '_wrapper');
    var popover = document.getElementById(id + '_popover');
    var labelEl = document.getElementById(id + '_label');
    var native = document.getElementById(id);
    var trigger = document.getElementById(id + '_trigger');
    if (labelEl) labelEl.textContent = label;
    if (wrapper) wrapper.classList.remove('open');
    if (popover) {
      popover.hidden = true;
      popover.querySelectorAll('.krix-dropdown-option').forEach(function(opt) {
        var match = opt.getAttribute('data-value') === value;
        opt.classList.toggle('selected', match);
        opt.setAttribute('aria-selected', match ? 'true' : 'false');
      });
    }
    if (trigger) trigger.setAttribute('aria-expanded', 'false');
    if (native) {
      native.value = value;
      native.dispatchEvent(new Event('change', { bubbles: true }));
    }
  };

  window.setCustomDropdownValue = function(id, value) {
    var popover = document.getElementById(id + '_popover');
    var labelEl = document.getElementById(id + '_label');
    var native = document.getElementById(id);
    if (native) native.value = value;
    var nextLabel = '';
    if (popover) {
      popover.querySelectorAll('.krix-dropdown-option').forEach(function(opt) {
        var match = opt.getAttribute('data-value') === String(value);
        opt.classList.toggle('selected', match);
        opt.setAttribute('aria-selected', match ? 'true' : 'false');
        if (match) nextLabel = opt.textContent.trim();
      });
    }
    if (labelEl && nextLabel) labelEl.textContent = nextLabel;
  };

  document.addEventListener('click', function(e) {
    if (!e.target.closest('.krix-custom-dropdown')) closeSelects(null);
    if (!e.target.closest('.kebab-wrap')) window.closeAllPopovers(null);
    if (document.documentElement.classList.contains('nav-open') && !e.target.closest('#appSidebar, #topbarNavToggle')) {
      window.toggleNav(false);
    }
  });

  document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
      closeSelects(null);
      window.closeAllPopovers(null);
      window.toggleNav(false);
    }
  });

  window.kyokoFmtTime = function(ts) {
    if (!ts) return '--';
    var d = new Date(Number(ts) * 1000);
    if (isNaN(d.getTime())) return '--';
    var fmt = window.KYOKO_TIME_FORMAT || '12h';
    try {
      return d.toLocaleString([], {
        year: 'numeric', month: 'short', day: 'numeric',
        hour: '2-digit', minute: '2-digit', hour12: fmt !== '24h'
      });
    } catch (e) { return d.toLocaleString(); }
  };

  window.kyokoCopyPath = async function(pathStr) {
    if (!pathStr) return;
    try {
      await navigator.clipboard.writeText(pathStr);
      if (typeof toast === 'function') toast('Copied path to clipboard');
    } catch (e) {
      var ta = document.createElement('textarea');
      ta.value = pathStr;
      document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); if (typeof toast === 'function') toast('Copied path to clipboard'); }
      catch (_) { if (typeof toast === 'function') toast('Copy failed', true); }
      document.body.removeChild(ta);
    }
  };

  window.kyokoApplyDisplayPrefs = function(s) {
    var density = (s && s.card_detail_level) || localStorage.getItem('kyoko-density') || 'balanced';
    var showPath = (s && typeof s.show_saved_path_on_cards === 'boolean')
      ? s.show_saved_path_on_cards
      : (localStorage.getItem('kyoko-show-path') === '1');
    var saveBtnMode = (s && s.show_save_to_device_btn) || localStorage.getItem('kyoko-save-btn-mode') || 'auto';
    window.KYOKO_CARD_DENSITY = density;
    window.KYOKO_SHOW_PATH = showPath;
    window.KYOKO_SAVE_BTN_MODE = saveBtnMode;
    if (document.body) {
      document.body.dataset.density = density;
      document.body.dataset.showPath = (density === 'detailed' || showPath) ? '1' : '0';
    }
  };

  window.kyokoShouldShowSaveBtn = function() {
    var mode = window.KYOKO_SAVE_BTN_MODE || 'auto';
    if (mode === 'always') return true;
    var host = (window.location.hostname || '').toLowerCase();
    var isLocal = (host === '127.0.0.1' || host === 'localhost' || host === '::1');
    if (mode === 'remote_only') return !isLocal;
    return true;
  };

  window.kyokoSaveBtnLabel = function() {
    var host = (window.location.hostname || '').toLowerCase();
    var isLocal = (host === '127.0.0.1' || host === 'localhost' || host === '::1');
    return isLocal ? 'Save Copy to Browser' : 'Save to Device';
  };

  window.dismissCookieBanner = function() {
    var el = document.getElementById('cookie-banner');
    if (el) el.classList.remove('show');
    try { localStorage.setItem('kyoko-cookie-ack', '1'); } catch (e) {}
  };

  document.addEventListener('DOMContentLoaded', function() {
    window.kyokoApplyDisplayPrefs();
    try {
      if (!localStorage.getItem('kyoko-cookie-ack')) {
        var b = document.getElementById('cookie-banner');
        if (b) b.classList.add('show');
      }
    } catch (e) {}
  });
})();
"""


def render_topbar(active="home", standalone=True, speed_btn_html="", extra_right=""):
    # Hamburger menu: ONLY web pages and Help (no Command Palette, no Switch Theme, no Docs/Legal)
    nav_items = [
        ("home", "/", "Home", "home"),
        ("dashboard", "/dashboard", "Dashboard", "activity"),
        ("upload", "/upload", "Upload", "upload_cloud"),
        ("history", "/history", "History", "history"),
        ("settings", "/settings", "Settings", "settings"),
        ("help", "/help", "Help", "help"),
    ]
    sidebar_html = ""
    left_html = ""
    if standalone:
        links = []
        for key, href, label, ico_name in nav_items:
            cls = "sb-link active" if active == key else "sb-link"
            aria = ' aria-current="page"' if active == key else ""
            links.append(
                f'<a class="{cls}" href="{href}"{aria}><span class="sb-link-l">{icon(ico_name, "ico")}<span>{label}</span></span></a>'
            )
        left_html = (
            f'<button type="button" id="topbarNavToggle" class="icon-btn topbar-menu-btn" '
            f'onclick="event.stopPropagation();toggleNav()" aria-label="Open menu" title="Menu" '
            f'aria-expanded="false" aria-controls="appSidebar">'
            f'<span class="icon-menu">{icon("sidebar", "ico-lg")}</span>'
            f'<span class="icon-close">{icon("x", "ico-lg")}</span>'
            f"</button>"
        )
        sidebar_html = f"""
<aside class="krix-sidebar" id="appSidebar" aria-label="Primary navigation" onclick="event.stopPropagation()">
  <nav class="sb-nav">
    {"".join(links)}
  </nav>
</aside>
<div class="krix-scrim" onclick="toggleNav(false)"></div>"""

    href_brand = "/" if standalone else "#top"
    return f"""{sidebar_html}
<header class="topbar">
  <div class="tb-left">{left_html}</div>
  <div class="tb-center">
    <a class="brand" href="{href_brand}">
      <img class="brand-avatar" src="{KYOKO_LOGO_DATA_URI}" alt="KYOKO">
      <span>KYOKO</span>
    </a>
  </div>
  <div class="tb-right">
    {speed_btn_html}
    {extra_right}
  </div>
</header>
"""


def render_cookie_banner(standalone=True):
    if not standalone:
        return ""
    return f"""
<aside class="cookie-banner" id="cookie-banner" role="dialog" aria-label="Local security and cookies">
  <div class="cookie-head">
    <span style="display:inline-flex;align-items:center;gap:8px">{icon("cookie", "ico")}<span>Local Security &amp; Cookies</span></span>
    <button class="icon-btn sm" type="button" onclick="dismissCookieBanner()" aria-label="Close">{icon("x", "ico-sm")}</button>
  </div>
  <p class="cookie-body">KYOKO binds to <code class="mono">127.0.0.1</code> with a single <code class="mono">HttpOnly; SameSite=Strict</code> session cookie (<code class="mono">kyoko_session</code>). Zero tracking.</p>
  <div class="cookie-foot">
    <a class="btn sm ghost" href="/privacy">Privacy</a>
    <button class="btn sm primary" type="button" onclick="dismissCookieBanner()">Got it</button>
  </div>
</aside>
"""


def render_footer(standalone=True):
    if not standalone:
        return ""
    return f"""
<footer class="page-foot">
  <a href="/privacy">Privacy</a>
  <a href="/terms">Terms</a>
  <a href="/help">Help</a>
</footer>
{render_cookie_banner(standalone=standalone)}
"""


def render_home_footer():
    return render_footer(standalone=True)

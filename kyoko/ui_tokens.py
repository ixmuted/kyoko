# kyoko/ui_tokens.py — Shared editorial design tokens, 62+ SVG icons, Krix-inspired compact menu, Kebab menu, 3-dot search loader & cookie banner

from kyoko.assets import KYOKO_LOGO_DATA_URI

FONT_LINKS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..600;1,6..72,400&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
"""

FAVICON_TAG = f'<link rel="icon" type="image/png" href="{KYOKO_LOGO_DATA_URI}">'

# 62 crisp inline SVG icons including custom modern arrows, kebab, hamburger, regex, eye, folder_open, wifi, calendar, upload_cloud & official Google Colab SVG
ICONS = {
    "home": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9.5"/><path d="M9 21v-6h6v6"/></svg>',
    "history": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l3.5 2"/></svg>',
    "settings": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z"/></svg>',
    "help": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9.5"/><path d="M9.4 9.3a2.7 2.7 0 0 1 5.2.9c0 1.8-2.6 2.3-2.6 3.8"/><circle cx="12" cy="17.2" r=".7" fill="currentColor" stroke="none"/></svg>',
    "menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="16" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg>',
    "more_vertical": '<svg viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="5.5" r="1.65"/><circle cx="12" cy="12" r="1.65"/><circle cx="12" cy="18.5" r="1.65"/></svg>',
    "arrow_up": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5"/><path d="m6 11 6-6 6 6"/></svg>',
    "arrow_down": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14"/><path d="m6 13 6 6 6-6"/></svg>',
    "bell": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>',
    "volume": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>',
    "save_device": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12"/><path d="M7 11l5 5 5-5"/><rect x="3" y="17" width="18" height="4" rx="1.5"/></svg>',
    "archive": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="5" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/></svg>',
    "fingerprint": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12C2 6.5 6.5 2 12 2a10 10 0 0 1 8 4"/><path d="M5 19.5C5.5 18 6 15 6 12c0-.7.12-1.37.34-2"/><path d="M17.29 21.02c.12-.6.43-2.3.5-3.02"/><path d="M12 10a2 2 0 0 0-2 2c0 1.02-.1 2.51-.26 4"/><path d="M8.65 22c.21-.66.45-1.32.57-2"/><path d="M14 13.12c0 2.38 0 6.38-1 8.88"/><path d="M2 16h.01"/><path d="M21.8 16c.2-2 .131-5.354 0-6"/><path d="M9 6.8a6 6 0 0 1 9 5.2c0 .47 0 1.17-.02 2"/></svg>',
    "command": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M18 3a3 3 0 0 0-3 3v12a3 3 0 0 0 3 3 3 3 0 0 0 3-3 3 3 0 0 0-3-3H6a3 3 0 0 0-3 3 3 3 0 0 0 3 3 3 3 0 0 0 3-3V6a3 3 0 0 0-3-3 3 3 0 0 0-3 3 3 3 0 0 0 3 3h12a3 3 0 0 0 3-3 3 3 0 0 0-3-3z"/></svg>',
    "scan_shield": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/></svg>',
    "external_link": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>',
    "keyboard": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="M6 8h.01M10 8h.01M14 8h.01M18 8h.01M8 12h.01M12 12h.01M16 12h.01M7 16h10"/></svg>',
    "torrent": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9.5"/><path d="M16.5 9.5a5 5 0 0 0-8.6 3.5c0 2.8 2.2 5 5 5h6.6"/><path d="M14.5 11.5a2.8 2.8 0 0 0-4.8 2c0 1.6 1.3 2.8 2.9 2.8h5.4"/><circle cx="12.2" cy="13.5" r="1" fill="currentColor" stroke="none"/></svg>',
    "activity": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>',
    "sidebar": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><line x1="9" y1="4" x2="9" y2="20"/></svg>',
    "cpu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/></svg>',
    "server": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="8" rx="2"/><rect x="2" y="13" width="20" height="8" rx="2"/><line x1="6" y1="7" x2="6.01" y2="7"/><line x1="6" y1="17" x2="6.01" y2="17"/></svg>',
    "upload_cloud": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 14.9A7 7 0 1 1 15.7 8h1.8a4.5 4.5 0 0 1 2.5 8.2"/><path d="M12 12v9"/><path d="m8 16 4-4 4 4"/></svg>',
    "eye": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12s3.8-7 10-7 10 7 10 7-3.8 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>',
    "folder_open": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2"/></svg>',
    "calendar": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>',
    "wifi": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M1.42 9a16 16 0 0 1 21.16 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><circle cx="12" cy="20" r="1" fill="currentColor" stroke="none"/></svg>',
    "cookie": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a10 10 0 1 0 10 10 4 4 0 0 1-5-5 4 4 0 0 1-5-5Z"/><circle cx="8.5" cy="9.5" r=".9" fill="currentColor" stroke="none"/><circle cx="15.5" cy="14.5" r=".9" fill="currentColor" stroke="none"/><circle cx="10.5" cy="16" r=".9" fill="currentColor" stroke="none"/></svg>',
    "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.6-3.6"/></svg>',
    "sun": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>',
    "moon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3 7 7 0 0 0 21 12.8Z"/></svg>',
    "gauge": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg>',
    "plus": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>',
    "upload": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12"/><path d="m7 8 5-5 5 5"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/></svg>',
    "download": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/></svg>',
    "clipboard": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/></svg>',
    "pause": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/></svg>',
    "play": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="6 4 20 12 6 20 6 4"/></svg>',
    "trash": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M10 11v6M14 11v6"/></svg>',
    "folder": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/></svg>',
    "folder_plus": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/><path d="M12 11v6M9 14h6"/></svg>',
    "sliders": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="6" x2="20" y2="6"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="18" x2="20" y2="18"/><circle cx="9" cy="6" r="2" fill="var(--surface-0)"/><circle cx="15" cy="12" r="2" fill="var(--surface-0)"/><circle cx="10" cy="18" r="2" fill="var(--surface-0)"/></svg>',
    "rss": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11a9 9 0 0 1 9 9"/><path d="M4 4a16 16 0 0 1 16 16"/><circle cx="5" cy="19" r="1.5" fill="currentColor" stroke="none"/></svg>',
    "terminal": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>',
    "refresh": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><polyline points="21 3 21 9 15 9"/></svg>',
    "rotate_ccw": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg>',
    "external": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 3h7v7"/><path d="M10 14 21 3"/><path d="M21 14v5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5"/></svg>',
    "copy": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
    "check": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
    "x": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg>',
    "chevron_down": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>',
    "chevron_up": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="18 15 12 9 6 15"/></svg>',
    "chevron_left": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6"/></svg>',
    "chevron_right": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"/></svg>',
    "info": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9.5"/><line x1="12" y1="16" x2="12" y2="12"/><circle cx="12" cy="8" r=".7" fill="currentColor" stroke="none"/></svg>',
    "shield": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/></svg>',
    "lock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>',
    "key": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="7.5" cy="15.5" r="4.5"/><path d="m21 2-9.6 9.6"/><path d="m15.5 7.5 3 3L22 7l-3-3"/></svg>',
    "code": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>',
    "bell": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>',
    "sort": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m3 16 4 4 4-4"/><path d="M7 20V4"/><path d="m21 8-4-4-4 4"/><path d="M17 4v16"/></svg>',
    "tag": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2H2v10l9.3 9.3a2 2 0 0 0 2.8 0l6.2-6.2a2 2 0 0 0 0-2.8L12 2Z"/><circle cx="7" cy="7" r="1.5" fill="currentColor" stroke="none"/></svg>',
    "filter": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polygon points="22 3 2 3 10 12.5 10 19 14 21 14 12.5 22 3"/></svg>',
    "keyboard": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="5" width="20" height="14" rx="2"/><path d="M6 9h.01M10 9h.01M14 9h.01M18 9h.01M8 13h.01M12 13h.01M16 13h.01M7 16h10"/></svg>',
    "zap": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>',
    "globe": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9.5"/><path d="M2.5 12h19"/><path d="M12 2.5a14.5 14.5 0 0 1 0 19 14.5 14.5 0 0 1 0-19Z"/></svg>',
    "hard_drive": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="12" x2="2" y2="12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11Z"/><circle cx="6" cy="16" r="1" fill="currentColor" stroke="none"/><circle cx="10" cy="16" r="1" fill="currentColor" stroke="none"/></svg>',
    "file_text": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="14" y2="17"/></svg>',
    "layers": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 12 12 17 22 12"/><polyline points="2 17 12 22 22 17"/></svg>',
    "sparkle": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l2.2 6.8L21 12l-6.8 2.2L12 21l-2.2-6.8L3 12l6.8-2.2L12 3Z"/></svg>',
    "alert": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z"/><line x1="12" y1="9" x2="12" y2="13"/><circle cx="12" cy="17" r=".7" fill="currentColor" stroke="none"/></svg>',
    "archive": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="5" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/></svg>',
    "check_square": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="3"/><polyline points="9 12 11.2 14.2 15.5 9.8"/></svg>',
    "save": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2Z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg>',
    "link": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9.5"/><polyline points="12 7 12 12 15.5 14"/></svg>',
    "colab": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M16.9414 4.9757a7.033 7.033 0 0 0-4.9308 2.0646 7.033 7.033 0 0 0-.1232 9.8068l2.395-2.395a3.6455 3.6455 0 0 1 5.1497-5.1478l2.397-2.3989a7.033 7.033 0 0 0-4.8877-1.9297zM7.07 4.9855a7.033 7.033 0 0 0-4.8878 1.9316l2.3911 2.3911a3.6434 3.6434 0 0 1 5.0227.1271l1.7341-2.9737-.0997-.0802A7.033 7.033 0 0 0 7.07 4.9855zm15.0093 2.1721l-2.3892 2.3911a3.6455 3.6455 0 0 1-5.1497 5.1497l-2.4067 2.4068a7.0362 7.0362 0 0 0 9.9456-9.9476zM1.932 7.1674a7.033 7.033 0 0 0-.002 9.6816l2.397-2.397a3.6434 3.6434 0 0 1-.004-4.8916zm7.664 7.4235c-1.38 1.3816-3.5863 1.411-5.0168.1134l-2.397 2.395c2.4693 2.3328 6.263 2.5753 9.0072.5455l.1368-.1115z"/></svg>',
    "github": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2C6.48 2 2 6.58 2 12.26c0 4.53 2.87 8.37 6.84 9.73.5.1.68-.22.68-.49 0-.24-.01-.88-.01-1.72-2.78.62-3.37-1.37-3.37-1.37-.45-1.18-1.11-1.5-1.11-1.5-.91-.64.07-.63.07-.63 1 .07 1.53 1.06 1.53 1.06.9 1.57 2.36 1.12 2.94.85.09-.67.35-1.12.63-1.38-2.22-.26-4.55-1.14-4.55-5.08 0-1.12.39-2.04 1.03-2.76-.1-.26-.45-1.3.1-2.71 0 0 .84-.28 2.75 1.05A9.38 9.38 0 0 1 12 6.84c.85 0 1.71.12 2.51.35 1.91-1.33 2.75-1.05 2.75-1.05.55 1.41.2 2.45.1 2.71.64.72 1.03 1.64 1.03 2.76 0 3.95-2.34 4.82-4.57 5.07.36.32.68.94.68 1.9 0 1.37-.01 2.48-.01 2.82 0 .27.18.59.69.49A10.02 10.02 0 0 0 22 12.26C22 6.58 17.52 2 12 2Z"/></svg>',
}


def icon(name, cls="ico"):
    svg = ICONS.get(name, ICONS["info"])
    return svg.replace("<svg ", f'<svg class="{cls}" ', 1)


BASE_CSS = """
:root,
[data-theme="dark"] {
  --bg: #262624;
  --bg-side: #1f1e1d;
  --surface-0: #30302e;
  --surface-1: #2b2b29;
  --surface-2: #3a3938;
  --fg: #faf9f5;
  --fg-2: #dedcd1;
  --fg-3: #9c9a92;
  --border-subtle: rgba(222, 220, 209, 0.1);
  --border-medium: rgba(222, 220, 209, 0.2);
  --border-strong: rgba(222, 220, 209, 0.32);
  --accent: #d97757;
  --accent-hover: #e58a6b;
  --accent-tint: rgba(217, 119, 87, 0.14);
  --accent-border: rgba(217, 119, 87, 0.42);
  --success: #4ade80;
  --success-tint: rgba(74, 222, 128, 0.12);
  --warn: #f59e0b;
  --warn-tint: rgba(245, 158, 11, 0.12);
  --error: #f87171;
  --error-tint: rgba(248, 113, 113, 0.12);
  --info: #60a5fa;
  --info-tint: rgba(96, 165, 250, 0.12);
  --shadow-sm: 0 2px 6px rgba(0, 0, 0, 0.35);
  --shadow-md: 0 12px 32px rgba(0, 0, 0, 0.52);
  --shadow-lg: 0 24px 64px rgba(0, 0, 0, 0.68);
  --select-chevron: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14' viewBox='0 0 24 24' fill='none' stroke='%2396948c' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='6 9 12 15 18 9'/%3E%3C/svg%3E");
  color-scheme: dark;
}

[data-theme="light"] {
  --bg: #faf9f5;
  --bg-side: #f2f0e8;
  --surface-0: #ffffff;
  --surface-1: #f5f4ed;
  --surface-2: #eceae0;
  --fg: #141413;
  --fg-2: #3d3d3a;
  --fg-3: #6e6d67;
  --border-subtle: rgba(20, 20, 19, 0.09);
  --border-medium: rgba(20, 20, 19, 0.17);
  --border-strong: rgba(20, 20, 19, 0.28);
  --accent: #c6613f;
  --accent-hover: #b25232;
  --accent-tint: rgba(198, 97, 63, 0.11);
  --accent-border: rgba(198, 97, 63, 0.36);
  --success: #16a34a;
  --success-tint: rgba(22, 163, 74, 0.11);
  --warn: #d97706;
  --warn-tint: rgba(217, 119, 6, 0.11);
  --error: #dc2626;
  --error-tint: rgba(220, 38, 38, 0.11);
  --info: #2563eb;
  --info-tint: rgba(37, 99, 235, 0.11);
  --shadow-sm: 0 2px 6px rgba(20, 20, 19, 0.06);
  --shadow-md: 0 12px 28px rgba(20, 20, 19, 0.1);
  --shadow-lg: 0 24px 60px rgba(20, 20, 19, 0.16);
  --select-chevron: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14' viewBox='0 0 24 24' fill='none' stroke='%236e6d67' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='6 9 12 15 18 9'/%3E%3C/svg%3E");
  color-scheme: light;
}

* { box-sizing: border-box; scrollbar-width: thin; scrollbar-color: var(--border-medium) transparent; }
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border-medium); border-radius: 999px; border: 2px solid transparent; background-clip: padding-box; }
::-webkit-scrollbar-thumb:hover { background: var(--border-strong); border: 2px solid transparent; background-clip: padding-box; }

html, body {
  margin: 0; padding: 0; min-height: 100vh;
  background: var(--bg); color: var(--fg);
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  font-size: 14px; line-height: 1.55;
  -webkit-font-smoothing: antialiased;
  transition: background-color 180ms ease, color 180ms ease;
}
body { display: flex; flex-direction: column; overflow-x: hidden; }
a { color: var(--accent); text-decoration: none; transition: color 140ms ease; }
a:hover { color: var(--accent-hover); }

.ico { width: 15px; height: 15px; flex-shrink: 0; display: inline-block; vertical-align: middle; }
.ico-sm { width: 13px; height: 13px; flex-shrink: 0; display: inline-block; vertical-align: middle; }
.ico-lg { width: 18px; height: 18px; flex-shrink: 0; display: inline-block; vertical-align: middle; }
.ico-xl { width: 22px; height: 22px; flex-shrink: 0; display: inline-block; vertical-align: middle; }
.mono { font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace; }
.serif { font-family: 'Newsreader', Georgia, serif; }
.hidden { display: none !important; }

/* Full-bleed Topbar (No green dot on web page; Krix-inspired compact hamburger menu next to speed) */
.topbar {
  position: sticky; top: 0; z-index: 45;
  width: 100%; height: 58px;
  background: color-mix(in srgb, var(--bg-side) 90%, transparent);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border-bottom: 1px solid var(--border-subtle);
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 28px; gap: 16px;
}
.tb-left { display: flex; align-items: center; gap: 18px; min-width: 0; }
.brand {
  display: inline-flex; align-items: center; gap: 10px;
  color: var(--fg); font-weight: 600; flex-shrink: 0;
}
.brand:hover { color: var(--fg); }
.brand-avatar {
  width: 28px; height: 28px; border-radius: 8px; object-fit: cover;
  border: 1px solid var(--border-medium);
  transition: transform 160ms ease;
}
.brand:hover .brand-avatar { transform: scale(1.05); }
.brand-name {
  font-family: 'Newsreader', Georgia, serif;
  font-size: 19px; font-weight: 600; letter-spacing: 0.04em; line-height: 1;
}
.nav { display: flex; align-items: center; gap: 4px; overflow-x: auto; scrollbar-width: none; }
.nav::-webkit-scrollbar { display: none; }
.nav-link {
  display: inline-flex; align-items: center; gap: 7px;
  height: 34px; padding: 0 12px; border-radius: 8px;
  color: var(--fg-3); font-size: 13px; font-weight: 500;
  border: 1px solid transparent; white-space: nowrap;
  transition: background-color 140ms ease, color 140ms ease, border-color 140ms ease;
}
.nav-link:hover { color: var(--fg); background: var(--surface-1); }
.nav-link.active { color: var(--fg); background: var(--surface-1); border-color: var(--border-medium); }
.tb-right { display: flex; align-items: center; gap: 8px; flex-shrink: 0; position: relative; }

/* Compact Krix-Inspired Hamburger Popover (Never full-page) */
.hamb-wrap { position: relative; }
.hamb-popover {
  position: absolute; top: calc(100% + 10px); right: 0; z-index: 80;
  width: 248px;
  background: var(--surface-0);
  border: 1px solid var(--border-medium);
  border-radius: 14px;
  padding: 8px;
  box-shadow: var(--shadow-lg);
  display: none; flex-direction: column; gap: 2px;
  transform-origin: top right;
  animation: menuPop 140ms cubic-bezier(.2,.8,.2,1);
}
.hamb-popover.open { display: flex; }
@keyframes menuPop {
  from { opacity: 0; transform: scale(0.95) translateY(-4px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}
.hamb-label {
  font-size: 10.5px; font-weight: 600; text-transform: uppercase;
  letter-spacing: 0.06em; color: var(--fg-3); padding: 6px 10px 4px;
}
.hamb-item {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 8px 10px; border-radius: 8px;
  color: var(--fg-2); font-size: 13px; font-weight: 500;
  border: none; background: transparent; width: 100%; text-align: left;
  cursor: pointer; font-family: inherit;
  transition: background-color 120ms ease, color 120ms ease;
}
.hamb-item:hover { background: var(--surface-1); color: var(--fg); }
.hamb-item.active { background: var(--accent-tint); color: var(--accent); }
.hamb-item-l { display: inline-flex; align-items: center; gap: 9px; }
.hamb-div { height: 1px; background: var(--border-subtle); margin: 5px 6px; }

/* Buttons & Generous Controls */
.btn, .icon-btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 7px;
  height: 36px; padding: 0 14px; border-radius: 9px;
  font-family: inherit; font-size: 13px; font-weight: 500;
  background: var(--surface-1); color: var(--fg-2);
  border: 1px solid var(--border-medium);
  cursor: pointer; white-space: nowrap; user-select: none;
  transition: background-color 140ms ease, border-color 140ms ease, color 140ms ease, transform 90ms ease, box-shadow 140ms ease;
}
.btn:hover, .icon-btn:hover { background: var(--surface-2); color: var(--fg); border-color: var(--border-strong); }
.btn:active, .icon-btn:active { transform: translateY(1px); }
.btn:disabled, .icon-btn:disabled { opacity: 0.45; cursor: not-allowed; transform: none; }
.icon-btn { width: 36px; padding: 0; }
.btn-sm { height: 34px; padding: 0 12px; font-size: 12.5px; border-radius: 8px; }
.icon-btn.sm { width: 34px; height: 34px; border-radius: 8px; }
.btn-primary { background: var(--accent); color: #fff; border-color: transparent; font-weight: 600; }
.btn-primary:hover { background: var(--accent-hover); color: #fff; border-color: transparent; box-shadow: 0 4px 14px rgba(217,119,87,0.28); }
.btn-ghost { background: transparent; border-color: transparent; color: var(--fg-3); }
.btn-ghost:hover { background: var(--surface-1); color: var(--fg); border-color: var(--border-subtle); }
.btn-danger { color: var(--error); border-color: rgba(248, 113, 113, 0.28); background: var(--error-tint); }
.btn-danger:hover { background: rgba(248, 113, 113, 0.2); border-color: var(--error); color: var(--error); }
.btn-active, .icon-btn.active { background: var(--accent-tint); color: var(--accent); border-color: var(--accent-border); }

/* Inputs, Selects & Clean Search Bars with Regex Toggle */
.input, .textarea, .select {
  background: var(--bg-side); color: var(--fg);
  border: 1px solid var(--border-medium); border-radius: 9px;
  font-family: inherit; font-size: 13.5px;
  transition: border-color 140ms ease, box-shadow 140ms ease;
}
.input { height: 38px; padding: 0 12px; width: 100%; }
.textarea { padding: 11px 13px; width: 100%; resize: vertical; font-family: 'JetBrains Mono', monospace; font-size: 12.5px; line-height: 1.55; }
.select {
  height: 38px; padding: 0 34px 0 12px;
  appearance: none; -webkit-appearance: none; -moz-appearance: none;
  background-image: var(--select-chevron); background-repeat: no-repeat;
  background-position: right 11px center; background-size: 14px 14px;
  cursor: pointer; line-height: 36px; min-width: 124px;
}
.select option { background: var(--surface-0); color: var(--fg); }
.input:focus, .textarea:focus, .select:focus {
  outline: none; border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-tint);
}

.search-field {
  position: relative; display: flex; align-items: center;
  flex: 1; min-width: 190px;
}
.search-field .s-ico {
  position: absolute; left: 11px; color: var(--fg-3); pointer-events: none;
}
.search-field .input { padding-left: 34px; padding-right: 42px; }
.regex-btn {
  position: absolute; right: 5px;
  height: 26px; padding: 0 7px; border-radius: 6px;
  border: 1px solid transparent; background: transparent; color: var(--fg-3);
  font-family: 'JetBrains Mono', monospace; font-size: 11.5px; font-weight: 600;
  cursor: pointer; transition: all 130ms ease;
}
.regex-btn:hover { background: var(--surface-2); color: var(--fg); }
.regex-btn.active { background: var(--accent-tint); color: var(--accent); border-color: var(--accent-border); }

/* Cool 3-Dot Jumping Search Animation */
.search-loader {
  display: inline-flex; align-items: center; gap: 10px;
  padding: 14px 16px; color: var(--fg-3); font-size: 13px;
}
.search-dots { display: inline-flex; align-items: center; gap: 5px; }
.search-dots span {
  width: 7px; height: 7px; border-radius: 50%;
  background: var(--accent); display: inline-block;
  animation: kyokoBounce 0.9s infinite ease-in-out;
}
.search-dots span:nth-child(2) { animation-delay: 0.14s; }
.search-dots span:nth-child(3) { animation-delay: 0.28s; }
@keyframes kyokoBounce {
  0%, 80%, 100% { transform: translateY(0); opacity: 0.45; }
  40% { transform: translateY(-6px); opacity: 1; }
}

/* Non-Clipping Kebab Menu */
.kebab-wrap { position: relative; display: inline-flex; }
.kebab-menu {
  position: absolute; top: calc(100% + 6px); right: 0; z-index: 75;
  min-width: 204px;
  background: var(--surface-0);
  border: 1px solid var(--border-medium);
  border-radius: 12px; padding: 6px;
  box-shadow: var(--shadow-lg);
  display: none; flex-direction: column; gap: 2px;
  transform-origin: top right;
  animation: menuPop 120ms cubic-bezier(.2,.8,.2,1);
}
.kebab-menu.open { display: flex; }
.kebab-menu.up { top: auto; bottom: calc(100% + 6px); transform-origin: bottom right; }
.kebab-item {
  display: flex; align-items: center; gap: 9px;
  width: 100%; padding: 8px 10px; border-radius: 8px;
  border: none; background: transparent; color: var(--fg-2);
  font-family: inherit; font-size: 13px; font-weight: 500;
  cursor: pointer; text-align: left; text-decoration: none;
  transition: background-color 110ms ease, color 110ms ease;
}
.kebab-item:hover { background: var(--surface-1); color: var(--fg); }
.kebab-item.danger { color: var(--error); }
.kebab-item.danger:hover { background: var(--error-tint); color: var(--error); }
.kebab-div { height: 1px; background: var(--border-subtle); margin: 4px 6px; }

/* Toggle Switch */
.switch {
  position: relative; display: inline-flex; align-items: center; gap: 9px;
  cursor: pointer; user-select: none; font-size: 13px; color: var(--fg-2);
}
.switch input { position: absolute; opacity: 0; width: 0; height: 0; }
.switch-track {
  width: 36px; height: 20px; border-radius: 999px;
  background: var(--surface-2); border: 1px solid var(--border-medium);
  position: relative; transition: background-color 160ms ease, border-color 160ms ease;
  flex-shrink: 0;
}
.switch-track::after {
  content: ""; position: absolute; top: 2px; left: 2px;
  width: 14px; height: 14px; border-radius: 50%;
  background: var(--fg-3); transition: transform 160ms cubic-bezier(.2,.8,.2,1), background-color 160ms ease;
}
.switch input:checked + .switch-track { background: var(--accent); border-color: var(--accent); }
.switch input:checked + .switch-track::after { transform: translateX(16px); background: #fff; }

/* Full-Page Main Container */
.page { flex: 1; width: 100%; max-width: none; margin: 0; padding: 24px 32px 56px; }

.card {
  background: var(--surface-0);
  border: 1px solid var(--border-subtle);
  border-radius: 13px;
  transition: border-color 160ms ease, box-shadow 160ms ease;
}

.pill {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 2px 9px; border-radius: 999px;
  font-size: 11.5px; font-weight: 500;
  background: var(--surface-1); color: var(--fg-2);
  border: 1px solid var(--border-subtle);
}
.pill-accent { background: var(--accent-tint); color: var(--accent); border-color: var(--accent-border); }
.pill-success { background: var(--success-tint); color: var(--success); border-color: rgba(74, 222, 128, 0.3); }
.pill-warn { background: var(--warn-tint); color: var(--warn); border-color: rgba(245, 158, 11, 0.3); }
.pill-error { background: var(--error-tint); color: var(--error); border-color: rgba(248, 113, 113, 0.3); }
.pill-info { background: var(--info-tint); color: var(--info); border-color: rgba(96, 165, 250, 0.3); }

.pagination {
  display: flex; align-items: center; justify-content: space-between;
  gap: 12px; flex-wrap: wrap;
  padding-top: 14px; margin-top: 14px;
  border-top: 1px solid var(--border-subtle);
  font-size: 12.5px; color: var(--fg-3);
}
.page-btns { display: flex; align-items: center; gap: 6px; }

.footer {
  width: 100%; border-top: 1px solid var(--border-subtle);
  background: var(--bg-side); padding: 18px 32px;
  display: flex; align-items: center; justify-content: space-between;
  flex-wrap: wrap; gap: 14px; font-size: 12.5px; color: var(--fg-3);
}
.footer-left { display: inline-flex; align-items: center; gap: 8px; }
.footer-links { display: flex; align-items: center; gap: 18px; flex-wrap: wrap; }
.footer a { color: var(--fg-3); display: inline-flex; align-items: center; gap: 5px; }
.footer a:hover { color: var(--fg); }

/* Custom Error & Status Toast */
.toast {
  position: fixed; right: 24px; bottom: 24px; z-index: 95;
  background: var(--surface-0); color: var(--fg);
  border: 1px solid var(--border-strong);
  border-radius: 11px; padding: 12px 16px;
  font-size: 13px; box-shadow: var(--shadow-lg);
  display: flex; align-items: center; gap: 9px; max-width: 420px;
  opacity: 0; transform: translateY(10px); pointer-events: none;
  transition: opacity 160ms ease, transform 160ms cubic-bezier(.2,.8,.2,1);
}
.toast.show { opacity: 1; transform: translateY(0); pointer-events: auto; }
.toast.err { border-color: var(--error); background: color-mix(in srgb, var(--surface-0) 90%, var(--error)); }

/* First-Visit Krix-Style Cookie & Security Banner */
.cookie-banner {
  position: fixed; left: 24px; bottom: 24px; z-index: 88;
  width: min(390px, calc(100vw - 32px));
  background: var(--surface-0);
  border: 1px solid var(--border-medium);
  border-radius: 14px; padding: 15px 16px;
  box-shadow: var(--shadow-lg);
  display: none; flex-direction: column; gap: 10px;
  animation: modalIn 180ms cubic-bezier(.2,.8,.2,1);
}
.cookie-banner.show { display: flex; }
.cookie-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; font-weight: 600; font-size: 13.5px; }
.cookie-body { font-size: 12.5px; color: var(--fg-3); line-height: 1.5; margin: 0; }
.cookie-foot { display: flex; align-items: center; justify-content: flex-end; gap: 8px; }

/* Modal */
.modal-backdrop {
  position: fixed; inset: 0; z-index: 85;
  background: rgba(0, 0, 0, 0.62); backdrop-filter: blur(5px);
  display: none; align-items: center; justify-content: center; padding: 20px;
}
.modal-backdrop.open { display: flex; }
.modal-box {
  width: 100%; max-width: 560px; max-height: 86vh;
  background: var(--surface-0); border: 1px solid var(--border-medium);
  border-radius: 16px; box-shadow: var(--shadow-lg);
  display: flex; flex-direction: column; overflow: hidden;
  animation: modalIn 150ms cubic-bezier(.2,.8,.2,1);
}
@keyframes modalIn {
  from { opacity: 0; transform: scale(0.97) translateY(6px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}
.modal-head {
  padding: 16px 20px; border-bottom: 1px solid var(--border-subtle);
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
}
.modal-title {
  font-family: 'Newsreader', Georgia, serif;
  font-size: 19px; font-weight: 600; margin: 0;
  display: inline-flex; align-items: center; gap: 9px;
}
.modal-body { padding: 18px 20px; overflow-y: auto; flex: 1; }
.modal-foot {
  padding: 13px 20px; border-top: 1px solid var(--border-subtle);
  background: var(--bg-side); display: flex; align-items: center; justify-content: flex-end; gap: 8px;
}

@media (max-width: 820px) {
  .topbar { padding: 0 14px; height: 54px; }
  .tb-left { gap: 10px; }
  .brand-name { font-size: 17px; }
  .nav-link span { display: none; }
  .nav-link { padding: 0 9px; }
  .page { padding: 16px 14px 40px; }
  .footer { padding: 16px 14px; }
}

/* Light-opaque Search History Popover */
.search-box{position:relative}
.sh-pop{
  position:absolute;top:calc(100% + 6px);left:0;right:0;z-index:120;
  background:rgba(255,255,255,0.11);
  backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);
  border:1px solid rgba(255,255,255,0.20);
  border-radius:10px;padding:6px;box-shadow:0 14px 36px rgba(0,0,0,0.45);
  display:none;max-height:240px;overflow-y:auto;
}
[data-theme="light"] .sh-pop{
  background:rgba(255,255,255,0.92);
  border-color:rgba(0,0,0,0.12);
  box-shadow:0 12px 30px rgba(0,0,0,0.12);
}
.sh-pop.open{display:block;animation:kFade .14s ease}
.sh-head{display:flex;align-items:center;justify-content:space-between;padding:4px 8px 6px;font-size:11px;font-weight:600;color:var(--text-3);text-transform:uppercase;letter-spacing:.05em}
.sh-clear{background:none;border:none;color:var(--text-3);font-size:11px;cursor:pointer;padding:2px 6px;border-radius:4px}
.sh-clear:hover{color:var(--err);background:rgba(255,255,255,0.08)}
.sh-item{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:7px 9px;border-radius:7px;cursor:pointer;font-size:13px;color:var(--text-1);transition:background .12s}
.sh-item:hover{background:rgba(255,255,255,0.12)}
[data-theme="light"] .sh-item:hover{background:rgba(0,0,0,0.05)}
.sh-item-t{display:inline-flex;align-items:center;gap:8px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sh-del{background:none;border:none;color:var(--text-3);cursor:pointer;padding:2px 5px;border-radius:4px;font-size:13px;line-height:1}
.sh-del:hover{color:var(--err);background:rgba(255,255,255,0.10)}

/* Multiselect Floating Bulk Action Bar */
.bulk-float{
  position:fixed;left:50%;bottom:22px;transform:translateX(-50%) translateY(90px);
  z-index:180;display:flex;align-items:center;gap:8px;flex-wrap:wrap;
  background:var(--surface-2);border:1px solid var(--border-2);
  border-radius:14px;padding:10px 14px;box-shadow:0 18px 48px rgba(0,0,0,0.55);
  transition:transform .2s cubic-bezier(.2,.8,.2,1),opacity .2s;opacity:0;pointer-events:none;
}
.bulk-float.show{transform:translateX(-50%) translateY(0);opacity:1;pointer-events:auto}
.bulk-cnt{font-size:12.5px;font-weight:600;color:var(--accent);padding:0 8px;border-right:1px solid var(--border-1)}
.sel-chk{width:16px;height:16px;accent-color:var(--accent);cursor:pointer;flex-shrink:0}

/* Segmented Tabs (Normal vs Advanced Settings) */
.seg-tabs{display:flex;flex-wrap:wrap;gap:6px;background:var(--surface-1);border:1px solid var(--border-1);border-radius:11px;padding:5px;margin-bottom:18px}
.seg-tab{
  display:inline-flex;align-items:center;gap:7px;padding:8px 14px;border-radius:8px;
  border:none;background:transparent;color:var(--text-2);font-size:13px;font-weight:500;cursor:pointer;
  transition:background .15s,color .15s;
}
.seg-tab:hover{color:var(--text-1);background:var(--surface-2)}
.seg-tab.active{background:var(--accent);color:#fff;font-weight:600}

/* Command Palette */
.cmd-overlay{
  position:fixed;inset:0;z-index:260;background:rgba(0,0,0,0.62);
  backdrop-filter:blur(6px);display:none;align-items:flex-start;justify-content:center;padding-top:11vh;
}
.cmd-overlay.open{display:flex;animation:kFade .14s ease}
.cmd-box{
  width:min(580px,92vw);background:var(--surface-1);border:1px solid var(--border-2);
  border-radius:14px;overflow:hidden;box-shadow:0 24px 64px rgba(0,0,0,0.65);
}
.cmd-top{display:flex;align-items:center;gap:10px;padding:12px 16px;border-bottom:1px solid var(--border-1)}
.cmd-top input{flex:1;background:transparent;border:none;outline:none;color:var(--text-1);font-size:14.5px}
.cmd-list{max-height:340px;overflow-y:auto;padding:8px}
.cmd-row{
  display:flex;align-items:center;justify-content:space-between;gap:10px;
  padding:9px 12px;border-radius:8px;cursor:pointer;color:var(--text-1);font-size:13.5px;
}
.cmd-row:hover,.cmd-row.sel{background:var(--surface-2)}
.cmd-row-l{display:inline-flex;align-items:center;gap:10px}
.cmd-tag{font-size:11px;color:var(--text-3);font-family:var(--mono)}

/* Industrial-Grade Zero-Overflow, Toggle Pair & Mobile Responsive Hardening */
html, body { overflow-x: hidden; max-width: 100%; }
*, *::before, *::after { box-sizing: border-box; }
.page, .container, .card, .s-section, .job-card, .hist-card, .doc-card, .field { min-width: 0; max-width: 100%; }
.job-name, .hist-name, .mono, .code-box { overflow-wrap: anywhere; word-break: break-word; }

.toggle-pair {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px 16px;
  align-items: stretch;
  margin-bottom: 14px;
}
.toggle-pair .toggle-row {
  margin: 0;
  height: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--surface-2);
  border: 1px solid var(--border-1);
}

.thumb-box {
  width: 38px; height: 38px; flex-shrink: 0;
  border-radius: 9px; overflow: hidden;
  display: inline-flex; align-items: center; justify-content: center;
  background: var(--surface-2); border: 1px solid var(--border-1);
  color: var(--accent);
}
.thumb-box img { width: 100%; height: 100%; object-fit: cover; display: block; }
.save-path-hint {
  font-size: 11.5px; color: var(--fg-3, var(--text-3));
  font-family: var(--mono); margin-top: 3px;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 100%;
}
body[data-show-path="0"] .save-path-hint { display: none !important; }
body[data-density="minimal"] .save-path-hint,
body[data-density="minimal"] .meta-extra,
body[data-density="minimal"] .job-extra-row { display: none !important; }
body[data-density="minimal"] .job-card,
body[data-density="minimal"] .hist-card { padding: 10px 14px; }
body[data-density="detailed"] .save-path-hint { display: block !important; }
.job-extra-row { display: none; flex-wrap: wrap; gap: 6px; margin-top: 5px; font-size: 11.5px; color: var(--fg-3, var(--text-3)); font-family: var(--mono); }
body[data-density="detailed"] .job-extra-row { display: flex; }

@media (max-width: 768px) {
  .topbar { padding: 0 12px !important; gap: 8px; }
  .nav { display: none !important; }
  .page, main { padding-left: 12px !important; padding-right: 12px !important; }
  .page-head { flex-direction: column; align-items: flex-start !important; gap: 12px; }
  .head-actions, .toolbar, .toolbar-left, .toolbar-right { width: 100%; flex-wrap: wrap; }
  .search-field, .search-box { width: 100% !important; max-width: 100% !important; }
  .toggle-pair { grid-template-columns: 1fr; }
  .settings-layout { grid-template-columns: 1fr !important; }
  .settings-nav { display: none !important; }
  .seg-tabs { overflow-x: auto; flex-wrap: nowrap; -webkit-overflow-scrolling: touch; }
  .seg-tab { white-space: nowrap; flex-shrink: 0; }
  .job-top, .hist-card { flex-wrap: wrap; gap: 10px; }
  .bulk-float { left: 12px; right: 12px; transform: translateY(90px); justify-content: center; }
  .bulk-float.show { transform: translateY(0); }
  .drawer { width: 100vw !important; max-width: 100vw !important; }
  .kebab-menu { right: 0; left: auto; max-width: calc(100vw - 24px); }
}
@media (max-width: 480px) {
  .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }
  .btn { padding: 7px 10px; font-size: 12.5px; }
}
/* ---------- Krix-style Shell: Clean Topbar + Compact Floating Sidebar ---------- */
.topbar {
  position: sticky; top: 0; z-index: 100;
  width: 100%; height: 56px;
  background: var(--bg);
  border-bottom: 1px solid var(--border-subtle);
  display: grid; grid-template-columns: 1fr auto 1fr;
  align-items: center; padding: 0 20px; gap: 12px;
}
.tb-left { display: flex; align-items: center; gap: 8px; justify-self: start; min-width: 0; }
.tb-center { display: flex; align-items: center; justify-self: center; }
.tb-right { display: flex; align-items: center; gap: 6px; justify-self: end; flex-shrink: 0; position: relative; }
.topbar-menu-btn .icon-menu { display: inline-flex; }
.topbar-menu-btn .icon-close { display: none; }
body.nav-open .topbar-menu-btn .icon-menu { display: none; }
body.nav-open .topbar-menu-btn .icon-close { display: inline-flex; }

.krix-scrim {
  position: fixed; inset: 0; background: rgba(0, 0, 0, 0.5);
  z-index: 95; opacity: 0; pointer-events: none; transition: opacity .16s ease;
}
body.nav-open .krix-scrim { opacity: 1; pointer-events: auto; }

.krix-sidebar {
  position: fixed; top: 62px; left: 20px;
  width: min(272px, calc(100vw - 24px));
  max-height: calc(100dvh - 78px);
  background: var(--bg-side);
  border: 1px solid var(--border-subtle);
  border-radius: 16px;
  box-shadow: var(--shadow-lg);
  display: flex; flex-direction: column;
  z-index: 105;
  opacity: 0; transform: translateY(-8px) scale(0.98);
  pointer-events: none;
  transition: opacity .16s ease, transform .16s ease;
  overflow: hidden;
}
body.nav-open .krix-sidebar { opacity: 1; transform: none; pointer-events: auto; }
.sb-nav { display: flex; flex-direction: column; gap: 2px; padding: 8px; overflow-y: auto; flex: 1; }
.sb-sec-lbl { padding: 10px 10px 4px; font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--fg-3); }
.sb-link {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  height: 38px; padding: 0 10px; border-radius: 8px;
  color: var(--fg-2); font-size: 14px; font-weight: 450;
  border: none; background: transparent; width: 100%; text-align: left;
  cursor: pointer; font-family: inherit;
  transition: background .12s ease, color .12s ease;
}
.sb-link-l { display: inline-flex; align-items: center; gap: 10px; min-width: 0; }
.sb-link svg { flex-shrink: 0; color: var(--fg-3); }
.sb-link:hover { background: var(--surface-1); color: var(--fg); }
.sb-link.active { background: var(--surface-2); color: var(--fg); font-weight: 500; }
.sb-link.active svg { color: var(--fg); }
.sb-foot { padding: 8px; border-top: 1px solid var(--border-subtle); display: flex; flex-direction: column; gap: 2px; }

/* Honest Offline Disconnect Banner */
.offline-banner {
  display: none; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
  padding: 12px 16px; margin-bottom: 16px;
  background: var(--error-tint); border: 1px solid rgba(248, 113, 113, 0.35);
  border-radius: 12px; color: var(--fg); font-size: 13.5px;
}
.offline-banner.show { display: flex; }
.offline-banner-l { display: flex; align-items: center; gap: 10px; }
.offline-banner code { font-family: 'JetBrains Mono', ui-monospace, monospace; font-size: 12px; background: var(--surface-1); padding: 2px 7px; border-radius: 6px; border: 1px solid var(--border-subtle); }

/* ---------- Krix Editorial Homepage (.hm-*) ---------- */
.page.hm-page { max-width: 1040px; padding: 36px 24px 32px; }
.hm { display: flex; flex-direction: column; gap: 76px; padding-top: 8px; width: 100%; min-width: 0; }
.hm > section { min-width: 0; max-width: 100%; }
.hm-hero { display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, .9fr); gap: 44px; align-items: center; padding-top: 20px; }
.hm-hero > * { min-width: 0; max-width: 100%; }
.hm-title { margin: 0; font-family: 'Newsreader', ui-serif, Georgia, serif; font-size: clamp(32px, 4.8vw, 54px); line-height: 1.08; letter-spacing: -0.025em; font-weight: 400; color: var(--fg); overflow-wrap: break-word; }
.hm-title strong { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; font-weight: 600; letter-spacing: -0.03em; }
.hm-lead { margin: 18px 0 0; max-width: 54ch; font-size: 16.5px; line-height: 1.6; color: var(--fg-3); }
.hm-endpoint { display: flex; align-items: center; gap: 10px; margin-top: 24px; width: 100%; max-width: 540px; min-width: 0; padding: 8px 8px 8px 16px; background: var(--surface-0); border: 1px solid var(--border-medium); border-radius: 14px; }
.hm-endpoint code { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 13px; color: var(--fg-2); font-family: 'JetBrains Mono', ui-monospace, monospace; }
.hm-cta { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 18px; }
.hm-art { position: relative; }
.hm-art::before { content: ""; position: absolute; inset: -16px; background: radial-gradient(60% 60% at 60% 40%, var(--accent-tint), transparent 70%); z-index: 0; pointer-events: none; }
.hm-term { position: relative; z-index: 1; background: #1b1b1a; color: #e8e6dc; border-radius: 20px; overflow: hidden; box-shadow: var(--shadow-lg); border: 1px solid rgba(255, 255, 255, 0.08); }
.hm-term-head { display: flex; align-items: center; gap: 12px; padding: 12px 16px; font: 500 12px 'JetBrains Mono', ui-monospace, monospace; color: #9c9a92; border-bottom: 1px solid rgba(255, 255, 255, 0.08); }
.hm-dots { display: inline-flex; gap: 6px; }
.hm-dots span { width: 10px; height: 10px; border-radius: 50%; background: #454443; }
.hm-dots span:nth-child(1) { background: #ff5f56; }
.hm-dots span:nth-child(2) { background: #ffbd2e; }
.hm-dots span:nth-child(3) { background: #27c93f; }
.hm-term-body { padding: 22px 20px 26px; min-height: 206px; font: 13px/1.75 'JetBrains Mono', ui-monospace, monospace; overflow-wrap: anywhere; }
.hm-dim { color: #8a8880; }
.hm-line { margin-top: 10px; }
.hm-prompt { color: #d97757; margin-right: 10px; }
.hm-cur { display: inline-block; width: 8px; height: 15px; margin-left: 4px; vertical-align: -3px; background: #d97757; animation: hm-blink 1s steps(2) infinite; }
.hm-out { margin-top: 6px; color: #9fd8a8; }
@keyframes hm-blink { 50% { opacity: 0; } }

.hm-stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); border-top: 1px solid var(--border-subtle); border-bottom: 1px solid var(--border-subtle); }
.hm-stat { padding: 24px 20px; border-left: 1px solid var(--border-subtle); }
.hm-stat:first-child { border-left: 0; padding-left: 0; }
.hm-stat-n { font-family: 'Newsreader', ui-serif, Georgia, serif; font-size: clamp(28px, 3.6vw, 40px); letter-spacing: -0.02em; line-height: 1.05; color: var(--fg); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hm-stat-n.accent { color: var(--accent); }
.hm-stat-n.ok { color: var(--success); }
.hm-stat-n.muted { color: var(--fg-3); }
.hm-stat-l { margin-top: 8px; font-size: 13px; color: var(--fg-3); }

.hm-sec-head { max-width: 64ch; margin-bottom: 26px; }
.hm-eyebrow { font-size: 12px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: var(--accent); }
.hm-h2 { margin: 8px 0 0; font-family: 'Newsreader', ui-serif, Georgia, serif; font-size: clamp(26px, 3.4vw, 38px); font-weight: 400; line-height: 1.15; letter-spacing: -0.02em; color: var(--fg); }
.hm-sub { margin: 10px 0 0; font-size: 15.5px; line-height: 1.6; color: var(--fg-3); }

.hm-steps { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
.hm-step { padding: 26px; background: var(--surface-1); border: 1px solid var(--border-subtle); border-radius: 20px; }
.hm-step-n { font-family: 'Newsreader', ui-serif, Georgia, serif; font-size: 36px; line-height: 1; color: var(--accent); }
.hm-step h3 { margin: 16px 0 0; font-size: 17px; font-weight: 500; color: var(--fg); }
.hm-step p { margin: 8px 0 0; font-size: 14px; line-height: 1.6; color: var(--fg-3); }

.hm-caps { display: flex; flex-direction: column; gap: 16px; }
.hm-cap { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); gap: 32px; align-items: center; padding: 32px; background: var(--surface-1); border: 1px solid var(--border-subtle); border-radius: 24px; }
.hm-cap > * { min-width: 0; }
.hm-cap:nth-child(even) .hm-cap-text { order: 2; }
.hm-cap h3 { margin: 12px 0 0; font-family: 'Newsreader', ui-serif, Georgia, serif; font-size: clamp(22px, 2.6vw, 28px); font-weight: 400; letter-spacing: -0.015em; color: var(--fg); }
.hm-cap p { margin: 10px 0 20px; font-size: 14.5px; line-height: 1.65; color: var(--fg-3); }
.hm-specs { background: var(--surface-0); border: 1px solid var(--border-subtle); border-radius: 16px; overflow: hidden; }
.hm-spec { display: flex; flex-direction: column; gap: 3px; padding: 15px 18px; border-top: 1px solid var(--border-subtle); }
.hm-spec:first-child { border-top: 0; }
.hm-spec span { font-size: 11.5px; letter-spacing: 0.04em; text-transform: uppercase; color: var(--fg-3); }
.hm-spec strong { font-size: 14px; font-weight: 500; color: var(--fg); }

.features-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.feature-card { background: var(--surface-0); border: 1px solid var(--border-subtle); border-radius: 16px; padding: 20px; display: flex; flex-direction: column; gap: 8px; }
.feature-icon { width: 34px; height: 34px; border-radius: 10px; background: var(--surface-1); border: 1px solid var(--border-subtle); display: inline-flex; align-items: center; justify-content: center; color: var(--accent); margin-bottom: 4px; }
.feature-title { font-size: 15px; font-weight: 500; color: var(--fg); }
.feature-desc { font-size: 13.5px; line-height: 1.55; color: var(--fg-3); }

.hm-secure { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.3fr); gap: 44px; padding: 48px; background: var(--fg); color: var(--bg); border-radius: 28px; }
.hm-secure > * { min-width: 0; }
.hm-secure .hm-h2 { color: var(--bg); }
.hm-secure .hm-sub { color: var(--bg); opacity: 0.72; }
.hm-secure-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 26px 28px; align-content: start; }
.hm-secure-list > div { padding-top: 14px; border-top: 1px solid color-mix(in srgb, var(--bg) 22%, transparent); }
.hm-secure-list h3 { margin: 0; font-size: 15.5px; font-weight: 500; color: var(--bg); }
.hm-secure-list p { margin: 6px 0 0; font-size: 13.5px; line-height: 1.6; color: var(--bg); opacity: 0.74; }

.hm-code-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; align-items: start; }
.hm-code-card { background: var(--surface-0); border: 1px solid var(--border-subtle); border-radius: 16px; overflow: hidden; }
.hm-code-head { display: flex; align-items: center; justify-content: space-between; padding: 10px 14px; border-bottom: 1px solid var(--border-subtle); font-family: 'JetBrains Mono', ui-monospace, monospace; font-size: 12px; color: var(--fg-3); }
.hm-code-card pre { margin: 0; padding: 16px; font-family: 'JetBrains Mono', ui-monospace, monospace; font-size: 12.5px; line-height: 1.6; color: var(--fg-2); overflow-x: auto; white-space: pre-wrap; word-break: break-word; }

.ws-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.ws-card { display: flex; align-items: center; gap: 14px; padding: 18px 20px; background: var(--surface-0); border: 1px solid var(--border-subtle); border-radius: 16px; color: var(--fg); transition: border-color .14s ease, background .14s ease; }
.ws-card:hover { border-color: var(--border-medium); background: var(--surface-1); color: var(--fg); }
.ws-icon { width: 40px; height: 40px; border-radius: 11px; background: var(--surface-1); border: 1px solid var(--border-subtle); display: inline-flex; align-items: center; justify-content: center; color: var(--accent); flex-shrink: 0; }
.ws-body { flex: 1; min-width: 0; }
.ws-title { font-size: 15px; font-weight: 500; color: var(--fg); display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.ws-desc { font-size: 13px; color: var(--fg-3); margin-top: 3px; line-height: 1.45; }
.ws-go { color: var(--fg-3); flex-shrink: 0; }

.hm-faq { border-top: 1px solid var(--border-subtle); }
.hm-faq-item { border-bottom: 1px solid var(--border-subtle); }
.hm-faq-item summary { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 18px 0; font-size: 16px; font-weight: 450; color: var(--fg); cursor: pointer; list-style: none; }
.hm-faq-item summary::-webkit-details-marker { display: none; }
.hm-faq-item summary::after { content: "+"; font-size: 22px; color: var(--fg-3); transition: transform .22s ease, color .15s ease; }
.hm-faq-item[open] summary::after { transform: rotate(45deg); color: var(--accent); }
.hm-faq-item p { margin: 0; padding: 0 32px 20px 0; max-width: 70ch; font-size: 14.5px; line-height: 1.65; color: var(--fg-3); }

.hm-final { text-align: center; padding: 56px 24px; background: var(--surface-2); border-radius: 28px; }
.hm-final .hm-sub { margin-left: auto; margin-right: auto; }

.hm-footer { margin-top: 64px; background: #0f0f0e; color: #e8e6dc; border-top: 1px solid rgba(250, 249, 245, 0.08); }
.hm-footer-inner { width: 100%; max-width: 1080px; margin: 0 auto; padding: 56px 24px 32px; }
.hm-footer-grid { display: grid; grid-template-columns: 1.65fr repeat(4, minmax(0, 1fr)); gap: 36px 28px; align-items: start; }
.hm-footer-brand { display: flex; flex-direction: column; gap: 14px; max-width: 320px; }
.hm-footer-logo { display: inline-flex; align-items: center; gap: 10px; font-family: 'Newsreader', ui-serif, Georgia, serif; font-size: 23px; font-weight: 400; color: #faf9f5; width: fit-content; }
.hm-footer-logo img { width: 28px; height: 28px; border-radius: 7px; }
.hm-footer-tagline { margin: 0; font-size: 13.5px; line-height: 1.65; color: #9c9a92; }
.hm-footer-col { display: flex; flex-direction: column; gap: 12px; min-width: 0; }
.hm-footer-heading { margin: 0; font-size: 11.5px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: #faf9f5; }
.hm-footer-col ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 9px; }
.hm-footer-col a { font-size: 13.5px; color: #9c9a92; }
.hm-footer-col a:hover { color: #faf9f5; }
.hm-footer-bottom { margin-top: 44px; padding-top: 20px; border-top: 1px solid rgba(250, 249, 245, 0.1); display: flex; align-items: center; justify-content: space-between; gap: 14px 20px; flex-wrap: wrap; font-size: 12.5px; color: #8a8880; }
.hm-footer-legal { display: flex; flex-wrap: wrap; gap: 10px 18px; }
.hm-footer-legal a { color: #9c9a92; }
.hm-footer-legal a:hover { color: #faf9f5; }

@media (max-width: 900px) {
  .hm { gap: 56px; }
  .hm-hero, .hm-cap, .hm-secure, .hm-code-grid, .hm-steps, .features-grid, .ws-grid { grid-template-columns: minmax(0, 1fr); }
  .hm-cap:nth-child(even) .hm-cap-text { order: 0; }
  .hm-cap { padding: 24px; gap: 20px; }
  .hm-secure { padding: 30px 22px; gap: 28px; }
  .hm-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .hm-stat:nth-child(3) { border-left: 0; padding-left: 0; }
  .hm-stat:nth-child(n+3) { border-top: 1px solid var(--border-subtle); }
  .hm-footer-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .hm-footer-brand { grid-column: 1 / -1; }
}
@media (max-width: 560px) {
  .hm-secure-list { grid-template-columns: minmax(0, 1fr); }
  .hm-final { padding: 40px 18px; }
}

"""

THEME_INIT_SCRIPT = """
(function() {
  try {
    var saved = localStorage.getItem('kyoko-theme');
    var t = saved || document.documentElement.getAttribute('data-theme') || 'dark';
    document.documentElement.setAttribute('data-theme', t);
  } catch (e) {}
})();
"""

THEME_TOGGLE_SCRIPT = """
(function() {
  function syncThemeIcons() {
    var cur = document.documentElement.getAttribute('data-theme') || 'dark';
    var sun = document.getElementById('ico-sun');
    var moon = document.getElementById('ico-moon');
    if (sun && moon) {
      sun.style.display = cur === 'dark' ? 'inline-block' : 'none';
      moon.style.display = cur === 'light' ? 'inline-block' : 'none';
    }
  }
  window.toggleKyokoTheme = function() {
    var cur = document.documentElement.getAttribute('data-theme') || 'dark';
    var next = cur === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    try { localStorage.setItem('kyoko-theme', next); } catch (e) {}
    syncThemeIcons();
  };
  window.toggleHambMenu = function(ev) {
    if (ev) ev.stopPropagation();
    var pop = document.getElementById('hamb-popover');
    if (pop) pop.classList.toggle('open');
  };
  window.toggleNav = function(force) {
    var open = (typeof force === 'boolean') ? force : !document.body.classList.contains('nav-open');
    document.body.classList.toggle('nav-open', open);
    var btn = document.getElementById('topbarNavToggle');
    if (btn) btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  };
  window.closeAllPopovers = function() {
    var pop = document.getElementById('hamb-popover');
    if (pop) pop.classList.remove('open');
    document.querySelectorAll('.kebab-menu.open').forEach(function(m) { m.classList.remove('open'); });
  };
  window.toggleKebab = function(btn, ev) {
    if (ev) ev.stopPropagation();
    var wrap = btn.closest('.kebab-wrap');
    var menu = wrap ? wrap.querySelector('.kebab-menu') : null;
    if (!menu) return;
    var wasOpen = menu.classList.contains('open');
    window.closeAllPopovers();
    if (!wasOpen) {
      var rect = btn.getBoundingClientRect();
      menu.classList.toggle('up', (window.innerHeight - rect.bottom) < 260);
      menu.classList.add('open');
    }
  };
  window.fmtTimestamp = function(ts) {
    if (!ts) return '--';
    try {
      var mode = (window.KYOKO_TIME_FORMAT || localStorage.getItem('kyoko-time-format') || '12h');
      var d = new Date(Number(ts) * 1000);
      return d.toLocaleString(undefined, {
        year: 'numeric', month: 'short', day: 'numeric',
        hour: '2-digit', minute: '2-digit', hour12: mode !== '24h'
      });
    } catch (e) { return '--'; }
  };
  window.dismissCookieBanner = function() {
    var b = document.getElementById('cookie-banner');
    if (b) b.classList.remove('show');
    try { localStorage.setItem('kyoko-cookie-ack', '1'); } catch (e) {}
  };
  window.searchDotsHtml = function(label) {
    return '<div class="search-loader"><span class="search-dots"><span></span><span></span><span></span></span><span>' + (label || 'Searching') + '</span></div>';
  };

  // Small 38x38 thumbnail with real /thumb image support + custom category SVG fallback
  window.kyokoThumbHtml = function(name, category, savePath) {
    var n = String(name || '').toLowerCase();
    var c = String(category || '').toLowerCase();
    var sp = String(savePath || '');
    var svg = '<svg class="ico" viewBox="0 0 24 24"><path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/><path d="M2 12l10 5 10-5"/></svg>';
    if (/\\.(mp4|mkv|avi|mov|webm)$/.test(n) || c.indexOf('movie') !== -1 || c.indexOf('video') !== -1 || c.indexOf('tv') !== -1 || c.indexOf('anime') !== -1) {
      svg = '<svg class="ico" viewBox="0 0 24 24"><rect x="2" y="3" width="20" height="18" rx="2"/><polygon points="10 8 16 12 10 16 10 8"/></svg>';
    } else if (/\\.(mp3|flac|wav|ogg|m4a)$/.test(n) || c.indexOf('music') !== -1 || c.indexOf('audio') !== -1) {
      svg = '<svg class="ico" viewBox="0 0 24 24"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>';
    } else if (/\.(zip|rar|7z|tar|gz|iso)$/.test(n) || c.indexOf('software') !== -1 || c.indexOf('game') !== -1) {
      svg = '<svg class="ico" viewBox="0 0 24 24"><rect x="2" y="3" width="20" height="5" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/></svg>';
    } else if (/\.(png|jpe?g|webp|gif)$/.test(n) || c.indexOf('image') !== -1) {
      svg = '<svg class="ico" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>';
    } else if (c.indexOf('upload') !== -1) {
      svg = '<svg class="ico" viewBox="0 0 24 24"><path d="M16 16l-4-4-4 4"/><path d="M12 12v9"/><path d="M20.39 18.39A5 5 0 0 0 18 9h-1.26A8 8 0 1 0 3 16.3"/></svg>';
    }
    var isImg = /\.(png|jpe?g|webp|gif)$/i.test(sp || n);
    if (isImg && sp && window.KYOKO_TOKEN) {
      try {
        var b64 = btoa(unescape(encodeURIComponent(sp))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
        var url = '/thumb?p=' + encodeURIComponent(b64) + '&token=' + encodeURIComponent(window.KYOKO_TOKEN);
        return '<div class="thumb-box"><img src="' + url + '" alt="" loading="lazy" onerror="this.parentElement.innerHTML=this.dataset.fb" data-fb="' + svg.replace(/"/g,'&quot;') + '"></div>';
      } catch (e) {}
    }
    return '<div class="thumb-box">' + svg + '</div>';
  };

  // Fast multi-keyword AND + regex matcher used across every page
  window.kyokoMatch = function(text, query, useRegex) {
    var q = String(query || '').trim();
    if (!q) return true;
    var hay = String(text || '');
    if (useRegex) {
      try { return new RegExp(q, 'i').test(hay); } catch (e) { return false; }
    }
    var low = hay.toLowerCase();
    var toks = q.toLowerCase().split(/[\s._\-/]+/).filter(Boolean);
    for (var i = 0; i < toks.length; i++) {
      if (low.indexOf(toks[i]) === -1) return false;
    }
    return true;
  };

  // Real Browser Desktop Notifications + Web Audio Chime
  window.kyokoPlayChime = function() {
    try {
      var Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      var ctx = new Ctx();
      var now = ctx.currentTime;
      [587.33, 880].forEach(function(freq, idx) {
        var osc = ctx.createOscillator();
        var gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(freq, now + idx * 0.11);
        gain.gain.setValueAtTime(0.001, now + idx * 0.11);
        gain.gain.exponentialRampToValueAtTime(0.08, now + idx * 0.11 + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.11 + 0.22);
        osc.connect(gain); gain.connect(ctx.destination);
        osc.start(now + idx * 0.11); osc.stop(now + idx * 0.11 + 0.24);
      });
    } catch (e) {}
  };
  window.kyokoNotify = function(title, body, kind) {
    try {
      var prefs = JSON.parse(localStorage.getItem('kyoko-notif-prefs') || '{}');
      if (prefs.notify_sound) window.kyokoPlayChime();
      if (prefs.notify_browser_desktop && 'Notification' in window && Notification.permission === 'granted') {
        new Notification(title || 'KYOKO', { body: body || '' });
      }
    } catch (e) {}
  };

  // Persistent Light-Opaque Search History Popover for every search bar
  window._kyokoShCache = {};
  try { window._kyokoShCache = JSON.parse(localStorage.getItem('kyoko-search-history') || '{}') || {}; } catch (e) {}
  function _saveShLocal() { try { localStorage.setItem('kyoko-search-history', JSON.stringify(window._kyokoShCache)); } catch (e) {} }
  function _shApi(payload) {
    try {
      var tok = window.KYOKO_TOKEN || '';
      if (!tok) return;
      fetch('/api/action', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Kyoko-Token': tok },
        body: JSON.stringify(payload)
      }).then(function(r) { return r.json(); }).then(function(d) {
        if (d && d.ok && d.buckets) { window._kyokoShCache = d.buckets; _saveShLocal(); }
      }).catch(function() {});
    } catch (e) {}
  }
  window.kyokoRecordSearch = function(scope, q) {
    q = String(q || '').trim();
    if (!q || q.length > 200) return;
    var arr = (window._kyokoShCache[scope] || []).filter(function(x) { return x.toLowerCase() !== q.toLowerCase(); });
    arr.unshift(q);
    window._kyokoShCache[scope] = arr.slice(0, 15);
    _saveShLocal();
    _shApi({ action: 'add_search_history', scope: scope, query: q });
  };
  window.kyokoAttachSearchHistory = function(inputEl, scope, onSelect) {
    if (!inputEl || inputEl.dataset.shBound) return;
    inputEl.dataset.shBound = '1';
    var wrap = inputEl.closest('.search-box') || inputEl.parentElement;
    if (!wrap) return;
    wrap.style.position = 'relative';
    var pop = document.createElement('div');
    pop.className = 'sh-pop';
    wrap.appendChild(pop);
    function renderPop() {
      var list = window._kyokoShCache[scope] || [];
      if (!list.length) { pop.classList.remove('open'); return; }
      var html = '<div class="sh-head"><span>Recent Searches</span><button type="button" class="sh-clear">Clear</button></div>';
      list.forEach(function(term) {
        var esc = term.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');
        html += '<div class="sh-item" data-q="' + esc + '"><span class="sh-item-t">' + esc + '</span><button type="button" class="sh-del" data-del="' + esc + '" title="Remove">&times;</button></div>';
      });
      pop.innerHTML = html;
      pop.classList.add('open');
      var clr = pop.querySelector('.sh-clear');
      if (clr) clr.onclick = function(ev) {
        ev.stopPropagation();
        window._kyokoShCache[scope] = [];
        _saveShLocal();
        _shApi({ action: 'clear_search_history', scope: scope });
        pop.classList.remove('open');
      };
      pop.querySelectorAll('.sh-item').forEach(function(row) {
        row.onclick = function(ev) {
          ev.stopPropagation();
          var val = row.getAttribute('data-q') || '';
          inputEl.value = val;
          pop.classList.remove('open');
          if (typeof onSelect === 'function') onSelect(val);
          inputEl.dispatchEvent(new Event('input', { bubbles: true }));
        };
      });
      pop.querySelectorAll('.sh-del').forEach(function(btn) {
        btn.onclick = function(ev) {
          ev.stopPropagation();
          var val = btn.getAttribute('data-del') || '';
          window._kyokoShCache[scope] = (window._kyokoShCache[scope] || []).filter(function(x) { return x !== val; });
          _saveShLocal();
          _shApi({ action: 'delete_search_history', scope: scope, query: val });
          renderPop();
        };
      });
    }
    inputEl.addEventListener('focus', function() { renderPop(); });
    inputEl.addEventListener('click', function(ev) { ev.stopPropagation(); renderPop(); });
    inputEl.addEventListener('keydown', function(ev) {
      if (ev.key === 'Enter' && inputEl.value.trim()) {
        window.kyokoRecordSearch(scope, inputEl.value.trim());
        pop.classList.remove('open');
      } else if (ev.key === 'Escape') {
        pop.classList.remove('open');
      }
    });
    document.addEventListener('click', function(ev) {
      if (!wrap.contains(ev.target)) pop.classList.remove('open');
    });
  };

  // Customizable Global Keyboard Shortcuts + Command Palette
  window.KYOKO_DEFAULT_SHORTCUTS = {
    focus_search: '/',
    command_palette: 'ctrl+k',
    open_torrent_search: 'ctrl+shift+f',
    add_torrent: 'n',
    toggle_alt_speed: 'a',
    toggle_theme: 't',
    select_all: 'ctrl+a',
    go_home: 'g h',
    go_upload: 'g u',
    go_history: 'g y',
    go_settings: 'g s',
    go_help: 'g ?',
    close_modal: 'escape'
  };
  window.kyokoShortcuts = Object.assign({}, window.KYOKO_DEFAULT_SHORTCUTS);
  try {
    var savedSc = JSON.parse(localStorage.getItem('kyoko-shortcuts') || '{}');
    if (savedSc && typeof savedSc === 'object') Object.assign(window.kyokoShortcuts, savedSc);
  } catch (e) {}

  window.openCommandPalette = function() {
    var ov = document.getElementById('kyoko-cmd-overlay');
    if (!ov) {
      ov = document.createElement('div');
      ov.id = 'kyoko-cmd-overlay';
      ov.className = 'cmd-overlay';
      ov.innerHTML = '<div class="cmd-box" onclick="event.stopPropagation()"><div class="cmd-top"><svg class="ico" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg><input id="kyoko-cmd-input" type="text" autocomplete="off" aria-label="Command palette"><kbd class="mono" style="font-size:11px;opacity:.6">ESC</kbd></div><div class="cmd-list" id="kyoko-cmd-list"></div></div>';
      ov.onclick = function() { ov.classList.remove('open'); };
      document.body.appendChild(ov);
    }
    var cmds = [
      { label: 'Home', tag: 'g h', run: function(){ location.href = '/'; } },
      { label: 'Transfer Dashboard', tag: 'g d', run: function(){ location.href = '/dashboard'; } },
      { label: 'Upload / Create Public Torrent', tag: 'g u', run: function(){ location.href = '/upload'; } },
      { label: 'Transfer History & Zip', tag: 'g y', run: function(){ location.href = '/history'; } },
      { label: 'Settings (Normal, Notifications, Shortcuts, Advanced)', tag: 'g s', run: function(){ location.href = '/settings'; } },
      { label: 'Help & QuickWitty Guide', tag: 'g ?', run: function(){ location.href = '/help'; } },
      { label: 'Privacy & 10-Tier Security', tag: '/privacy', run: function(){ location.href = '/privacy'; } },
      { label: 'Terms of Service', tag: '/terms', run: function(){ location.href = '/terms'; } },
      { label: 'Open Torrent Search Drawer', tag: window.kyokoShortcuts.open_torrent_search, run: function(){ if (typeof openSearchDrawer === 'function') openSearchDrawer(); else location.href = '/?search=1'; } },
      { label: 'Toggle Dark / Light Theme', tag: window.kyokoShortcuts.toggle_theme, run: function(){ window.toggleKyokoTheme(); } },
      { label: 'Toggle Alt-Speed Mode', tag: window.kyokoShortcuts.toggle_alt_speed, run: function(){ if (typeof toggleAltSpeed === 'function') toggleAltSpeed(); } },
      { label: 'Visit QuickWitty (quickwitty.onrender.com)', tag: 'External', run: function(){ window.open('https://quickwitty.onrender.com', '_blank', 'noopener'); } }
    ];
    var inp = document.getElementById('kyoko-cmd-input');
    var listEl = document.getElementById('kyoko-cmd-list');
    function draw(q) {
      var items = cmds.filter(function(c){ return window.kyokoMatch(c.label + ' ' + c.tag, q, false); });
      listEl.innerHTML = items.map(function(c, i){
        return '<div class="cmd-row' + (i===0?' sel':'') + '" data-i="' + i + '"><span class="cmd-row-l">' + c.label + '</span><span class="cmd-tag">' + c.tag + '</span></div>';
      }).join('') || '<div style="padding:14px;text-align:center;color:var(--text-3);font-size:13px">No matching commands</div>';
      listEl.querySelectorAll('.cmd-row').forEach(function(row){
        row.onclick = function(){ ov.classList.remove('open'); items[Number(row.dataset.i)].run(); };
      });
    }
    inp.value = '';
    draw('');
    inp.oninput = function(){ draw(inp.value); };
    inp.onkeydown = function(ev){
      if (ev.key === 'Escape') { ov.classList.remove('open'); }
      else if (ev.key === 'Enter') {
        var first = listEl.querySelector('.cmd-row');
        if (first) first.click();
      }
    };
    ov.classList.add('open');
    setTimeout(function(){ inp.focus(); }, 20);
  };

  function _eventCombo(e) {
    var parts = [];
    if (e.ctrlKey || e.metaKey) parts.push('ctrl');
    if (e.altKey) parts.push('alt');
    if (e.shiftKey && e.key.length > 1) parts.push('shift');
    parts.push(String(e.key || '').toLowerCase());
    return parts.join('+');
  }
  var _chordBuf = '';
  var _chordTimer = null;

  document.addEventListener('click', function() { window.closeAllPopovers(); });
  document.addEventListener('keydown', function(e) {
    var tag = (e.target && e.target.tagName || '').toLowerCase();
    var inInput = (tag === 'input' || tag === 'textarea' || tag === 'select' || (e.target && e.target.isContentEditable));
    var combo = _eventCombo(e);
    var sc = window.kyokoShortcuts || window.KYOKO_DEFAULT_SHORTCUTS;

    if (combo === (sc.close_modal || 'escape') || e.key === 'Escape') {
      window.closeAllPopovers();
      var cmdOv = document.getElementById('kyoko-cmd-overlay');
      if (cmdOv) cmdOv.classList.remove('open');
      return;
    }
    if (combo === (sc.command_palette || 'ctrl+k')) {
      e.preventDefault(); window.openCommandPalette(); return;
    }
    if (combo === (sc.open_torrent_search || 'ctrl+shift+f')) {
      e.preventDefault();
      if (typeof openSearchDrawer === 'function') openSearchDrawer();
      else location.href = '/?search=1';
      return;
    }
    if (inInput) return;

    var kLow = String(e.key || '').toLowerCase();
    if (!e.ctrlKey && !e.altKey && !e.metaKey && kLow.length === 1) {
      var candidate = _chordBuf ? (_chordBuf + ' ' + kLow) : kLow;
      clearTimeout(_chordTimer);
      var chordMatched = false;
      [['go_home','/'],['go_dashboard','/dashboard'],['go_upload','/upload'],['go_history','/history'],['go_settings','/settings'],['go_help','/help']].forEach(function(pair){
        if (sc[pair[0]] === candidate) { e.preventDefault(); _chordBuf = ''; location.href = pair[1]; chordMatched = true; }
      });
      if (chordMatched) return;
      _chordBuf = kLow;
      _chordTimer = setTimeout(function(){ _chordBuf = ''; }, 700);
    }

    if (combo === sc.focus_search) {
      var sEl = document.querySelector('.search-box input[type="search"], .search-box input[type="text"], #q-filter, #h-q, #s-q, #help-q');
      if (sEl) { e.preventDefault(); sEl.focus(); }
    } else if (combo === sc.toggle_theme) {
      e.preventDefault(); window.toggleKyokoTheme();
    } else if (combo === sc.toggle_alt_speed && typeof toggleAltSpeed === 'function') {
      e.preventDefault(); toggleAltSpeed();
    } else if (combo === sc.add_torrent) {
      var addBox = document.getElementById('add-input');
      if (addBox) { e.preventDefault(); addBox.focus(); }
    } else if (combo === sc.select_all && typeof window.kyokoToggleSelectAll === 'function') {
      e.preventDefault(); window.kyokoToggleSelectAll();
    } else if (e.key === 'm') {
      e.preventDefault(); window.toggleNav();
    }
  });
  document.addEventListener('DOMContentLoaded', function() {
    syncThemeIcons();
    try {
      if (!localStorage.getItem('kyoko-cookie-ack')) {
        var b = document.getElementById('cookie-banner');
        if (b) b.classList.add('show');
      }
    } catch (e) {}
  });
  syncThemeIcons();

  window.kyokoCopyPath = async function(pathStr) {
    var p = String(pathStr || '').trim();
    if (!p) { if (typeof toast === 'function') toast('No saved path available yet', true); return; }
    try {
      await navigator.clipboard.writeText(p);
      if (typeof toast === 'function') toast('Copied path to clipboard');
    } catch (e) {
      var ta = document.createElement('textarea');
      ta.value = p; ta.style.position = 'fixed'; ta.style.opacity = '0';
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
  document.addEventListener('DOMContentLoaded', function() { window.kyokoApplyDisplayPrefs(); });
})();
"""


def render_topbar(active="home", standalone=True, speed_btn_html="", extra_right=""):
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
            f'onclick="event.stopPropagation();toggleNav()" aria-label="Open menu" title="Menu (m)" '
            f'aria-expanded="false" aria-controls="appSidebar">'
            f'<span class="icon-menu">{icon("sidebar", "ico-lg")}</span>'
            f'<span class="icon-close">{icon("x", "ico-lg")}</span>'
            f'</button>'
        )
        sidebar_html = f"""
<aside class="krix-sidebar" id="appSidebar" aria-label="Primary navigation" onclick="event.stopPropagation()">
  <nav class="sb-nav">
    <div class="sb-sec-lbl">Workspace</div>
    {"".join(links)}
    <div class="sb-sec-lbl">Docs &amp; Legal</div>
    <a class="sb-link {"active" if active == "privacy" else ""}" href="/privacy"><span class="sb-link-l">{icon("shield", "ico")}<span>Privacy &amp; Security</span></span></a>
    <a class="sb-link {"active" if active == "terms" else ""}" href="/terms"><span class="sb-link-l">{icon("file_text", "ico")}<span>Terms of Service</span></span></a>
  </nav>
  <div class="sb-foot">
    <button class="sb-link" type="button" onclick="toggleNav(false);openCommandPalette()"><span class="sb-link-l">{icon("command", "ico")}<span>Command Palette</span></span><kbd class="mono" style="font-size:11px;opacity:.6">Ctrl+K</kbd></button>
    <button class="sb-link" type="button" onclick="toggleKyokoTheme();toggleNav(false)"><span class="sb-link-l">{icon("sun", "ico")}<span>Switch Theme</span></span><kbd class="mono" style="font-size:11px;opacity:.6">t</kbd></button>
  </div>
</aside>
<div class="krix-scrim" onclick="toggleNav(false)"></div>"""

    theme_btn = (
        '<button class="icon-btn" type="button" onclick="toggleKyokoTheme()" title="Switch theme (t)" aria-label="Switch theme">'
        + icon("sun").replace('class="ico"', 'class="ico" id="ico-sun"')
        + icon("moon").replace('class="ico"', 'class="ico" id="ico-moon" style="display:none"')
        + "</button>"
    )

    href_brand = "/" if standalone else "#top"
    return f"""{sidebar_html}
<header class="topbar">
  <div class="tb-left">{left_html}</div>
  <div class="tb-center">
    <a class="brand" href="{href_brand}">
      <img class="brand-avatar" src="{KYOKO_LOGO_DATA_URI}" alt="KYOKO">
      <span class="brand-name">KYOKO</span>
    </a>
  </div>
  <div class="tb-right">
    {speed_btn_html}
    {extra_right}
    {theme_btn}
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
    <button class="icon-btn sm btn-ghost" type="button" onclick="dismissCookieBanner()" aria-label="Close">{icon("x", "ico-sm")}</button>
  </div>
  <p class="cookie-body">KYOKO binds strictly to <code class="mono">127.0.0.1</code> with a 128-char API token, RSA-2048 + SHA-512 signing, and a single <code class="mono">HttpOnly; SameSite=Strict</code> session cookie (<code class="mono">kyoko_session</code>). Zero tracking.</p>
  <div class="cookie-foot">
    <a class="btn btn-sm btn-ghost" href="/privacy">{icon("shield", "ico-sm")}<span>Details</span></a>
    <button class="btn btn-sm btn-primary" type="button" onclick="dismissCookieBanner()">{icon("check", "ico-sm")}<span>Got it</span></button>
  </div>
</aside>
"""


def render_footer(standalone=True):
    if not standalone:
        return ""
    return f"""
<footer class="footer">
  <div class="footer-left">
    {icon("layers", "ico-sm")}
    <span>KYOKO &middot; Local-First BitTorrent Workspace</span>
  </div>
  <div class="footer-links">
    <a href="/">{icon("home", "ico-sm")}Home</a>
    <a href="/upload">{icon("upload_cloud", "ico-sm")}Upload</a>
    <a href="/history">{icon("history", "ico-sm")}History</a>
    <a href="/settings">{icon("settings", "ico-sm")}Settings</a>
    <a href="/help">{icon("help", "ico-sm")}Help</a>
    <a href="/privacy">{icon("shield", "ico-sm")}Privacy</a>
    <a href="/terms">{icon("file_text", "ico-sm")}Terms</a>
    <a href="https://github.com/ixmuted/kyoko" target="_blank" rel="noopener">{icon("github", "ico-sm")}GitHub</a>
  </div>
</footer>
{render_cookie_banner(standalone=standalone)}
"""


def render_home_footer():
    return f"""
<footer class="hm-footer" aria-label="Site footer">
  <div class="hm-footer-inner">
    <div class="hm-footer-grid">
      <div class="hm-footer-brand">
        <a href="/" class="hm-footer-logo">
          <img src="{KYOKO_LOGO_DATA_URI}" alt="KYOKO" width="28" height="28">
          <span>KYOKO</span>
        </a>
        <p class="hm-footer-tagline">Local-first parallel BitTorrent workspace with multi-source search, SHA-512 verification, and encrypted local vaults.</p>
      </div>
      <div class="hm-footer-col">
        <h3 class="hm-footer-heading">Workspace</h3>
        <ul>
          <li><a href="/dashboard">Transfer Dashboard</a></li>
          <li><a href="/upload">Upload &amp; Create</a></li>
          <li><a href="/history">Transfer History</a></li>
          <li><a href="/settings">Settings</a></li>
        </ul>
      </div>
      <div class="hm-footer-col">
        <h3 class="hm-footer-heading">Platform</h3>
        <ul>
          <li><a href="/#platform">Capabilities</a></li>
          <li><a href="/#security">Security</a></li>
          <li><a href="/#quickstart">Quick start</a></li>
          <li><a href="/#faq">FAQ</a></li>
        </ul>
      </div>
      <div class="hm-footer-col">
        <h3 class="hm-footer-heading">Resources</h3>
        <ul>
          <li><a href="/help">Help &amp; Setup Guide</a></li>
          <li><a href="https://github.com/ixmuted/kyoko" target="_blank" rel="noopener noreferrer">GitHub Repository</a></li>
          <li><a href="https://quickwitty.onrender.com" target="_blank" rel="noopener noreferrer">QuickWitty</a></li>
        </ul>
      </div>
      <div class="hm-footer-col">
        <h3 class="hm-footer-heading">Legal</h3>
        <ul>
          <li><a href="/privacy">Privacy Policy</a></li>
          <li><a href="/terms">Terms of Service</a></li>
        </ul>
      </div>
    </div>
    <div class="hm-footer-bottom">
      <span>KYOKO &middot; Local-First BitTorrent Workspace</span>
      <div class="hm-footer-legal">
        <a href="/privacy">Privacy</a>
        <a href="/terms">Terms</a>
        <a href="/help">Help</a>
        <a href="https://github.com/ixmuted/kyoko" target="_blank" rel="noopener noreferrer">GitHub</a>
      </div>
    </div>
  </div>
</footer>
{render_cookie_banner(standalone=True)}
"""

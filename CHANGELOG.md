# KYOKO — Session Changelog (Mobile, Tablet, Desktop/Web & Android)

## 1. Branding, Logo & Vector Assets (Mobile-Only SVG)
- **Replaced auto-vectorized SVG with uploaded `Hori Portrait.svg`**:
  - Removed the older auto-vectorized SVG completely; `kyoko/static/kyoko_logo.svg` is now a byte-for-byte copy of `Hori Portrait.svg` (698,221 bytes, `1000x1000` viewBox, zero quality reduction).
  - Served `/static/kyoko_logo.svg` with `Cache-Control: public, max-age=86400` in `kyoko/server_routes.py`.
  - Updated `kyoko/ui_tokens.py` (`MOBILE_BRAND_SVG`) to render `/static/kyoko_logo.svg` exclusively on mobile (`@media (max-width: 899px)` via `<picture>`), while restoring the high-res PNG (`kyoko_logo.png`) in `kyoko/assets.py` and the favicon for desktop/web.
  - Regenerated `android/app/src/main/res/drawable/ic_kyoko_logo.xml` from `Hori Portrait.svg` (colorful VectorDrawable used for the adaptive launcher icon, Android 12+ splash screen, and download notification large icon), with even-odd-safe path chunking across 40 `<path>` elements and relative integer compaction on the single oversized ink-lineart path (`76,509` → `25,260` chars, max `27,967` chars) to comply with Android AAPT2's 32 KB string limit.
- **Mobile Header Wordmark**: Fixed `Kyoko` text visibility next to the logo in the mobile top bar (`.mb-brand .sb-wordmark`).

## 2. Mobile In-App Toasts (Claude-Style Redesign & Smart Filtering)
- **Visual Redesign (`kyoko/ui_css_mobile_pages.py`)**:
  - Redesigned mobile toasts (`<= 899px`) into a minimal centered floating pill above the bottom dock (`#282826` dark / `#1F1E1C` light, subtle hairline border, soft shadow, compact `13.5px` copy, tap-anywhere to dismiss, close-button clutter removed).
  - Desktop/web toast styling and behavior remain untouched.
- **Single-Toast & Importance Filtering (`kyoko/ui_js_core.py`, `kyoko/ui_js_widgets.py`)**:
  - Enforced a maximum of **1 visible toast at a time** on mobile (new toasts replace the active one instead of stacking) with calmer auto-dismiss durations (`2.4s` confirmations, `4.2s` errors).
  - **Shown on mobile**: errors, clipboard copies, file/archive downloads and saves, backup/settings import & export, update status and restart notices, destructive/bulk removals and restores, transfer additions, and transfer completion/failure notifications (`important: true`).
  - **Suppressed on mobile**: noisy or transient actions whose state is already immediately reflected inline (`Paused all`, `Resumed all`, `Moved up/down`, `Force start`, `Recheck started`, `Selection updated`, `Trackers added`, `Renamed`, `Source removed`, `Custom source saved`, `Engine mode`, `Drive auto-sync`, `Cached searches cleared`, `Search history cleared`, `Notifications allowed`, `Preparing download…`, `Scanning…`, `Checking feeds…`, `Opening GitHub release…`).

## 3. Claude-Style Multi-Select (Workstation & Library)
- **Clean Minimal Multi-Select UI (`kyoko/ui_css_mobile_polish.py`, `kyoko/ui_css_mobile_pages.py`, `kyoko/web_ui_js_queue.py`, `kyoko/page_history.py`)**:
  - Replaced the cluttered multi-select bar and expanded cards with a compact Claude-style selection header (`X`, `<N> selected`, action buttons limited to **ZIP/Archive** and **Delete**, plus a kebab menu for **Select all / Deselect all**).
  - Simplified selectable rows to show only clean checkboxes, item name, and size — removing extra buttons, badges, and magnet controls during multi-select.
  - Hid Workstation `.stats` cards while multi-select is active and eliminated download-tick flickering during selection.
  - Removed annoying haptic vibration (`navigator.vibrate`) on long-press multi-select.
- **Disabled Text Selection & Long-Press Copy/Paste Guard (`kyoko/ui_css_mobile.py`)**:
  - Disabled accidental Android WebView text selection / copy-paste popups across all UI chrome while preserving normal text selection inside `<input>`, `<textarea>`, and editable fields.

## 4. Mobile Navigation, Footer, Animations & Tablet Scaling
- **Footer / Bottom Dock (`kyoko/ui_css_mobile.py`)**:
  - Removed the dark background behind the 4 footer SVG buttons so the dock blends seamlessly with the page surface (only the top header keeps the dark background).
  - Fixed the bottom SVG active/fill glitch on the Upload page and clipped SVG overflow on the footer.
- **Smooth Animations & Flicker Fixes**:
  - Removed janky page-switch flicker and laggy scroll repaints across mobile views, matching the smooth easing of dropdown transitions.
- **Tablet Scaling (`kyoko/ui_css_mobile.py`)**:
  - Kept tablets (`600px–899px`) on the **exact same mobile UI layout** (preserving the 2×2 stat card grid instead of switching to a 4-column layout) while proportionally scaling up header height, logo, icons, bottom dock, stat cards, transfer/library rows, inputs, sheets, and toast pills.

## 5. Workstation, Upload, Library, Transfer Details & Settings
- **Workstation**:
  - Stat cards (Download, Upload, Active, Disk free) now always remain visible even when empty.
  - Redesigned the mobile pause/resume button on active download cards.
  - Fixed the kebab menu `Copy magnet` icon to use the proper torrent SVG (`torrent`) in both Workstation and Library.
  - Renamed Library's `Re-add to Workstation` action to `Restore`.
- **Upload / Create Torrent (`kyoko/page_upload.py`)**:
  - Made **Create a torrent** open by default on mobile.
  - Replaced the separate torrent rename control with inline editing directly in the torrent name container, placed the **Seed** button in its spot, and added clear character/size labels.
- **Transfer Details Inspector (`kyoko/ui_css_mobile_inspector.py`, `kyoko/web_ui_js_drawers.py`)**:
  - Converted the Overview top metrics into 4 clean Workstation-style stat cards.
  - Styled the 4 top detail tabs (`Overview`, `Files`, `Peers & Trackers`, `Options`) cleanly like Settings navigation.
  - Removed the duplicate `Copy magnet` button in mobile Transfer Details.
  - Added an SVG icon to `None`, renamed it clearly, and matched `None` and `ZIP` button widths equally.
  - Connected the last tile cleanly in grouped sections (including the Peers & Trackers Swarm tile and all connected tile stacks).
  - Redesigned the `Force start` SVG icon.
- **Library (`kyoko/page_history.py`)**:
  - Removed the duplicate extra search bar on mobile.
  - Disabled `Clear history` when history is empty, and disabled `Pause`, `Resume`, and `Select transfers` when no transfers exist or none are selected (applied on both mobile and desktop/web).
- **Settings & Popups (`kyoko/ui_settings*.py`, `kyoko/ui_css_mobile_pages.py`)**:
  - Fixed the category tag SVG label alignment and custom search tile collision.
  - Fixed Engine Mode status text clipping on mobile and simplified the 4 engine mode labels to `Auto`, `Normal`, `WebRTC`, and `Both`.
  - Made clicking the custom URL toggle show/hide cleanly on repeat clicks.
  - Removed the redundant `Close` button from Engine Log modals (keeping only the `×` button).
  - Removed redundant `Version`, `Platform`, and `Up to date` labels from the Version/Status popup on both PC and mobile.
  - Hid unnecessary default scrollbars in desktop/web/Colab settings and prevented overscroll on mobile settings root when there is nothing to scroll.
  - Verified selected font (`ui_font`, default `Newsreader` serif) propagates consistently across Workstation, Search, Upload, Library, and Settings (auto-reloading on web; applying after restart on desktop/mobile).

## 6. Android Native Downloads & Notifications (`android/app/src/main/java/com/kyoko/app/`)
- **Fixed Mobile Torrent Downloads**: Resolved mobile download saving and native bridge handling (`KyokoService.kt`, `MainActivity.kt`, `kyoko/android_entry.py`).
- **Professional Download-Only Notifications (`KyokoService.kt`, `MainActivity.kt`)**:
  - Suppressed persistent background notifications when the engine is merely idle/running — notifications now appear **only** while an active download is in progress (or on completion/failure).
  - Added a clean progress bar, percentage readout, colorful `ic_kyoko_logo` large icon, and a direct **Cancel** action button.

## 7. Verification & Code Quality
- All 69 unit tests pass (`python3 -m unittest discover -s tests -q`).
- Every `.py` module in `kyoko/` strictly adheres to the `<= 500` lines modularity limit.
- Verified 23 HD mobile screenshots (`0` JS exceptions) covering Workstation, Upload, Library, Settings subpages, Light/Dark themes, Multi-select, Mobile SVG logo, and Claude-style mobile toasts.

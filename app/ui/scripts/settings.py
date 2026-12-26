from pathlib import Path

_ASSETS = Path(__file__).with_name("assets")
SETTINGS_GUARDS_JS = (_ASSETS / "settings_guards.js").read_text(encoding="utf-8")
SETTINGS_UPDATES_JS = (_ASSETS / "settings_updates.js").read_text(encoding="utf-8")


def render_updates_widget(plat_label):
    import html as _hl
    from app.ui.assets import icon as _ic
    from app.core.updater import APP_VERSION, RELEASES_URL
    E = _hl.escape
    return (
        '<div class="upd-panel" data-setting-row="version_status" data-cat="updates" data-label="Version and updates" data-hay="version update github release auto check download install">'
        '<div class="upd-head">'
        '<div class="upd-head-main">'
        f'<div class="upd-title-row"><span class="upd-ver">KYOKO <span class="mono">v<span id="updCurVer">{E(APP_VERSION)}</span></span></span>'
        f'<span class="badge" id="updPlatBadge">{E(plat_label)}</span>'
        '<span class="badge" id="updStatusBadge">Not checked</span></div>'
        '<div class="row-desc" id="updDesc">Check GitHub Releases for newer builds and fixes.</div>'
        '</div>'
        '<div class="upd-actions">'
        f'<button class="btn sm" type="button" id="btnCheckUpd">{_ic("refresh-cw", 14)}<span>Check for updates</span></button>'
        f'<button class="btn sm primary hidden" type="button" id="btnInstallUpd">{_ic("download", 14)}<span id="btnInstallUpdLbl">Download &amp; install</span></button>'
        f'<a class="btn btn-ghost sm" id="updRelLink" href="{E(RELEASES_URL)}" target="_blank" rel="noopener noreferrer">{_ic("external-link", 14)}<span>Releases</span></a>'
        '</div></div>'
        '<div class="upd-meta-grid">'
        f'<div class="upd-meta-cell"><span class="upd-meta-k">Installed version</span><span class="upd-meta-v mono">v{E(APP_VERSION)}</span></div>'
        f'<div class="upd-meta-cell"><span class="upd-meta-k">Platform</span><span class="upd-meta-v" id="updPlatVal">{E(plat_label)}</span></div>'
        '<div class="upd-meta-cell"><span class="upd-meta-k">Channel</span><span class="upd-meta-v" id="updChanVal">GitHub Releases</span></div>'
        '</div>'
        '<div class="upd-prog hidden" id="updProgRow" data-setting-row="version_progress" data-cat="updates" data-label="Update progress" data-hay="update progress download">'
        '<div class="upd-prog-top"><span id="updProgLbl">Downloading update…</span><span id="updProgPct" class="mono">0%</span></div>'
        '<div class="progress"><span id="updProgBar" style="width:0%"></span></div></div>'
        '<div class="upd-notes hidden" id="updNotesRow" data-setting-row="version_notes" data-cat="updates" data-label="Release notes" data-hay="release notes changelog">'
        '<div class="upd-notes-head" id="updNotesTitle">Release notes</div>'
        '<pre id="updNotesBody" class="upd-notes-body"></pre>'
        '</div></div>'
    )


SETTINGS_JS = (_ASSETS / "settings.js").read_text(encoding="utf-8")

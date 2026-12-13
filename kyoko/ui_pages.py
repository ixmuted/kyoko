# kyoko/ui_pages.py — Page router and shared UI helpers for Home, Upload, History, Settings, Docs, and 404.

import html as html_lib

from kyoko.page_history import render_history_page as _render_history
from kyoko.page_home import render_home_page  # noqa: F401
from kyoko.page_upload import render_upload_page as _render_upload
from kyoko.ui_docs import render_help_page, render_privacy_page, render_security_page, render_terms_page  # noqa: F401
from kyoko.ui_icons import icon
from kyoko.ui_settings import render_settings_page  # noqa: F401
from kyoko.ui_tokens import page_shell


def search_box(wid, inp, label, extra=""):
    return (
        f'<div class="search {extra}" id="{wid}"><span>{icon("search", 16)}</span>'
        f'<input id="{inp}" type="text" placeholder="" aria-label="{html_lib.escape(label)}" autocomplete="off">'
        f'<button type="button" class="clear" aria-label="Clear search">{icon("x", 14)}</button></div>'
    )


def pager(pid, prev, nxt, info):
    return (
        f'<div class="pager hidden" id="{pid}">'
        f'<button class="pager-btn" id="{prev}" type="button" aria-label="Previous page">{icon("chevron-left", 15)}</button>'
        f'<span class="pager-info" id="{info}">Page 1 of 1</span>'
        f'<button class="pager-btn" id="{nxt}" type="button" aria-label="Next page">{icon("chevron-right", 15)}</button>'
        f'</div>'
    )


def render_upload_page(manager, port, token):
    return _render_upload(manager, port, token, search_box, pager)


def render_history_page(manager, port, token):
    return _render_history(manager, port, token, search_box, pager)


def render_not_found_page(bad_path="", settings=None):
    p = html_lib.escape(bad_path or "")
    body = f"""
<div class="page narrow"><div class="nf"><div class="code">404</div><h1 class="page-title">Page not found</h1>
<p class="page-sub">{f'<span class="inline-code">{p}</span> does not exist.' if p else 'That page does not exist.'}</p>
<div class="cluster" style="justify-content:center"><a class="btn primary" href="/">{icon("home", 16)}<span>Go home</span></a><a class="btn" href="/dashboard">{icon("activity", 16)}<span>Hub</span></a></div></div></div>"""
    return page_shell("Not found", "", body, "", settings=settings, surface_app=False)

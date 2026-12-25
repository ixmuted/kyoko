import html as html_lib

from app.ui.pages.history import render_history_page as _render_history
from app.ui.pages.home import render_home_page
from app.ui.pages.upload import render_upload_page as _render_upload
from app.ui.pages.docs import render_help_page, render_info_page, render_privacy_page, render_security_page, render_terms_page
from app.ui.assets import icon, illustration
from app.ui.pages.settings import render_settings_page
from app.ui.tokens import page_shell

def search_box(wid, inp, label, extra="", placeholder=""):
    ph = html_lib.escape(placeholder or label, quote=True)
    return (
        f'<div class="search-field {html_lib.escape(extra, quote=True)}" id="{html_lib.escape(wid, quote=True)}"><span class="search-ico">{icon("search", 15)}</span>'
        f'<input id="{html_lib.escape(inp, quote=True)}" type="text" placeholder="{ph}" aria-label="{html_lib.escape(label, quote=True)}" autocomplete="off">'
        f'<button type="button" class="clear" aria-label="Clear search">{icon("x-sm", 13)}</button></div>'
    )

def pager(pid, prev, nxt, info):
    return (
        f'<div class="pager hidden" id="{html_lib.escape(pid, quote=True)}">'
        f'<button class="pager-btn" id="{html_lib.escape(prev, quote=True)}" type="button" aria-label="Previous page">{icon("chevron-left", 15)}</button>'
        f'<span class="pager-info" id="{html_lib.escape(info, quote=True)}">Page 1 of 1</span>'
        f'<button class="pager-btn" id="{html_lib.escape(nxt, quote=True)}" type="button" aria-label="Next page">{icon("chevron-right", 15)}</button>'
        f'</div>'
    )

def render_upload_page(manager, port, token):
    return _render_upload(manager, port, token, search_box, pager)

def render_history_page(manager, port, token):
    return _render_history(manager, port, token, search_box, pager)

def render_not_found_page(bad_path="", settings=None):
    p = html_lib.escape(bad_path or "")
    msg = f'<span class="inline-code">{p}</span> does not exist or has moved.' if p else "That page does not exist or has moved."
    body = f"""
<div class="nf">{illustration("notfound")}<h1>Page not found</h1>
<p>{msg}</p>
<div class="cluster" style="justify-content:center"><a class="btn primary" href="/workstation">{icon("workstation", 16)}<span>Open Workstation</span></a><a class="btn" href="/">{icon("home", 16)}<span>Go home</span></a></div></div>"""
    return page_shell("Not found", "not_found", body, "", settings=settings, surface_app=False)


window.__kyRenderDeepDetails = function (slotId, res, fallbackMsg) {
  var slot = document.getElementById(slotId);
  if (!slot || !res || !res.ok) return;
  var parts = [];
  if (res.live && (res.live.ul_speed || res.live.peers)) {
    parts.push('<div class="insp-row"><span>Upload rate</span><span class="mono">' + esc(fmtBytes(res.live.ul_speed || 0)) + '/s &middot; ' + (res.live.peers || 0) + ' peer(s)</span></div>');
  }
  if (res.piece_length) parts.push('<div class="insp-row"><span>Piece size</span><span class="mono">' + esc(fmtBytes(res.piece_length)) + '</span></div>');
  if (res.comment) parts.push('<div class="insp-row"><span>Comment</span><span style="word-break:break-word">' + esc(res.comment) + '</span></div>');
  var fs = res.files || [];
  var warn = (res.entry && res.entry.save_path && !res.files_exist) ? '<span class="badge warn">Not on disk</span>' : '';
  parts.push('<div class="set-section-head" style="margin-top:10px"><span class="set-section-title">Files (' + fs.length + ')</span>' + warn + '</div>');
  if (fs.length) {
    parts.push('<div class="hash" style="max-height:150px;overflow:auto;padding:8px 10px;border-radius:8px;margin-top:4px">' + fs.map(function (f) {
      return '<div style="display:flex;justify-content:space-between;gap:10px;font-size:12px;padding:3px 0"><span class="mono" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="' + esc(f.rel) + '">' + esc(f.rel) + '</span><span class="mono" style="flex-shrink:0;color:var(--ink-muted)">' + esc(f.size_h || fmtBytes(f.size)) + '</span></div>';
    }).join('') + '</div>');
  } else {
    parts.push('<div class="row-desc">' + esc(fallbackMsg || 'No local payload files found.') + '</div>');
  }
  var trs = res.trackers || [];
  if (trs.length) {
    parts.push('<div class="set-section-head" style="margin-top:10px"><span class="set-section-title">Trackers (' + trs.length + ')</span></div>');
    parts.push('<div class="hash mono" style="max-height:110px;overflow:auto;padding:8px 10px;border-radius:8px;margin-top:4px;font-size:11px;line-height:1.5;word-break:break-all">' + trs.map(function (t) { return esc(t); }).join('<br>') + '</div>');
  }
  slot.innerHTML = parts.join('');
};

function __kyIsPhoneDet() {
  return !!((window.KYOKO_UI && window.KYOKO_UI.isPhone && window.KYOKO_UI.isPhone()) || (window.matchMedia && window.matchMedia('(max-width: 899px)').matches));
}

var __kyLibDetSeq = 0, __kyUpDetSeq = 0;

window.__kyOpenLibraryDetails = async function (h, cfg) {
  if (!h) return;
  var reqSeq = ++__kyLibDetSeq;
  var srcL = cfg.source(h), ihL = cfg.hash(h), dL = cfg.ts(h), K = window.KYOKO || {}, isMob = __kyIsPhoneDet();
  var stL = (cfg.states && Object.prototype.hasOwnProperty.call(cfg.states, h.status)) ? cfg.states[h.status] : [h.status || 'Unknown', 'plain', 'file'];
  var isBm = h.status === 'bookmarked';
  if (isBm) {
    var bmHtml = '<div class="lib-det-sheet">' +
      '<div class="insp-row"><span>Status</span><span class="pill ' + esc(stL[1]) + '">' + esc(stL[0]) + '</span></div>' +
      '<div class="row-desc" style="margin:6px 0 4px">Saved bookmark — add it anytime to start downloading.</div>' +
      '<div class="insp-row"><span>Size</span><span class="mono">' + esc(h.size ? fmtBytes(h.size) : '--') + '</span></div>' +
      (h.category ? '<div class="insp-row"><span>Category</span><span>' + esc(h.category) + '</span></div>' : '') +
      (dL ? '<div class="insp-row"><span>Saved</span><span class="mono">' + esc(cfg.fmtDate(dL)) + '</span></div>' : '') +
      (ihL ? '<div class="insp-row"><span>Infohash</span><span class="mono" style="word-break:break-all;font-size:11px">' + esc(ihL) + '</span></div>' : '') +
      '<div class="lib-det-acts">' +
        (srcL ? '<button type="button" class="btn primary" data-lib-det-readd="' + esc(h.id) + '">' + I('download', 15) + '<span>Add</span></button>' : '') +
        (srcL ? '<button type="button" class="btn" data-lib-det-copy="' + esc(h.id) + '">' + I('copy', 15) + '<span>Copy magnet</span></button>' : '') +
        (srcL || ihL ? '<button type="button" class="btn" data-lib-det-qr="' + esc(h.id) + '">' + I('qr-code', 15) + '<span>QR code</span></button>' : '') +
        (srcL ? '<button type="button" class="btn" data-lib-det-share="' + esc(h.id) + '">' + I('link', 15) + '<span>Share link</span></button>' : '') +
        '<button type="button" class="btn" data-lib-det-rename="' + esc(h.id) + '">' + I('edit', 15) + '<span>Rename</span></button>' +
      '</div></div>';
    dialog({ title: h.name || 'Bookmark', flushHead: true, hideActions: true, html: bmHtml });
    return;
  }
  var hasFiles = h.files_present !== false;
  var allowDir = !!(hasFiles && h.save_path && !K.inColab);
  var detHtml = '<div class="lib-det-sheet">' +
    '<div class="insp-row"><span>Status</span><span class="pill ' + esc(stL[1]) + '">' + esc(stL[0]) + '</span></div>' +
    (!hasFiles && !h.seeding ? '<div class="row-desc" style="color:var(--warn);margin:6px 0 4px">Files were moved or deleted from the download folder.</div>' : '') +
    '<div class="insp-row"><span>Size</span><span class="mono">' + esc(h.size ? fmtBytes(h.size) : '--') + '</span></div>' +
    (h.category ? '<div class="insp-row"><span>Category</span><span>' + esc(h.category) + '</span></div>' : '') +
    (dL ? '<div class="insp-row"><span>Date</span><span class="mono">' + esc(cfg.fmtDate(dL)) + '</span></div>' : '') +
    (ihL ? '<div class="insp-row"><span>Infohash</span><span class="mono" style="word-break:break-all;font-size:11px">' + esc(ihL) + '</span></div>' : '') +
    (h.save_path ? '<div class="insp-row"><span>Save path</span><span class="mono" style="word-break:break-all;font-size:11px">' + esc(h.save_path) + '</span></div>' : '') +
    '<div id="libDetDeep" class="lib-det-deep" style="margin-top:10px"><div class="row-desc">Loading files &amp; trackers…</div></div>' +
    '<div class="lib-det-acts">' +
      (isMob && srcL && (hasFiles || h.seeding) ? '<button type="button" class="btn' + (h.seeding ? '' : ' primary') + '" data-lib-det-seed="' + esc(h.id) + '">' + I(h.seeding ? 'pause' : 'sprout', 15) + '<span>' + (h.seeding ? 'Stop seeding' : 'Start seeding') + '</span></button>' : '') +
      (srcL ? '<button type="button" class="btn' + (!hasFiles && !h.seeding ? ' primary' : '') + '" data-lib-det-readd="' + esc(h.id) + '">' + I(hasFiles ? 'refresh-cw' : 'download', 15) + '<span>' + (hasFiles ? 'Restore' : 'Add again') + '</span></button>' : '') +
      (srcL || ihL ? '<button type="button" class="btn' + (h.bookmarked ? ' is-bookmarked' : '') + '" data-lib-det-bm="' + esc(h.id) + '">' + I(h.bookmarked ? 'bookmark-filled' : 'bookmark', 15) + '<span>' + (h.bookmarked ? 'Remove bookmark' : 'Bookmark') + '</span></button>' : '') +
      (srcL ? '<button type="button" class="btn" data-lib-det-copy="' + esc(h.id) + '">' + I('copy', 15) + '<span>Copy magnet</span></button>' : '') +
      (allowDir ? '<button type="button" class="btn" data-lib-det-open="' + esc(h.id) + '">' + I('folder-open', 15) + '<span>Open folder</span></button>' : '') +
      (srcL || ihL ? '<button type="button" class="btn" data-lib-det-qr="' + esc(h.id) + '">' + I('qr-code', 15) + '<span>Share QR</span></button>' : '') +
    '</div></div>';
  dialog({ title: h.name || 'Transfer details', flushHead: true, hideActions: true, html: detHtml });
  try {
    var res = await act('get_history_details', { entry_id: h.id });
    if (reqSeq !== __kyLibDetSeq) return;
    window.__kyRenderDeepDetails('libDetDeep', res, 'No local payload files found.');
  } catch (err) {}
};

window.__kyOpenUploadDetails = async function (u, cfg) {
  if (!u) return;
  var reqSeq = ++__kyUpDetSeq;
  var ih = u.info_hash || extractInfoHash(u.magnet || ''), isMob = __kyIsPhoneDet();
  var stBadge = u.seeding ? '<span class="pill ok">Seeding</span>' : '<span class="pill plain">Idle</span>';
  var detHtml = '<div class="lib-det-sheet">' +
    '<div class="insp-row"><span>Status</span>' + stBadge + '</div>' +
    '<div class="insp-row"><span>Privacy</span><span class="badge">' + (u.private ? 'Private' : 'Public') + '</span></div>' +
    '<div class="insp-row"><span>Size</span><span class="mono">' + esc(u.size_h || fmtBytes(u.size)) + '</span></div>' +
    '<div class="insp-row"><span>Created</span><span class="mono">' + esc(cfg.fmtDate(u.created_at)) + '</span></div>' +
    (ih ? '<div class="insp-row"><span>Infohash</span><span class="mono" style="word-break:break-all;font-size:11px">' + esc(ih) + '</span></div>' : '') +
    (u.source_path ? '<div class="insp-row"><span>Source</span><span class="mono" style="word-break:break-all;font-size:11px">' + esc(u.source_path) + '</span></div>' : '') +
    '<div id="upDetDeep" class="lib-det-deep" style="margin-top:10px"><div class="row-desc">Loading files &amp; trackers…</div></div>' +
    '<div class="lib-det-acts">' +
      (u.magnet ? '<button type="button" class="btn primary" data-up-det-copy="' + esc(u.id) + '">' + I('copy', 15) + '<span>Copy magnet</span></button>' : '') +
      (u.magnet || ih ? '<button type="button" class="btn" data-up-det-qr="' + esc(u.id) + '">' + I('qr-code', 15) + '<span>Share QR</span></button>' : '') +
      (u.download_url ? '<button type="button" class="btn" data-up-det-dl="' + esc(u.id) + '">' + I('download', 15) + '<span>.torrent</span></button>' : '') +
      (isMob ? '<button type="button" class="btn' + (u.seeding ? '' : ' primary') + '" data-up-det-seed="' + esc(u.id) + '">' + I(u.seeding ? 'pause' : 'sprout', 15) + '<span>' + (u.seeding ? 'Stop seeding' : 'Start seeding') + '</span></button>' : '') +
    '</div></div>';
  dialog({ title: u.name || 'Transfer details', flushHead: true, hideActions: true, html: detHtml });
  try {
    var res = await act('get_upload_details', { upload_id: u.id });
    if (reqSeq !== __kyUpDetSeq) return;
    window.__kyRenderDeepDetails('upDetDeep', res, 'File manifest unavailable.');
  } catch (err) {}
};

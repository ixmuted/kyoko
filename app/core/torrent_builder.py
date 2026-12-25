import os
import re
import time
import hashlib
import urllib.parse

from app.core.guards import (
    clamp_piece_length,
    filter_tracker_urls,
    filter_web_seeds,
    is_within_dir,
    sanitize_upload_name,
    strip_control_chars,
)

def bencode(obj):
    if isinstance(obj, bool):
        return b"i1e" if obj else b"i0e"
    if isinstance(obj, int):
        return f"i{obj}e".encode("ascii")
    if isinstance(obj, bytes):
        return f"{len(obj)}:".encode("ascii") + obj
    if isinstance(obj, str):
        raw = obj.encode("utf-8")
        return f"{len(raw)}:".encode("ascii") + raw
    if isinstance(obj, (list, tuple)):
        return b"l" + b"".join(bencode(x) for x in obj) + b"e"
    if isinstance(obj, dict):
        items = []
        for k in sorted(obj.keys(), key=lambda x: x.encode("utf-8") if isinstance(x, str) else x):
            kb = k.encode("utf-8") if isinstance(k, str) else bytes(k)
            items.append(bencode(kb) + bencode(obj[k]))
        return b"d" + b"".join(items) + b"e"
    raise TypeError(f"Unsupported bencode type: {type(obj)}")

def _pick_piece_length(total_size, requested=0):
    clamped = clamp_piece_length(requested)
    if clamped > 0:
        return clamped
    if total_size < 16 * 1024 * 1024:
        return 256 * 1024
    if total_size < 512 * 1024 * 1024:
        return 512 * 1024
    if total_size < 4 * 1024 * 1024 * 1024:
        return 1024 * 1024
    return 4 * 1024 * 1024

def build_torrent_from_path(
    target_path,
    output_dir,
    name=None,
    trackers=None,
    comment="",
    piece_length=0,
    private=False,
    web_seeds=None,
    allowed_roots=None,
):
    raw_target = os.path.abspath(os.path.expanduser(str(target_path)))
    if os.path.islink(raw_target):
        raise ValueError("Symlinks are not allowed as torrent source.")
    target_path = os.path.realpath(raw_target)
    if allowed_roots:
        if not any(is_within_dir(target_path, r) for r in allowed_roots if r):
            raise PermissionError("Target path is outside allowed roots.")
    if not os.path.exists(target_path):
        raise FileNotFoundError(f"Path not found: {target_path}")

    trackers = filter_tracker_urls(trackers or [])
    web_seeds = filter_web_seeds(web_seeds or [])
    raw_name = strip_control_chars(name or os.path.basename(target_path.rstrip(os.sep)) or "kyoko_torrent")
    raw_name = raw_name.replace("\\", "/").split("/")[-1]
    torrent_name = re.sub(r'[<>:"/\\|?*]+', "_", raw_name).strip(" .")
    if not torrent_name or torrent_name in (".", ".."):
        torrent_name = "kyoko_torrent"

    files_meta = []
    if os.path.isfile(target_path):
        total_size = os.path.getsize(target_path)
        file_entries = [(target_path, None, total_size)]
    else:
        file_entries = []
        total_size = 0
        for root, dirs, files in os.walk(target_path, followlinks=False):
            dirs[:] = sorted(d for d in dirs if not os.path.islink(os.path.join(root, d)))
            for fn in sorted(files):
                full = os.path.join(root, fn)
                if os.path.islink(full) or not os.path.isfile(full):
                    continue
                if not is_within_dir(full, target_path):
                    continue
                sz = os.path.getsize(full)
                rel = os.path.relpath(full, target_path).split(os.sep)
                if any(seg in ("", ".", "..") for seg in rel):
                    continue
                file_entries.append((full, rel, sz))
                files_meta.append({"length": sz, "path": rel})
                total_size += sz
        if not file_entries:
            raise ValueError("Selected folder contains no regular files.")

    plen = _pick_piece_length(total_size, piece_length)
    pieces = bytearray()
    buf = bytearray()

    for full, _rel, expected_sz in file_entries:
        read_sz = 0
        with open(full, "rb") as f:
            while True:
                chunk = f.read(plen - len(buf))
                if not chunk:
                    break
                buf.extend(chunk)
                read_sz += len(chunk)
                if len(buf) == plen:
                    pieces.extend(hashlib.sha1(buf).digest())
                    buf.clear()
        if read_sz != expected_sz:
            raise ValueError(f"File changed while reading: {os.path.basename(full)} (expected {expected_sz} bytes, read {read_sz}).")
    if buf:
        pieces.extend(hashlib.sha1(buf).digest())

    info = {
        "name": torrent_name,
        "piece length": plen,
        "pieces": bytes(pieces),
    }
    if private:
        info["private"] = 1
    if os.path.isfile(target_path):
        info["length"] = total_size
    else:
        info["files"] = files_meta

    meta = {
        "info": info,
        "created by": "KYOKO",
        "creation date": int(time.time()),
    }
    if comment:
        meta["comment"] = strip_control_chars(comment, max_len=2048)
    if trackers:
        meta["announce"] = trackers[0]
        meta["announce-list"] = [[t] for t in trackers]
    if web_seeds:
        meta["url-list"] = web_seeds

    info_hash = hashlib.sha1(bencode(info)).hexdigest()
    raw_torrent = bencode(meta)

    os.makedirs(output_dir, exist_ok=True)
    safe_base = sanitize_upload_name(torrent_name, fallback="kyoko").strip("._ ") or "kyoko"
    safe_fn = "".join(c if c.isalnum() or c in "._- " else "_" for c in safe_base).strip(" .") or "kyoko"
    out_path = os.path.join(output_dir, f"{safe_fn}.torrent")
    idx = 1
    while os.path.exists(out_path):
        out_path = os.path.join(output_dir, f"{safe_fn}_{idx}.torrent")
        idx += 1
    if not is_within_dir(out_path, output_dir):
        raise ValueError("Invalid torrent output path.")
    with open(out_path, "wb") as f:
        f.write(raw_torrent)

    params = [f"xt=urn:btih:{info_hash}", f"dn={urllib.parse.quote(torrent_name)}"]
    for tr in trackers[:12]:
        params.append(f"tr={urllib.parse.quote(tr)}")
    magnet = "magnet:?" + "&".join(params)

    return {
        "ok": True,
        "name": torrent_name,
        "info_hash": info_hash,
        "magnet": magnet,
        "torrent_path": out_path,
        "total_size": total_size,
        "piece_length": plen,
        "piece_count": len(pieces) // 20,
        "file_count": len(file_entries),
        "private": bool(private),
    }

# kyoko/torrent_maker.py — Pure-Python BEncode .torrent & Magnet URI generator

import os
import time
import hashlib
import urllib.parse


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
    if requested and int(requested) >= 16384:
        return int(requested)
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
):
    target_path = os.path.abspath(os.path.expanduser(str(target_path)))
    if not os.path.exists(target_path):
        raise FileNotFoundError(f"Path not found: {target_path}")

    trackers = [t.strip() for t in (trackers or []) if str(t).strip()]
    web_seeds = [w.strip() for w in (web_seeds or []) if str(w).strip()]
    torrent_name = (name or os.path.basename(target_path.rstrip(os.sep)) or "kyoko_torrent").strip()

    files_meta = []
    if os.path.isfile(target_path):
        total_size = os.path.getsize(target_path)
        file_entries = [(target_path, None, total_size)]
    else:
        file_entries = []
        total_size = 0
        for root, dirs, files in os.walk(target_path):
            dirs.sort()
            for fn in sorted(files):
                full = os.path.join(root, fn)
                if not os.path.isfile(full):
                    continue
                sz = os.path.getsize(full)
                rel = os.path.relpath(full, target_path).split(os.sep)
                file_entries.append((full, rel, sz))
                files_meta.append({"length": sz, "path": rel})
                total_size += sz
        if not file_entries:
            raise ValueError("Selected folder contains no files.")

    plen = _pick_piece_length(total_size, piece_length)
    pieces = bytearray()
    buf = bytearray()

    for full, _rel, _sz in file_entries:
        with open(full, "rb") as f:
            while True:
                chunk = f.read(plen - len(buf))
                if not chunk:
                    break
                buf.extend(chunk)
                if len(buf) == plen:
                    pieces.extend(hashlib.sha1(buf).digest())
                    buf.clear()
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
        meta["comment"] = str(comment)
    if trackers:
        meta["announce"] = trackers[0]
        meta["announce-list"] = [[t] for t in trackers]
    if web_seeds:
        meta["url-list"] = web_seeds

    info_hash = hashlib.sha1(bencode(info)).hexdigest()
    raw_torrent = bencode(meta)

    os.makedirs(output_dir, exist_ok=True)
    safe_fn = "".join(c if c.isalnum() or c in "._- " else "_" for c in torrent_name).strip() or "kyoko"
    out_path = os.path.join(output_dir, f"{safe_fn}.torrent")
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

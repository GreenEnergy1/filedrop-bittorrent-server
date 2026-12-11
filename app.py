import hashlib
from datetime import datetime
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, send_from_directory

from config import Config\nfrom torrent_manager import ensure_torrent, torrent_path_for

app = Flask(__name__)
app.config.from_object(Config)

FILES_DIR = Path(Config.FILES_DIR).resolve()
FILES_DIR.mkdir(parents=True, exist_ok=True)
_checksums = {}


def is_hidden(rel: Path) -> bool:
    return any(part.startswith(".") for part in rel.parts)


def human_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    size = float(num_bytes)
    for unit in ("KB", "MB", "GB"):
        size /= 1024
        if size < 1024 or unit == "GB":
            return f"{size:.1f} {unit}"
    return f"{size:.1f} GB"


def file_icon(filename: str) -> str:
    ext = Path(filename).suffix.lower().lstrip(".")
    groups = {
        "pdf": "document-signed",
        "zip": "archive", "rar": "archive", "7z": "archive", "tar": "archive", "gz": "archive",
        "mp3": "file-music", "wav": "file-music", "flac": "file-music", "ogg": "file-music",
        "m4a": "file-music", "aac": "file-music", "wma": "file-music",
        "mp4": "video-camera", "mkv": "video-camera", "mov": "video-camera", "avi": "video-camera", "webm": "video-camera",
        "png": "file-gif", "jpg": "file-gif", "jpeg": "file-gif", "gif": "file-gif",
        "webp": "file-gif", "svg": "file-gif", "bmp": "file-gif",
        "doc": "document", "docx": "document", "odt": "document", "rtf": "document",
        "xls": "file", "xlsx": "file", "csv": "file", "ods": "file",
        "ppt": "file", "pptx": "file", "odp": "file",
        "py": "file", "js": "file", "ts": "file", "html": "file", "css": "file",
        "json": "file", "xml": "file", "yml": "file", "yaml": "file", "sh": "file",
        "txt": "document", "md": "document", "log": "document",
    }
    return groups.get(ext, "file")


def list_files():
    items = []
    for path in FILES_DIR.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        rel = path.relative_to(FILES_DIR)
        if is_hidden(rel):
            continue
        stat = path.stat()
        if path.name.endswith(".torrent"):
            continue
        torrent_status = "Torrent not generated"
        try:
            _, torrent_status = ensure_torrent(path)
        except (RuntimeError, OSError) as exc:
            torrent_status = str(exc)
        items.append({
            "path": rel.as_posix(), "name": path.name, "size": stat.st_size,
            "size_label": human_size(stat.st_size),
            "modified": datetime.fromtimestamp(stat.st_mtime),
            "icon": file_icon(path.name),
            "torrent_available": torrent_path_for(path).is_file(),
            "torrent_status": torrent_status,
        })
    return sorted(items, key=lambda item: item["path"].lower())


def build_tree(files):
    root = {"kind": "folder", "name": "", "path": "", "children": {}, "size": 0}

    def ensure_folder(relative_path):
        node = root
        parent_parts = []
        for part in Path(relative_path).parts:
            parent_parts.append(part)
            folder_path = "/".join(parent_parts)
            node = node["children"].setdefault(part, {
                "kind": "folder", "name": part, "path": folder_path,
                "children": {}, "size": 0,
            })
        return node

    # Preserve empty directories as visible folders too.
    for folder in FILES_DIR.rglob("*"):
        if folder.is_symlink() or not folder.is_dir():
            continue
        relative = folder.relative_to(FILES_DIR)
        if not is_hidden(relative):
            ensure_folder(relative)

    for file_info in files:
        parts = Path(file_info["path"]).parts
        parent = ensure_folder(Path(*parts[:-1])) if len(parts) > 1 else root
        parent["children"][parts[-1]] = {
            **file_info, "kind": "file", "name": parts[-1],
        }

    def finalize(node):
        children = list(node["children"].values())
        for child in children:
            if child["kind"] == "folder":
                finalize(child)
                child["size_label"] = human_size(child["size"])
        node["children"] = sorted(
            children, key=lambda child: (child["kind"] != "folder", child["name"].lower())
        )
        node["size"] = sum(child["size"] for child in node["children"])

    finalize(root)
    return root["children"]

def resolve_file(filename: str):
    rel = Path(filename)
    if rel.is_absolute() or is_hidden(rel):
        abort(404)
    candidate = FILES_DIR / rel
    if candidate.is_symlink():
        abort(404)
    target = candidate.resolve()
    if FILES_DIR not in target.parents or not target.is_file():
        abort(404)
    return rel, target


@app.route("/")
def index():
    files = list_files()
    return render_template(
        "index.html", title=Config.TITLE, files=files, tree=build_tree(files),
        total=human_size(sum(item["size"] for item in files)), files_dir=str(FILES_DIR),
    )


@app.route("/download/<path:filename>")
def download(filename):
    rel, _ = resolve_file(filename)
    return send_from_directory(FILES_DIR, rel.as_posix(), as_attachment=True)


@app.route("/torrent/<path:filename>")
def download_torrent(filename):
    _, target = resolve_file(filename)
    torrent_file = torrent_path_for(target)
    if not torrent_file.is_file():
        try:
            ensure_torrent(target)
        except (RuntimeError, OSError):
            abort(503, description="Could not generate the torrent file. Check the server logs.")
    return send_from_directory(torrent_file.parent, torrent_file.name, as_attachment=True)


@app.route("/checksum/<path:filename>")
def checksum(filename):
    rel, target = resolve_file(filename)
    stat = target.stat()
    key = (rel.as_posix(), stat.st_mtime_ns, stat.st_size)
    if key not in _checksums:
        digest = hashlib.sha256()
        with open(target, "rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        _checksums[key] = digest.hexdigest()
    return jsonify(path=rel.as_posix(), sha256=_checksums[key])


@app.route("/healthz")
def healthz():
    return "ok"


if __name__ == "__main__":
    import logging
    from waitress import serve
    from discovery import ServiceAdvertisement

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    print(f"Serving {FILES_DIR} on http://{Config.HOST}:{Config.PORT}")
    print(f"qBittorrent Web UI: {Config.QBITTORRENT_URL or 'not configured'}")
    if not Config.TRACKER_URL:
        print("No tracker configured: torrents rely on DHT/PeX/Local Peer Discovery where supported.")
    advertisement = ServiceAdvertisement()
    advertisement.start()
    try:
        serve(app, host=Config.HOST, port=Config.PORT, threads=8)
    finally:
        advertisement.close()

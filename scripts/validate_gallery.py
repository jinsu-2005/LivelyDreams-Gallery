#!/usr/bin/env python3
"""Validate LivelyDreams Gallery themes, wallpaper manifests, and package archives."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import zipfile
from typing import Iterable

HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
EXTERNAL_REF_RE = re.compile(
    r"""<(?:script[^>]+src|link[^>]+href)=["'](https?://[^"']+)["']""",
    re.IGNORECASE,
)

ALLOWED_LICENSES = {
    "CC0-1.0",
    "MIT",
    "CC-BY-4.0",
    "CC-BY-SA-4.0",
    "CC-BY-NC-4.0",
    "CC-BY-NC-SA-4.0",
    "CC-BY-NC-SA-3.0",
    "GPL-3.0",
    "GPL-3.0-only",
    "Apache-2.0",
    "BSD-3-Clause",
    "Community",
}

COLOR_KEYS = [
    "default_accent",
    "bg_canvas",
    "bg_rail",
    "bg_surface",
    "bg_elevated",
    "bg_hover",
    "bg_popover",
    "bg_modal",
    "text_primary",
    "text_secondary",
    "text_muted",
]

BUILTIN_THEME_IDS = {
    "true-dark",
    "clean-light",
    "midnight-blue",
    "oled-black",
    "nord-frost",
    "synthwave-neon",
    "emerald-slate",
}

FORBIDDEN_EXTENSIONS = {
    ".exe",
    ".dll",
    ".bat",
    ".cmd",
    ".ps1",
    ".psm1",
    ".vbs",
    ".vbe",
    ".jsa",
    ".scr",
    ".msi",
    ".msp",
    ".com",
    ".pif",
    ".hta",
    ".cpl",
    ".jar",
    ".reg",
    ".sys",
    ".drv",
    ".sh",
    ".appimage",
}

THUMB_EXTS = (".png", ".jpg", ".jpeg", ".webp")
MAX_THUMB_BYTES = 5 * 1024 * 1024
MAX_PREVIEW_GIF_BYTES = 8 * 1024 * 1024
MAX_WEB_ZIP_UNPACKED_BYTES = 250 * 1024 * 1024
MAX_ZIP_FILES = 5000
MAX_ZIP_COMPRESSION_RATIO = 200
MAX_VIDEO_BYTES = 150 * 1024 * 1024


def slugify(raw: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", raw.strip().lower()).strip("-")
    return cleaned[:48].strip("-")


def validate_themes(themes_dir: pathlib.Path) -> tuple[list[str], list[str], int]:
    errors: list[str] = []
    warnings: list[str] = []
    seen_ids: set[str] = set()
    files = sorted(themes_dir.glob("*.json")) if themes_dir.is_dir() else []

    for p in files:
        try:
            data = json.loads(p.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            errors.append(f"{p}: invalid JSON ({exc})")
            continue

        if not isinstance(data, dict):
            errors.append(f"{p}: root must be a JSON object")
            continue

        tid = str(data.get("id", "")).strip()
        if not tid or not SLUG_RE.match(tid) or len(tid) > 48:
            errors.append(f"{p}: invalid theme id '{tid}' (use lowercase kebab-case, max 48 chars)")
        elif tid != p.stem:
            errors.append(f"{p}: theme id '{tid}' does not match filename stem '{p.stem}'")
        elif tid in BUILTIN_THEME_IDS:
            errors.append(f"{p}: theme id '{tid}' conflicts with a built-in LivelyDreams theme")
        elif tid in seen_ids:
            errors.append(f"{p}: duplicate theme id '{tid}'")
        seen_ids.add(tid)

        if not str(data.get("name", "")).strip():
            errors.append(f"{p}: missing required field 'name'")
        if not str(data.get("subtitle", "")).strip():
            errors.append(f"{p}: missing required field 'subtitle'")
        if not str(data.get("author", "")).strip():
            errors.append(f"{p}: missing required field 'author'")

        lic = str(data.get("license", "")).strip()
        if lic not in ALLOWED_LICENSES:
            errors.append(f"{p}: disallowed or missing license '{lic}'")

        tags = data.get("tags")
        if not isinstance(tags, list) or not tags or not all(isinstance(t, str) and t.strip() for t in tags):
            errors.append(f"{p}: 'tags' must be a non-empty list of strings")

        th = data.get("theme")
        if not isinstance(th, dict):
            errors.append(f"{p}: missing 'theme' object")
            continue

        inner_id = str(th.get("id", "")).strip()
        if inner_id != tid:
            errors.append(f"{p}: theme.id '{inner_id}' must match root id '{tid}'")
        if not isinstance(th.get("is_dark"), bool):
            errors.append(f"{p}: theme.is_dark must be a boolean")
        for key in ("name", "subtitle"):
            if not str(th.get(key, "")).strip():
                errors.append(f"{p}: missing theme.{key}")
        for key in COLOR_KEYS:
            val = str(th.get(key, "")).strip()
            if not HEX_RE.match(val):
                errors.append(f"{p}: invalid hex color for theme.{key}: '{val}' (expected #RRGGBB)")

    return errors, warnings, len(files)


def validate_wallpapers(wallpapers_dir: pathlib.Path) -> tuple[list[str], list[str], int]:
    errors: list[str] = []
    warnings: list[str] = []
    seen_ids: set[str] = set()
    files = sorted(wallpapers_dir.glob("*/manifest.json")) if wallpapers_dir.is_dir() else []

    for p in files:
        folder = p.parent
        try:
            data = json.loads(p.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            errors.append(f"{p}: invalid JSON ({exc})")
            continue

        if not isinstance(data, dict):
            errors.append(f"{p}: root must be a JSON object")
            continue

        wid = str(data.get("id", "")).strip()
        if not wid or not SLUG_RE.match(wid) or len(wid) > 64:
            errors.append(f"{p}: invalid wallpaper id '{wid}' (use lowercase kebab-case, max 64 chars)")
        elif wid != folder.name:
            errors.append(f"{p}: id '{wid}' does not match folder name '{folder.name}'")
        elif wid in seen_ids:
            errors.append(f"{p}: duplicate wallpaper id '{wid}'")
        seen_ids.add(wid)

        for req in ("title", "author", "resolution"):
            if not str(data.get(req, "")).strip():
                errors.append(f"{p}: missing required field '{req}'")

        kind = str(data.get("kind", "")).strip().lower()
        if kind not in {"web", "video"}:
            errors.append(f"{p}: 'kind' must be 'web' or 'video' (got '{kind}')")

        tags = data.get("tags")
        if not isinstance(tags, list) or not tags or not all(isinstance(t, str) and t.strip() for t in tags):
            errors.append(f"{p}: 'tags' must be a non-empty list of strings")

        lic = str(data.get("license", "")).strip()
        if lic not in ALLOWED_LICENSES:
            errors.append(f"{p}: disallowed or missing license '{lic}'")

        accent = str(data.get("preview_accent", "")).strip()
        if accent and not HEX_RE.match(accent):
            errors.append(f"{p}: invalid hex color for preview_accent: '{accent}'")

        size_mb = data.get("size_mb")
        if not isinstance(size_mb, (int, float)) or size_mb <= 0:
            errors.append(f"{p}: 'size_mb' must be a positive number (got '{size_mb}')")

        for url_field in ("author_url", "thumb_url", "preview_url", "download_url"):
            url_val = str(data.get(url_field, "")).strip()
            if url_val and not url_val.startswith("https://"):
                errors.append(f"{p}: '{url_field}' must use https:// (got '{url_val}')")

        dl = str(data.get("download_url", "")).strip()
        sha = str(data.get("sha256", "")).strip()
        if dl and not SHA256_RE.match(sha):
            errors.append(f"{p}: valid 64-char hex 'sha256' is required when 'download_url' is set")

        thumbs = [f for f in folder.iterdir() if f.is_file() and f.stem == "thumb" and f.suffix.lower() in THUMB_EXTS]
        if not thumbs:
            warnings.append(f"{p}: no local thumb.(png|jpg|webp) found in {folder}")
        else:
            for tf in thumbs:
                if tf.stat().st_size > MAX_THUMB_BYTES:
                    warnings.append(f"{tf}: thumbnail is {tf.stat().st_size / (1024*1024):.1f} MB (recommend < 2 MB)")

        gif = folder / "preview.gif"
        if gif.is_file() and gif.stat().st_size > MAX_PREVIEW_GIF_BYTES:
            warnings.append(f"{gif}: preview.gif is {gif.stat().st_size / (1024*1024):.1f} MB (recommend < 2 MB)")

        for child in folder.iterdir():
            if child.is_file() and child.suffix.lower() in FORBIDDEN_EXTENSIONS:
                errors.append(f"{child}: forbidden executable file committed in wallpaper directory")

    return errors, warnings, len(files)


def _is_safe_zip_member(name: str) -> bool:
    norm = name.replace("\\", "/")
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
        return False
    parts = [part for part in norm.split("/") if part not in ("", ".")]
    return ".." not in parts


def check_package_file(path: pathlib.Path, kind: str) -> tuple[list[str], list[str], dict[str, object]]:
    errors: list[str] = []
    warnings: list[str] = []
    info: dict[str, object] = {}

    if not path.is_file():
        return [f"Package file not found: {path}"], warnings, info

    size_bytes = path.stat().st_size
    info["size_bytes"] = size_bytes
    info["size_mb"] = round(size_bytes / (1024 * 1024), 2)

    if size_bytes < 128:
        return [f"Package file is suspiciously small ({size_bytes} bytes)"], warnings, info

    kind = kind.strip().lower()
    if kind == "video":
        if path.suffix.lower() not in {".mp4", ".m4v", ".mov"}:
            errors.append(f"Video wallpaper must be an .mp4 file (got '{path.suffix}')")
        if size_bytes > MAX_VIDEO_BYTES:
            errors.append(
                f"Video wallpaper exceeds {MAX_VIDEO_BYTES // (1024 * 1024)} MB limit ({info['size_mb']} MB)"
            )
        header = path.read_bytes()[:64]
        if b"ftyp" not in header:
            errors.append("File does not appear to be a valid MP4 container (missing 'ftyp' box)")
        return errors, warnings, info

    if kind == "web":
        if size_bytes > MAX_WEB_ZIP_UNPACKED_BYTES:
            errors.append(
                f"ZIP package exceeds {MAX_WEB_ZIP_UNPACKED_BYTES // (1024 * 1024)} MB limit ({info['size_mb']} MB)"
            )
        try:
            with zipfile.ZipFile(path, "r") as zf:
                infos = zf.infolist()
                if not infos:
                    return ["ZIP archive is empty"], warnings, info
                if len(infos) > MAX_ZIP_FILES:
                    errors.append(f"ZIP archive has too many files ({len(infos)} > {MAX_ZIP_FILES})")

                total_unpacked = 0
                has_index = False
                detected_manifests: list[str] = []
                external_refs: set[str] = set()
                top_dirs: set[str] = set()
                root_files: list[str] = []

                for zi in infos:
                    name = zi.filename.replace("\\", "/")
                    if not _is_safe_zip_member(name):
                        errors.append(f"Unsafe path traversal entry inside ZIP: '{zi.filename}'")
                        continue
                    if zi.is_dir():
                        continue
                    parts = [p for p in name.split("/") if p]
                    if len(parts) == 1:
                        root_files.append(parts[0].lower())
                    else:
                        top_dirs.add(parts[0])

                    total_unpacked += zi.file_size
                    if zi.compress_size > 0 and zi.file_size > 1024 * 1024:
                        ratio = zi.file_size / zi.compress_size
                        if ratio > MAX_ZIP_COMPRESSION_RATIO:
                            errors.append(f"Suspicious compression ratio ({ratio:.0f}x) for '{zi.filename}'")

                    ext = pathlib.PurePosixPath(name).suffix.lower()
                    if ext in FORBIDDEN_EXTENSIONS:
                        errors.append(f"Forbidden executable file inside ZIP: '{zi.filename}'")

                    base_lower = parts[-1].lower()
                    if base_lower == "index.html" and len(parts) <= 2:
                        has_index = True
                    if base_lower in {
                        "livelyinfo.json",
                        "livelyproperties.json",
                        "project.json",
                        "sucroseinfo.json",
                        "sucroseproperties.json",
                        "wallpaper.js",
                    } and parts[-1] not in detected_manifests:
                        detected_manifests.append(parts[-1])

                    if ext in {".html", ".htm"} and zi.file_size <= 512 * 1024:
                        try:
                            text = zf.read(zi).decode("utf-8", errors="ignore")
                            for ref in EXTERNAL_REF_RE.findall(text):
                                external_refs.add(ref)
                        except Exception:
                            pass

                if total_unpacked > MAX_WEB_ZIP_UNPACKED_BYTES:
                    errors.append(
                        f"Unpacked ZIP size exceeds {MAX_WEB_ZIP_UNPACKED_BYTES // (1024 * 1024)} MB "
                        f"({total_unpacked / (1024 * 1024):.1f} MB)"
                    )
                if not has_index:
                    errors.append(
                        "Web wallpaper ZIP must contain an 'index.html' at the root (or inside one wrapper folder)"
                    )
                if external_refs:
                    sample = ", ".join(sorted(external_refs)[:3])
                    warnings.append(
                        f"Detected {len(external_refs)} external CDN reference(s) (e.g. {sample}). "
                        "Bundling assets locally ensures offline playback."
                    )

                info["file_count"] = len([z for z in infos if not z.is_dir()])
                info["unpacked_mb"] = round(total_unpacked / (1024 * 1024), 2)
                info["detected_manifests"] = sorted(detected_manifests)
                info["wrapped_in_folder"] = not root_files and len(top_dirs) == 1
        except zipfile.BadZipFile:
            errors.append("Package is not a valid ZIP archive")
        except Exception as exc:
            errors.append(f"Failed inspecting ZIP archive: {exc}")
        return errors, warnings, info

    return [f"Unknown wallpaper kind '{kind}' (expected 'web' or 'video')"], warnings, info


def print_report(errors: Iterable[str], warnings: Iterable[str], summary: str) -> None:
    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    print(summary)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate LivelyDreams Gallery manifests & packages.")
    parser.add_argument("--root", default=".", help="Gallery repository root directory")
    parser.add_argument("--check-package", help="Optional path to a .zip or .mp4 package to validate")
    parser.add_argument("--kind", choices=["web", "video"], default="web", help="Package kind for --check-package")
    args = parser.parse_args()

    if args.check_package:
        errs, warns, info = check_package_file(pathlib.Path(args.check_package), args.kind)
        print_report(errs, warns, f"Package check complete: {json.dumps(info)}")
        return 1 if errs else 0

    root = pathlib.Path(args.root).resolve()
    t_errs, t_warns, t_count = validate_themes(root / "themes")
    w_errs, w_warns, w_count = validate_wallpapers(root / "wallpapers")
    errors = t_errs + w_errs
    warnings = t_warns + w_warns

    summary = f"Validated {w_count} wallpapers and {t_count} themes ({len(errors)} error(s), {len(warnings)} warning(s))."
    print_report(errors, warnings, summary)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

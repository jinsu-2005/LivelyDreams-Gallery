#!/usr/bin/env python3
"""Parse, validate, and publish community Issue Form submissions for LivelyDreams Gallery."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

# Allow importing validate_gallery from the same scripts directory.
SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import validate_gallery as vg  # noqa: E402

REPO_OWNER = os.environ.get("GALLERY_REPO_OWNER", "jinsu-2005")
REPO_NAME = os.environ.get("GALLERY_REPO_NAME", "LivelyDreams-Gallery")
COMMUNITY_RELEASE_TAG = os.environ.get("GALLERY_RELEASE_TAG", "community")
PAGES_BASE_URL = f"https://{REPO_OWNER}.github.io/{REPO_NAME}"
RELEASE_BASE_URL = f"https://github.com/{REPO_OWNER}/{REPO_NAME}/releases/download/{COMMUNITY_RELEASE_TAG}"

SECTION_RE = re.compile(r"^###\s+(.+?)\s*$", re.MULTILINE)
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\((https://[^\s)]+)\)")
HTML_SRC_RE = re.compile(r"""(?:src|href)=["'](https://[^"']+)["']""", re.IGNORECASE)
BARE_URL_RE = re.compile(r"https://[^\s)>\"']+")
CODE_BLOCK_RE = re.compile(r"```(?:json)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)

TRUSTED_GH_TOKEN_HOSTS = {"github.com", "api.github.com"}
USER_AGENT = "LivelyDreams-Gallery-Bot/1.0"
MAX_DOWNLOAD_BYTES = 160 * 1024 * 1024
MAX_IMAGE_DOWNLOAD_BYTES = 10 * 1024 * 1024


def parse_issue_sections(body: str) -> dict[str, str]:
    """Parse GitHub Issue Form markdown into {normalized_heading: value}."""
    matches = list(SECTION_RE.finditer(body or ""))
    sections: dict[str, str] = {}
    for idx, match in enumerate(matches):
        heading = match.group(1).strip().lower()
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(body)
        raw = body[start:end].strip()
        if raw.lower() == "_no response_":
            raw = ""
        sections[heading] = raw
    return sections


def get_section(sections: dict[str, str], *prefixes: str) -> str:
    for prefix in prefixes:
        p = prefix.lower()
        for key, val in sections.items():
            if key == p or key.startswith(p):
                return val.strip()
    return ""


def extract_https_urls(text: str) -> list[str]:
    if not text:
        return []
    found: list[str] = []
    for regex in (MD_LINK_RE, HTML_SRC_RE, BARE_URL_RE):
        for m in regex.findall(text):
            url = m.strip().rstrip(".,;:")
            if url.startswith("https://") and url not in found:
                found.append(url)
    return found


def pick_url(text: str, preferred_exts: tuple[str, ...] = ()) -> str:
    urls = extract_https_urls(text)
    if not urls:
        return ""
    if preferred_exts:
        for u in urls:
            path_lower = urllib.parse.urlparse(u).path.lower()
            if any(path_lower.endswith(ext) for ext in preferred_exts):
                return u
    return urls[0]


def normalize_tags(raw: str) -> list[str]:
    seen: set[str] = set()
    tags: list[str] = []
    for part in re.split(r"[,;\n]+", raw or ""):
        tag = part.strip()
        if tag and tag.lower() not in seen:
            seen.add(tag.lower())
            tags.append(tag)
    return tags


def detect_submission_type(labels: list[str], title: str, sections: dict[str, str]) -> str:
    label_set = {l.lower() for l in labels}
    if "theme" in label_set or title.lower().startswith("[theme]"):
        return "theme"
    if "wallpaper" in label_set or title.lower().startswith("[wallpaper]"):
        return "wallpaper"
    if get_section(sections, "theme json"):
        return "theme"
    return "wallpaper"


def parse_wallpaper_submission(sections: dict[str, str]) -> tuple[dict[str, Any], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    title = get_section(sections, "title")
    raw_slug = get_section(sections, "slug")
    slug = vg.slugify(raw_slug or title)
    kind = get_section(sections, "wallpaper type", "kind", "submission type").lower()
    if "video" in kind:
        kind = "video"
    elif "web" in kind:
        kind = "web"

    author = get_section(sections, "author name") or "Community"
    author_url_raw = get_section(sections, "author profile url")
    author_url = pick_url(author_url_raw) if author_url_raw else ""
    if author_url_raw and not author_url:
        warnings.append(f"Author Profile URL `{author_url_raw}` is not a valid `https://` URL — it will be omitted.")

    tags = normalize_tags(get_section(sections, "tags"))
    license_id = get_section(sections, "license")
    resolution = get_section(sections, "resolution") or ("Responsive Web" if kind == "web" else "1920x1080")
    accent = get_section(sections, "preview accent color", "accent").strip() or "#38BDF8"
    if accent and not accent.startswith("#") and re.match(r"^[0-9A-Fa-f]{6}$", accent):
        accent = f"#{accent}"

    package_raw = get_section(sections, "package upload", "package", "download url")
    package_url = pick_url(package_raw, (".zip", ".mp4", ".m4v", ".mov"))
    thumb_raw = get_section(sections, "thumbnail image", "thumbnail")
    thumb_url = pick_url(thumb_raw, (".png", ".jpg", ".jpeg", ".webp"))
    preview_raw = get_section(sections, "animated hover preview", "preview gif")
    preview_url = pick_url(preview_raw, (".gif",))

    if not title:
        errors.append("Missing **Title**.")
    if not slug or not vg.SLUG_RE.match(slug):
        errors.append("Could not derive a valid lowercase kebab-case **Slug / ID** from Title.")
    if kind not in {"web", "video"}:
        errors.append("Invalid **Wallpaper Type** — select `web` or `video`.")
    if not tags:
        errors.append("Provide at least 1 tag in **Tags** (comma-separated, e.g. `Interactive, Shader`).")
    if license_id not in vg.ALLOWED_LICENSES:
        errors.append(f"License `{license_id}` is not allowed. Choose one of: {', '.join(sorted(vg.ALLOWED_LICENSES))}.")
    if not vg.HEX_RE.match(accent):
        errors.append(f"**Preview Accent Color** `{accent}` must be a `#RRGGBB` hex color (e.g. `#38BDF8`).")
    if not package_url:
        errors.append("Missing **Package Upload or Download URL** (attach `.zip`/`.mp4` or paste an `https://` URL).")
    if not thumb_url:
        errors.append("Missing **Thumbnail Image** (attach a 16:9 PNG/JPG/WebP or paste an `https://` URL).")
    if not preview_url:
        warnings.append("No optional `preview.gif` attached — the card will use the static thumbnail until a GIF is added.")

    data = {
        "id": slug,
        "title": title,
        "author": author,
        "author_url": author_url or f"https://github.com/{REPO_OWNER}/{REPO_NAME}",
        "kind": kind,
        "tags": tags,
        "license": license_id,
        "resolution": resolution,
        "preview_accent": accent.upper(),
        "package_url": package_url,
        "source_thumb_url": thumb_url,
        "source_preview_url": preview_url,
    }
    return data, errors, warnings


def parse_theme_submission(
    sections: dict[str, str],
) -> tuple[dict[str, Any], list[str], list[str], str]:
    """Return (theme_envelope, errors, warnings, attached_json_url)."""
    errors: list[str] = []
    warnings: list[str] = []

    name = get_section(sections, "theme name", "name")
    raw_slug = get_section(sections, "slug")
    slug = vg.slugify(raw_slug or name)
    subtitle = get_section(sections, "subtitle")
    author = get_section(sections, "author name", "author")
    license_id = get_section(sections, "license") or "MIT"
    tags = normalize_tags(get_section(sections, "tags"))
    raw_json_section = get_section(sections, "theme json")

    attached_url = ""
    raw_json_text = ""

    code_match = CODE_BLOCK_RE.search(raw_json_section)
    if code_match:
        raw_json_text = code_match.group(1).strip()
    elif raw_json_section.lstrip().startswith("{"):
        raw_json_text = raw_json_section.strip()
    else:
        attached_url = pick_url(raw_json_section, (".json",))

    parsed_obj: dict[str, Any] | None = None
    if raw_json_text:
        try:
            loaded = json.loads(raw_json_text)
            if isinstance(loaded, dict):
                parsed_obj = loaded
            else:
                errors.append("Theme JSON must be a JSON object.")
        except Exception as exc:
            errors.append(f"Invalid Theme JSON: {exc}")
    elif not attached_url:
        errors.append("Missing **Theme JSON** — paste JSON or attach a `.json` file.")

    envelope = build_theme_envelope(parsed_obj, name, slug, subtitle, author, license_id, tags) if parsed_obj else {}
    if parsed_obj:
        v_errs = validate_theme_object(envelope)
        errors.extend(v_errs)

    if not name and not envelope.get("name"):
        errors.append("Missing **Theme Name**.")
    if not subtitle and not envelope.get("subtitle"):
        errors.append("Missing **Subtitle**.")
    if not author and not envelope.get("author"):
        errors.append("Missing **Author Name**.")
    if license_id not in vg.ALLOWED_LICENSES:
        errors.append(f"License `{license_id}` is not allowed.")
    if not tags and not envelope.get("tags"):
        errors.append("Provide at least 1 tag in **Tags** (e.g. `Dark, Pastel`).")

    return envelope, errors, warnings, attached_url


def build_theme_envelope(
    obj: dict[str, Any],
    name: str,
    slug: str,
    subtitle: str,
    author: str,
    license_id: str,
    tags: list[str],
) -> dict[str, Any]:
    inner = obj.get("theme") if isinstance(obj.get("theme"), dict) else obj
    final_name = name or str(obj.get("name") or inner.get("name") or "").strip()
    final_slug = slug or vg.slugify(str(obj.get("id") or inner.get("id") or final_name))
    final_subtitle = subtitle or str(obj.get("subtitle") or inner.get("subtitle") or "").strip()
    final_author = author or str(obj.get("author") or inner.get("author") or "Community").strip()
    final_license = license_id or str(obj.get("license") or "MIT").strip()
    final_tags = tags or (obj.get("tags") if isinstance(obj.get("tags"), list) else ["Dark"])

    normalized_theme: dict[str, Any] = {
        "id": final_slug,
        "name": final_name,
        "subtitle": final_subtitle,
        "author": final_author,
        "is_dark": bool(inner.get("is_dark", True)),
        "is_system_default": False,
        "is_custom": True,
    }
    for key in vg.COLOR_KEYS:
        val = str(inner.get(key, "")).strip()
        normalized_theme[key] = val.upper() if vg.HEX_RE.match(val) else val

    return {
        "id": final_slug,
        "name": final_name,
        "subtitle": final_subtitle,
        "author": final_author,
        "license": final_license,
        "tags": final_tags,
        "theme": normalized_theme,
    }


def validate_theme_object(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    tid = str(data.get("id", "")).strip()
    if not tid or not vg.SLUG_RE.match(tid) or len(tid) > 48:
        errors.append(f"Invalid theme id `{tid}` (use lowercase kebab-case, max 48 chars).")
    if tid in vg.BUILTIN_THEME_IDS:
        errors.append(f"Theme id `{tid}` conflicts with a built-in LivelyDreams theme.")
    th = data.get("theme", {})
    for key in vg.COLOR_KEYS:
        val = str(th.get(key, "")).strip()
        if not vg.HEX_RE.match(val):
            errors.append(f"Invalid hex color for `theme.{key}`: `{val}` (expected `#RRGGBB`).")
    return errors


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://"):
            raise urllib.error.URLError(f"Refusing non-HTTPS redirect to {newurl}")
        new_req = super().redirect_request(req, fp, code, msg, headers, newurl)
        # Strip Authorization header if redirecting off trusted GitHub hosts.
        new_host = (urllib.parse.urlparse(newurl).hostname or "").lower()
        if new_req and new_host not in TRUSTED_GH_TOKEN_HOSTS:
            new_req.remove_header("Authorization")
        return new_req


def download_file(url: str, dst: pathlib.Path, max_bytes: int = MAX_DOWNLOAD_BYTES) -> tuple[int, str, str]:
    """Download an HTTPS URL safely. Returns (size_bytes, sha256_hex, content_type)."""
    if not url.startswith("https://"):
        raise ValueError(f"Only https:// URLs are allowed (got {url})")

    headers = {"User-Agent": USER_AGENT}
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    gh_token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if gh_token and host in TRUSTED_GH_TOKEN_HOSTS:
        headers["Authorization"] = f"Bearer {gh_token}"

    opener = urllib.request.build_opener(_SafeRedirectHandler)
    req = urllib.request.Request(url, headers=headers)
    hasher = hashlib.sha256()
    total = 0

    with opener.open(req, timeout=120) as resp:
        ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        cl_header = resp.headers.get("Content-Length")
        if cl_header and cl_header.isdigit() and int(cl_header) > max_bytes:
            raise ValueError(f"Remote file exceeds {max_bytes // (1024 * 1024)} MB limit.")

        with dst.open("wb") as fh:
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise ValueError(f"Remote file exceeded {max_bytes // (1024 * 1024)} MB limit while downloading.")
                fh.write(chunk)
                hasher.update(chunk)

    return total, hasher.hexdigest(), ctype


def detect_image_ext(path: pathlib.Path, ctype: str, source_url: str) -> str:
    head = path.read_bytes()[:16]
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if head.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if head.startswith(b"RIFF") and head[8:12] == b"WEBP":
        return ".webp"
    if head.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    url_ext = pathlib.PurePosixPath(urllib.parse.urlparse(source_url).path).suffix.lower()
    if url_ext in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
        return ".jpg" if url_ext == ".jpeg" else url_ext
    if "png" in ctype:
        return ".png"
    if "jpeg" in ctype or "jpg" in ctype:
        return ".jpg"
    if "webp" in ctype:
        return ".webp"
    return ""


def save_thumbnail(src: pathlib.Path, dst_dir: pathlib.Path, detected_ext: str) -> str:
    """Save thumbnail as thumb.png (preferred via Pillow) or original image ext."""
    if detected_ext == ".png":
        target = dst_dir / "thumb.png"
        target.write_bytes(src.read_bytes())
        return "thumb.png"
    try:
        from PIL import Image  # type: ignore

        with Image.open(src) as img:
            target = dst_dir / "thumb.png"
            img.convert("RGB").save(target, format="PNG", optimize=True)
            return "thumb.png"
    except Exception:
        ext = detected_ext if detected_ext in {".jpg", ".webp"} else ".png"
        name = f"thumb{ext}"
        (dst_dir / name).write_bytes(src.read_bytes())
        return name


def render_check_comment(
    sub_type: str,
    summary_rows: list[tuple[str, str]],
    errors: list[str],
    warnings: list[str],
) -> str:
    marker = "<!-- livelydreams-submission-check -->"
    status_line = (
        "✅ **Ready for maintainer review!**"
        if not errors
        else "⚠️ **Action needed before this submission can be approved.**"
    )
    lines = [
        marker,
        f"### Automated {sub_type.title()} Submission Check",
        "",
        status_line,
        "",
    ]
    if summary_rows:
        lines.append("| Field | Parsed Value |")
        lines.append("| --- | --- |")
        for k, v in summary_rows:
            safe_v = str(v).replace("|", "\\|").replace("\n", " ")
            lines.append(f"| **{k}** | {safe_v} |")
        lines.append("")

    if errors:
        lines.append("#### Errors to fix")
        for e in errors:
            lines.append(f"- ❌ {e}")
        lines.append("")
        lines.append("_Edit this issue to fix the items above — this check will re-run automatically._")
        lines.append("")

    if warnings:
        lines.append("#### Notes")
        for w in warnings:
            lines.append(f"- 💡 {w}")
        lines.append("")

    if not errors:
        lines.append(
            "Next step: A maintainer will review the files & license and add the **`approved`** label to publish this live automatically."
        )
    return "\n".join(lines)


def write_output(name: str, value: str) -> None:
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as fh:
            delimiter = "EOF_LD_OUT"
            fh.write(f"{name}<<{delimiter}\n{value}\n{delimiter}\n")


def run_check(event_path: pathlib.Path, comment_out: pathlib.Path | None) -> int:
    event = json.loads(event_path.read_text(encoding="utf-8"))
    issue = event.get("issue", {})
    title = str(issue.get("title", ""))
    body = str(issue.get("body", ""))
    labels = [str(l.get("name", "")) for l in issue.get("labels", [])]
    sections = parse_issue_sections(body)
    sub_type = detect_submission_type(labels, title, sections)

    root = pathlib.Path(".").resolve()
    if sub_type == "theme":
        envelope, errors, warnings, attached_url = parse_theme_submission(sections)
        if attached_url and not envelope:
            try:
                with tempfile.TemporaryDirectory() as td:
                    tmp_json = pathlib.Path(td) / "theme.json"
                    download_file(attached_url, tmp_json, max_bytes=2 * 1024 * 1024)
                    obj = json.loads(tmp_json.read_text(encoding="utf-8-sig"))
                    if isinstance(obj, dict):
                        envelope = build_theme_envelope(
                            obj,
                            get_section(sections, "theme name", "name"),
                            vg.slugify(get_section(sections, "slug") or get_section(sections, "theme name", "name")),
                            get_section(sections, "subtitle"),
                            get_section(sections, "author name", "author"),
                            get_section(sections, "license") or "MIT",
                            normalize_tags(get_section(sections, "tags")),
                        )
                        errors = [e for e in errors if not e.startswith("Missing **Theme JSON**")]
                        errors.extend(validate_theme_object(envelope))
            except Exception as exc:
                errors.append(f"Could not download/parse attached theme JSON: {exc}")

        if envelope.get("id") and (root / "themes" / f"{envelope['id']}.json").exists():
            warnings.append(f"A theme with id `{envelope['id']}` already exists — approving will update it.")
        rows = [
            ("Name", envelope.get("name", get_section(sections, "theme name", "name") or "—")),
            ("ID / Slug", f"`{envelope.get('id', '—')}`"),
            ("Subtitle", envelope.get("subtitle", "—")),
            ("Author", envelope.get("author", "—")),
            ("License", envelope.get("license", "—")),
            ("Mode", "Dark" if envelope.get("theme", {}).get("is_dark", True) else "Light"),
            ("Accent", f"`{envelope.get('theme', {}).get('default_accent', '—')}`"),
        ]
    else:
        data, errors, warnings = parse_wallpaper_submission(sections)
        if data["id"] and (root / "wallpapers" / data["id"] / "manifest.json").exists():
            warnings.append(f"A wallpaper with id `{data['id']}` already exists — approving will overwrite its manifest.")
        rows = [
            ("Title", data["title"] or "—"),
            ("ID / Slug", f"`{data['id'] or '—'}`"),
            ("Type", f"`{data['kind'] or '—'}`"),
            ("Author", data["author"]),
            ("Tags", ", ".join(data["tags"]) or "—"),
            ("License", f"`{data['license'] or '—'}`"),
            ("Resolution", data["resolution"]),
            ("Accent", f"`{data['preview_accent']}`"),
            ("Package", "Attached / URL found" if data["package_url"] else "Missing"),
            ("Thumbnail", "Attached / URL found" if data["source_thumb_url"] else "Missing"),
            ("Hover GIF", "Attached / URL found" if data["source_preview_url"] else "None (optional)"),
        ]

    comment = render_check_comment(sub_type, rows, errors, warnings)
    if comment_out:
        comment_out.write_text(comment, encoding="utf-8")
    else:
        print(comment)

    write_output("has_errors", "true" if errors else "false")
    write_output("submission_type", sub_type)
    return 0


def run_publish(event_path: pathlib.Path, out_dir: pathlib.Path) -> int:
    event = json.loads(event_path.read_text(encoding="utf-8"))
    issue = event.get("issue", {})
    title = str(issue.get("title", ""))
    body = str(issue.get("body", ""))
    labels = [str(l.get("name", "")) for l in issue.get("labels", [])]
    sections = parse_issue_sections(body)
    sub_type = detect_submission_type(labels, title, sections)

    root = pathlib.Path(".").resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if sub_type == "theme":
        envelope, errors, warnings, attached_url = parse_theme_submission(sections)
        if attached_url and not envelope:
            tmp_json = out_dir / "theme_src.json"
            download_file(attached_url, tmp_json, max_bytes=2 * 1024 * 1024)
            obj = json.loads(tmp_json.read_text(encoding="utf-8-sig"))
            envelope = build_theme_envelope(
                obj,
                get_section(sections, "theme name", "name"),
                vg.slugify(get_section(sections, "slug") or get_section(sections, "theme name", "name")),
                get_section(sections, "subtitle"),
                get_section(sections, "author name", "author"),
                get_section(sections, "license") or "MIT",
                normalize_tags(get_section(sections, "tags")),
            )
            errors = [e for e in errors if not e.startswith("Missing **Theme JSON**")]
            errors.extend(validate_theme_object(envelope))

        if errors:
            raise SystemExit("Theme validation failed:\n- " + "\n- ".join(errors))

        slug = envelope["id"]
        themes_dir = root / "themes"
        themes_dir.mkdir(parents=True, exist_ok=True)
        dest = themes_dir / f"{slug}.json"
        dest.write_text(json.dumps(envelope, indent=2) + "\n", encoding="utf-8")

        t_errs, _, _ = vg.validate_themes(themes_dir)
        if t_errs:
            raise SystemExit("Repository theme validation failed:\n- " + "\n- ".join(t_errs))

        result = {
            "submission_type": "theme",
            "slug": slug,
            "title": envelope["name"],
            "commit_path": f"themes/{slug}.json",
            "package_asset": "",
            "download_url": "",
            "thumb_url": "",
            "preview_url": "",
            "sha256": "",
            "size_mb": 0,
            "warnings": warnings,
        }
        (out_dir / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        write_output("result_json", json.dumps(result))
        return 0

    # Wallpaper publish
    data, errors, warnings = parse_wallpaper_submission(sections)
    if errors:
        raise SystemExit("Wallpaper submission validation failed:\n- " + "\n- ".join(errors))

    slug = data["id"]
    kind = data["kind"]
    ext = ".zip" if kind == "web" else ".mp4"
    asset_name = f"{slug}{ext}"
    pkg_path = out_dir / asset_name

    print(f"Downloading package from {data['package_url']} ...")
    size_bytes, sha256_hex, _ = download_file(data["package_url"], pkg_path, max_bytes=MAX_DOWNLOAD_BYTES)
    pkg_errs, pkg_warns, _ = vg.check_package_file(pkg_path, kind)
    warnings.extend(pkg_warns)
    if pkg_errs:
        raise SystemExit("Uploaded package failed safety/format checks:\n- " + "\n- ".join(pkg_errs))

    size_mb = round(max(size_bytes / (1024 * 1024), 0.01), 2)

    wp_dir = root / "wallpapers" / slug
    wp_dir.mkdir(parents=True, exist_ok=True)

    thumb_tmp = out_dir / "thumb_src"
    print(f"Downloading thumbnail from {data['source_thumb_url']} ...")
    _, _, thumb_ctype = download_file(data["source_thumb_url"], thumb_tmp, max_bytes=MAX_IMAGE_DOWNLOAD_BYTES)
    thumb_ext = detect_image_ext(thumb_tmp, thumb_ctype, data["source_thumb_url"])
    if thumb_ext not in {".png", ".jpg", ".webp"}:
        raise SystemExit(f"Thumbnail must be PNG, JPG, or WebP (detected '{thumb_ext or thumb_ctype}').")
    thumb_filename = save_thumbnail(thumb_tmp, wp_dir, thumb_ext)

    preview_url_out = ""
    if data["source_preview_url"]:
        gif_tmp = out_dir / "preview_src.gif"
        print(f"Downloading preview.gif from {data['source_preview_url']} ...")
        _, _, gif_ctype = download_file(data["source_preview_url"], gif_tmp, max_bytes=vg.MAX_PREVIEW_GIF_BYTES)
        if detect_image_ext(gif_tmp, gif_ctype, data["source_preview_url"]) == ".gif":
            (wp_dir / "preview.gif").write_bytes(gif_tmp.read_bytes())
            preview_url_out = f"{PAGES_BASE_URL}/wallpapers/{slug}/preview.gif"
        else:
            warnings.append("Attached preview file was not a valid GIF — skipped.")

    manifest = {
        "id": slug,
        "title": data["title"],
        "author": data["author"],
        "author_url": data["author_url"],
        "kind": kind,
        "tags": data["tags"],
        "license": data["license"],
        "size_mb": size_mb,
        "resolution": data["resolution"],
        "thumb_url": f"{PAGES_BASE_URL}/wallpapers/{slug}/{thumb_filename}",
        "preview_url": preview_url_out,
        "download_url": f"{RELEASE_BASE_URL}/{asset_name}",
        "sha256": sha256_hex,
        "preview_accent": data["preview_accent"],
        "bundled_source_hint": data["title"],
    }
    (wp_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    w_errs, _, _ = vg.validate_wallpapers(root / "wallpapers")
    if w_errs:
        raise SystemExit("Repository wallpaper validation failed:\n- " + "\n- ".join(w_errs))

    result = {
        "submission_type": "wallpaper",
        "slug": slug,
        "title": data["title"],
        "commit_path": f"wallpapers/{slug}",
        "package_asset": str(pkg_path),
        "asset_name": asset_name,
        "download_url": manifest["download_url"],
        "thumb_url": manifest["thumb_url"],
        "preview_url": preview_url_out,
        "sha256": sha256_hex,
        "size_mb": size_mb,
        "warnings": warnings,
    }
    (out_dir / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    write_output("result_json", json.dumps(result))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Check or publish a LivelyDreams Gallery issue submission.")
    parser.add_argument("--mode", choices=["check", "publish"], required=True)
    parser.add_argument("--event", required=True, help="Path to GitHub Actions event JSON file")
    parser.add_argument("--comment-out", help="Path to write Markdown bot comment (check mode)")
    parser.add_argument("--work-dir", default="/tmp/ld-submission", help="Working dir for downloaded assets (publish mode)")
    args = parser.parse_args()

    event_path = pathlib.Path(args.event)
    if args.mode == "check":
        return run_check(event_path, pathlib.Path(args.comment_out) if args.comment_out else None)
    return run_publish(event_path, pathlib.Path(args.work_dir))


if __name__ == "__main__":
    sys.exit(main())

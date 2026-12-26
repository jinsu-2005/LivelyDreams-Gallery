# Contributing to LivelyDreams Gallery

Thank you for sharing your wallpapers and themes with the **[LivelyDreams](https://github.com/jinsu-2005/LivelyDreams)** community!

There are two ways to contribute:
1. **[Easy Upload via GitHub Issue Form](#1-easy-upload-via-issue-form-no-git-needed)** — best for creators and new users.
2. **[Pull Request via Git](#2-pull-request-workflow-developers)** — best for developers and batch updates.

---

## 1. Easy Upload via Issue Form (No Git Needed)

### Submitting a Wallpaper (`.zip` or `.mp4`)

1. Click **[Submit a Wallpaper](https://github.com/jinsu-2005/LivelyDreams-Gallery/issues/new?template=submit-wallpaper.yml)**.
2. Fill out:
   - **Title** — clear display name (e.g. `Neon Mist`).
   - **Slug / ID** *(optional)* — lowercase kebab-case folder name (auto-generated from Title if blank).
   - **Wallpaper Type** — `web` (`.zip`) or `video` (`.mp4`).
   - **Author Name** and optional **Author Profile URL**.
   - **Tags** — 2–5 comma-separated tags so filters work (recommended: `Audio Reactive`, `Interactive`, `Shader`, `WebGL`, `Clock`, `Minimal`, `Rain`, `Space`, `Ocean`, `Nature`, `Fluid`, `Neon`, `Synthwave`, `Calm`, `Ambient`, `Anime`, `3D`).
   - **License** — choose the exact license covering your submission.
   - **Resolution** — `Responsive Web` for HTML/WebGL packs, or `1920x1080` / `2560x1440` / `3840x2160` for video loops.
   - **Preview Accent Color** — hex color like `#38BDF8` for the card badge/accent.
   - **Package Upload / URL** — drag-and-drop your `.zip` or `.mp4` directly into the text box (GitHub supports attachments up to **25 MB**), or paste a direct `https://` link (e.g. a GitHub Release asset URL) for larger files.
   - **Thumbnail Image** — drag-and-drop a `16:9` PNG/JPG/WebP screenshot (`1280×720` or `640×360` recommended).
   - **Animated Hover Preview** *(optional)* — drag-and-drop a short looping `preview.gif` (3–5 seconds, under 2 MB recommended).
3. Tick the copyright & safety checkboxes and submit the issue.
4. Wait ~15 seconds for the automated **submission check bot** to reply:
   - If anything is missing, edit your issue and the bot re-checks automatically.
   - Once a maintainer reviews and applies the `approved` label, GitHub Actions uploads your package to the `community` release, computes its `sha256`, commits the manifest & previews, deploys GitHub Pages, and closes the issue with your live links!

### Submitting an App Theme (`.json`)

1. Click **[Submit a Theme](https://github.com/jinsu-2005/LivelyDreams-Gallery/issues/new?template=submit-theme.yml)**.
2. Paste your theme JSON (inside a ` ```json ` block) or attach your `.json` file.
3. The bot validates all 11 `#RRGGBB` color tokens immediately. After maintainer approval (`approved` label), it publishes automatically into `themes.json`.

---

## 2. Pull Request Workflow (Developers)

1. Fork this repository and create a branch (e.g. `add-neon-mist`).
2. Add your files:
   - **Wallpaper:** `wallpapers/<slug>/manifest.json`, `thumb.png`, and optional `preview.gif`. Upload the `.zip`/`.mp4` to your own public HTTPS release URL (or request a maintainer to mirror it into the `community` release).
   - **Theme:** `themes/<slug>.json`.
3. Validate locally (Python 3.10+, standard library only):
   ```bash
   python scripts/validate_gallery.py
   ```
   To also verify a wallpaper package archive locally:
   ```bash
   python scripts/validate_gallery.py --check-package path/to/my-wallpaper.zip --kind web
   ```
4. Open a Pull Request. The `Validate Gallery PR` workflow runs automatically.

---

## Package & Quality Guidelines

### Web Wallpapers (`.zip`)
- Must contain an `index.html` at the root (or inside a single top-level wrapper folder).
- **Zero executables:** `.exe`, `.dll`, `.bat`, `.cmd`, `.ps1`, `.vbs`, `.scr`, `.msi`, `.hta`, `.jar`, etc. are automatically rejected.
- **Offline-friendly:** Bundle JS, CSS, shaders, fonts, images, and audio locally. Avoid external CDNs and never include tracking/analytics scripts.
- **Max unpacked size:** 250 MB.
- Optional manifests supported natively by LivelyDreams:
  - `LivelyInfo.json` + `LivelyProperties.json`
  - `project.json` (Wallpaper Engine Web)
  - `SucroseInfo.json` + `SucroseProperties.json`
  - `wallpaper.js` (DesktopHut WebGL)

### Video Wallpapers (`.mp4`)
- Valid MP4 container (H.264 recommended for broadest DXVA hardware decode support).
- Smooth loop, no watermarks, no audio blaring by default.
- Target ≤ 50 MB for fast downloads (hard limit: 150 MB).

### Thumbnail & Preview Assets
- `thumb.png` (or `.jpg`/`.webp`): 16:9 aspect ratio, crisp representative frame, under 2 MB.
- `preview.gif` *(optional)*: 3–5 seconds seamless loop, 384–480px wide, under 2 MB so hover previews stay instant.

---

## Manifest Schemas

### Wallpaper (`wallpapers/<slug>/manifest.json`)

```json
{
  "id": "neon-mist",
  "title": "Neon Mist",
  "author": "Your Name",
  "author_url": "https://github.com/your-name",
  "kind": "web",
  "tags": ["Interactive", "Shader", "Neon"],
  "license": "CC0-1.0",
  "size_mb": 1.25,
  "resolution": "Responsive Web",
  "thumb_url": "https://jinsu-2005.github.io/LivelyDreams-Gallery/wallpapers/neon-mist/thumb.png",
  "preview_url": "https://jinsu-2005.github.io/LivelyDreams-Gallery/wallpapers/neon-mist/preview.gif",
  "download_url": "https://github.com/jinsu-2005/LivelyDreams-Gallery/releases/download/community/neon-mist.zip",
  "sha256": "<64-char lowercase hex sha256>",
  "preview_accent": "#38BDF8",
  "bundled_source_hint": "Neon Mist"
}
```

### App Theme (`themes/<slug>.json`)

```json
{
  "id": "nordic-dusk",
  "name": "Nordic Dusk",
  "subtitle": "Muted Slate Dark",
  "author": "Your Name",
  "license": "MIT",
  "tags": ["Dark", "Slate"],
  "theme": {
    "id": "nordic-dusk",
    "name": "Nordic Dusk",
    "subtitle": "Muted Slate Dark",
    "author": "Your Name",
    "is_dark": true,
    "is_system_default": false,
    "is_custom": true,
    "default_accent": "#7DD3FC",
    "bg_canvas": "#141820",
    "bg_rail": "#10141B",
    "bg_surface": "#1B212C",
    "bg_elevated": "#232A38",
    "bg_hover": "#2B3445",
    "bg_popover": "#181D27",
    "bg_modal": "#141820",
    "text_primary": "#E2E8F0",
    "text_secondary": "#94A3B8",
    "text_muted": "#64748B"
  }
}
```

*Reserved built-in theme IDs (cannot be overridden):* `true-dark`, `clean-light`, `midnight-blue`, `oled-black`, `nord-frost`, `synthwave-neon`, `emerald-slate`.

---

## Review Labels

| Label | Meaning |
| --- | --- |
| `submission` | New community submission awaiting check/review |
| `wallpaper` / `theme` | Submission category |
| `needs-info` | Missing attachment, invalid field, or requested fix |
| `approved` | Maintainer approved — triggers automatic release & publish |
| `published` | Live on GitHub Pages and inside LivelyDreams Discover |
| `rejected` | Did not meet safety, quality, or licensing requirements |

---

## Content & Licensing Rules

- Allowed licenses: `CC0-1.0`, `MIT`, `CC-BY-4.0`, `CC-BY-SA-4.0`, `CC-BY-NC-4.0`, `CC-BY-NC-SA-4.0`, `CC-BY-NC-SA-3.0`, `GPL-3.0`, `GPL-3.0-only`, `Apache-2.0`, `BSD-3-Clause`, `Community`.
- Preferred licenses for new submissions: **`CC0-1.0`**, **`MIT`**, or **`CC-BY-4.0`**.
- Do not submit malware, obfuscated scripts, remote miners, tracking pixels, NSFW/explicit media, or stolen paid packs.
- Always credit original authors when submitting ports or adaptations with permission.

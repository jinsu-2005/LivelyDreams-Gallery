<div align="center">
  <h1>LivelyDreams Gallery</h1>
  <p><strong>Official community wallpaper &amp; app theme catalog for <a href="https://github.com/jinsu-2005/LivelyDreams">LivelyDreams</a>.</strong></p>
  <p>Free, open, SHA-256 verified live wallpapers and themes synced straight into the app's <strong>Discover</strong> tab.</p>

  <p>
    <a href="https://apps.microsoft.com/detail/9NJH2DT493S4"><img src="https://img.shields.io/badge/Microsoft%20Store-Available%20Now-0078d4?style=flat-square&logo=microsoftstore&logoColor=white" alt="Get LivelyDreams on Microsoft Store" /></a>
    <a href="https://jinsu-2005.github.io/LivelyDreams-Gallery/"><img src="https://img.shields.io/badge/browse-live%20gallery-34D399?style=flat-square" alt="Browse Live Gallery" /></a>
    <a href="https://github.com/jinsu-2005/LivelyDreams-Gallery/issues/new/choose"><img src="https://img.shields.io/badge/submit-wallpaper%20%2F%20theme-38BDF8?style=flat-square" alt="Submit Wallpaper or Theme" /></a>
    <a href="https://github.com/jinsu-2005/LivelyDreams-Gallery/actions/workflows/build-catalog.yml"><img src="https://github.com/jinsu-2005/LivelyDreams-Gallery/actions/workflows/build-catalog.yml/badge.svg" alt="Build Catalog" /></a>
    <a href="https://github.com/jinsu-2005/LivelyDreams"><img src="https://img.shields.io/badge/app-LivelyDreams-1C1C1C?style=flat-square" alt="LivelyDreams App" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/repo%20license-MIT-blue?style=flat-square" alt="MIT License" /></a>
  </p>

  <p>
    <a href="https://apps.microsoft.com/detail/9NJH2DT493S4"><strong>Get LivelyDreams (Microsoft Store)</strong></a> ·
    <a href="https://jinsu-2005.github.io/LivelyDreams-Gallery/"><strong>Browse Web Gallery</strong></a> ·
    <a href="https://github.com/jinsu-2005/LivelyDreams-Gallery/issues/new?template=submit-wallpaper.yml"><strong>Submit a Wallpaper</strong></a> ·
    <a href="https://github.com/jinsu-2005/LivelyDreams-Gallery/issues/new?template=submit-theme.yml"><strong>Submit a Theme</strong></a> ·
    <a href="CONTRIBUTING.md"><strong>Contribution Guide</strong></a> ·
    <a href="https://github.com/jinsu-2005/LivelyDreams-Gallery/discussions"><strong>Discussions</strong></a>
  </p>
</div>

---

## How It Works

Every wallpaper and theme in this repository is compiled automatically by GitHub Actions into static JSON feeds hosted on GitHub Pages — zero backend servers, zero tracking, zero ads:

- **Wallpapers Catalog:** [`catalog.json`](https://jinsu-2005.github.io/LivelyDreams-Gallery/catalog.json) (18+ live wallpapers, hover `preview.gif` clips, and SHA-256 checksums)
- **App Themes Catalog:** [`themes.json`](https://jinsu-2005.github.io/LivelyDreams-Gallery/themes.json) (6+ installable Windows 11 Studio color palettes)
- **Live Web Browser:** [jinsu-2005.github.io/LivelyDreams-Gallery](https://jinsu-2005.github.io/LivelyDreams-Gallery/)
- **Heavy Packages:** Stored in **GitHub Releases** (`v1.0.0` for launch packs and `community` for new user uploads) rather than bloating `.git` history.

Inside **LivelyDreams**, open the **Discover** tab to browse, preview on hover, and install with one click — every download is verified against its manifest `sha256` before import.

---

## Contribute a Wallpaper or Theme

You can contribute in **two ways** — no Git experience is required for the recommended upload flow.

### Option 1: Easy Upload via Issue Form (Recommended for New Users)

1. Open the **[Submission Chooser](https://github.com/jinsu-2005/LivelyDreams-Gallery/issues/new/choose)**.
2. Choose **[Submit a Wallpaper](https://github.com/jinsu-2005/LivelyDreams-Gallery/issues/new?template=submit-wallpaper.yml)** (`.zip` web pack or `.mp4` video loop) or **[Submit a Theme](https://github.com/jinsu-2005/LivelyDreams-Gallery/issues/new?template=submit-theme.yml)** (`.json`).
3. Fill in the title, author, tags, license, and attach your package + `16:9` thumbnail (and optional animated `preview.gif`).
   - *Tip:* GitHub Issues accept direct drag-and-drop uploads up to **25 MB** per file. For larger 4K `.mp4` loops, paste a direct `https://` download link (for example, from your own GitHub Release).
4. Our **submission check bot** automatically validates your form and replies with a checklist.
5. Once a maintainer reviews and adds the `approved` label, **GitHub Actions automatically**:
   - Scans the package for safety (zip-slip protection, no executables)
   - Computes the exact `sha256` checksum and file size
   - Uploads the package to the [`community` GitHub Release](https://github.com/jinsu-2005/LivelyDreams-Gallery/releases)
   - Commits `wallpapers/<slug>/` (or `themes/<slug>.json`) and rebuilds GitHub Pages
   - Replies on your issue with the live links and marks it `published`!

### Option 2: Pull Request (Developers & Git Users)

See **[`CONTRIBUTING.md`](CONTRIBUTING.md)** for full manifest schemas, packaging rules, and local validation:

```bash
python scripts/validate_gallery.py
```

---

## Supported Wallpaper Formats

| Type | Requirements | Notes |
| --- | --- | --- |
| **Web Wallpaper (`.zip`)** | Must contain `index.html` (offline-safe assets, no tracking) | Supports **Lively**, **Wallpaper Engine (Web)**, **Sucrose**, **DesktopHut**, and plain HTML5/WebGL/Canvas |
| **Video Wallpaper (`.mp4`)** | H.264/HEVC MP4, seamless loop, 1080p–4K, ≤ 150 MB | Direct DXVA hardware decoding inside LivelyDreams |
| **App Theme (`.json`)** | Valid `ThemeDefinition` JSON with 11 `#RRGGBB` colors | Instant hot-swap inside LivelyDreams Studio |

For universal creator schemas (`LivelyInfo.json`, `LivelyProperties.json`, `project.json`, `SucroseInfo.json`, `window.livelyAudioListener`, etc.), read the [Universal Web Wallpaper Compatibility Guide](https://github.com/jinsu-2005/LivelyDreams/blob/main/docs/WEB_WALLPAPER_COMPATIBILITY.md).

---

## Current App Themes

| Theme | Mode | Accent | License |
| --- | --- | --- | --- |
| **Catppuccin Mocha** | Dark | `#CBA6F7` | MIT |
| **Cyber Amber** | Dark | `#F59E0B` | GPL-3.0 |
| **Gruvbox Charcoal** | Dark | `#FABD2F` | MIT |
| **Rose Pine** | Dark | `#EBBCBA` | MIT |
| **Solarized Dawn** | Light | `#268BD2` | MIT |
| **Tokyo Night** | Dark | `#7AA2F7` | MIT |

Browse all wallpapers with live hover previews on the **[Live Web Gallery](https://jinsu-2005.github.io/LivelyDreams-Gallery/)**.

---

## Repository Layout

```text
LivelyDreams-Gallery/
├── site/
│   └── index.html                  # Public searchable web gallery UI
├── themes/
│   └── <slug>.json                 # Installable Studio app themes
├── wallpapers/
│   └── <slug>/
│       ├── manifest.json           # Metadata, URLs, tags, license & SHA-256
│       ├── thumb.png               # 16:9 card thumbnail
│       └── preview.gif             # Optional animated hover preview
├── scripts/
│   ├── validate_gallery.py         # Manifest, theme, zip & mp4 validator
│   └── process_submission.py       # Automated Issue Form checker & publisher
└── .github/
    ├── ISSUE_TEMPLATE/
    │   ├── config.yml              # Chooser links
    │   ├── submit-wallpaper.yml    # No-Git wallpaper upload form
    │   ├── submit-theme.yml        # No-Git theme upload form
    │   └── report-wallpaper.yml    # Broken pack / takedown report form
    ├── PULL_REQUEST_TEMPLATE.md
    └── workflows/
        ├── build-catalog.yml       # Compiles catalog.json, themes.json & deploys Pages
        ├── validate-pr.yml         # Validates PRs & pushes
        ├── submission-check.yml    # Instant bot check on new submission issues
        └── publish-submission.yml  # Auto-publishes when maintainer adds `approved`
```

---

## Licensing & Takedowns

- Repository scripts, workflows, site, and documentation are licensed under the **[MIT License](LICENSE)**.
- Individual community **wallpapers** and **themes** retain the license stated in their `manifest.json` / `.json` file (e.g. `CC0-1.0`, `MIT`, `CC-BY-4.0`, `CC-BY-NC-SA-3.0`, `GPL-3.0`). All credit goes to the original creators.
- Found a broken package, attribution error, or copyright concern? Open a **[Report / Takedown Issue](https://github.com/jinsu-2005/LivelyDreams-Gallery/issues/new?template=report-wallpaper.yml)** and see [`SECURITY.md`](SECURITY.md).

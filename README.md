# LivelyDreams Gallery

Official community catalog for **[LivelyDreams](https://github.com/jinsu-2005/LivelyDreams)** — zero-cost, GitHub-hosted **App Themes** and **Live Wallpapers** served statically via GitHub Pages.

## Why a Separate Repository?
- Keeps the main `LivelyDreams` app repository tiny and pure `GPL-3.0`.
- Isolates community media licensing (`CC0-1.0`, `MIT`, `CC-BY-4.0`) from app source code.
- Lets artists submit wallpapers using a simple GitHub Issue Form — no coding or Git required.
- Stores heavy `.mp4` / `.zip` files in **GitHub Releases** (up to 2 GB per file) rather than bloating `.git` history.

## Directory Structure
```text
LivelyDreams-Gallery/
├── themes/
│   ├── catppuccin-mocha.json
│   ├── tokyo-night.json
│   ├── rose-pine.json
│   ├── gruvbox-charcoal.json
│   ├── solarized-dawn.json
│   └── cyber-amber.json
├── wallpapers/
│   └── <slug>/
│       └── manifest.json
└── .github/
    ├── ISSUE_TEMPLATE/
    │   └── submit-wallpaper.yml
    └── workflows/
        ├── validate-pr.yml
        └── build-catalog.yml
```

## Setup (60 Seconds)
1. Create a public GitHub repo named `jinsu-2005/LivelyDreams-Gallery`.
2. Copy everything from this template folder into that repo and push to `main`.
3. In GitHub **Settings -> Pages**, set **Source** to **GitHub Actions**.
4. The `build-catalog.yml` workflow automatically publishes:
   - `https://jinsu-2005.github.io/LivelyDreams-Gallery/catalog.json`
   - `https://jinsu-2005.github.io/LivelyDreams-Gallery/themes.json`

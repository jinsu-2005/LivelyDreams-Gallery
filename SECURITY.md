# Security & Content Safety Policy

## How Packages Are Verified
- Every package submitted to **LivelyDreams Gallery** undergoes automated checks (`scripts/validate_gallery.py`) for dangerous file extensions, zip-slip path traversal, archive bombs, manifest correctness, and size limits.
- Every published wallpaper entry includes a **SHA-256** checksum. **LivelyDreams** verifies downloads against this checksum before importing them into your library.
- No community submission is auto-merged without maintainer review (`approved` label gate).

## Reporting Malicious Packages or Vulnerabilities
If you discover a suspicious wallpaper, unsafe script, broken checksum, or workflow security vulnerability:
1. For urgent security vulnerabilities in workflows or scripts, please avoid posting exploit details publicly; use GitHub's **Security -> Report a vulnerability** advisory form on this repository if enabled, or contact the maintainer directly via [github.com/jinsu-2005](https://github.com/jinsu-2005).
2. For unsafe or broken gallery items, open a **[Report / Takedown Issue](https://github.com/jinsu-2005/LivelyDreams-Gallery/issues/new?template=report-wallpaper.yml)**.

## Copyright & Takedown Requests
If you are a copyright holder and would like a wallpaper or attribution updated or removed, open a **[Report / Takedown Issue](https://github.com/jinsu-2005/LivelyDreams-Gallery/issues/new?template=report-wallpaper.yml)** with:
- The wallpaper ID/title
- Proof of ownership or source link
- Whether you prefer updated credit or full removal

Valid takedown requests are prioritized promptly.

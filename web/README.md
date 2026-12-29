# CropCast Landing & Safe APK Download Page

Static, zero-cost, bilingual (**English & Hindi**) website built with plain HTML, CSS, and JavaScript. Includes:
- CropCast 5-step farmer journey overview
- Interactive **Figure 3 decision rule preview** (runs right in the browser)
- Safe **GitHub Releases `.apk` download card** with **SHA-256 checksum** copy button and Android install guide
- Built-in privacy safeguards summary

## Preview Locally

Open [index.html](index.html) directly in your browser (or run `python -m http.server 5500` inside `web/`).

## Publish Free on GitHub Pages

1. Push your CropCast repository to GitHub.
2. In `web/index.html`, confirm your GitHub repo link (`Aviralsahu960/CropCast` is pre-filled) and replace `REPLACE_WITH_RELEASE_SHA256_AFTER_BUILD` with your real release `.apk` SHA-256 hash.
3. Go to **GitHub → Settings → Pages → Deploy from branch** and point it to your repo's `web/` folder (or a GitHub Actions workflow).

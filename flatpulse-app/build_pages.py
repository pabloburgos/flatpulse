"""Build static GitHub Pages bundle in ./docs for FlatEU."""
import os
import shutil
import subprocess
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_DIR = os.path.join(ROOT_DIR, "flatpulse-app")
DOCS_DIR = os.path.join(ROOT_DIR, "docs")


def main():
    # 1. Regenerate locales, cities.json (with portalConfig), and bundle.js
    subprocess.run([sys.executable, os.path.join(APP_DIR, "build_data.py")], cwd=ROOT_DIR, check=True)

    # 2. Rebuild ./docs cleanly with ONLY static web assets
    if os.path.exists(DOCS_DIR):
        shutil.rmtree(DOCS_DIR)
    os.makedirs(DOCS_DIR, exist_ok=True)

    # Static root files
    for fname in ("index.html", "styles.css", "app.js", "logos.js", "map-style.js", "transit.js", "vehicles3d.js", "globe-earth.js", "universities.js"):
        src = os.path.join(APP_DIR, fname)
        shutil.copy2(src, os.path.join(DOCS_DIR, fname))

    # Disable Jekyll processing on GitHub Pages
    with open(os.path.join(DOCS_DIR, ".nojekyll"), "w", encoding="utf-8") as f:
        f.write("")

    # Copy data bundle & cities.json (never copy caches/keys/db)
    docs_data = os.path.join(DOCS_DIR, "data")
    os.makedirs(docs_data, exist_ok=True)
    for fname in ("bundle.js", "cities.json"):
        src = os.path.join(APP_DIR, "data", fname)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(docs_data, fname))

    # Copy brand assets
    src_brand = os.path.join(APP_DIR, "assets", "brand")
    if os.path.exists(src_brand):
        shutil.copytree(src_brand, os.path.join(DOCS_DIR, "assets", "brand"))

    # Copy locales
    src_locales = os.path.join(APP_DIR, "locales")
    if os.path.exists(src_locales):
        shutil.copytree(src_locales, os.path.join(DOCS_DIR, "locales"))

    # Safety assertion: ensure no flats/ folder leaked into docs
    assert not os.path.exists(os.path.join(DOCS_DIR, "assets", "flats")), "Unexpected assets/flats in docs/"

    total_bytes = 0
    file_count = 0
    for folder, _, files in os.walk(DOCS_DIR):
        for fn in files:
            total_bytes += os.path.getsize(os.path.join(folder, fn))
            file_count += 1
    print(f"Built docs/ for GitHub Pages: {file_count} files, {total_bytes / 1024:.1f} KB total.")


if __name__ == "__main__":
    main()

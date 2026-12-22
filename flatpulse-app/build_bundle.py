import os
import zipfile

root_dir = "flatpulse-app"
zip_path = "flatpulse_deploy.zip"

ALLOWED_PY_FILES = {"europe_providers.py", "cache_db.py", "national_providers.py"}

with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for folder, _, files in os.walk(root_dir):
        for fname in files:
            if fname.endswith(".py") and fname not in ALLOWED_PY_FILES:
                continue
            full_path = os.path.join(folder, fname)
            rel_path = os.path.relpath(full_path, root_dir)
            zf.write(full_path, rel_path)

# Build self-contained single-file mirror in varsovia_minimal_app.html
with open(os.path.join(root_dir, "index.html"), "r", encoding="utf-8") as f:
    html = f.read()
with open(os.path.join(root_dir, "styles.css"), "r", encoding="utf-8") as f:
    css = f.read()
with open(os.path.join(root_dir, "data", "bundle.js"), "r", encoding="utf-8") as f:
    bundle_js = f.read()

logos_path = os.path.join(root_dir, "logos.js")
if os.path.exists(logos_path):
    with open(logos_path, "r", encoding="utf-8") as f:
        logos_js = f.read()
else:
    logos_js = ""

with open(os.path.join(root_dir, "app.js"), "r", encoding="utf-8") as f:
    app_js = f.read()

html_single = html.replace(
    '<link rel="stylesheet" href="./styles.css">',
    f"<style>\n{css}\n</style>"
).replace(
    '<script src="./data/bundle.js"></script>\n  <script src="./logos.js"></script>\n  <script src="./app.js"></script>',
    f"<script>\n{bundle_js}\n</script>\n  <script>\n{logos_js}\n</script>\n  <script>\n{app_js}\n</script>"
)

with open("varsovia_minimal_app.html", "w", encoding="utf-8") as f:
    f.write(html_single)

print(f"Created {zip_path} ({os.path.getsize(zip_path)} bytes) and single-file varsovia_minimal_app.html ({len(html_single)} chars).")

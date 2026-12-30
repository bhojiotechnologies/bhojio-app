import os
import re
import shutil
import sys
from pathlib import Path

www_dir = Path(sys.argv[1])
res_dir = Path(sys.argv[2])
role = sys.argv[3].strip().lower()
name = sys.argv[4].strip()
repo_root = Path(os.environ.get("BHOJIO_REPO_ROOT", ".")).resolve()

ROLE_META = {
    "customer": ("Bhojio Customer", "CUSTOMER APP"),
    "partner":  ("Bhojio Partner",  "PARTNER / HOTEL APP"),
    "rider":    ("Bhojio Rider",    "RIDER / DELIVERY APP"),
    "admin":    ("Bhojio Admin",    "ADMIN CONTROL APP"),
}
title, tag = ROLE_META.get(role, (name, f"{role.upper()} APP"))

(www_dir / "app-role.json").write_text(f'{{"role":"{role}","title":"{title}"}}\n', encoding="utf-8")

index_file = www_dir / "index.html"
if index_file.exists():
    html = index_file.read_text(encoding="utf-8")
    html = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", html, flags=re.DOTALL)
    html = re.sub(r'id="roleSplashScreen" class="splash-screen [^"]*"', f'id="roleSplashScreen" class="splash-screen splash-{role}"', html)
    html = re.sub(r'id="splashTitle"[^>]*>[^<]*<', f'id="splashTitle">{title}<', html)
    html = re.sub(r'id="splashTag"[^>]*>[^<]*<', f'id="splashTag">{tag}<', html)
    html = re.sub(r'<script id="bhojio-hard-role">.*?</script>', "", html, flags=re.DOTALL)

    guard = f"""<script id="bhojio-hard-role">
window.BHOJIO_BUILD_ROLE = "{role}";
window.BHOJIO_LOCKED_ROLE = "{role}";
window.BHOJIO_BUILD_TITLE = "{title}";
try {{
  ["bhojio_role","userRole","activeRole","role"].forEach(k => localStorage.removeItem(k));
  localStorage.setItem("bhojio_locked_role", "{role}");
}} catch (_) {{}}
</script>"""
    html = html.replace("</head>", guard + "\n</head>", 1) if "</head>" in html else guard + html
    index_file.write_text(html, encoding="utf-8")

# Strictly use role-specific icon (no old logo.png fallback, no extra tint/badge)
icon_candidates = [
    repo_root / "assets" / f"icon-{role}.png",
    Path("assets") / f"icon-{role}.png",
    repo_root / f"icon-{role}.png",
    Path(f"icon-{role}.png"),
]
role_icon = next((p for p in icon_candidates if p.exists()), None)
if role_icon is None:
    raise FileNotFoundError(f"Missing role icon for '{role}': expected assets/icon-{role}.png")

out_logo = www_dir / "assets/logo.png"
out_logo.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(role_icon, out_logo)

# Remove adaptive XML overrides that can keep old launcher icon
anydpi = res_dir / "mipmap-anydpi-v26"
if anydpi.exists():
    for xml_name in ["ic_launcher.xml", "ic_launcher_round.xml"]:
        xml_path = anydpi / xml_name
        if xml_path.exists():
            xml_path.unlink()

sizes = {
    "mipmap-mdpi": 48,
    "mipmap-hdpi": 72,
    "mipmap-xhdpi": 96,
    "mipmap-xxhdpi": 144,
    "mipmap-xxxhdpi": 192,
}

try:
    from PIL import Image, ImageOps
    im = Image.open(role_icon).convert("RGBA")
    for folder, px in sizes.items():
        d_path = res_dir / folder
        d_path.mkdir(parents=True, exist_ok=True)
        inner = int(px * 0.86)
        fitted = ImageOps.contain(im, (inner, inner))
        canvas = Image.new("RGBA", (px, px), (255, 255, 255, 255))
        canvas.paste(fitted, ((px - fitted.width) // 2, (px - fitted.height) // 2), fitted)
        for fname in ["ic_launcher.png", "ic_launcher_round.png", "ic_launcher_foreground.png"]:
            canvas.save(d_path / fname, "PNG")
except Exception:
    for folder in sizes:
        d_path = res_dir / folder
        d_path.mkdir(parents=True, exist_ok=True)
        for fname in ["ic_launcher.png", "ic_launcher_round.png", "ic_launcher_foreground.png"]:
            shutil.copyfile(role_icon, d_path / fname)

values_dir = res_dir / "values"
values_dir.mkdir(parents=True, exist_ok=True)
(values_dir / "styles.xml").write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
    '    <style name="AppTheme" parent="Theme.AppCompat.Light.NoActionBar">\n'
    '        <item name="colorPrimary">#EA580C</item>\n'
    '        <item name="colorPrimaryDark">#C2410C</item>\n'
    '        <item name="colorAccent">#EA580C</item>\n'
    '    </style>\n'
    '    <style name="AppTheme.NoActionBarLaunch" parent="Theme.AppCompat.Light.NoActionBar">\n'
    '        <item name="android:windowBackground">@android:color/white</item>\n'
    '    </style>\n'
    '</resources>\n',
    encoding="utf-8",
)

app_name = os.environ.get("BHOJIO_APP_NAME", name)
app_id = os.environ.get("BHOJIO_APP_ID", f"in.bhojio.{role}")
(values_dir / "strings.xml").write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
    f'    <string name="app_name">{app_name}</string>\n'
    f'    <string name="title_activity_main">{app_name}</string>\n'
    f'    <string name="package_name">{app_id}</string>\n'
    f'    <string name="custom_url_scheme">{app_id}</string>\n'
    '</resources>\n',
    encoding="utf-8",
)

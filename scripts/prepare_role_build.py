import re
import sys
from pathlib import Path

www_dir = Path(sys.argv[1])
res_dir = Path(sys.argv[2])
role = sys.argv[3].strip().lower()
name = sys.argv[4].strip()

role_titles = {
    "customer": "Bhojio Customer",
    "partner": "Bhojio Partner",
    "rider": "Bhojio Rider",
    "admin": "Bhojio Admin",
}
title = role_titles.get(role, name)

# 1. Hard-bake role, splash title, and strict role-login guard in index.html
index_file = www_dir / "index.html"
if index_file.exists():
    html = index_file.read_text(encoding="utf-8")
    html = re.sub(r'id="splashTitle"[^>]*>[^<]*<', f'id="splashTitle">{title}<', html)
    html = re.sub(r'id="splashTag"[^>]*>[^<]*<', f'id="splashTag">{role.upper()} APP<', html)
    html = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", html, flags=re.DOTALL)

    guard = f"""<script id="bhojio-hard-role">
window.BHOJIO_BUILD_ROLE = "{role}";
window.BHOJIO_BUILD_TITLE = "{title}";
window.BHOJIO_ROLE_LABELS = {{
  customer: "Bhojio Customer",
  partner: "Bhojio Partner",
  rider: "Bhojio Rider",
  admin: "Bhojio Admin"
}};
window.bhojioNormalizeRole = function(r) {{
  r = String(r || "").toLowerCase().trim();
  if (r === "restaurant" || r === "store" || r === "vendor") return "partner";
  if (r === "delivery" || r === "delivery_boy" || r === "driver") return "rider";
  return r;
}};
window.bhojioCanLoginRole = function(userRole) {{
  return window.bhojioNormalizeRole(userRole) === window.BHOJIO_BUILD_ROLE;
}};
window.bhojioEnforceRoleLogin = function(userRole, logoutFn) {{
  if (!window.bhojioCanLoginRole(userRole)) {{
    try {{ if (typeof logoutFn === "function") logoutFn(); }} catch (_) {{}}
    alert("Access Denied: Yeh " + window.BHOJIO_BUILD_TITLE + " hai. Is account se yahan login nahi ho sakta.");
    return false;
  }}
  return true;
}};
document.addEventListener("DOMContentLoaded", function() {{
  document.title = window.BHOJIO_BUILD_TITLE;
  var el = document.getElementById("bhojioSplashTitle");
  if (el) el.textContent = window.BHOJIO_BUILD_TITLE;
}});
</script>"""

    html = re.sub(r'<script id="bhojio-hard-role">.*?</script>', "", html, flags=re.DOTALL)
    if "</head>" in html:
        html = html.replace("</head>", guard + "\n</head>", 1)
    else:
        html = guard + html
    index_file.write_text(html, encoding="utf-8")

# 2. Distinct role tint + badge + safe-padded mipmap icons
base_candidates = [
    Path("assets/logo.png"),
    Path("1798462801441.png"),
    Path("logo.png"),
]
base_png = next((p for p in base_candidates if p.exists()), None)

if base_png is not None:
    out_logo = www_dir / "assets/logo.png"
    out_logo.parent.mkdir(parents=True, exist_ok=True)

    tints = {
        "customer": (234, 88, 12, 55),
        "partner": (5, 150, 105, 85),
        "rider": (37, 99, 235, 85),
        "admin": (185, 28, 28, 95),
    }
    badges = {
        "customer": (234, 88, 12, 255),
        "partner": (5, 150, 105, 255),
        "rider": (37, 99, 235, 255),
        "admin": (185, 28, 28, 255),
    }

    try:
        from PIL import Image, ImageDraw, ImageOps

        im = Image.open(base_png).convert("RGBA")
        r, g, b, a = tints.get(role, (234, 88, 12, 55))
        tinted = Image.alpha_composite(im, Image.new("RGBA", im.size, (r, g, b, a)))

        w, h = tinted.size
        draw = ImageDraw.Draw(tinted)
        rad = max(12, int(min(w, h) * 0.14))
        br = badges.get(role, (234, 88, 12, 255))
        draw.ellipse(
            [w - rad * 2 - 8, h - rad * 2 - 8, w - 8, h - 8],
            fill=br,
            outline=(255, 255, 255, 255),
            width=max(3, rad // 5),
        )
        tinted.save(out_logo, "PNG")

        sizes = {
            "mipmap-mdpi": 48,
            "mipmap-hdpi": 72,
            "mipmap-xhdpi": 96,
            "mipmap-xxhdpi": 144,
            "mipmap-xxxhdpi": 192,
        }
        for folder, px in sizes.items():
            d_path = res_dir / folder
            d_path.mkdir(parents=True, exist_ok=True)
            inner = int(px * 0.74)
            fitted = ImageOps.contain(tinted, (inner, inner))
            canvas = Image.new("RGBA", (px, px), (255, 247, 237, 255))
            canvas.paste(fitted, ((px - fitted.width) // 2, (px - fitted.height) // 2), fitted)
            for name in ["ic_launcher.png", "ic_launcher_round.png", "ic_launcher_foreground.png"]:
                canvas.save(d_path / name, "PNG")
    except Exception:
        import shutil

        shutil.copyfile(base_png, out_logo)
        for folder in ["mipmap-mdpi", "mipmap-hdpi", "mipmap-xhdpi", "mipmap-xxhdpi", "mipmap-xxxhdpi"]:
            d_path = res_dir / folder
            d_path.mkdir(parents=True, exist_ok=True)
            for name in ["ic_launcher.png", "ic_launcher_round.png", "ic_launcher_foreground.png"]:
                shutil.copyfile(base_png, d_path / name)

# 3. Clean styles.xml without XML declaration indentation errors
values_dir = res_dir / "values"
values_dir.mkdir(parents=True, exist_ok=True)
(values_dir / "styles.xml").write_text(
    """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme" parent="Theme.AppCompat.Light.NoActionBar">
        <item name="colorPrimary">#EA580C</item>
        <item name="colorPrimaryDark">#C2410C</item>
        <item name="colorAccent">#EA580C</item>
    </style>
    <style name="AppTheme.NoActionBarLaunch" parent="Theme.AppCompat.Light.NoActionBar">
        <item name="android:windowBackground">@android:color/white</item>
    </style>
</resources>
""",
    encoding="utf-8",
)

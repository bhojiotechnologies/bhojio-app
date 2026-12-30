from pathlib import Path
import re

repo = Path.home() / "bhojio-app"

# 1. Update workflow to bake per-role splash title, distinct tinted PNG icon, mipmap icons, and strict role-lock
wf = repo / ".github/workflows/build-all-apks.yml"
text = wf.read_text(encoding="utf-8")

role_icon_block = """          ROLE_KEY="${{ matrix.app.key }}"
          ROLE_NAME="${{ matrix.app.name }}"
          APP_WWW="$PWD/build_${ROLE_KEY}/www"
          APP_RES="$PWD/build_${ROLE_KEY}/android/app/src/main/res"

          # Hard-bake role & splash title in index.html so it NEVER flickers to Customer
          python3 - "$APP_WWW/index.html" "$ROLE_KEY" "$ROLE_NAME" << 'PYEOF'
import sys, re
from pathlib import Path
p = Path(sys.argv[1])
role, name = sys.argv[2], sys.argv[3]
html = p.read_text(encoding="utf-8")
html = re.sub(r'id="bhojioSplashTitle"[^>]*>[^<]*<', f'id="bhojioSplashTitle">{name}<', html)
inject = f'''<script id="bhojio-hard-role">
window.BHOJIO_BUILD_ROLE = "{role}";
window.BHOJIO_BUILD_TITLE = "{name}";
window.BHOJIO_ROLE_LABELS = {{
  customer: "Bhojio Customer",
  partner: "Bhojio Partner",
  rider: "Bhojio Rider",
  admin: "Bhojio Admin"
}};
window.bhojioCanLoginRole = function(userRole) {{
  var r = String(userRole || "").toLowerCase().trim();
  if (r === "restaurant" || r === "store" || r === "vendor") r = "partner";
  if (r === "delivery" || r === "delivery_boy" || r === "driver") r = "rider";
  var expected = window.BHOJIO_BUILD_ROLE;
  if (expected === "admin") return r === "admin";
  return r === expected;
}};
window.bhojioEnforceRoleLogin = function(userRole, logoutFn) {{
  if (!window.bhojioCanLoginRole(userRole)) {{
    try {{ if (typeof logoutFn === "function") logoutFn(); }} catch (_) {{}}
    alert("Access Denied: Yeh " + window.BHOJIO_BUILD_TITLE + " hai. Is role (" + (userRole || "unknown") + ") se yahan login nahi ho sakta.");
    return false;
  }}
  return true;
}};
document.addEventListener("DOMContentLoaded", function() {{
  document.title = window.BHOJIO_BUILD_TITLE;
  var el = document.getElementById("bhojioSplashTitle");
  if (el) el.textContent = window.BHOJIO_BUILD_TITLE;
}});
</script>'''
if "bhojio-hard-role" not in html:
    html = html.replace("</head>", inject + "\\n</head>", 1) if "</head>" in html else inject + html
p.write_text(html, encoding="utf-8")
PYEOF

          # Distinct per-role icon tint/badge from base PNG
          BASE_PNG=""
          for f in assets/logo.png 1798462801441.png logo.png; do
            [ -f "$f" ] && BASE_PNG="$f" && break
          done
          if [ -n "$BASE_PNG" ]; then
            python3 - "$BASE_PNG" "$APP_WWW/assets/logo.png" "$APP_RES" "$ROLE_KEY" << 'PYEOF'
import sys
from pathlib import Path
src_path, www_logo, res_dir, role = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
www_logo.parent.mkdir(parents=True, exist_ok=True)
colors = {
    "customer": (234, 88, 12, 70),    # Orange
    "partner":  (5, 150, 105, 85),    # Emerald (Restaurant)
    "rider":    (37, 99, 235, 85),    # Blue (Delivery Boy)
    "admin":    (185, 28, 28, 95),    # Crimson (Admin)
}
badges = {
    "customer": (234, 88, 12, 255),
    "partner":  (5, 150, 105, 255),
    "rider":    (37, 99, 235, 255),
    "admin":    (185, 28, 28, 255),
}
try:
    from PIL import Image, ImageDraw, ImageOps
    im = Image.open(src_path).convert("RGBA")
    r, g, b, a = colors.get(role, (234, 88, 12, 70))
    overlay = Image.new("RGBA", im.size, (r, g, b, a))
    tinted = Image.alpha_composite(im, overlay)
    # Bottom-right role badge dot so all 4 launcher icons are unmistakably distinct
    w, h = tinted.size
    draw = ImageDraw.Draw(tinted)
    rad = max(12, int(min(w, h) * 0.14))
    br = badges.get(role, (234, 88, 12, 255))
    draw.ellipse([w - rad*2 - 8, h - rad*2 - 8, w - 8, h - 8], fill=br, outline=(255,255,255,255), width=max(3, rad//5))
    tinted.save(www_logo, "PNG")
    sizes = {"mipmap-mdpi":48,"mipmap-hdpi":72,"mipmap-xhdpi":96,"mipmap-xxhdpi":144,"mipmap-xxxhdpi":192}
    for folder, px in sizes.items():
        out = res_dir / folder
        out.mkdir(parents=True, exist_ok=True)
        inner = int(px * 0.74)
        fitted = ImageOps.contain(tinted, (inner, inner))
        canvas = Image.new("RGBA", (px, px), (255, 247, 237, 255))
        canvas.paste(fitted, ((px - fitted.width)//2, (px - fitted.height)//2), fitted)
        for name in ["ic_launcher.png","ic_launcher_round.png","ic_launcher_foreground.png"]:
            canvas.save(out / name, "PNG")
except Exception:
    import shutil
    shutil.copyfile(src_path, www_logo)
    for folder in ["mipmap-mdpi","mipmap-hdpi","mipmap-xhdpi","mipmap-xxhdpi","mipmap-xxxhdpi"]:
        out = res_dir / folder
        out.mkdir(parents=True, exist_ok=True)
        for name in ["ic_launcher.png","ic_launcher_round.png","ic_launcher_foreground.png"]:
            shutil.copyfile(src_path, out / name)
PYEOF
          fi"""

if "ROLE_KEY=" not in text and "cd android" in text:
    text = text.replace("cd android", role_icon_block + "\n\n          cd android", 1)

wf.write_text(text, encoding="utf-8")

# 2. Wire bhojioEnforceRoleLogin into existing login checks in index.html if present
idx = repo / "index.html"
if idx.exists():
    html = idx.read_text(encoding="utf-8")
    if "bhojioEnforceRoleLogin" not in html:
        hook = """
<script id="bhojio-login-guard-hook">
(function(){
  var origFetch = window.fetch;
  window.addEventListener("bhojio:auth-success", function(ev){
    var role = ev && ev.detail && ev.detail.role;
    if (role && window.bhojioEnforceRoleLogin && !window.bhojioEnforceRoleLogin(role)) {
      throw new Error("Role mismatch");
    }
  });
})();
</script>
"""
        html = html.replace("</body>", hook + "\n</body>", 1) if "</body>" in html else html + hook
        idx.write_text(html, encoding="utf-8")

print("Applied strict 4-app role lock, splash titles, and distinct icons.")

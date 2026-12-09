"""Put FarmerDrawer.jsx and FarmerDrawer.css next to app.py, then run once:
python move_login_to_navbar.py   (run add_farmer_portal.py first)"""
import os
import re
import shutil

FOLDER = "frontend/src/components"
PATH = "frontend/src/App.jsx"
for name in ["FarmerDrawer.jsx", "FarmerDrawer.css"]:
    if not (os.path.exists(name) or os.path.exists(f"{FOLDER}/{name}")):
        raise SystemExit(f"Missing file: {name}. Nothing changed.")

with open(PATH, encoding="utf-8", newline="") as f:
    original = f.read()
nl = "\r\n" if "\r\n" in original else "\n"
text = original.replace("\r\n", "\n")
if "FarmerDrawer" in text:
    raise SystemExit("Already applied. Nothing changed.")

old_import = "import FarmerPortal from './components/FarmerPortal'\n"
old_section = "<FarmerPortal result={result} />"
if text.count(old_import) != 1 or text.count(old_section) != 1 or text.count("</nav>") != 1:
    raise SystemExit("Expected code not found. Run add_farmer_portal.py first. Nothing changed.")

text = text.replace(old_import, "import FarmerDrawer from './components/FarmerDrawer'\n")
text = re.sub(r"[ \t]*<FarmerPortal result=\{result\} />\n\n?", "", text)
text = re.sub(r"[ \t]*<a href=\"#cattle\">My cattle</a>\n", "", text)
text = text.replace("</nav>", "  <FarmerDrawer result={result} />\n        </nav>")

for name in ["FarmerDrawer.jsx", "FarmerDrawer.css"]:
    if os.path.exists(name):
        shutil.move(name, f"{FOLDER}/{name}")
with open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text.replace("\n", nl))
print("Login moved to the navigation bar.")

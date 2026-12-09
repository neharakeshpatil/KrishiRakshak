"""Put cattle.py, CattleProfiles.jsx, CattleProfiles.css and this script in the
project folder, then run once: python add_cattle_feature.py"""
import os
import shutil

EDITS = {
    "app.py": [
        ("CORS(app)\n", "CORS(app)\n\nfrom cattle import bp as cattle_bp\n\napp.register_blueprint(cattle_bp)\n"),
    ],
    "frontend/src/App.jsx": [
        ("import BiomarkerDetails", "import CattleProfiles from './components/CattleProfiles'\nimport BiomarkerDetails"),
        ('<a href="#prediction">Assessment</a>', '<a href="#cattle">My cattle</a>\n          <a href="#prediction">Assessment</a>'),
        ("        <DiseaseKnowledgeChat ", "        <CattleProfiles result={result} />\n\n        <DiseaseKnowledgeChat "),
    ],
}
MOVES = {
    "CattleProfiles.jsx": "frontend/src/components/CattleProfiles.jsx",
    "CattleProfiles.css": "frontend/src/components/CattleProfiles.css",
}

for name in ["cattle.py", *MOVES]:
    if not os.path.exists(name) and not os.path.exists(MOVES.get(name, name)):
        raise SystemExit(f"Missing file: {name}. Nothing changed.")

pending = {}
for path, edits in EDITS.items():
    with open(path, encoding="utf-8", newline="") as f:
        original = f.read()
    nl = "\r\n" if "\r\n" in original else "\n"
    text = original.replace("\r\n", "\n")
    if "cattle_bp" in text or "CattleProfiles" in text:
        continue
    for old, new in edits:
        if text.count(old) != 1:
            raise SystemExit(f"Expected code not found in {path}: {old!r}. Nothing changed.")
        text = text.replace(old, new)
    pending[path] = text.replace("\n", nl)

for source, target in MOVES.items():
    if os.path.exists(source):
        shutil.move(source, target)
for path, text in pending.items():
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
print("Cattle profiles added.")

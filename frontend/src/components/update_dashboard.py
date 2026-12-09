"""Copy the new files into frontend/src/components (cattle.py next to app.py),
then put this next to app.py and run once: python update_dashboard.py"""
PATH = "frontend/src/App.jsx"
with open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()
old = "<FarmerDrawer result={result} />"
if text.count(old) != 1:
    raise SystemExit("Nothing changed: already updated, or move_login_to_navbar.py has not been run.")
with open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text.replace(old, "<FarmerDrawer result={result} imageFile={imageFile} />"))
print("Done.")

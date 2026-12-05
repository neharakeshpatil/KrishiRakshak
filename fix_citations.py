"""Run once from the folder containing disease_knowledge.py: python fix_citations.py"""
import ast
import shutil

PATH = "disease_knowledge.py"

HELPER = '''    @staticmethod
    def _keep_cited_sentences(answer):
        """Tidy citation style and drop uncited sentences before validation."""
        # "[1, 2]" -> "[1] [2]"
        answer = re.sub(
            r"\\[(\\d+(?:\\s*,\\s*\\d+)+)\\]",
            lambda m: " ".join(f"[{n.strip()}]" for n in m.group(1).split(",")),
            answer,
        )
        # "text. [1]" -> "text [1]."
        answer = re.sub(r"([.!?])[ \\t]*((?:\\[\\d+\\][ \\t]*)*\\[\\d+\\])", r" \\2\\1", answer)
        lines = []
        for line in answer.splitlines():
            kept = [
                s for s in re.split(r"(?<=[.!?])\\s+", line.strip())
                if re.search(r"\\[\\d+\\]", s)
                or DiseaseKnowledgeBase._is_visual_statement(s)
            ]
            if kept:
                lines.append(" ".join(kept))
        # If nothing is cited, return the original so validation rejects it.
        return "\\n".join(lines) or answer

'''

with open(PATH, encoding="utf-8", newline="") as f:
    original = f.read()
nl = "\r\n" if "\r\n" in original else "\n"
text = original.replace("\r\n", "\n")

if "_keep_cited_sentences" in text:
    raise SystemExit("Already applied. Nothing changed.")

edits = [
    ("            answer = answer.strip()\n",
     "            answer = answer.strip()\n"
     "            print(\"RAW MODEL ANSWER:\", ascii(answer), flush=True)\n"
     "            answer = self._keep_cited_sentences(answer)\n"),
    ("    @staticmethod\n    def _is_visual_statement(",
     HELPER + "    @staticmethod\n    def _is_visual_statement("),
    ('f"USER QUESTION:\\n{question}\\n\\nGenerate a concise answer."',
     'f"USER QUESTION:\\n{question}\\n\\nGenerate a concise answer. End EVERY sentence with a source ID "\n'
     '            "before the full stop, like this: Fever is common [1]. Do not write an introduction or any "\n'
     '            "sentence without a source ID."'),
]
for old, new in edits:
    if text.count(old) != 1:
        raise SystemExit(f"Could not find the expected code, nothing changed: {old!r}")
    text = text.replace(old, new)

ast.parse(text)
shutil.copyfile(PATH, PATH + ".bak")
with open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text.replace("\n", nl))
print("Done. Backup saved as disease_knowledge.py.bak")
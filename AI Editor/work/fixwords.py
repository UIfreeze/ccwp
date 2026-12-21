# usage: fixwords.py t.json fixes.tsv out_words.tsv
# fixes.tsv lines: word@start<TAB>replacement   (empty replacement = drop; "#" before word = caption break)
import json, sys
d = json.load(open(sys.argv[1]))
fx = {}
for l in open(sys.argv[2], encoding="utf-8"):
    l = l.rstrip("\n")
    if not l or l.startswith("//"): continue
    k, v = l.split("\t") if "\t" in l else (l, "")
    fx[k] = v
used = set(); out = []
for s in d["segments"]:
    for w in s["words"]:
        k = f"{w['w'].strip()}@{w['s']:.2f}"
        word = w['w'].strip()
        if k in fx:
            used.add(k); word = fx[k]
            if word == "": continue
            if word.startswith("#"): out.append("#"); word = word[1:]
        out.append(f"{w['s']:.2f}\t{w['e']:.2f}\t{word}")
missing = set(fx) - used
if missing: print("UNUSED FIXES:", missing)
open(sys.argv[3], "w", encoding="utf-8").write("\n".join(out) + "\n")
print("words", sum(1 for x in out if x != "#"))

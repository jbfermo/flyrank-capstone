import csv, pathlib, re

root = pathlib.Path("data/images")

links = {}
for line in pathlib.Path("data/links.txt").read_text(encoding="utf-8-sig").splitlines():
    m = re.search(r"pexels\.com/photo/(?:.*-)?(\d+)/?$", line.strip())
    if m:
        links[m.group(1)] = line.strip()

rows, unmatched = [], []
for p in sorted(root.glob("*/*")):
    if p.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
        continue
    url = next((links[n] for n in re.findall(r"\d+", p.stem) if n in links), "")
    if not url:
        unmatched.append(p.name)
    rows.append([p.relative_to(root).as_posix(),
                 p.parent.name.replace("_", " "), url, "easy"])

with open("data/manifest.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["file", "subject", "source_url", "difficulty"])
    w.writerows(rows)

size = sum((root / r[0]).stat().st_size for r in rows) / 1_000_000
print(len(rows), "images,", round(size, 1), "MB")
print("No link found:", unmatched)
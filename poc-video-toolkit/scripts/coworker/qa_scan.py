"""Scan silent takes before narration: OCR for risky text, change score for dead time, red banners.

Usage:
  python3 qa_scan.py <raw_dir> <work_dir> [extra_patterns.json]

extra_patterns.json: {"sandbox": "(?i)sandbox \\\\(?myorg", "customer": "(?i)acme"} — add the org and
sandbox names of the production, never commit them.
Writes <work_dir>/qa.json (per take: hits, change scores per 5 s frame, last change) and prints a summary.
Needs ffmpeg, tesseract and Pillow (uv run --with pillow).
"""
import glob
import json
import os
import re
import subprocess
import sys

from PIL import Image, ImageChops, ImageStat

PATTERNS = {
    "tool_error": r"(?i)encountered an error|something went wrong|error occurred|unable to",
    "feedback_modal": r"(?i)why wasn.t it helpful|tell us more",
    "system_banner": r"(?i)lightning sync|is retiring",
    "setup_error": r"(?i)critical steps",
    "raw_id": r"\b(001|003|005|006|00T|00U|500)[A-Za-z0-9]{12,15}\b",
}


def red_pixels(img: Image.Image) -> int:
    im = img.convert("RGB").resize((320, int(320 * img.height / img.width)))
    px, (w, h) = im.load(), im.size
    return sum(1 for x in range(w) for y in range(int(h * 0.15), int(h * 0.85))
               if px[x, y][0] > 170 and px[x, y][1] < 60 and px[x, y][2] < 60)


def main() -> None:
    raw, work = sys.argv[1], sys.argv[2]
    pats = dict(PATTERNS)
    if len(sys.argv) > 3:
        pats.update(json.load(open(sys.argv[3])))
    os.makedirs(work, exist_ok=True)
    takes = sorted(glob.glob(os.path.join(raw, "*.mov")))
    for f in takes:
        d = os.path.join(work, os.path.basename(f)[:-4])
        os.makedirs(d, exist_ok=True)
        if not glob.glob(f"{d}/f*.png"):
            subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-vf", "fps=1/5,scale=1512:-1", f"{d}/f%04d.png"], check=True)
    # Tesseract inside a Python thread pool wrote empty files; xargs with one thread per process works.
    subprocess.run(f"find {work} -name '*.png' | sed 's/\\.png$//' | xargs -P 6 -I{{}} sh -c "
                   f"'[ -s \"{{}}.txt\" ] || tesseract \"{{}}.png\" \"{{}}\" --psm 3 >/dev/null 2>&1'",
                   shell=True, env={**os.environ, "OMP_THREAD_LIMIT": "1"})
    res = {}
    for f in takes:
        name = os.path.basename(f)[:-4]
        frames = sorted(glob.glob(os.path.join(work, name, "f*.png")))
        hits, scores, prev = [], [], None
        for i, p in enumerate(frames):
            text = open(p[:-4] + ".txt", errors="ignore").read()
            for k, rx in pats.items():
                for m in re.finditer(rx, text):
                    hits.append((i * 5, k, m.group(0)[:50]))
            img = Image.open(p)
            if red_pixels(img) > 20:
                hits.append((i * 5, "red_banner", ""))
            g = img.convert("L")
            w, h = g.size
            g = g.crop((0, int(h * 0.2), w, h)).resize((300, 150))  # skip the menu bar clock
            scores.append(0 if prev is None else ImageStat.Stat(ImageChops.difference(g, prev)).mean[0])
            prev = g
        last = max([i * 5 for i, s in enumerate(scores) if s > 0.08] or [0])
        res[name] = {"last_change_s": last, "hits": hits, "scores": [round(s, 2) for s in scores]}
        summary = {}
        for t, k, _ in hits:
            summary.setdefault(k, []).append(t)
        print(name, "action ends ~", last, "s |", {k: (len(v), sorted(set(v))[:8]) for k, v in summary.items()})
    json.dump(res, open(os.path.join(work, "qa.json"), "w"), indent=1)


if __name__ == "__main__":
    main()

"""Turn raw takes into silent 1280x720 chapter cuts: crop browser chrome, mask the org name, speed up waits.

Usage:
  python3 edit_cuts.py <config.json> [chapter ...]

config.json:
{
  "ffmpeg": "<ffmpeg with drawtext, e.g. the imageio-ffmpeg binary>",
  "raw_dir": "...", "cut_dir": "...", "qa_json": "<work_dir>/qa.json",
  "font": "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
  "crop": {"w": 3024, "h": 1701, "y": 263},          # Retina laptop: remove menu bar, tabs, address bar
  "shifted": {"take-prefix": {"h": 1627, "y": 337}}, # takes whose layout a banner pushed down
  "mask": {"x": 0, "y": 0, "w": 300, "h": 23},        # sandbox name pill left after the crop (1280 space)
  "start": {"take-name": 2},                           # seconds to skip at the start of a take
  "chapters": {"01": ["take-name"], "05": ["take-a", "take-b"]}
}
"""
import json
import os
import re
import subprocess
import sys

STILL, MIN_RUN, SPEED = 0.08, 3, 6  # change score threshold, 3 frames of 5 s = 15 s, x6


def segments(scores, start=0):
    end = max([i * 5 for i, x in enumerate(scores) if x > STILL] or [len(scores) * 5]) + 5
    low = [x <= STILL for x in scores]
    segs, cur, k = [], start, start // 5
    while k * 5 < end:
        if k < len(low) and low[k]:
            j = k
            while j < len(low) and low[j] and j * 5 < end:
                j += 1
            if j - k >= MIN_RUN:
                a, b = k * 5 + 2, min(j * 5 - 2, end)
                if a > cur:
                    segs.append((cur, a, 1))
                segs.append((a, b, SPEED))
                cur, k = b, j
                continue
        k += 1
    if cur < end:
        segs.append((cur, end, 1))
    return segs


def render(cfg, qa, name, out):
    segs = segments(qa[name]["scores"], cfg.get("start", {}).get(name, 0))
    c = cfg["crop"]
    for prefix, alt in cfg.get("shifted", {}).items():
        if name.startswith(prefix):
            c = {**c, **alt}
    f = []
    for i, (a, b, sp) in enumerate(segs):
        chain = f"[0:v]trim={a}:{b},setpts=(PTS-STARTPTS)/{sp},crop={c['w']}:{c['h']}:0:{c['y']},scale=1280:-2"
        chain += ",pad=1280:720:0:0:white,setsar=1,fps=30"
        if sp > 1:
            chain += (f",drawtext=fontfile='{cfg['font']}':text='Sped up x{sp}':x=w-tw-24:y=h-th-60:fontsize=26:"
                      "fontcolor=white:box=1:boxcolor=0x032D60@0.85:boxborderw=10")
        f.append(chain + f"[s{i}]")
    m = cfg["mask"]
    f.append("".join(f"[s{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0[c]")
    f.append(f"[c]drawbox=x={m['x']}:y={m['y']}:w={m['w']}:h={m['h']}:color=white:t=fill[v]")
    subprocess.run([cfg["ffmpeg"], "-loglevel", "error", "-y", "-i", os.path.join(cfg["raw_dir"], name + ".mov"),
                    "-filter_complex", ";".join(f), "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", out], check=True)
    return segs


def duration(ff, p):
    o = subprocess.run([ff, "-i", p], capture_output=True, text=True).stderr
    h, mi, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", o).groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def main():
    cfg = json.load(open(sys.argv[1]))
    qa = json.load(open(cfg["qa_json"]))
    os.makedirs(cfg["cut_dir"], exist_ok=True)
    for ch in sys.argv[2:] or cfg["chapters"]:
        parts = []
        for name in cfg["chapters"][ch]:
            part = os.path.join(cfg["cut_dir"], f"_part_{name}.mp4")
            print(ch, name, render(cfg, qa, name, part))
            parts.append(part)
        out = os.path.join(cfg["cut_dir"], f"ch{ch}_silent.mp4")
        if len(parts) == 1:
            os.replace(parts[0], out)
        else:
            lst = os.path.join(cfg["cut_dir"], "_list.txt")
            open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
            subprocess.run([cfg["ffmpeg"], "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
        print(ch, "duration", round(duration(cfg["ffmpeg"], out), 1))


if __name__ == "__main__":
    main()

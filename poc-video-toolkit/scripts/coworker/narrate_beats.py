"""Narrate chapter cuts beat by beat, with optional opening slides, captions and a chapter title.

Usage:
  python3 narrate_beats.py <config.json> [chapter ...]

config.json:
{
  "ffmpeg": "<ffmpeg with drawtext and subtitles>", "tts": "<toolkit>/scripts/tts.py",
  "voice_id": "Xb7hH8MSUJpSbSDYk0k2",
  "cut_dir": "...", "audio_dir": "...", "final_dir": "...", "slide_dir": "...",
  "ocr_dir": "<optional: folder per chapter with f0001.txt ... from OCR of the cut every 2 s>",
  "font": "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
  "beats": "<beats.json>"
}

beats.json:
{"02": {"title": "2 · Morning: prepare the visit",
        "slides": [["s07.png", "Narration while this slide shows."]],           # optional
        "beats": [[null, "First line."], ["Key Contacts|Here.s a", "Line when this text appears."]],
        "times": [1.0, 32.5]}}                                                  # optional, seconds in the cut

A beat starts at its fixed time, else when its anchor regex first appears in the cut's OCR, and never
before the previous beat has finished. Store the times once computed so re-renders don't need OCR.
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

CFG = json.load(open(sys.argv[1]))
FF = CFG["ffmpeg"]
B = json.load(open(CFG["beats"]))


def out_name(ch):
    t = re.sub(r"^\d+\s*·\s*", "", B[ch]["title"]).replace(":", " -").replace("/", "-").strip()
    return f"ch{ch} - {t}"


def dur(p):
    o = subprocess.run([FF, "-i", p], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", o).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


def tts(text):
    h = hashlib.md5((CFG["voice_id"] + text).encode()).hexdigest()[:12]
    p = os.path.join(CFG["audio_dir"], f"beat_{h}.mp3")
    if not os.path.exists(p):
        subprocess.run(["uv", "run", "-q", CFG["tts"], "--text", text, "--output", p, "--voice-id", CFG["voice_id"],
                        "--language", "en", "--stability", "0.5", "--speed", "1.0"], check=True, capture_output=True)
    return p


def ocr(ch):
    d = CFG.get("ocr_dir")
    if not d:
        return []
    return [(i * 2, open(f, errors="ignore").read()) for i, f in enumerate(sorted(glob.glob(os.path.join(d, f"ch{ch}", "f*.txt"))))]


def ts(t):
    return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:06.3f}".replace(".", ",")


def caption_blocks(text, n=80):
    out, cur = [], ""
    for w in text.split():
        if len(cur) + len(w) + 1 > n and cur:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        out.append(cur)
    return [" ".join(out[i:i + 2]) for i in range(0, len(out), 2)]


def slides(ch, items):
    segs, placed, t = [], [], 0.0
    for i, (img, text) in enumerate(items):
        a = tts(text)
        d = dur(a) + 1.2
        out = os.path.join(CFG["final_dir"], f"_slide_{ch}_{i}.mp4")
        subprocess.run([FF, "-loglevel", "error", "-y", "-loop", "1", "-t", f"{d:.2f}", "-i", os.path.join(CFG["slide_dir"], img),
                        "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2:white,setsar=1,fps=30,"
                               f"fade=t=in:st=0:d=0.4,fade=t=out:st={d - 0.4:.2f}:d=0.4",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", out], check=True)
        segs.append(out)
        placed.append((t + 0.5, text, a))
        t += d
    return segs, placed, t


def build(ch):
    cut = os.path.join(CFG["cut_dir"], f"ch{ch}_silent.mp4")
    placed, offset, vid = [], 0.0, cut
    if B[ch].get("slides"):
        segs, placed, offset = slides(ch, B[ch]["slides"])
        lst = os.path.join(CFG["final_dir"], f"_list_{ch}.txt")
        open(lst, "w").write("".join(f"file '{s}'\n" for s in segs + [cut]))
        vid = os.path.join(CFG["final_dir"], f"_full_{ch}.mp4")
        subprocess.run([FF, "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", vid], check=True)
    D, oc, t = dur(vid), ocr(ch), offset
    times = B[ch].get("times") or [None] * len(B[ch]["beats"])
    found = []
    for (anchor, text), fixed in zip(B[ch]["beats"], times):
        start = t
        if fixed is not None:
            start = max(t, offset + fixed)
        elif anchor:
            hits = [tt for tt, x in oc if re.search(anchor, x, re.I) and offset + tt >= t - 1]
            if hits:
                start = max(t, offset + hits[0] + 0.5)
            else:
                print(f"  {ch}: anchor not found: {anchor}")
        a = tts(text)
        placed.append((start, text, a))
        found.append(round(start - offset, 1))
        t = start + dur(a) + 0.6
    srt, k = [], 1
    for start, text, a in placed:
        bl = caption_blocks(text)
        per = dur(a) / len(bl)
        for i, b in enumerate(bl):
            srt.append(f"{k}\n{ts(start + i * per)} --> {ts(start + (i + 1) * per - 0.05)}\n{b}\n")
            k += 1
    total = max(D, t + 1.0)
    sp = os.path.join(CFG["final_dir"], out_name(ch) + ".srt")
    open(sp, "w").write("\n".join(srt))
    inputs, flt = ["-i", vid], []
    for i, (s, _, a) in enumerate(placed):
        inputs += ["-i", a]
        flt.append(f"[{i + 1}:a]adelay={int(s * 1000)}|{int(s * 1000)},aformat=channel_layouts=stereo[a{i}]")
    flt.append("".join(f"[a{i}]" for i in range(len(placed))) + f"amix=inputs={len(placed)}:normalize=0,apad,atrim=0:{total:.2f}[aout]")
    title = B[ch]["title"].replace("'", "\u2019").replace(":", "\\:")
    flt.append(f"[0:v]tpad=stop_mode=clone:stop_duration={max(0, total - D) + 0.1:.2f},trim=0:{total:.2f},"
               f"drawtext=fontfile='{CFG['font']}':text='{title}':x=40:y=70:fontsize=32:fontcolor=white:box=1:"
               f"boxcolor=0x032D60@0.9:boxborderw=16:enable='between(t,{offset:.2f},{offset + 5:.2f})',"
               f"subtitles='{sp.replace(':', chr(92) + ':')}':force_style='FontName=Arial,FontSize=16,PrimaryColour=&H00FFFFFF,"
               "BackColour=&H90000000,BorderStyle=4,Outline=0,Shadow=0,MarginV=22'[vout]")
    out = os.path.join(CFG["final_dir"], out_name(ch) + ".mp4")
    subprocess.run([FF, "-loglevel", "error", "-y", *inputs, "-filter_complex", ";".join(flt), "-map", "[vout]", "-map", "[aout]",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out], check=True)
    print(ch, "final", round(dur(out), 1), "times in cut", found)


os.makedirs(CFG["final_dir"], exist_ok=True)
os.makedirs(CFG["audio_dir"], exist_ok=True)
for ch in sys.argv[2:] or sorted(B):
    build(ch)

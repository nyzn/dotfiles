---
name: text-mask-intro
description: "Text-mask intro for a video: a big title (city, place, topic) with the clip playing inside the letters, then a zoom through one letter into the full picture. Use when the user says text-mask-intro, Text-Masken-Intro, Schriftmaske, Titel mit Video in den Buchstaben, durch den Buchstaben zoomen, or wants the MAROKKO intro again with another word. Not for normal titles, captions or lower thirds."
---

# Text-mask intro

A short title fills 80 % of the width. The clip plays sharp and bright inside the letters; outside them the same clip runs on, dimmed and blurred. After a beat the camera flies through the thickest letter near the middle of the word, faster and faster, until the clip fills the frame and simply continues.

## Inputs

| | Default |
|---|---|
| Title | one word, up to about 9 letters; always set in capitals |
| Clip | needed, at least 2.4 s; fast cuts inside the first 2 s look best |
| Format | 1080x1920, 30 fps (`--w --h --fps`) |
| Outside the letters | 32 % brightness, blur 18. Pure black only when asked for (`--bg_dim 0`) |
| Sound | the clip's own sound if it has any; no whoosh unless asked for |

Ask only if the title or the clip is missing.

## Run

Needs ffmpeg and `python3 -m pip install numpy opencv-python-headless fonttools cairocffi` (macOS also `brew install cairo`; `--break-system-packages` if pip says "externally managed"). On macOS set `FF` / `FP` as in the `video-editor` skill. The script is next to this file.

```bash
python3 textmask_intro.py --text MAROKKO --video clip.mp4 --out intro.mp4 --preview 0.6,1.6,2.2
```

- Output is 2.4 s to put in front of the edit (`-f concat`, or re-encode in the final pass). `--dur 0` renders the whole clip with the intro on top instead.
- Several clips inside the letters: cut them together first, then pass that file.
- iPhone HDR clips: tonemap first (`video-editor`, section 3); the script refuses HDR.
- Font: Montserrat ExtraBold, else Futura Bold, Inter Bold, DejaVu Sans Bold. Another one with `--font file.ttf`. Bold fonts only: thin strokes cannot be flown through.

## Timing

| Time | What happens |
|---|---|
| 0–0.3 s | title fades in, 95 → 100 % size |
| 0.3–1.1 s | title stands still |
| 1.1–2.2 s | zoom through the letter, starts slow and speeds up |
| from 2.2 s | full picture, untouched clip |

Keep these for every title so the intros look like a series. For music, move `--t_zoom` / `--t_full` onto beats.

## Check before delivering

Look at the previews: title readable and not touching the edges, letter edges clean, no letter edge left at 2.2 s, no jump from 2.17 to 2.2 s. Then name the letter it flies through (the script prints it).

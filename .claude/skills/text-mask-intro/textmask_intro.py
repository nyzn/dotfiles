#!/usr/bin/env python3
"""Text-mask intro: the clip plays inside a big title, then the camera flies through one letter into the full picture.

usage: textmask_intro.py --text MAROKKO --video clip.mp4 --out intro.mp4 [--preview 0.6,1.6,2.2]

The clip itself is never scaled or moved: output = clip inside the letters, dimmed and blurred clip outside.
Once the zoom has ended the clip runs on untouched. Timing, font and zoom stay the same for every title.
Uses $FF / $FP for ffmpeg / ffprobe when set. Needs numpy, opencv, fonttools and cairocffi.
"""
import argparse, glob, json, math, os, subprocess, sys

FF = os.environ.get("FF") or "ffmpeg"
FP = os.environ.get("FP") or "ffprobe"
FONT_DIRS = ("~/Library/Fonts", "/Library/Fonts", "/System/Library/Fonts/Supplemental", "~/.fonts",
             "~/.local/share/fonts", "/usr/share/fonts", "/usr/local/share/fonts")
FONTS = ("Montserrat-ExtraBold.ttf", "Montserrat[[]wght].ttf", "Futura.ttc", "Inter-Bold.otf", "Inter-Bold.ttf",
         "DejaVuSans-Bold.ttf")


def die(msg):
    sys.exit(f"textmask_intro.py: {msg}")


try:
    import cairocffi as cairo, cv2, numpy as np
    from fontTools.pens.cairoPen import CairoPen
    from fontTools.ttLib import TTCollection, TTFont
except (ImportError, OSError) as e:
    die(f"{e}\n  python3 -m pip install numpy opencv-python-headless fonttools cairocffi   (macOS also: brew install cairo)")

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--text", required=True, help="one short word, set in capitals")
ap.add_argument("--video", required=True, help="SDR clip at least as long as the intro")
ap.add_argument("--out", required=True)
ap.add_argument("--font", help="font file; default: Montserrat ExtraBold, then Futura, Inter, DejaVu Sans")
ap.add_argument("--w", type=int, default=1080)
ap.add_argument("--h", type=int, default=1920)
ap.add_argument("--fps", type=float, default=30)
ap.add_argument("--width", type=float, default=0.80, help="title width as a share of the frame width")
ap.add_argument("--tracking", type=float, default=0.03, help="letter spacing in em")
ap.add_argument("--dur", type=float, default=2.4, help="output length in s; 0 = the whole clip")
ap.add_argument("--t_in", type=float, default=0.30, help="title faded in")
ap.add_argument("--t_zoom", type=float, default=1.10, help="zoom starts")
ap.add_argument("--t_full", type=float, default=2.20, help="full picture")
ap.add_argument("--ease", type=float, default=1.6, help="zoom ease-in exponent")
ap.add_argument("--bg_dim", type=float, default=0.32, help="brightness outside the letters (0 = black)")
ap.add_argument("--bg_blur", type=float, default=18, help="blur outside the letters (sigma in px)")
ap.add_argument("--preview", default="", help="comma list of times to save as OUT_<t>s.jpg")
a = ap.parse_args()
W, H = a.w, a.h
if not os.path.isfile(a.video):
    die(f"no such file: {a.video}")
if os.path.exists(a.out):
    die(f"{a.out} already exists; choose another --out")
if not 0 < a.t_in < a.t_zoom < a.t_full or (a.dur and a.dur < a.t_full):
    die("need 0 < t_in < t_zoom < t_full <= dur")

streams = json.loads(subprocess.run([FP, "-v", "error", "-show_streams", "-of", "json", a.video],
                                    capture_output=True, text=True).stdout or "{}").get("streams", [])
v = next((s for s in streams if s["codec_type"] == "video"), None) or die(f"{a.video} has no video stream")
has_audio = any(s["codec_type"] == "audio" for s in streams)
if v.get("color_transfer") in ("arib-std-b67", "smpte2084"):
    die("the clip is HDR; tonemap it to SDR first (video-editor skill, section 3)")


def load_font():
    path = a.font
    if not path:
        path = next((p for name in FONTS for d in FONT_DIRS
                     for p in glob.glob(f"{os.path.expanduser(d)}/**/{name}", recursive=True)), None)
    if not path or not os.path.isfile(path):
        die("no usable font found; pass one with --font")
    if path.endswith(".ttc"):
        fonts = TTCollection(path).fonts
        font = next((f for f in fonts if (f["name"].getDebugName(2) or "") == "Bold"), fonts[0])
    else:
        font = TTFont(path)
    if "fvar" in font:
        from fontTools.varLib.instancer import instantiateVariableFont
        font = instantiateVariableFont(font, {x.axisTag: 800 if x.axisTag == "wght" else x.defaultValue
                                              for x in font["fvar"].axes})
    return path, font


path, font = load_font()
text = a.text.upper().strip()
glyphset, cmap, upm = font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm
missing = [c for c in text if ord(c) not in cmap]
if missing or not text:
    die(f"{os.path.basename(path)} has no glyph for {' '.join(missing) or 'an empty title'}")
cap = getattr(font["OS/2"], "sCapHeight", 0) or int(upm * 0.7)
glyphs, x = [], 0.0
for ch in text:
    glyphs.append((cmap[ord(ch)], x))
    x += glyphset[cmap[ord(ch)]].width + a.tracking * upm
total = x - a.tracking * upm
k = a.width * W / total                              # font units -> pixels
x0, base = (W - total * k) / 2, H / 2 + cap * k / 2  # cap height centred on the frame


def mask(s=1.0, ax=W / 2, ay=H / 2, only=None):
    surf = cairo.ImageSurface(cairo.FORMAT_A8, W, H)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    ctx.translate(ax, ay); ctx.scale(s, s); ctx.translate(-ax, -ay)
    ctx.translate(x0, base); ctx.scale(k, -k)
    for i, (g, gx) in enumerate(glyphs):
        if only is None or i == only:
            ctx.save(); ctx.translate(gx, 0)
            glyphset[g].draw(CairoPen(glyphset, ctx))
            ctx.restore()
    ctx.set_source_rgba(0, 0, 0, 1); ctx.fill(); surf.flush()
    return np.frombuffer(surf.get_data(), np.uint8).reshape(H, surf.get_stride())[:, :W].copy()


# Fly through the thickest stroke near the middle of the word: that needs the least zoom to fill the frame.
best = None
for i in sorted({max(0, len(text) // 2 - 1), len(text) // 2, min(len(text) - 1, len(text) // 2 + 1)}):
    dist = cv2.distanceTransform((mask(only=i) > 127).astype(np.uint8), cv2.DIST_L2, 5)
    _, d, _, p = cv2.minMaxLoc(dist)
    if best is None or d > best[1]:
        best = (i, d, p)
target, radius, (ax, ay) = best
if radius < 4:
    die("the strokes are too thin to fly through; use a shorter title or a bolder font")
s_end = max(math.hypot(cx - ax, cy - ay) for cx in (0, W) for cy in (0, H)) / (radius - 1.5) * 1.08
first, last = math.ceil(a.t_zoom * a.fps), math.ceil(a.t_full * a.fps) - 1  # zoom frames; `last` is the last masked one


def params(i):
    if i < a.t_in * a.fps:
        u = i / (a.t_in * a.fps)
        e = u * u * (3 - 2 * u)
        return 0.95 + 0.05 * e, W / 2, H / 2, e
    if i < first:
        return 1.0, ax, ay, 1.0
    return math.exp(math.log(s_end) * ((i - first) / (last - first)) ** a.ease), ax, ay, 1.0


matrix = "bt601" if v.get("color_space") in ("smpte170m", "bt470bg") else "bt709"
full = v.get("color_range") == "pc" or v.get("pix_fmt", "").startswith("yuvj")
fit = (f"fps={a.fps},scale={W}:{H}:force_original_aspect_ratio=increase:in_color_matrix={matrix}:"
       f"in_range={'pc' if full else 'tv'},crop={W}:{H}")
length = ["-t", str(a.dur)] if a.dur else []
raw = ["-f", "rawvideo", "-pix_fmt", "rgb24"]
dec = subprocess.Popen([FF, "-v", "error", "-i", a.video, *length, "-vf", fit, *raw, "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen([FF, "-v", "error", "-y", *raw, "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-", "-i", a.video,
                        "-map", "0:v", "-map", "1:a:0?", *(["-af", "apad"] if has_audio else []), "-shortest", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
                        "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-c:a", "aac", "-b:a", "320k",
                        "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
previews = {round(float(t) * a.fps): t for t in a.preview.split(",") if t}
n = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    frame = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    if n <= last:
        s, cx, cy, fade = params(n)
        m = mask(s, cx, cy)
        if n == last and m.min() < 255:
            print("WARNING: letter edges still visible on the last zoom frame", file=sys.stderr)
        alpha = cv2.merge([cv2.convertScaleAbs(m, alpha=fade)] * 3)
        small = cv2.resize(frame, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        if a.bg_blur > 0:
            small = cv2.GaussianBlur(small, (0, 0), a.bg_blur / 4)
        outside = cv2.convertScaleAbs(cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR), alpha=a.bg_dim)
        frame = cv2.add(cv2.multiply(frame, alpha, scale=1 / 255), cv2.multiply(outside, 255 - alpha, scale=1 / 255))
    if n in previews:
        name = f"{os.path.splitext(a.out)[0]}_{previews[n]}s.jpg"
        cv2.imwrite(name, cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))
        print("preview", name)
    enc.stdin.write(frame.tobytes())
    n += 1
enc.stdin.close()
if dec.wait() or enc.wait():
    die("ffmpeg failed")
if n <= last:
    die(f"the clip has only {n / a.fps:.2f} s, the zoom ends at {a.t_full} s; use a longer clip or shorter times")
print(f"{a.out}: {n} frames, {os.path.basename(path)}, flies through '{text[target]}' (letter {target + 1}) up to {s_end * 100:.0f} %")

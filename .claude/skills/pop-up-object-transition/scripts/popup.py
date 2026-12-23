#!/usr/bin/env python3
"""Pop-Up Object Transition.
  popup.py frame  CLIP ZEIT BILD.png [B H]   Frame im Ausgabeformat speichern (zum Ablesen der Koordinaten)
  popup.py masken config.json                nur ausschneiden, Kontrollbild schreiben
  popup.py render config.json                Video, Kontrollbild und 3 Standbilder schreiben"""
import json, os, subprocess as sp, sys
import cv2, numpy as np

SR = 48000
KEG = next((d for d in ("/opt/homebrew/opt/ffmpeg-full/bin/", "/usr/local/opt/ffmpeg-full/bin/") if os.path.isdir(d)), "")  # macOS: ffmpeg-full liegt nicht im PATH, normales Homebrew-ffmpeg kann kein HDR (zscale)
FF, FP = (os.environ.get(v) or KEG + n for v, n in (("FF", "ffmpeg"), ("FP", "ffprobe")))

def standbild(p): return p.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"))

def info(p):
    j = json.loads(sp.check_output([FP, "-v", "error", "-show_streams", "-show_format", "-of", "json", p]))
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    w, h = v["width"], v["height"]
    rot = next((d["rotation"] for d in v.get("side_data_list", []) if "rotation" in d), 0)
    if abs(int(rot)) % 180 == 90: w, h = h, w
    a, b = map(int, v["avg_frame_rate"].split("/")) if v.get("avg_frame_rate", "0/0") != "0/0" else (30, 1)
    return dict(w=w, h=h, fps=a / b if a and b else 30, ton=any(s["codec_type"] == "audio" for s in j["streams"]),
                trc=v.get("color_transfer", ""), mat=v.get("color_space", "unknown"), rgb=v["pix_fmt"].startswith(("rgb", "bgr", "gbr", "pal")))

def lesen(p, W, H, fps, ab=0.0, nur=None):
    """Frames als BGR im Ausgabeformat (formatfuellend, mittig beschnitten)."""
    i, vf = info(p), []
    if i["trc"] in ("arib-std-b67", "smpte2084"):  # HDR (z. B. iPhone) nach SDR
        if b" zscale " not in sp.check_output([FF, "-hide_banner", "-filters"], stderr=sp.DEVNULL):
            sys.exit(f"{p} ist HDR, aber {FF} hat kein zscale. Auf dem Mac: brew install ffmpeg-full")
        vf.append("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
        i["mat"] = "bt709"
    mat = "" if i["rgb"] or i["mat"] not in ("unknown", "bt709") else (":in_color_matrix=bt709" if i["h"] >= 720 or i["mat"] == "bt709" else "")
    vf.append(f"fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase:flags=bicubic{mat},crop={W}:{H}")
    ein = ["-i", p] if standbild(p) else ["-ss", f"{ab:.6f}", "-i", p]
    pr = sp.Popen([FF, "-v", "error", *ein, "-an", "-vf", ",".join(vf), *(["-frames:v", str(nur)] if nur else []),
                   "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=sp.PIPE, stderr=sp.PIPE)
    n, voll = W * H * 3, False
    try:
        while len(b := pr.stdout.read(n)) == n:
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
        voll = True
    finally:
        pr.stdout.close(); fehler = pr.stderr.read().decode(errors="replace").strip(); pr.wait()
        # nach fruehem Abbruch meldet ffmpeg nur die geschlossene Pipe, das ist kein Fehler
        if voll and (pr.returncode or fehler): print(f"ACHTUNG: {p} liess sich nicht sauber lesen, Ergebnis kann zu kurz sein:\n{fehler[:400]}")

def bild(p, t, W, H, fps):
    f = next(lesen(p, W, H, fps, t, 1), None)
    if f is None: sys.exit(f"Kein Frame bei {t}s in {p} - Zeit liegt hinter dem Clip-Ende.")
    return f.copy()

def ton(p, ab=0.0):
    if not info_ton(p): return np.zeros((0, 2), np.float32)
    b = sp.check_output([FF, "-v", "error", "-ss", f"{ab:.6f}", "-i", p, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"])
    return np.frombuffer(b, np.float32).reshape(-1, 2).copy()

def info_ton(p):
    if standbild(p): return False
    return bool(sp.check_output([FP, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", p]).strip())

# ---------- Ausschneiden ----------
def flaeche(poly, W, H):
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.array(poly, np.int32)], 255)
    return m

def ausschneiden(e, voll, leer, vorn, feather):
    """RGBA in voller Bildgroesse. Quelle: fertiges PNG oder GrabCut, gestuetzt auf den Unterschied zu
    "leer" = Basisbild plus alle schon ausgeschnittenen Elemente dahinter."""
    H, W = voll.shape[:2]
    x, y, w, h = e.get("box") or cv2.boundingRect(np.array(e["polygon"], np.int32)) if "box" in e or "polygon" in e else (0, 0, W, H)
    if "png" in e:
        p = cv2.imread(e["png"], cv2.IMREAD_UNCHANGED)
        if p is None or p.ndim < 3 or p.shape[2] != 4: sys.exit(f"{e['png']}: braucht einen Alphakanal")
        if p.dtype == np.uint16: p = (p // 257).astype(np.uint8)
        if p.shape[:2] != (H, W):
            if "box" not in e: sys.exit(f"{e['png']}: ist nicht {W}x{H} gross, deshalb box [x, y, Breite, Hoehe] angeben")
            g = np.zeros((H, W, 4), np.uint8)
            if x < 0 or y < 0 or x + w > W or y + h > H: sys.exit(f"{e['name']}: box ragt aus dem Bild")
            g[y:y+h, x:x+w] = cv2.resize(p, (w, h), interpolation=cv2.INTER_AREA); p = g
        rgb, m = p[..., :3].copy(), (p[..., 3] > 0).astype(np.uint8) * 255
        if not m.any(): sys.exit(f"{e['png']}: ist komplett transparent")
    else:
        rgb = voll.copy()
        erlaubt = flaeche(e["polygon"], W, H) if "polygon" in e else cv2.rectangle(np.zeros((H, W), np.uint8), (x, y), (x+w-1, y+h-1), 255, -1)
        if vorn is not None: erlaubt[vorn > 0] = 0
        a, b = cv2.GaussianBlur(voll, (0, 0), 1.5).astype(np.float32), cv2.GaussianBlur(leer, (0, 0), 1.5).astype(np.float32)
        d = np.abs(a - b).max(2)
        r = (a + 8) / (b + 8)
        schatten = (r.max(2) < 1.03) & (r.min(2) > .35) & (r.max(2) - r.min(2) < .10)  # gleichmaessig dunkler = Schatten
        neu = (d > e["schwelle"]) & (erlaubt > 0)
        kern = cv2.erode((neu & ~schatten).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        gc = np.full((H, W), cv2.GC_BGD, np.uint8)
        gc[(erlaubt > 0)] = cv2.GC_PR_BGD
        gc[neu & ~schatten] = cv2.GC_PR_FGD
        gc[kern | (cv2.morphologyEx((neu & ~schatten & (d > 60)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0)] = cv2.GC_FGD  # auch duenne Teile wie Stiele
        rand = 60
        x0, y0, x1, y1 = max(0, x-rand), max(0, y-rand), min(W, x+w+rand), min(H, y+h+rand)
        t = gc[y0:y1, x0:x1].copy()
        if not np.isin(t, (1, 3)).any(): sys.exit(f"{e['name']}: nichts gefunden - box/polygon oder zeit pruefen")
        cv2.grabCut(voll[y0:y1, x0:x1].copy(), t, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
        m = np.zeros((H, W), np.uint8)
        m[y0:y1, x0:x1] = np.isin(t, (1, 3)).astype(np.uint8) * 255
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        if n < 2: sys.exit(f"{e['name']}: Maske leer - polygon enger ziehen oder PNG liefern")
        gr = st[1:, 4].max()
        m = np.isin(lab, [k for k in range(1, n) if st[k, 4] > .08 * gr]).astype(np.uint8) * 255
        n, lab, st, _ = cv2.connectedComponentsWithStats(255 - m)  # kleine Loecher schliessen
        for k in range(1, n):
            if st[k, 4] < .03 * gr: m[lab == k] = 255
        m = cv2.threshold(cv2.GaussianBlur(m, (0, 0), 1.5), 127, 255, cv2.THRESH_BINARY)[1]
    vor = m.copy()
    # Unterkante, die hinter dem Vordergrund steckt, nach unten verlaengern: sonst klafft beim Ueberschiessen eine Luecke
    if vorn is not None:
        L, unter = int(.045 * H), cv2.dilate(vorn, np.ones((13, 1), np.uint8)) > 0
        sp_alle = np.flatnonzero(m.any(0))
        fuss = [(c, np.flatnonzero(m[:, c])[-1]) for c in sp_alle]
        tief = cv2.erode(vorn, np.ones((25, 1), np.uint8)) > 0  # reicht das Bild schon weit dahinter, ist es vollstaendig
        fuss = [(c, u) for c, u in fuss if (unter[u, c] or unter[min(H-1, u+4), c]) and not tief[u, c]]
        if len(fuss) > .3 * len(sp_alle):  # nur wenn das Element wirklich dahinter steckt, nicht bei blosser Beruehrung
            zeilen, grenze = np.arange(H), []
            for seite, (c0, u0) in ((0, fuss[0]), (-1, fuss[-1])):  # Umriss links/rechts als Parabel weiterfuehren
                ys = np.array([y for y in range(max(0, u0 - 70), u0 - 5) if m[y].any()])
                xs = np.array([np.flatnonzero(m[y])[seite] for y in ys])
                kurve = np.polyfit(ys - u0, xs, 2) if len(ys) > 20 else (0, 0, c0)
                grenze.append(np.polyval(kurve, np.clip(zeilen - u0, -70, L)))
            for c, u in fuss:
                q = max(0, u - 5); drin = (c >= grenze[0][u:u+L]) & (c <= grenze[1][u:u+L])
                e_ = u + (len(drin) if drin.all() else int(np.argmin(drin)))
                rgb[q:u+L, c] = rgb[q, c]; m[q:e_, c] = 255
    if "png" in e:  # fertige Freistellung: weiche und halbtransparente Kanten (Haare, Glas) unveraendert uebernehmen
        al = np.where((m > 0) & (vor == 0), 255, p[..., 3]).astype(np.uint8)
        bx, by, bw, bh = cv2.boundingRect(m); s = np.s_[by:by+bh, bx:bx+bw]
        return dict(rgb=rgb[s], a=al[s], x=bx, y=by, w=bw, h=bh)
    # Saum entfernen: Randfarbe von innen uebernehmen, Kante ca. 1 px einziehen und weichzeichnen
    k3 = np.ones((3, 3), np.uint8)
    innen, aussen = cv2.erode(m, k3, iterations=3), cv2.dilate(m, k3, iterations=4)
    bx, by, bw, bh = cv2.boundingRect(aussen)
    s = np.s_[by:by+bh, bx:bx+bw]
    rgb[s] = cv2.inpaint(rgb[s].copy(), cv2.subtract(aussen, innen)[s], 3, cv2.INPAINT_TELEA)
    al = cv2.GaussianBlur(m, (0, 0), max(.5, feather * 1.2)).astype(np.float32) / 255
    al = (np.clip((al - .45) / .45, 0, 1) * 255).astype(np.uint8)
    return dict(rgb=rgb[s], a=al[s], x=bx, y=by, w=bw, h=bh)

# ---------- Bewegung ----------
def pose(f, unten=.12):
    """f = Frames seit Start, auf 30 fps bezogen. Rueckgabe: Versatz (Anteil Bildhoehe, + = unten), Groesse."""
    if f >= 20: return 0., 1.
    if f < 10:
        u = 1 - (1 - f / 10) ** 3
        return unten + (-.02 - unten) * u, .90 + .14 * u
    if f < 15:
        c = np.cos(np.pi / 2 * (f - 10) / 5)
        return -.02 * c, 1 + .04 * c
    n = np.sin(np.pi * (f - 15) / 5)
    return .003 * n, 1 - .004 * n

def auflegen(ziel, o, dy, s):
    H, W = ziel.shape[:2]
    ax, ay = o["w"] / 2, o["h"]  # Anker: Mitte unten
    X, Y = o["x"] + ax * (1 - s), o["y"] + ay * (1 - s) + dy * H
    x0, y0 = max(0, int(np.floor(X)) - 1), max(0, int(np.floor(Y)) - 1)
    x1, y1 = min(W, int(np.ceil(X + o["w"] * s)) + 1), min(H, int(np.ceil(Y + o["h"] * s)) + 1)
    if x1 <= x0 or y1 <= y0: return
    M = np.float32([[s, 0, X - x0], [0, s, Y - y0]])
    g = (x1 - x0, y1 - y0)
    rgb = cv2.warpAffine(o["rgb"], M, g, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    a = cv2.warpAffine(o["a"], M, g, flags=cv2.INTER_LINEAR).astype(np.float32)[..., None] / 255
    z = ziel[y0:y1, x0:x1]
    z[:] = np.rint(z * (1 - a) + rgb * a).astype(np.uint8)

# ---------- Ton ----------
def pop_ton(i):
    t = np.arange(int(.09 * SR)) / SR
    f0 = 420 * 2 ** (min(i, 12) / 12)  # jeder Pop einen Halbton hoeher
    ph = 2 * np.pi * np.cumsum(f0 * (1 + 1.1 * np.exp(-t / .012))) / SR
    s = np.sin(ph) * np.exp(-t / .022) * np.minimum(1, t / .0008)
    return s / np.abs(s).max()

def whoosh_ton(d):
    n = int(d * SR); t = np.linspace(0, 1, n)
    r = np.convolve(np.random.default_rng(1).standard_normal(n), np.hanning(48), "same")
    r -= np.convolve(r, np.ones(400) / 400, "same")
    s = r * np.sin(np.pi * t) ** 2
    return s / np.abs(s).max()

def dazu(sp_, i, s, db):
    i = int(i); e = min(len(sp_), i + len(s))
    if 0 <= i < e: sp_[i:e] += (s[:e-i] * 10 ** (db / 20)).reshape(-1, 1)

# ---------- Hauptprogramm ----------
def laden(cfg):
    c = json.load(open(cfg, encoding="utf-8")); os.chdir(os.path.dirname(os.path.abspath(cfg)))
    c["szene"] = c.get("szene")
    if c["szene"] and "freeze" not in c: sys.exit("freeze fehlt: Zeitpunkt in der Szene, an dem alle Elemente fertig stehen")
    if c["szene"] and standbild(c["szene"]): sys.exit("szene ist ein Standbild und kann nicht weiterlaufen: szene weglassen und das Bild als quelle der Elemente angeben")
    fest = standbild(c["basis"])
    i = info(c["szene"] or c["basis"])
    W, H = c.get("format") or (i["w"], i["h"]); c["W"], c["H"] = W // 2 * 2, H // 2 * 2
    c["fps"] = c.get("fps") or (info(c["szene"])["fps"] if c["szene"] else 30 if fest else info(c["basis"])["fps"])
    std = min((23.976, 24, 25, 29.97, 30, 50, 59.94, 60), key=lambda x: abs(x - c["fps"]))  # iPhone liefert z. B. 29.98
    c["fps"] = std if abs(std - c["fps"]) < .1 else round(c["fps"], 3)
    W, H, F = c["W"], c["H"], c["fps"]
    k = F / 30; ab = c.get("abstand", 5) * k; n = len(c["elemente"]); land = 15 * k
    if "beats" in c:       starts = [round(b * F) - round(land) for b in c["beats"]]
    else:
        s0 = round(c["beat"] * F) - round(land) if "beat" in c else c["start"] * F
        starts = [round(s0 + j * ab) for j in range(n)]
    if len(starts) != n: sys.exit("beats: genau ein Zeitpunkt pro Element")
    if min(starts) < 0: sys.exit("Erster Pop laege vor dem Clipanfang - start/beat spaeter setzen")
    c["starts"], c["landung"], c["ende"] = starts, [s + round(land) for s in starts], max(starts) + int(np.ceil(20 * k))
    c["leer"] = bild(c["basis"], max(0, (min(starts) - 1) / F), W, H, F)
    c["voll"] = bild(c["szene"], c["freeze"], W, H, F) if c["szene"] else None
    vorn = flaeche(c["vordergrund"], W, H) if c.get("vordergrund") else None
    c["vorn"] = vorn
    c["obj"], ref = [None] * n, c["leer"].copy()
    for j in sorted(range(n), key=lambda j: c["elemente"][j].get("ebene", j)):  # von hinten nach vorne
        e = c["elemente"][j]; e.setdefault("name", f"Element {j+1}"); e.setdefault("schwelle", c.get("schwelle", 20))
        if "quelle" in e or "zeit" in e: q = bild(e.get("quelle") or c["szene"], e.get("zeit", c.get("freeze", 0)), W, H, F)
        elif c["voll"] is not None: q = c["voll"]
        elif "png" in e: q = c["leer"]
        else: sys.exit(f"{e['name']}: weder szene noch quelle noch png angegeben")
        o = ausschneiden(e, q, c["leer"] if "quelle" in e else ref, vorn, c.get("feather", 1.5))
        o["ebene"] = e.get("ebene", j); c["obj"][j] = o
        if "quelle" in e or "zeit" in e:  # Saumbereich echt uebernehmen, sonst haelt das naechste Element ihn fuer sich
            t = np.zeros((H, W), np.uint8); t[o["y"]:o["y"]+o["h"], o["x"]:o["x"]+o["w"]] = o["a"]
            t = cv2.dilate(t, np.ones((9, 9), np.uint8)) > 0; ref[t] = q[t]
        else: auflegen(ref, o, 0, 1)
        if vorn is not None: ref[vorn > 0] = c["leer"][vorn > 0]
    return c

def kontrollbild(c, p):
    k = []
    for o in c["obj"]:
        a = o["a"].astype(np.float32)[..., None] / 255
        for bg in ((255, 0, 255), (20, 20, 20)):  # Magenta zeigt Hintergrundreste, Schwarz zeigt helle Saeume
            t = (o["rgb"] * a + np.float32(bg) * (1 - a)).astype(np.uint8)
            s = 420 / max(t.shape[:2]); t = cv2.resize(t, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
            z = np.full((440, 440, 3), bg, np.uint8); z[10:10+t.shape[0], 10:10+t.shape[1]] = t; k.append(z)
    cv2.imwrite(p, np.vstack([np.hstack(k[0::2]), np.hstack(k[1::2])]))

def render(c):
    W, H, F, E = c["W"], c["H"], c["fps"], c["ende"]
    aus = c.get("ausgabe", "popup.mp4"); stamm = os.path.splitext(aus)[0]
    kontrollbild(c, stamm + "_masken.png")
    if c["voll"] is not None:
        frei = np.full((H, W), 255, np.uint8)
        for o in c["obj"]: frei[max(0, o["y"]-40):o["y"]+o["h"]+40, max(0, o["x"]-40):o["x"]+o["w"]+40] = 0
        if frei.any():
            d = cv2.mean(cv2.absdiff(cv2.GaussianBlur(c["leer"], (0, 0), 3), cv2.GaussianBlur(c["voll"], (0, 0), 3)), frei)[:3]
            print(f"Hintergrund Basis/Szene: Abweichung {max(d):.1f}/255" + ("  ACHTUNG: Kamera oder Licht weicht ab, Uebergang wird sichtbar" if max(d) > 6 else "  ok"))
    v = stamm + "_stumm.mp4"
    enc = sp.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(F), "-i", "-",
                    "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "17", "-preset", "medium",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", v], stdin=sp.PIPE)
    ordnung = sorted(range(len(c["obj"])), key=lambda j: c["obj"][j]["ebene"])
    def szene(i, f):
        if i < min(c["starts"]): return f
        z = f.copy()
        for j in ordnung:
            if i >= c["starts"][j]: auflegen(z, c["obj"][j], *pose((i - c["starts"][j]) * 30 / F, c.get("unten", .12)))
        if c["vorn"] is not None: z[c["vorn"] > 0] = f[c["vorn"] > 0]
        return z
    n, letzt = 0, None
    for f in lesen(c["basis"], W, H, F):
        if c["szene"] and n > E: break
        letzt = f; enc.stdin.write(szene(n, f).tobytes()); n += 1
    if letzt is None: sys.exit(f"{c['basis']}: kein Bild lesbar")
    if not c["szene"] and standbild(c["basis"]): E += round(c.get("nachlauf", 2) * F)  # Standbild: Ergebnis noch stehen lassen
    if n <= E and not standbild(c["basis"]): print(f"Hinweis: Basisclip endet vor dem letzten Pop, letztes Bild wird {E + 1 - n} Frames gehalten")
    while n <= E: enc.stdin.write(szene(n, letzt).tobytes()); n += 1
    if c["szene"]:
        fertig, g = szene(E, letzt), c.get("angleichen", 4)  # gleicht Schatten/Kanten unauffaellig an die echte Szene an
        for i, f in enumerate(lesen(c["szene"], W, H, F, c["freeze"])):
            if i == 0: continue
            if i <= g: f = cv2.addWeighted(f, i / (g + 1), fertig, 1 - i / (g + 1), 0)
            enc.stdin.write(f.tobytes()); n += 1
    enc.stdin.close()
    if enc.wait(): sys.exit("Encoder-Fehler")
    N = int(n * SR / F); spur = np.zeros((N, 2), np.float32)
    schnitt = int((E + 1) * SR / F) if c["szene"] else N
    a = ton(c["basis"])[:schnitt]; spur[:len(a)] = a
    if c["szene"]:
        b = ton(c["szene"], c["freeze"] + 1 / F)[:N - schnitt]; r = min(480, len(b))
        spur[schnitt-480:schnitt] *= np.linspace(1, 0, 480)[:, None]
        if r: b[:r] *= np.linspace(0, 1, r)[:, None]
        spur[schnitt:schnitt+len(b)] = b
    if c.get("musik"):
        m = ton(c["musik"])[:N]; spur[:len(m)] += m * 10 ** (c.get("musik_db", 0) / 20)
    if c.get("sound", True):
        for j, l in enumerate(c["landung"]): dazu(spur, round(l * SR / F), pop_ton(j), c.get("pop_db", -14))
    if c.get("whoosh"):
        for s in c["starts"]: dazu(spur, round(s * SR / F), whoosh_ton(1 / 3), c.get("pop_db", -14) - 10)
    sp_max = np.abs(spur).max(); spur *= min(1, .95 / max(sp_max, 1e-9))
    sp.run([FF, "-v", "error", "-y", "-i", v, "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", aus], input=spur.astype(np.float32).tobytes(), check=True)
    os.remove(v)
    mitte = (c["starts"][len(c["starts"]) // 2] + round(6 * F / 30))
    for name, i in (("1_vorher", min(c["starts"]) - 1), ("2_mitte", mitte), ("3_ende", min(n - 1, c["ende"] + 6))):
        sp.run([FF, "-v", "error", "-y", "-ss", f"{max(0, i) / F:.6f}", "-i", aus, "-frames:v", "1", f"{stamm}_{name}.png"], check=True)
    for e, s, l in zip(c["elemente"], c["starts"], c["landung"]): print(f"{e['name']}: Start Frame {s}, Landung + Pop-Sound Frame {l} ({l / F:.3f}s)")
    print(f"{aus}: {W}x{H}, {F} fps, {n} Frames; Effekt {(c['ende'] - min(c['starts'])) / F:.2f}s")

if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    if sys.argv[1] == "frame":
        i = info(sys.argv[2]); W, H = map(int, sys.argv[5:7]) if len(sys.argv) > 6 else (i["w"], i["h"])
        cv2.imwrite(sys.argv[4], bild(sys.argv[2], float(sys.argv[3]), W, H, i["fps"]))
    else:
        c = laden(sys.argv[2])
        kontrollbild(c, os.path.splitext(c.get("ausgabe", "popup.mp4"))[0] + "_masken.png") if sys.argv[1] == "masken" else render(c)

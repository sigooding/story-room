"""NINE MINUTES OF HOT — the picture.

Four plates, four slow moves, the mix underneath. The camera never cuts on a
word; every dissolve lands in a silence. Title burns in over the six seconds of
running water before she speaks, and is gone before she does.

    python3 makevideo.py     # -> release/nine_minutes_of_hot.mp4
"""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1280, 720, 24
HERE = os.path.dirname(os.path.abspath(__file__))
TMP = "/tmp/claude-0/s/001815939808/scratchpad/nm"
os.makedirs(TMP, exist_ok=True)

AUDIO = "release/nine_minutes_of_hot.mp3"
DUR = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries",
    "format=duration", "-of", "csv=p=0", AUDIO],
    capture_output=True, text=True).stdout)

XF = 2.0  # dissolve
# (plate, seconds held, move)
SHOTS = [
    ("art/01_the_bathroom.jpg", 100.0, "in"),
    ("art/02_the_club.png",      70.0, "out"),
    ("art/02_hotel_room.png",    80.0, "right"),
    ("art/03_the_terminal.png", DUR - 250.0 + XF, "in"),
]

# --- prepare oversized sources so the move never softens ------------------
for i, (src, _, _) in enumerate(SHOTS):
    im = Image.open(src).convert("RGB")
    s = max(2560 / im.width, 1440 / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    l = (im.width - 2560) // 2
    t = (im.height - 1440) // 2
    im.crop((l, t, l + 2560, t + 1440)).save(f"{TMP}/p{i}.png")

# --- the title, drawn once --------------------------------------------- 
def font(sz, path="/usr/share/fonts/truetype/inter/InterDisplay-Black.ttf"):
    for p in (path,
              "/usr/share/fonts/truetype/inter/Inter-Black.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()

card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(card)
f1, f2 = font(74), font(74)
sm = font(19)
def centre(txt, fnt, y, fill):
    w = d.textbbox((0, 0), txt, font=fnt)[2]
    d.text(((W - w) / 2, y), txt, font=fnt, fill=fill)
centre("NINE MINUTES", f1, 250, (233, 227, 214, 255))
centre("OF HOT", f2, 330, (201, 143, 60, 255))
sub = "A SHORT STORY  ·  1976"
w = d.textbbox((0, 0), sub, font=sm)[2]
d.text(((W - w) / 2, 440), sub, font=sm, fill=(154, 148, 136, 235))
card.save(f"{TMP}/title.png")

# --- one zoompan per shot ------------------------------------------------
def move(kind, n):
    if kind == "in":
        return (f"zoompan=z='min(1.0+0.00022*on,1.14)':d={n}"
                ":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'")
    if kind == "out":
        return (f"zoompan=z='max(1.14-0.00022*on,1.0)':d={n}"
                ":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'")
    return (f"zoompan=z='1.10':d={n}"
            f":x='(iw-iw/zoom)*(0.30+0.40*on/{n})':y='ih/2-(ih/zoom/2)'")

ins, filt, labels = [], [], []
for i, (_, hold, kind) in enumerate(SHOTS):
    n = int(round((hold + (XF if i else 0)) * FPS))
    ins += ["-loop", "1", "-framerate", str(FPS), "-t", f"{n/FPS:.3f}",
            "-i", f"{TMP}/p{i}.png"]
    filt.append(f"[{i}:v]{move(kind,n)},scale={W}:{H},setsar=1,format=yuv420p[v{i}]")
    labels.append(f"[v{i}]")

ins += ["-loop", "1", "-framerate", str(FPS), "-t", "9", "-i", f"{TMP}/title.png"]
ins += ["-i", AUDIO]
TITLE_IDX, AUDIO_IDX = len(SHOTS), len(SHOTS) + 1

chain, prev, off = [], "[v0]", 0.0
for i in range(1, len(SHOTS)):
    off += SHOTS[i - 1][1] - (0 if i == 1 else 0)
    out = f"[x{i}]"
    chain.append(f"{prev}{labels[i]}xfade=transition=fade:duration={XF}"
                 f":offset={off - XF if i > 1 else off}{out}")
    prev = out
filt += chain

# title over the opening, then gone; black at both ends
filt.append(f"[{TITLE_IDX}:v]format=rgba,fade=t=in:st=0.6:d=1.6:alpha=1,"
            f"fade=t=out:st=6.0:d=1.8:alpha=1,setpts=PTS-STARTPTS[ttl]")
filt.append(f"{prev}[ttl]overlay=0:0:eof_action=pass[withtitle]")
filt.append(f"[withtitle]fade=t=in:st=0:d=2.5,"
            f"fade=t=out:st={DUR-5.0:.2f}:d=5.0,"
            f"noise=alls=5:allf=t+u,eq=saturation=0.92:contrast=1.04[vout]")

cmd = ["ffmpeg", "-y", "-loglevel", "error", "-stats"] + ins + [
    "-filter_complex", ";".join(filt),
    "-map", "[vout]", "-map", f"{AUDIO_IDX}:a",
    "-c:v", "libx264", "-preset", "medium", "-crf", "20",
    "-pix_fmt", "yuv420p", "-r", str(FPS),
    "-c:a", "aac", "-b:a", "192k",
    "-t", f"{DUR:.3f}", "-movflags", "+faststart",
    "release/nine_minutes_of_hot.mp4"]
print("rendering %.1f s ..." % DUR)
subprocess.run(cmd, check=True)
print("done")

"""Neofetch-style ID badge for the GitHub profile README (light + dark SVG).

Runs in GitHub Actions. Photo for the halftone portrait:
  1) photo.jpg in the repo root (best: plain background, face centered)
  2) otherwise your GitHub avatar
  3) otherwise a "BC" monogram
"""
import base64
import calendar
import datetime
import io
import os
import urllib.request

import cv2
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont

USER = "bobcermak"
# Fill in (year, month, day) to show "Uptime" as your age, otherwise "Status" is shown.
BIRTHDATE = None

LINE = 58  # characters per info row

INFO = [
    ("OS", "Windows 11"),
    ("UPTIME", None),  # replaced by Uptime or Status
    ("Host", "bobcermak.cz"),
    ("Kernel", "Full-Stack Developer | Freelancer"),
    ("IDE", "VS Code + Claude Code"),
    None,
    ("Languages.Programming", "TypeScript, C#, Python, SQL"),
    ("Languages.Frameworks", "Next.js, React Native, .NET"),
    ("Languages.Real", "Czech, English"),
    None,
    ("Hobbies.Software", "AI agents, Raspberry Pi, UI"),
    ("Hobbies.Real", "drones, snowboarding, hockey"),
    None,
]
CONTACT = [
    ("Email", "bob.cermak.dev@gmail.com"),
    ("Website", "bobcermak.cz"),
    ("GitHub", "bobcermak"),
    ("Based", "Liberec, Czechia"),
]

THEMES = {
    # green palette
    "dark": dict(bg="#0f1411", border="#22302a", text="#e3ece5", user="#c5e384", host="#8ab98f",
                 key="#7fcf8a", val="#c5e384", sep="#34473b", ascii="#8ab98f"),
    "light": dict(bg="#f6faf5", border="#dbe8d8", text="#14261a", user="#2f7a3a", host="#5f9a66",
                  key="#4f8a57", val="#1f5f2a", sep="#c3d6bf", ascii="#3f7f4a"),
}


def uptime():
    if not BIRTHDATE:
        return None
    b = datetime.date(*BIRTHDATE)
    now = datetime.date.today()
    years = now.year - b.year - ((now.month, now.day) < (b.month, b.day))
    last = datetime.date(b.year + years, b.month, b.day)
    months, cur = 0, last
    while True:
        y, m = cur.year + cur.month // 12, cur.month % 12 + 1
        nxt = datetime.date(y, m, min(b.day, calendar.monthrange(y, m)[1]))
        if nxt > now:
            break
        cur, months = nxt, months + 1
    return f"{years} yr(s), {months} mo(s), {(now - cur).days} day(s)"


def github_stats():
    token = os.environ.get("ACCESS_TOKEN") or os.environ.get("GITHUB_TOKEN")
    stats = dict(repos="-", stars="-", commits="-", followers="-", prs="-", issues="-")
    if token:
        q = """query($login:String!){user(login:$login){
          followers{totalCount} pullRequests{totalCount} issues{totalCount}
          repositories(first:100,ownerAffiliations:OWNER){totalCount nodes{stargazers{totalCount}}}
          contributionsCollection{totalCommitContributions restrictedContributionsCount}}}"""
        try:
            r = requests.post("https://api.github.com/graphql", timeout=15,
                              json={"query": q, "variables": {"login": USER}},
                              headers={"Authorization": f"bearer {token}"})
            u = r.json()["data"]["user"]
            c = u["contributionsCollection"]
            stats = dict(
                repos=u["repositories"]["totalCount"],
                stars=sum(n["stargazers"]["totalCount"] for n in u["repositories"]["nodes"] if n),
                commits=c["totalCommitContributions"] + c["restrictedContributionsCount"],
                followers=u["followers"]["totalCount"],
                prs=u["pullRequests"]["totalCount"],
                issues=u["issues"]["totalCount"],
            )
            return stats
        except Exception as e:  # noqa: BLE001
            print("GraphQL failed, falling back to REST:", e)
    try:
        u = requests.get(f"https://api.github.com/users/{USER}", timeout=15).json()
        repos = requests.get(f"https://api.github.com/users/{USER}/repos?per_page=100", timeout=15).json()
        stats.update(repos=u["public_repos"], followers=u["followers"],
                     stars=sum(r["stargazers_count"] for r in repos))
    except Exception as e:  # noqa: BLE001
        print("REST failed:", e)
    return stats


FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"]


def monogram(dark):
    bg, fg = ("black", "white") if dark else ("white", "black")
    img = Image.new("RGB", (500, 400), bg)
    d = ImageDraw.Draw(img)
    font = None
    for path in FONTS:
        try:
            font = ImageFont.truetype(path, 190); break
        except OSError:
            pass
    d.text((250, 200), "BČ", fill=fg, font=font or ImageFont.load_default(), anchor="mm")
    return img


def load_photo(dark):
    if os.path.exists("photo.jpg"):
        return Image.open("photo.jpg")
    if os.environ.get("USE_AVATAR", "1") == "1":
        try:
            data = urllib.request.urlopen(f"https://github.com/{USER}.png?size=460", timeout=15).read()
            return Image.open(io.BytesIO(data))
        except Exception:  # noqa: BLE001
            pass
    return monogram(dark)


def halftone(dark, box_w=355, box_h=500, pitch=5):
    """Face-cropped halftone portrait as a base64 PNG (dots sized by brightness)."""
    img = load_photo(dark).convert("RGB")
    gray = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY)
    H, W = gray.shape

    # 1) crop around the face (fallback: centre)
    aspect = box_w / box_h
    try:
        faces = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml") \
            .detectMultiScale(gray, 1.1, 5, minSize=(W // 8, W // 8))
    except Exception:  # noqa: BLE001
        faces = []
    if len(faces):
        fx, fy, fw, fh = max(faces, key=lambda f: f[2] * f[3])
        cx, cy = fx + fw / 2, fy + fh * 0.62
        cw = fw * 2.0
    else:
        cx, cy, cw = W / 2, H / 2, W * 0.8
    ch = cw / aspect
    cw, ch = min(cw, W, H * aspect), min(ch, H, W / aspect)
    x0 = int(min(max(cx - cw / 2, 0), W - cw)); y0 = int(min(max(cy - ch * 0.45, 0), H - ch))
    crop = gray[y0:y0 + int(ch), x0:x0 + int(cw)]

    # 2) local contrast, then fade the busy background with an oval mask
    cols, rows = box_w // pitch, box_h // pitch
    crop = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(4, 4)).apply(crop)
    small = cv2.resize(crop, (cols, rows), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    yy, xx = np.mgrid[0:rows, 0:cols]
    d = ((xx - cols / 2) / (cols * 0.46)) ** 2 + ((yy - rows * 0.45) / (rows * 0.5)) ** 2
    mask = np.clip(1.6 - d * 1.1, 0, 1)
    small = np.clip((small - small.min()) / (np.ptp(small) + 1e-6), 0, 1)
    ink = small if dark else 1 - small  # dark theme: light = big dots
    ink = ink ** 1.15 * mask

    # 3) draw dots (4x supersampled)
    S = 4
    t = THEMES["dark" if dark else "light"]
    hexrgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))  # noqa: E731
    canvas = Image.new("RGB", (box_w * S, box_h * S), hexrgb(t["bg"]))
    dr = ImageDraw.Draw(canvas)
    fg, hi = hexrgb(t["ascii"]), hexrgb(t["val"])
    for r in range(rows):
        for c in range(cols):
            v = float(ink[r, c])
            if v < 0.06:
                continue
            rad = v * pitch * 0.62 * S
            px, py = (c + 0.5) * pitch * S, (r + 0.5) * pitch * S
            col = tuple(int(a + (b - a) * v) for a, b in zip(fg, hi))
            dr.ellipse((px - rad, py - rad, px + rad, py + rad), fill=col)
    canvas = canvas.resize((box_w, box_h), Image.Resampling.LANCZOS)
    buf = io.BytesIO(); canvas.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


def row(key, val, total):
    val = f"{val:,}" if isinstance(val, int) else str(val)
    if "." in key:
        a, b = key.split(".")
        k = f'<tspan class="key">{a}</tspan>.<tspan class="key">{b}</tspan>:'
    else:
        k = f'<tspan class="key">{key}</tspan>:'
    dots = total - len(key) - 1 - len(val)
    d = {0: "", 1: " ", 2: ". "}[max(0, dots)] if dots <= 2 else " " + "." * (dots - 2) + " "
    return f'{k}<tspan class="cc">{d}</tspan><tspan class="value">{val}</tspan>'


def build(theme, stats, up):
    t = THEMES[theme]
    art = halftone(theme == "dark")
    p = []
    p.append('<svg xmlns="http://www.w3.org/2000/svg" font-family="ConsolasFallback,Consolas,\'SF Mono\',Menlo,monospace" '
             'width="985px" height="530px" font-size="16px">')
    p.append(f"""<defs><style>
@font-face{{src:local('Consolas'),local('Consolas Bold');font-family:'ConsolasFallback';font-display:swap;size-adjust:109%}}
.key{{fill:{t['key']}}}.value{{fill:{t['val']}}}.cc{{fill:{t['sep']}}}.user{{fill:{t['user']}}}.host{{fill:{t['host']}}}
text,tspan{{white-space:pre}}
</style></defs>""")
    p.append(f'<rect width="985px" height="530px" fill="{t["bg"]}" rx="15" stroke="{t["border"]}" stroke-width="1"/>')
    p.append('<clipPath id="pc"><rect x="15" y="15" width="355" height="500" rx="10"/></clipPath>')
    p.append(f'<image x="15" y="15" width="355" height="500" clip-path="url(#pc)" href="data:image/png;base64,{art}"/>')

    p.append(f'<text x="390" y="30" fill="{t["text"]}">')
    p.append(f'<tspan x="390" y="30"><tspan class="user">bob</tspan>@<tspan class="host">cermak</tspan> '
             f'<tspan class="cc">{"-" * (LINE + 2 - 11)}</tspan></tspan>')
    y = 50
    p.append(f'<tspan x="390" y="{y}" class="cc">. </tspan>')
    y += 20
    for item in INFO:
        if item is None:
            p.append(f'<tspan x="390" y="{y}" class="cc">. </tspan>')
        else:
            k, v = item
            if k == "UPTIME":
                k, v = ("Uptime", up) if up else ("Status", "Open for freelance projects")
            p.append(f'<tspan x="390" y="{y}" class="cc">. </tspan>{row(k, v, LINE)}')
        y += 20
    p.append(f'<tspan x="390" y="{y}">- Contact <tspan class="cc">{"-" * (LINE + 2 - 10)}</tspan></tspan>')
    y += 20
    for k, v in CONTACT:
        p.append(f'<tspan x="390" y="{y}" class="cc">. </tspan>{row(k, v, LINE)}')
        y += 20
    p.append(f'<tspan x="390" y="{y}" class="cc">. </tspan>')
    y += 20
    p.append(f'<tspan x="390" y="{y}">- GitHub Stats <tspan class="cc">{"-" * (LINE + 2 - 15)}</tspan></tspan>')
    y += 20
    for (k1, v1), (k2, v2) in [(("Repos", stats["repos"]), ("Stars", stats["stars"])),
                               (("Commits", stats["commits"]), ("Followers", stats["followers"])),
                               (("PRs", stats["prs"]), ("Issues", stats["issues"]))]:
        p.append(f'<tspan x="390" y="{y}" class="cc">. </tspan>{row(k1, v1, 25)} | {row(k2, v2, 30)}')
        y += 20
    p.append("</text>")
    p.append("</svg>")
    return "\n".join(p), y


def main():
    stats, up = github_stats(), uptime()
    for theme in ("light", "dark"):
        svg, _ = build(theme, stats, up)
        with open(f"id_badge_{theme}.svg", "w", encoding="utf-8") as f:
            f.write(svg)


if __name__ == "__main__":
    main()

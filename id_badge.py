"""Neofetch-style ID badge for the GitHub profile README (light + dark SVG).

Runs in GitHub Actions every hour. Photo for the ASCII portrait:
  1) photo.jpg in the repo root (best: plain background, face centered)
  2) otherwise your GitHub avatar
  3) otherwise a "BC" monogram
"""
import calendar
import datetime
import io
import os
import urllib.request

import requests
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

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
    # palette from bobcermak.cz
    "dark": dict(bg="#111111", border="#262626", text="#e6e4e2", user="#cebeec", host="#8ab98f",
                 key="#f3ccb2", val="#96ace8", sep="#4a4847", ascii="#cebeec"),
    "light": dict(bg="#fafaf8", border="#e6e4e2", text="#111111", user="#6f86d6", host="#4f8a57",
                  key="#b8794a", val="#4f63b0", sep="#cfcdcb", ascii="#6f5fa0"),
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


def ascii_art(dark, width=36, height=25):
    img = load_photo(dark)
    img = img.convert("RGB")
    w, h = img.size
    aspect = 1.25
    if w / h > aspect:
        nw = int(h * aspect); img = img.crop(((w - nw) / 2, 0, (w + nw) / 2, h))
    else:
        nh = int(w / aspect); img = img.crop((0, (h - nh) / 2, w, (h + nh) / 2))
    bg = img.getpixel((0, 0))
    img = ImageEnhance.Contrast(img).enhance(1.4).resize((width, height), Image.Resampling.LANCZOS)
    chars = " .:-=+*#%@" if dark else "@%#*+=-:. "
    out = []
    for y in range(height):
        row = []
        for x in range(width):
            r, g, b = img.getpixel((x, y))
            if ((r - bg[0]) ** 2 + (g - bg[1]) ** 2 + (b - bg[2]) ** 2) ** 0.5 < 45:
                row.append("&#160;"); continue
            gray = 0.299 * r + 0.587 * g + 0.114 * b
            ch = chars[min(int(gray / 256 * len(chars)), len(chars) - 1)]
            row.append({"<": "&lt;", ">": "&gt;", "&": "&amp;", " ": "&#160;"}.get(ch, ch))
        out.append("".join(row))
    return out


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
    art = ascii_art(theme == "dark")
    p = []
    p.append('<svg xmlns="http://www.w3.org/2000/svg" font-family="ConsolasFallback,Consolas,\'SF Mono\',Menlo,monospace" '
             'width="985px" height="530px" font-size="16px">')
    p.append(f"""<defs><style>
@font-face{{src:local('Consolas'),local('Consolas Bold');font-family:'ConsolasFallback';font-display:swap;size-adjust:109%}}
.key{{fill:{t['key']}}}.value{{fill:{t['val']}}}.cc{{fill:{t['sep']}}}.user{{fill:{t['user']}}}.host{{fill:{t['host']}}}
text,tspan{{white-space:pre}}
</style></defs>""")
    p.append(f'<rect width="985px" height="530px" fill="{t["bg"]}" rx="15" stroke="{t["border"]}" stroke-width="1"/>')
    p.append(f'<text x="15" y="30" fill="{t["ascii"]}">')
    for i, line in enumerate(art):
        p.append(f'<tspan x="15" y="{30 + i * 20}">{line}</tspan>')
    p.append("</text>")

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

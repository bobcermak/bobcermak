"""Live status desk SVG: Prague time decides day/night, coffee steams if you pushed in the last 2 hours."""
import datetime
import json
import urllib.request
from zoneinfo import ZoneInfo

USER = "bobcermak"


def recently_pushed():
    try:
        req = urllib.request.Request(f"https://api.github.com/users/{USER}/events/public",
                                     headers={"User-Agent": "Mozilla/5.0"})
        events = json.loads(urllib.request.urlopen(req, timeout=15).read().decode())
        if events:
            last = datetime.datetime.strptime(events[0]["created_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
            return (datetime.datetime.now(datetime.timezone.utc) - last).total_seconds() < 7200
    except Exception:  # noqa: BLE001
        pass
    return False


def generate(now=None, steaming=None):
    now = now or datetime.datetime.now(ZoneInfo("Europe/Prague"))
    steaming = recently_pushed() if steaming is None else steaming
    day = 6 <= now.hour < 18

    # green palette
    wall = "#f6faf5" if day else "#0f1612"
    wall2 = "#eaf3e8" if day else "#16211a"
    sky_top, sky_bot = ("#a8d8b0", "#e3f2e1") if day else ("#08110b", "#1c3324")
    frame = "#cfe0cb" if day else "#2c4434"
    desk, desk_top = ("#6f9f75", "#8ab98f") if day else ("#2f5237", "#3e6a47")
    text = "#5f7a64" if day else "#7f9a84"
    glow = "#8ab98f" if day else "#c5e384"

    sky_body = ('<circle cx="470" cy="78" r="18" fill="#e9f5b8"/>'
                '<circle cx="470" cy="78" r="28" fill="#c5e384" opacity=".3"><animate attributeName="r" values="26;32;26" dur="4s" repeatCount="indefinite"/></circle>'
                if day else
                '<circle cx="470" cy="76" r="15" fill="#e9f5d8"/><circle cx="477" cy="71" r="14" fill="url(#sky)"/>')
    stars = "" if day else "".join(
        f'<circle cx="{x}" cy="{y}" r="1.3" fill="#fff"><animate attributeName="opacity" values=".2;1;.2" dur="{d}s" repeatCount="indefinite"/></circle>'
        for x, y, d in [(375, 60, 3), (395, 120, 4), (420, 70, 2.5), (505, 125, 3.5), (515, 55, 2.8), (410, 140, 4.2)])
    # little drone on patrol during the day
    drone = ('<g><animateTransform attributeName="transform" type="translate" values="0 0;40 -8;80 0;40 6;0 0" dur="9s" repeatCount="indefinite"/>'
             '<rect x="368" y="118" width="22" height="7" rx="3" fill="#111"/>'
             '<path d="M366 118h-8m40 0h-8" stroke="#111" stroke-width="2"/>'
             '<ellipse cx="358" cy="116" rx="8" ry="1.6" fill="#111" opacity=".6"><animate attributeName="rx" values="8;3;8" dur=".2s" repeatCount="indefinite"/></ellipse>'
             '<ellipse cx="398" cy="116" rx="8" ry="1.6" fill="#111" opacity=".6"><animate attributeName="rx" values="3;8;3" dur=".2s" repeatCount="indefinite"/></ellipse>'
             '<circle cx="379" cy="127" r="2" fill="#c5e384"/></g>') if day else ""

    steam = ""
    if steaming:
        steam = "".join(
            f'<path d="M{x} 182 Q {x-10} 162 {x} 142 T {x} 122" stroke="{"#cfe0cb" if day else "#c5e384"}" stroke-width="3" fill="none" opacity="{o}" stroke-linecap="round">'
            f'<animate attributeName="d" values="M{x} 182 Q {x-10} 162 {x} 142 T {x} 122;M{x} 182 Q {x+10} 162 {x} 142 T {x} 122;M{x} 182 Q {x-10} 162 {x} 142 T {x} 122" dur="{dur}s" repeatCount="indefinite"/></path>'
            for x, o, dur in [(140, .7, 3), (155, .45, 4)])

    code = [(248, 160, 296, "#8ab98f"), (248, 171, 318, "#c5e384"), (258, 182, 330, "#e3ece5"),
            (258, 193, 288, "#5fbf6e"), (248, 204, 306, "#a6d9a0")]
    code_svg = "".join(
        f'<line x1="{a}" y1="{y}" x2="{b}" y2="{y}" stroke="{c}" stroke-width="3" stroke-linecap="round">'
        f'<animate attributeName="x2" values="{a};{b};{b}" keyTimes="0;.4;1" dur="4s" begin="{i*0.35}s" repeatCount="indefinite"/></line>'
        for i, (a, y, b, c) in enumerate(code))

    lamp = ('<circle cx="502" cy="154" r="7" fill="#e9f5b8"/>'
            '<path d="M488 156 L460 232 H548 L516 156Z" fill="#c5e384" opacity=".12"/>') if not day else ""
    h = now.hour
    period = "morning" if 5 <= h < 12 else "afternoon" if 12 <= h < 17 else "evening" if 17 <= h < 22 else "night"
    status = f"Status Desk | Prague, CZ | {period}"
    pushed = '<text x="580" y="40" font-family="monospace" font-size="11" fill="#8ab98f" text-anchor="end">[recently pushed, coffee is hot]</text>' if steaming else ""

    svg = f"""<svg width="600" height="300" viewBox="0 0 600 300" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky_top}"/><stop offset="1" stop-color="{sky_bot}"/></linearGradient>
    <linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{wall}"/><stop offset="1" stop-color="{wall2}"/></linearGradient>
    <radialGradient id="glow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="{glow}" stop-opacity=".28"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>
    <filter id="sh"><feDropShadow dx="0" dy="4" stdDeviation="5" flood-color="#14321c" flood-opacity=".18"/></filter>
    <clipPath id="win"><rect x="350" y="40" width="180" height="120" rx="12"/></clipPath>
    <clipPath id="card"><rect width="600" height="300" rx="18"/></clipPath>
  </defs>
  <g clip-path="url(#card)">
  <rect width="600" height="300" fill="url(#wall)"/>
  <g clip-path="url(#win)"><rect x="350" y="40" width="180" height="120" fill="url(#sky)"/>{stars}{sky_body}{drone}
    <path d="M350 160 L390 128 L420 146 L460 112 L500 140 L530 122 V160Z" fill="{"#5f9a66" if day else "#1e3a26"}" opacity=".7"/></g>
  <rect x="350" y="40" width="180" height="120" rx="12" fill="none" stroke="{frame}" stroke-width="6"/>
  <line x1="440" y1="40" x2="440" y2="160" stroke="{frame}" stroke-width="4"/>
  <line x1="350" y1="100" x2="530" y2="100" stroke="{frame}" stroke-width="4"/>

  <rect x="50" y="232" width="500" height="80" fill="{desk}" rx="6" filter="url(#sh)"/>
  <rect x="30" y="222" width="540" height="14" fill="{desk_top}" rx="6"/>

  <rect x="195" y="95" width="210" height="160" fill="url(#glow)"/>
  <rect x="230" y="138" width="140" height="90" rx="8" fill="#111111"/>
  <rect x="236" y="144" width="128" height="78" rx="4" fill="#1c1c1c"/>
  {code_svg}
  <rect x="212" y="226" width="176" height="8" rx="3" fill="#cfe0cb"/>

  <rect x="128" y="190" width="36" height="34" rx="6" fill="#c5e384"/>
  <path d="M164 198 C 176 198, 176 216, 164 216" stroke="#c5e384" stroke-width="4" fill="none"/>
  {steam}

  <path d="M482 222 L 500 156" stroke="{frame}" stroke-width="4" stroke-linecap="round"/>
  <path d="M486 158 Q 502 128 518 158Z" fill="#5fbf6e"/>
  {lamp}
  <rect x="470" y="218" width="26" height="6" rx="3" fill="{frame}"/>

  <text x="580" y="22" font-family="monospace" font-size="12" fill="{text}" text-anchor="end">{status}</text>
  {pushed}
  </g>
  <rect x=".5" y=".5" width="599" height="299" rx="17.5" fill="none" stroke="{"#dbe8d8" if day else "#22302a"}"/>
</svg>"""
    with open("live_desk.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    return svg


if __name__ == "__main__":
    generate()

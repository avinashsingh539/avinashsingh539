"""Generate the four Solar Atlas plates and their accessible repository links."""
import argparse
import hashlib
import math
import random
import re
import sys
import unicodedata
from collections import Counter
from datetime import date, timedelta
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from xml.etree import ElementTree
from github_data import USER, collect

ROOT = Path(__file__).resolve().parent
CYAN, AMBER, VIOLET = "#38BDF8", "#F59E0B", "#A855F7"
INK, MUTED, LINE = "#F0F4FF", "#A3B2C8", "#28344A"
PALETTE = [AMBER, CYAN, "#B9A1FF", "#F77EB9", "#5BDAC5", "#F7956A"]
MONO = "DejaVu Sans Mono,monospace"
SANS = "Inter,Segoe UI,DejaVu Sans,sans-serif"
SERIF = "Georgia,DejaVu Serif,serif"


def clean(value):
    return "".join(c for c in str(value) if c in "\n\t" or
                   (ord(c) >= 32 and unicodedata.category(c) != "Cs" and ord(c) not in (65534, 65535)))


def esc(value):
    return escape(clean(value), quote=True)


def text(x, y, value, size=14, color=INK, font=SANS, extra=""):
    return f'<text x="{x}" y="{y}" fill="{color}" font-family="{font}" font-size="{size}" {extra}>{esc(value)}</text>'


def label(x, y, value, color=MUTED, size=12):
    return text(x, y, value, size, color, MONO, 'letter-spacing="1"')


def rect(x, y, w, h, color, stroke="none", rad=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rad}" fill="{color}" stroke="{stroke}"/>'


def dot(x, y, radius, color):
    return f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{color}"/>'


def line(x1, y1, x2, y2, color=LINE):
    return f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{color}" fill="none"/>'


DEFS = """
<radialGradient id="space" cx=".38" cy=".45" r=".7">
 <stop stop-color="#16223B"/><stop offset=".57" stop-color="#0C1425"/><stop offset="1" stop-color="#060913"/>
</radialGradient>
<radialGradient id="corona"><stop stop-color="#FFBC51" stop-opacity=".8"/>
 <stop offset=".25" stop-color="#F89333" stop-opacity=".53"/><stop offset="1" stop-color="#EC6B32" stop-opacity="0"/></radialGradient>
<radialGradient id="photosphere" cx=".35" cy=".31" r=".85"><stop stop-color="#FFFADE"/>
 <stop offset=".49" stop-color="#FFDB83"/><stop offset=".8" stop-color="#FFAD50"/><stop offset="1" stop-color="#EA7047"/></radialGradient>
<linearGradient id="tail"><stop stop-color="#38BDF8" stop-opacity="0"/><stop offset="1" stop-color="#C3F5FF"/></linearGradient>
<style>
.pulse{animation:breathe 5s ease-in-out infinite alternate}.spin{animation:spin 12s linear infinite}
.still{display:none}
@keyframes breathe{from{opacity:.55}to{opacity:1}}@keyframes spin{to{transform:rotate(360deg)}}

@media(prefers-reduced-motion:reduce){.pulse,.spin{animation:none}.motion,.comet{display:none}.still{display:inline}}
</style>
"""


def plate(h, title, desc, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="960" height="{h}" viewBox="0 0 960 {h}" '
            f'role="img" aria-labelledby="title description"><title id="title">{esc(title)}</title>'
            f'<desc id="description">{esc(desc)}</desc><defs>{DEFS}</defs>'
            + rect(1, 1, 958, h-2, "url(#space)", LINE, 16) + body + '</svg>\n')


def stars(seed, width, height, n, top=0):
    rng = random.Random(seed)
    return "".join(dot(round(rng.uniform(8, width-8), 1), round(rng.uniform(top+7, height-7), 1),
                       rng.choice([.55, .7, 1, 1.15]), rng.choice(["#57657E", "#7888A2", "#9CACBE"])) for _ in range(n))


def top(s):
    return sorted(s["langs"].items(), key=lambda p: (-p[1], p[0]))[:5]


def status(s):
    return "REFERENCE PREVIEW" if s["demo"] else f'{s["today"]} UTC'


def sun(r):
    return (f'<g class="pulse">{dot(0, 0, r*3.8, "url(#corona)")}'
            f'<ellipse rx="{r*1.34}" ry="{r*.88}" transform="rotate(-32)" stroke="#FFBA62" fill="none" opacity=".65"/></g>'
            + dot(0, 0, r, "url(#photosphere)"))


def hero(s):
    langs = top(s)
    total = sum(s["langs"].values())
    b = stars(539, 950, 435, 235)
    b += label(30, 34, "SOLAR SYSTEM · @AVINASHSINGH539", CYAN) + text(930, 34, status(s), 12, MUTED, MONO, 'text-anchor="end"')
    b += line(30, 50, 930, 50) + text(32, 100, "Solar atlas", 46, INK, SERIF)
    b += label(34, 125, "AVINASH SINGH  /  HELIOCENTRIC VIEW", MUTED, 11)
    b += rect(691, 83, 239, 290, "#0D1524", LINE, 10) + label(711, 113, "ORBITAL BODIES", CYAN)
    b += line(711, 128, 911, 128)
    cx, cy = 350, 254
    b += f'<g transform="translate({cx} {cy}) rotate(-12)">'
    planets = ""
    # Repositories attach only to a planet whose language actually matches.
    for i, (name, value) in enumerate(langs):
        a, h = 68+53*i, 26+15*i
        color = PALETTE[i]
        b += f'<ellipse rx="{a}" ry="{h}" fill="none" stroke="{color}" stroke-opacity=".43"/>'
        angle = math.radians([211, 40, 156, 305, 21][i])
        x, y = round(a*math.cos(angle), 3), round(h*math.sin(angle), 3)
        path = f'M0,0 A{a},{h} 0 0 1 {-2*x},{-2*y} A{a},{h} 0 0 1 0,0'
        r = round(max(2.5, 29*math.sqrt(value/total)), 2)
        body = (f'<defs><radialGradient id="p{i}" cx=".3" cy=".22" r=".85"><stop stop-color="#FCF7EB"/>'
                f'<stop offset=".39" stop-color="{color}"/><stop offset="1" stop-color="#19223C"/></radialGradient></defs>'
                + dot(0, 0, r, f"url(#p{i})"))
        if i in (1, 3):
            body += f'<ellipse rx="{r*1.55}" ry="{r*.32}" transform="rotate(-20)" fill="none" stroke="{color}" stroke-width="1.6"/>'
        for j, repo in enumerate(p for p in s["featured"] if p["lang"] == name):
            body += f'<g transform="rotate({j*111})"><g class="spin"><title>{esc(repo["name"])}</title>{dot(r+6+j*3,0,2.4,"#ECF4FF")}</g></g>'
        planets += (f'<defs><g id="body{i}">{body}</g></defs><g class="motion" transform="translate({x} {y})"><g>'
                    f'<animateMotion path="{path}" dur="{24+i*9}s" repeatCount="indefinite"/>'
                    f'<use xlink:href="#body{i}"/></g></g><use class="still" xlink:href="#body{i}" x="{x}" y="{y}"/>')
    b += sun(23) + planets + '</g>'
    for i in range(min(s["pushes"], 5)):
        x, y = 55+i*102, 170+(i%3)*49
        b += (f'<g class="comet" opacity="0"><animate attributeName="opacity" values="0;0;.85;0;0" '
              f'keyTimes="0;.04;.09;.22;1" dur="{9+i}s" begin="-{i*2}s" repeatCount="indefinite"/>'
              f'<animateMotion path="M{x} {y} l140 -55" dur="{9+i}s" begin="-{i*2}s" repeatCount="indefinite"/>'
              '<path d="M-51 17 L0 0 L-48 19 Z" fill="url(#tail)"/>'+dot(0,0,1.8,"#EDFCFF")+'</g>')
    for i,(name,value) in enumerate(langs):
        y = 154+i*41
        b += dot(715,y-4,4,PALETTE[i])+text(729,y,short(name,17),15)+text(909,y+14,f"{100*value/total:.2f}%",11,MUTED,MONO,'text-anchor="end"')
    if not langs:
        b += text(711, 160, "Awaiting language data", 15)
    b += line(30, 393, 930, 393)+text(32,419,"planets = languages · moons = repos · comets = recent pushes",14,MUTED,MONO)
    return plate(439, "Solar atlas · Avinash Singh", "Five leading languages by source bytes, with moons for featured repositories sharing their primary language.", b)


def short(value, width):
    value = " ".join((value or "").split())
    return value if len(value) <= width else value[:width-1].rstrip()+"…"


def identity(s):
    b = label(30,32,"THE SUN   /   STELLAR IDENTITY",AMBER) + line(30,47,930,47)
    b += f'<g transform="translate(84 106)">{sun(17)}</g>'+text(148,98,"Avinash Singh",39,INK,SERIF)
    b += text(150,125,"@avinashsingh539   ·   Pune",15,CYAN,MONO)
    b += text(32,163,"Computer Engineering Student | Building scalable web apps, developer tools & AI-powered systems",17)
    for i,(name,n) in enumerate([("Followers",s["followers"]),("Total repositories",s["repos"]),("Total stars",s["stars"]),("Total contributions",sum(s["days"].values()))]):
        x = 32+226*i
        b += rect(x,186,218,84,"#0D1117",LINE,8)+text(x+16,223,f"{n:,}",29)+text(x+16,250,name,15,MUTED)
    return plate(289,"The Sun · Avinash Singh","Public repository totals and all available profile contributions.",b)


def repo_color(s, lang):
    for i,(name,_) in enumerate(top(s)):
        if name == lang:
            return PALETTE[i]
    color = s["colors"].get(lang,"")
    return color if re.fullmatch(r"#[0-9a-fA-F]{6}",color) else PALETTE[int(hashlib.sha256((lang or "").encode()).hexdigest()[:6],16)%6]


def moons(s):
    import textwrap
    b = label(30,32,"MOONS   /   FEATURED REPOSITORIES",VIOLET)+line(30,47,930,47)
    for i in range(4):
        x,y = 30+(i%2)*458,66+(i//2)*170
        b += rect(x,y,443,155,"#0D1117",LINE,10)+label(x+18,y+26,f"MOON 0{i+1}",VIOLET)
        if i >= len(s["featured"]):
            b += text(x+18,y+64,"Unoccupied orbit",19,MUTED,SERIF)
            continue
        r = s["featured"][i]
        b += text(x+18,y+56,short(r["name"],32),20,INK,MONO)
        desc = " ".join((r["desc"] or "No description provided.").split())
        for j,row in enumerate(textwrap.wrap(desc,width=47,max_lines=2,placeholder="…")):
            b += text(x+18,y+81+j*19,row,14,MUTED,MONO)
        b += line(x+18,y+113,x+425,y+113)+dot(x+22,y+133,4,repo_color(s,r["lang"]))
        b += text(x+33,y+138,short(r["lang"] or "Unclassified",16),14)
        b += text(x+426,y+138,f'★ {r["stars"]:,}    Forks {r["forks"]:,}',13,MUTED,MONO,'text-anchor="end"')
    return plate(411,"Moons · featured repositories",", ".join(r["name"] for r in s["featured"]),b)


def streaks(days,today):
    active = sorted(k for k,v in days.items() if v and k <= today)
    run = best = 0
    last = None
    for day in active:
        run = run+1 if last and (day-last).days == 1 else 1
        best = max(best,run)
        last = day
    return (run if last and (today-last).days <= 1 else 0), best


def stats(s):
    b = label(30,32,"PLANETS   /   LANGUAGE TELEMETRY",CYAN)+line(30,47,930,47)
    total = sum(s["langs"].values())
    langs = top(s)
    for i,(name,v) in enumerate(langs):
        y = 80+i*31
        pct = 100*v/total
        b += text(32,y,short(name,24),15)+rect(265,y-11,558,8,"#202D42",rad=4)
        width = round(558*pct/100,3)
        b += f'<g opacity=".12">{rect(264,y-14,width+2,14,PALETTE[i],rad=7)}</g>'
        b += rect(265,y-11,width,8,PALETTE[i],rad=4)+text(929,y,f"{pct:.2f}%",15,PALETTE[i],MONO,'text-anchor="end"')
    if not langs:
        b += text(32,86,"No classified source bytes yet.",16,MUTED)
    b += text(32,242,"Share of all classified bytes in owned public, non-fork repositories.",14,MUTED)
    b += line(30,262,930,262)+label(32,292,"ORBIT LOG   /   26 WEEKS",CYAN)
    today = s["today"]
    start = today-timedelta(days=(today.weekday()+1)%7+25*7)
    colors = ["#1B273B","#1F5570","#2288A2","#46BFCF","#9AF5ED"]
    for i in range(26):
        week = start+timedelta(weeks=i)
        if i == 0 or week.month != (week-timedelta(days=7)).month and i>=2:
            b += text(86+i*19,322,week.strftime("%b"),12,MUTED,MONO)
        for j in range(7):
            day = week+timedelta(days=j)
            n = s["days"].get(day,0)
            shade = sum(n>=threshold for threshold in [1,3,6,10])
            if day<=today:
                b += f'<g><title>{day}: {n} contributions</title>{rect(86+i*19,333+j*17,15,13,colors[shade],rad=3)}</g>'
    for j,name in [(1,"Mon"),(3,"Wed"),(5,"Fri")]:
        b += text(33,344+j*17,name,12,MUTED,MONO)
    for i,c in enumerate(colors):
        b += rect(405+i*17,469,13,11,c,rad=2)
    b += text(366,479,"Less",12,MUTED)+text(496,479,"More",12,MUTED)
    current,best = streaks(s["days"],today)
    for i,(name,n) in enumerate([("Days in orbit",current),("Longest orbit",best),("Revolutions · YTD commits",s["commits"])]):
        y=321+i*52
        b+=text(638,y,name,14,MUTED)+text(638,y+24,f"{n:,}",23,INK,MONO)
    return plate(502,"Planets and orbit log","Percentages rounded to two decimal places. Streaks use all available contribution dates.",b)


def preview():
    rng = random.Random(539)
    today=date(2026,12,4)
    days={today-timedelta(days=i): rng.choice([0,0,0,1,2,3,5,8,13]) for i in range(360)}
    rows=[("PAGEFAULT.DEV","Explore page replacement and virtual memory through interactive simulations.","TypeScript"),
          ("EduSense-AI","Tools for turning lecture material into active learning sessions.","Python"),
          ("Microfinance_Tracker_System","Track financial transactions and earnings across a microfinance system.","JavaScript"),
          ("Sanskrit-ocr","Extract Sanskrit text from images and translate the result.","Python")]
    return dict(today=today, days=days, commits=128, pushes=3, repos=17, stars=0, followers=1,
                langs=Counter(dict(zip(["Jupyter Notebook","TypeScript","Python","JavaScript","Java","CSS","HTML","Shell","Ruby","Lua"],[40,27,18,8,2,1,1,1,1,1]))),
                featured=[dict(name=n,full=USER+"/"+n,desc=d,lang=l,stars=0,forks=0) for n,d,l in rows],
                colors={},demo=True)


def generate(s,root):
    names=["solar-system","profile-card","moons-grid","stats-orbit"]
    readme=root/"README.md"
    original=readme.read_text(encoding="utf-8")
    start,end="<!-- orbits:start -->","<!-- orbits:end -->"
    if original.count(start)!=1 or original.count(end)!=1 or original.index(start)>original.index(end):
        raise ValueError("Keep one ordered pair of orbit link markers in README.md.")
    links=[]
    for r in s["featured"]:
        owner,name=r["full"].split("/")
        # Code spans preserve underscores and periods in GitHub repository names.
        links.append(f'[`{name}`](https://github.com/{quote(owner)}/{quote(name)})')
    replacement=start+"\n"+" · ".join(links)+"\n"+end
    updated=original[:original.index(start)]+replacement+original[original.index(end)+len(end):]
    (root/"assets").mkdir(exist_ok=True)
    with TemporaryDirectory(dir=root) as tmp:
        stage=Path(tmp)
        for name,render in zip(names,[hero,identity,moons,stats]):
            svg=render(s)
            if s["demo"] and name!="solar-system":
                svg=svg.replace("</svg>",text(928,31,"REFERENCE PREVIEW",11,MUTED,MONO,'text-anchor="end"')+"</svg>")
            ElementTree.fromstring(svg)
            (stage/(name+".svg")).write_text(svg,encoding="utf-8")
        for name in names:
            (stage/(name+".svg")).replace(root/"assets"/(name+".svg"))
        if updated!=original:
            (stage/"README.md").write_text(updated,encoding="utf-8")
            (stage/"README.md").replace(readme)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo",action="store_true",help="Generate labeled offline example assets")
    args=parser.parse_args()
    try:
        generate(preview() if args.demo else collect(),ROOT)
    except (OSError,RuntimeError,ValueError,KeyError) as exc:
        sys.exit(f"Solar Atlas generation failed: {exc}")

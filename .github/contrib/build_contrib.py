"""
Contribution activity: the year as a grid, a craft flies its length, a light
sweeps each week it passes, and on the busiest days it fires a thin beam that
makes that day flare. Text is plain <text> (no local fonts), so this also runs
in a GitHub Action on Linux to refresh the image every day.

Usage:
  python build_contrib.py out.svg --user HishamSheta          (needs GITHUB_TOKEN)
  python build_contrib.py out.svg --data days.json
  python build_contrib.py out.svg --demo                      (preview only, says DEMO on it)
  add --palette glacier etc. to recolor (see palette.py)
"""
import os, sys, json, math, random, argparse, datetime as dt, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SANS = "'Segoe UI Variable Display','Segoe UI',Inter,-apple-system,BlinkMacSystemFont,Roboto,'Helvetica Neue',Arial,sans-serif"
MONO = "'Cascadia Code',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
EASE = "cubic-bezier(0.23,1,0.32,1)"
LEVELS = ["#11302A", "#135C43", "#1E9468", "#36CF94", "#A6F6D3"]


def fetch(user, token):
    q = {"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions "
                  "weeks{contributionDays{date contributionCount}}}}}}", "variables": {"u": user}}
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps(q).encode(),
                                 headers={"Authorization": f"bearer {token}", "User-Agent": "profile-readme"})
    cal = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]


def demo():
    rnd = random.Random(7)
    end = dt.date(2026, 12, 21)
    start = end - dt.timedelta(days=end.weekday() + 1 + 52 * 7)
    out = []
    for i in range((end - start).days + 1):
        d = start + dt.timedelta(days=i)
        season = .55 + .45 * math.sin(i / 365 * 2 * math.pi * 1.6 + 1)
        wk = 0.35 if d.weekday() >= 4 else 1
        c = 0 if rnd.random() < .22 else int(rnd.expovariate(1 / (6 * season * wk)))
        out.append((d.isoformat(), c))
    return out


def level(c, q):
    if c == 0:
        return 0
    return 1 + sum(c > t for t in q)


def build(days, label_demo=False):
    days = sorted(days)
    first = dt.date.fromisoformat(days[0][0])
    pad = (first.weekday() + 1) % 7          # GitHub weeks start on Sunday
    cells = [None] * pad + days
    weeks = [cells[i:i + 7] for i in range(0, len(cells), 7)]
    counts = sorted(c for _, c in days if c > 0)
    q = [counts[int(len(counts) * f)] for f in (.25, .5, .75)] if counts else [1, 2, 3]
    total = sum(c for _, c in days)

    W = 920
    CELL, GAP = 12, 3.4
    P = CELL + GAP
    gx = (W - len(weeks) * P + GAP) / 2
    gy = 104
    gh = 7 * P - GAP
    craft_y = gy + gh + 30
    H = int(craft_y + 52)
    x0, y0, w0, h0 = 10, 8, W - 20, H - 26

    rects, white, months = [], [], []
    last_month = None
    for wi, wk in enumerate(weeks):
        x = gx + wi * P
        for di, d in enumerate(wk):
            if not d:
                continue
            y = gy + di * P
            rects.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{CELL}" height="{CELL}" rx="2.6" fill="{LEVELS[level(d[1], q)]}"/>')
            white.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{CELL}" height="{CELL}" rx="2.6"/>')
        d0 = next((d for d in wk if d), None)
        if d0:
            m = dt.date.fromisoformat(d0[0]).strftime("%b")
            if m != last_month and wi < len(weeks) - 2:
                months.append(f'<text class="mono" x="{x:.1f}" y="{gy - 10}" font-size="10.5" fill="#5E8C7A">{m}</text>')
                last_month = m

    # timing: the craft crosses the grid at constant speed; shots fire when it is under the column
    CYC, T0, FLY = 11.0, 2.2, 6.4
    ax, bx = gx - 60, gx + len(weeks) * P + 40          # craft path
    def t_at(x):
        return T0 + FLY * (x - ax) / (bx - ax)

    busiest = sorted(((c, d) for d, c in days if c > 0), reverse=True)[:9]
    shots, css = [], []
    bydate = {d: (i + pad) for i, (d, _) in enumerate(days)}
    for k, (c, d) in enumerate(busiest):
        idx = bydate[d]
        wi, di = divmod(idx, 7)
        cx = gx + wi * P + CELL / 2
        cy = gy + di * P
        t = t_at(cx)
        a = t / CYC * 100
        e = (t + .42) / CYC * 100
        css.append(f"@keyframes s{k}{{0%,{a:.2f}%{{opacity:0}}{a + .6:.2f}%{{opacity:1}}{e:.2f}%,100%{{opacity:0}}}}"
                   f".s{k}{{opacity:0;animation:s{k} {CYC}s linear infinite}}"
                   f"@keyframes f{k}{{0%,{a + .5:.2f}%{{opacity:0;transform:scale(1)}}{a + 1.2:.2f}%{{opacity:1;transform:scale(1.15)}}{e + 2.6:.2f}%,100%{{opacity:0;transform:scale(1.9)}}}}"
                   f".f{k}{{opacity:0;transform-box:fill-box;transform-origin:center;animation:f{k} {CYC}s {EASE} infinite}}")
        shots.append(f'<rect class="s{k}" x="{cx - 1:.1f}" y="{cy + CELL:.1f}" width="2" height="{craft_y - 12 - cy - CELL:.1f}" rx="1" fill="url(#beamV)"/>'
                     f'<rect class="f{k}" x="{cx - CELL / 2 - 1:.1f}" y="{cy - 1:.1f}" width="{CELL + 2}" height="{CELL + 2}" rx="3.4" fill="none" stroke="#E8FFF5" stroke-width="1.6"/>'
                     f'<rect class="s{k}" x="{cx - CELL / 2:.1f}" y="{cy:.1f}" width="{CELL}" height="{CELL}" rx="2.6" fill="#F2FFF9"/>')

    a_in, a_out = T0 / CYC * 100, (T0 + FLY) / CYC * 100
    css.append(f"@keyframes fly{{0%,{a_in:.2f}%{{transform:translateX(0);opacity:0}}{a_in + 3:.2f}%{{opacity:1}}{a_out - 3:.2f}%{{opacity:1}}{a_out:.2f}%,100%{{transform:translateX({bx - ax:.1f}px);opacity:0}}}}"
               f".craft{{opacity:0;animation:fly {CYC}s linear infinite}}"
               f".sweep{{opacity:0;animation:fly {CYC}s linear infinite}}")

    craft = (f'<g class="craft"><g transform="translate({ax},{craft_y})">'
             f'<path d="M-26 10.5h20" stroke="url(#trailH)" stroke-width="2.4" stroke-linecap="round"/>'
             f'<path d="M0 -12L8.5 9 0 5 -8.5 9Z" fill="#E8FFF5"/>'
             f'<path d="M0 -12L8.5 9 0 5Z" fill="#9FF5CF"/>'
             f'<rect x="-1.2" y="6" width="2.4" height="7" rx="1.2" fill="#36CF94"/></g></g>')
    sweep = (f'<g mask="url(#cellMask)"><rect class="sweep" x="{ax - 26}" y="{gy - 4}" width="52" height="{gh + 8}" fill="url(#sweepG)"/></g>')

    title = (f'<text x="{x0 + 30}" y="{y0 + 42}" font-size="21" font-weight="700" fill="#F0FBF6">Contribution activity</text>'
             f'<text x="{x0 + 30}" y="{y0 + 66}" font-size="13.5" fill="#8FB8A8">{total:,} contributions in the last year</text>')
    lx = x0 + w0 - 30 - 5 * 15 - 36
    legend = (f'<text class="mono" x="{lx - 8}" y="{y0 + 45}" text-anchor="end" font-size="10.5" fill="#5E8C7A">Less</text>'
              + "".join(f'<rect x="{lx + i * 15}" y="{y0 + 35}" width="12" height="12" rx="2.6" fill="{c}"/>' for i, c in enumerate(LEVELS))
              + f'<text class="mono" x="{lx + 5 * 15 + 6}" y="{y0 + 45}" font-size="10.5" fill="#5E8C7A">More</text>')
    demo_tag = (f'<text class="mono" x="{W / 2}" y="{y0 + 44}" text-anchor="middle" font-size="11" letter-spacing="2" fill="#FEBC2E">DEMO DATA — PREVIEW ONLY</text>' if label_demo else "")

    from kit import defs_common, glass, beam
    bcss, bsvg = beam(x0 + .8, y0 + .8, w0 - 1.6, h0 - 1.6, 21.2, "cbm", period=11, delay=9.0)
    defs = (defs_common() +
            '<linearGradient id="beamV" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#36CF94" stop-opacity=".1"/><stop offset=".6" stop-color="#A6F6D3"/><stop offset="1" stop-color="#fff"/></linearGradient>'
            '<linearGradient id="trailH" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#36CF94" stop-opacity="0"/><stop offset="1" stop-color="#A6F6D3"/></linearGradient>'
            '<linearGradient id="trail" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#36CF94" stop-opacity="0"/><stop offset="1" stop-color="#A6F6D3"/></linearGradient>'
            '<linearGradient id="sweepG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#A6F6D3" stop-opacity="0"/><stop offset=".5" stop-color="#E8FFF5" stop-opacity=".55"/><stop offset="1" stop-color="#A6F6D3" stop-opacity="0"/></linearGradient>'
            f'<mask id="cellMask" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><g fill="#fff">{"".join(white)}</g></mask>')
    style = (f"text{{font-family:{SANS}}}.mono{{font-family:{MONO}}}"
             f".grid{{opacity:0;animation:in .9s {EASE} .2s forwards}}@keyframes in{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}"
             + "".join(css) + bcss +
             "@media (prefers-reduced-motion: reduce){*{animation:none!important}.grid{opacity:1!important}.craft,.sweep,[class^=s],[class^=f]{display:none}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Contribution activity: {total} contributions in the last year">'
            f'<title>Contribution activity</title><defs>{defs}</defs><style>{style}</style>'
            f'{glass(x0, y0, w0, h0, 22, "gc")}{bsvg}<g class="grid">{title}{legend}{demo_tag}{"".join(months)}{"".join(rects)}</g>'
            f'{sweep}{"".join(shots)}{craft}</svg>')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--user"); ap.add_argument("--data"); ap.add_argument("--demo", action="store_true")
    ap.add_argument("--palette", default="emerald")
    A = ap.parse_args()
    if A.demo:
        days = demo()
    elif A.data:
        days = [tuple(x) for x in json.load(open(A.data))]
    else:
        days = fetch(A.user, os.environ["GITHUB_TOKEN"])
    svg = build(days, label_demo=A.demo)
    if A.palette != "emerald":
        from palette import recolor
        svg = recolor(svg, A.palette)
    os.makedirs(os.path.dirname(A.out) or ".", exist_ok=True)
    open(A.out, "w", encoding="utf-8", newline="\n").write(svg)
    print(A.out, f"{len(svg) / 1024:.1f} KB")


if __name__ == "__main__":
    main()

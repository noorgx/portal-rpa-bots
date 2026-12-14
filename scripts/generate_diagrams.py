"""Writes docs/diagrams/architecture.drawio (9 pages). Run: python scripts/generate_diagrams.py
Export: draw.io -x -f png -p <page, from 1> -o docs/diagrams/<n>.png docs/diagrams/architecture.drawio
"""

import pathlib
from xml.sax.saxutils import escape

OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "diagrams" / "architecture.drawio"

# One color meaning on every page
OURS = "#1971C2"  # built in this repo
EXT = "#E8590C"  # outside systems and people's tools
DATA = "#2B8A3E"  # data stores, queues, caches
INFRA = "#495057"  # hosting, CI, network
RED = "#C92A2A"  # failure path
GREY = "#868E96"
FILL = {OURS: "#E7F5FF", EXT: "#FFF4E6", DATA: "#EBFBEE", INFRA: "#F1F3F5", RED: "#FFF5F5"}

# AWS architecture icon colors (official categories)
AWS_COMPUTE = "#ED7100"
AWS_DB = "#C925D1"
AWS_STORAGE = "#7AA116"
AWS_NET = "#8C4FFF"
AWS_SEC = "#DD344C"
AWS_MGMT = "#E7157B"
AWS_APP = "#E7157B"


class Page:
    def __init__(self, key, name, w=1500, h=900):
        self.key, self.name, self.w, self.h = key, name, w, h
        self.cells, self.n = [], 1

    def id(self):
        self.n += 1
        return f"{self.key}{self.n}"

    def add(self, style, value="", x=0, y=0, w=120, h=60, parent="1", edge=False, src=None, tgt=None, points=None):
        cid = self.id()
        a = f'id="{cid}" value="{escape(value, {chr(34): "&quot;"})}" style="{style}" parent="{parent}"'
        if edge:
            a += ' edge="1"' + (f' source="{src}"' if src else "") + (f' target="{tgt}"' if tgt else "")
            pts = ""
            if points:
                pts = '<Array as="points">' + "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points) + "</Array>"
            geo = f'<mxGeometry relative="1" as="geometry">{pts}</mxGeometry>'
        else:
            a += ' vertex="1"'
            geo = f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/>'
        self.cells.append(f"<mxCell {a}>{geo}</mxCell>")
        return cid

    def title(self, text, sub=""):
        self.add("text;html=1;fontSize=20;fontStyle=1;align=left;verticalAlign=middle;", text, 40, 16, 1000, 32)
        if sub:
            self.add("text;html=1;fontSize=12;fontColor=#495057;align=left;verticalAlign=middle;", sub, 40, 46, 1300, 22)

    def box(self, label, x, y, w, h, color, bold=False, size=12):
        return self.add(
            f"rounded=1;arcSize=8;html=1;whiteSpace=wrap;fillColor={FILL.get(color, '#FFFFFF')};strokeColor={color};"
            f"strokeWidth=1.5;fontSize={size};{'fontStyle=1;' if bold else ''}",
            label, x, y, w, h,
        )

    def db(self, label, x, y, w=120, h=74, color=DATA):
        return self.add(
            f"shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=10;html=1;whiteSpace=wrap;fillColor={FILL[color]};"
            f"strokeColor={color};strokeWidth=1.5;fontSize=11;",
            label, x, y, w, h,
        )

    def queue(self, label, x, y, w=150, h=48):
        return self.add(
            f"shape=mxgraph.basic.layered_rect;dx=8;html=1;whiteSpace=wrap;fillColor={FILL[DATA]};strokeColor={DATA};"
            "strokeWidth=1.5;fontSize=11;",
            label, x, y, w, h,
        )

    def redis(self, label, x, y, size=54):
        # Official Redis logo shape from the draw.io "mscae" / "cisco" set is not stable; use the AWS ElastiCache icon.
        return self.aws("elasticache_for_redis", label, x, y, AWS_DB, size)

    def group(self, label, x, y, w, h, color, dashed=True):
        return self.add(
            f"rounded=1;arcSize=3;html=1;fillColor=none;{'dashed=1;' if dashed else ''}strokeColor={color};strokeWidth=2;"
            f"verticalAlign=top;align=left;spacingLeft=10;spacingTop=4;fontStyle=1;fontColor={color};fontSize=12;",
            label, x, y, w, h,
        )

    def aws_group(self, kind, label, x, y, w, h, stroke, dashed=False):
        icons = {"cloud": "group_aws_cloud_alt", "region": "group_region", "vpc": "group_vpc2",
                 "public": "group_security_group", "private": "group_security_group", "az": None}
        icon = icons.get(kind)
        style = (
            f"points=[];outlineConnect=0;html=1;whiteSpace=wrap;fontSize=12;fontStyle=1;container=1;collapsible=0;"
            f"recursiveResize=0;shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.{icon};strokeColor={stroke};fillColor=none;"
            f"verticalAlign=top;align=left;spacingLeft=30;fontColor={stroke};{'dashed=1;' if dashed else 'dashed=0;'}"
            if icon else
            f"rounded=0;html=1;fillColor=none;dashed=1;strokeColor={stroke};verticalAlign=top;align=center;fontColor={stroke};fontSize=12;fontStyle=1;"
        )
        return self.add(style, label, x, y, w, h)

    def aws(self, res, label, x, y, color, size=54):
        return self.add(
            f"sketch=0;outlineConnect=0;fontColor=#232F3E;gradientColor=none;fillColor={color};strokeColor=#ffffff;dashed=0;"
            f"verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;fontSize=11;fontStyle=0;aspect=fixed;"
            f"shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.{res};labelBackgroundColor=#FFFFFF;",
            label, x, y, size, size,
        )

    def person(self, label, x, y):
        return self.add(
            "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;fontSize=12;"
            "strokeColor=#343A40;fillColor=#FFFFFF;",
            label, x, y, 30, 56,
        )

    def arrow(self, s, t, label="", color=GREY, dashed=False, points=None, both=False):
        return self.add(
            f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;strokeColor={color};strokeWidth=1.5;"
            f"fontSize=10;labelBackgroundColor=#FFFFFF;{'dashed=1;' if dashed else ''}{'startArrow=block;startFill=1;' if both else ''}",
            label, edge=True, src=s, tgt=t, points=points,
        )

    def line(self, s, t, label=""):
        return self.add(f"endArrow=none;html=1;strokeColor={GREY};fontSize=10;labelBackgroundColor=#FFFFFF;", label, edge=True, src=s, tgt=t)

    def text(self, label, x, y, w=300, h=24, size=11, bold=False, color="#212529", align="left"):
        return self.add(
            f"text;html=1;whiteSpace=wrap;align={align};verticalAlign=middle;fontSize={size};fontColor={color};"
            f"{'fontStyle=1;' if bold else ''}",
            label, x, y, w, h,
        )

    def legend(self, x, y):
        self.text("Legend", x, y, 120, 20, 12, True)
        for i, (c, t) in enumerate([(OURS, "Built in this repo"), (EXT, "Outside system / user tool"),
                                    (DATA, "Data store / queue / cache"), (INFRA, "Hosting / CI / network"),
                                    (RED, "Failure path")]):
            self.add(f"rounded=1;html=1;fillColor={FILL[c]};strokeColor={c};strokeWidth=1.5;", "", x, y + 26 + i * 22, 16, 14)
            self.text(t, x + 24, y + 21 + i * 22, 190, 22, 11)

    def table(self, title, fields, x, y, color=DATA, w=240):
        h = 26 + 16 * len(fields)
        cid = self.add(
            f"swimlane;fontStyle=1;startSize=26;fillColor={FILL.get(color, '#fff')};strokeColor={color};html=1;fontSize=12;",
            title, x, y, w, h,
        )
        self.add("text;html=1;align=left;verticalAlign=top;spacingLeft=6;fontSize=10;whiteSpace=wrap;",
                 "<br>".join(fields), 0, 26, w, h - 26, parent=cid)
        return cid

    def az(self, path, label, x, y, size=50):
        return self.add(
            f"image;aspect=fixed;html=1;points=[];align=center;fontSize=11;image=img/lib/azure2/{path}.svg;"
            "verticalLabelPosition=bottom;verticalAlign=top;labelBackgroundColor=#FFFFFF;",
            label, x, y, size, size,
        )

    def phone(self, label, x, y, color=OURS):
        return self.add(
            f"shape=mxgraph.android.phone2;strokeWidth=2;html=1;fillColor={FILL[color]};strokeColor={color};"
            "verticalLabelPosition=bottom;verticalAlign=top;fontSize=11;whiteSpace=wrap;",
            label, x, y, 50, 90,
        )

    def state(self, label, x, y, color=OURS, w=150, h=50):
        return self.add(
            f"rounded=1;arcSize=30;html=1;whiteSpace=wrap;fillColor={FILL[color]};strokeColor={color};fontSize=11;",
            label, x, y, w, h,
        )

    def dot(self, x, y):
        return self.add("ellipse;html=1;fillColor=#212529;strokeColor=none;", "", x, y, 20, 20)

    def xml(self):
        edges = [c for c in self.cells if 'edge="1"' in c]
        others = [c for c in self.cells if 'edge="1"' not in c]
        body = '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(edges + others)
        return (
            f'<diagram id="{self.key}" name="{escape(self.name)}"><mxGraphModel dx="{self.w}" dy="{self.h}" grid="1" gridSize="10" '
            f'guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.w}" '
            f'pageHeight="{self.h}" math="0" shadow="0"><root>{body}</root></mxGraphModel></diagram>'
        )


pages = []


def msg(p, xs, a, b, label, y, color="#212529"):
    p.add(f"endArrow=block;endFill=1;html=1;strokeColor={color};fontSize=10;labelBackgroundColor=#FFFFFF;fontColor={color};", label, edge=True)
    p.cells[-1] = p.cells[-1].replace('<mxGeometry relative="1" as="geometry"></mxGeometry>',
        f'<mxGeometry relative="1" as="geometry"><mxPoint x="{xs[a]}" y="{y}" as="sourcePoint"/><mxPoint x="{xs[b]}" y="{y}" as="targetPoint"/></mxGeometry>')


def lifelines(p, cols, top=90, gap=300, x0=80, height=760):
    xs = []
    for i, (n, c) in enumerate(cols):
        x = x0 + i * gap
        xs.append(x + 90)
        p.box(f"<b>{n}</b>", x, top, 180, 40, c)
        p.add(f"line;strokeWidth=1;direction=south;html=1;dashed=1;strokeColor={GREY};", "", x + 89, top + 40, 2, height)
    return xs


# ---------- 1. Context ----------
p = Page("ctx", "1 System context", 1400, 700)
p.title("System context (C4 level 1)", "Bots that work web portals through the UI because the portals have no usable API")
ops = p.person("Operations team", 70, 160)
dev = p.person("RPA developer", 70, 430)
bots = p.box("<b>Portal RPA bots</b><br>Playwright + Prefect, audit log,<br>vision fallback", 300, 270, 280, 100, OURS)
ninja = p.box("<b>Invoice Ninja</b><br>client portal (invoices)", 700, 140, 260, 70, EXT)
espo = p.box("<b>EspoCRM</b><br>contacts, cases", 700, 300, 260, 70, EXT)
claude = p.box("<b>Claude API</b><br>computer use (fallback only, billed)", 700, 460, 260, 70, EXT)
pad = p.box("<b>PAD / UiPath</b><br>same invoice flow (Windows)", 300, 520, 280, 60, EXT)
gh = p.box("<b>GitHub Actions</b><br>unit + live portals e2e", 300, 90, 280, 60, INFRA)
p.arrow(ops, bots, "inputs (CSV, case queue), reports")
p.arrow(dev, gh, "push / PR")
p.arrow(gh, bots, "tests")
p.arrow(bots, ninja, "browser")
p.arrow(bots, espo, "browser")
p.arrow(bots, claude, "screenshot -> click point", dashed=True)
p.arrow(dev, pad, "", dashed=True)
p.legend(1100, 420)
pages.append(p)

# ---------- 2. Containers ----------
p = Page("cnt", "2 Containers", 1600, 860)
p.title("Containers (C4 level 2)", "docker compose project 'rpa'")
p.group("Invoice Ninja 5.14.1", 40, 90, 520, 300, EXT)
nw = p.box("<b>ninja-web</b> nginx :8012<br>alias ninja.test", 70, 130, 220, 60, EXT)
na = p.box("<b>ninja-app</b><br>php-fpm, snappdf (PDFs)", 320, 130, 210, 60, EXT)
ndb = p.db("MySQL 8.4", 90, 240, 120, 80)
nr = p.redis("Redis 8.6", 380, 250)
p.arrow(nw, na, "FastCGI")
p.arrow(na, ndb, "SQL", points=[(425, 225), (150, 225)])
p.arrow(na, nr, "queue, cache")
p.group("EspoCRM 9.3.12", 600, 90, 400, 300, EXT)
es = p.box("<b>espo</b> Apache :8013<br>alias espo.test", 630, 130, 220, 60, EXT)
edb = p.db("MariaDB 11.4", 660, 240, 120, 80)
p.arrow(es, edb, "SQL")
p.group("Bots", 40, 440, 960, 380, OURS)
bw = p.box("<b>bots</b> (Playwright Chromium, uv)<br>flows: invoices, crm_update, case_form<br>bots: runner, audit, vision", 70, 490, 380, 90, OURS)
pf = p.box("<b>prefect</b> 3.9.8 :4200<br>schedules, run history", 520, 490, 230, 70, OURS)
adb = p.db("audit-db Postgres 17<br>runs, steps, done_items<br>+ prefect database", 560, 620, 200, 110)
art = p.box("artifacts/<br>screenshots, invoice PDFs", 90, 650, 230, 60, DATA)
p.arrow(bw, nw, "HTTP (UI)", points=[(55, 535), (55, 160)])
p.arrow(bw, es, "HTTP (UI)", points=[(400, 470), (980, 470), (980, 160)])
p.arrow(bw, pf, "flow runs")
p.arrow(bw, adb, "audit rows", points=[(260, 600), (660, 600)])
p.arrow(pf, adb, "")
p.arrow(bw, art, "")
cl = p.box("<b>Claude API</b><br>claude-opus-5-5,<br>computer toolset", 1100, 490, 230, 80, EXT)
p.arrow(bw, cl, "only when all selectors miss", dashed=True, points=[(260, 455), (1215, 455)])
p.legend(1100, 640)
pages.append(p)

# ---------- 3. Deployment ----------
p = Page("dep", "3 Deployment", 1500, 760)
p.title("Deployment: CI and a single VM", "Same compose file everywhere; portals stand in for client systems")
p.group("GitHub Actions", 40, 90, 640, 600, INFRA)
steps = ["unit: ruff, pytest on local HTML + fake Claude client", "portal-e2e: compose up (portals, audit DB, Prefect)",
         "seed portals through their APIs", "build bot image", "e2e.sh: every flow twice, asserted from audit DB",
         "drift test on the live portal (stub vision)", "upload screenshots + PDFs"]
prev = None
for i, s_ in enumerate(steps):
    b = p.box(s_, 70, 130 + i * 75, 580, 50, INFRA, bold=i == 4)
    if prev:
        p.arrow(prev, b, "")
    prev = b
p.group("Client VM (4 vCPU, 8 GB)", 740, 90, 700, 380, DATA)
p.box("docker compose --profile bots up -d", 770, 130, 400, 40, INFRA)
p.box("bots: python -m flows.serve<br>invoices hourly, CRM + cases every 15 min", 770, 200, 400, 60, OURS)
p.box("Prefect UI :4200 (VPN only)", 770, 290, 400, 40, INFRA)
p.box("audit DB backups (pg_dump nightly)", 770, 350, 400, 40, DATA)
p.box("ANTHROPIC_API_KEY in secret store<br>(optional, enables live fallback)", 770, 410, 400, 50, EXT)
p.text("Real portals replace ninja/espo; bots reach them over HTTPS.", 740, 500, 700, 24, 11)
pages.append(p)

# ---------- 4. Data flow ----------
p = Page("df", "4 Data flow", 1600, 700)
p.title("Data flow: inputs to audited results")
inp = p.box("<b>inputs</b><br>crm_updates.csv, cases.json,<br>portal invoice list", 40, 150, 230, 80, DATA)
done = p.db("done_items<br>(flow, item_key)", 330, 300, 160, 90)
step = p.box("<b>Bot.step</b><br>retry x3, backoff 1-2 s,<br>screenshot per attempt", 330, 140, 220, 90, OURS)
sel = p.box("selectors in order", 620, 120, 180, 50, OURS)
vis = p.box("vision fallback<br>(one click)", 620, 210, 180, 60, EXT)
portal = p.box("<b>portal UI</b>", 880, 160, 160, 60, EXT)
steps_t = p.db("runs + steps<br>(audit)", 880, 300, 150, 90)
out = p.box("PDFs, updated records,<br>created cases", 1120, 150, 220, 60, DATA)
rep = p.box("reports: which item, which attempt,<br>which screenshot, which fallback", 1120, 320, 300, 60, DATA)
p.arrow(inp, step, "item")
p.arrow(step, done, "skip if done", dashed=True)
p.arrow(step, sel, "")
p.arrow(sel, vis, "all missed", color=RED)
p.arrow(sel, portal, "")
p.arrow(vis, portal, "click x,y")
p.arrow(portal, out, "")
p.arrow(step, steps_t, "every attempt", points=[(440, 270), (955, 270)])
p.arrow(steps_t, rep, "")
p.arrow(out, done, "mark done", points=[(1230, 450), (410, 450)])
p.legend(80, 450)
pages.append(p)

# ---------- 5. Sequence ----------
p = Page("seq", "5 Sequence", 1600, 920)
p.title("Sequence: download one invoice", "Normal path in black; failure and drift paths in red")
xs = lifelines(p, [("Prefect", INFRA), ("Bot runner", OURS), ("Portal (browser)", EXT), ("Audit DB", DATA), ("Claude", EXT)], gap=290)
msg(p, xs, 0, 1, "invoices_flow (hourly)", 160)
msg(p, xs, 1, 3, "is_done('invoices', '0003')? no", 200)
msg(p, xs, 1, 2, "list: tick 0003, click Download", 240)
msg(p, xs, 2, 1, "View Invoice page", 275)
msg(p, xs, 1, 2, "click Download (expect file)", 315)
msg(p, xs, 2, 1, "invoice-0003.pdf (%PDF, sha256)", 350)
msg(p, xs, 1, 3, "step ok + screenshot; mark_done", 390)
p.add(f"rounded=1;arcSize=4;html=1;whiteSpace=wrap;fillColor=none;strokeColor={RED};strokeWidth=1.5;fontSize=12;align=left;verticalAlign=top;spacingLeft=12;spacingTop=6;",
      "<b>alt: failures</b>", 50, 430, 1460, 450)
msg(p, xs, 2, 1, "timeout (no download event)", 480, RED)
msg(p, xs, 1, 3, "retry row + screenshot; wait 1 s, then 2 s", 515, RED)
p.text("each attempt reloads the list, so it never depends on where the last one stopped", xs[1] + 10, 530, 700, 22, 10, color=RED)
msg(p, xs, 1, 2, "page drift: #loginBtn renamed, every selector misses", 590, RED)
msg(p, xs, 1, 4, "screenshot + 'click the blue Login button'", 630, RED)
msg(p, xs, 4, 1, "left_click [x, y] (one action allowed)", 670, RED)
msg(p, xs, 1, 2, "mouse.click(x, y)", 705, RED)
msg(p, xs, 1, 3, "fallback row (point, description)", 740, RED)
msg(p, xs, 2, 1, "field marked invalid (validation)", 790, RED)
msg(p, xs, 1, 3, "ItemRejected: failed at once, no retry", 825, RED)
pages.append(p)

# ---------- 6. Use cases ----------
p = Page("uc", "6 Use cases", 1400, 700)
p.title("Use cases")
ops = p.person("Operations", 80, 250)
dev = p.person("RPA developer", 1250, 300)
p.group("Portal RPA bots", 260, 90, 900, 560, OURS)
items = [("Collect new invoice PDFs", 290, 120), ("Apply contact changes from a sheet", 290, 200), ("File support requests as cases", 290, 280),
         ("Read the audit trail for an item", 290, 360), ("Rerun safely after a failure", 290, 440), ("See which pages changed (fallbacks)", 290, 520),
         ("Fix a broken selector", 740, 200), ("Run e2e against live portals", 740, 300), ("Port a flow to PAD / UiPath", 740, 400)]
els = [p.add(f"ellipse;html=1;whiteSpace=wrap;fillColor={FILL[OURS]};strokeColor={OURS};fontSize=11;", t, x, y, 380, 56) for t, x, y in items]
for i in range(6):
    p.line(ops, els[i])
for i in range(6, 9):
    p.line(dev, els[i])
pages.append(p)

# ---------- 7. Modules ----------
p = Page("mod", "7 Modules", 1500, 760)
p.title("Modules")
run = p.table("bots.runner.Bot", ["step(name, fn): retries, backoff, screenshots", "click / fill(Target)", "ItemRejected: no retry"], 60, 110, OURS, 380)
tgt = p.table("bots.runner.Target", ["name, description", "selectors (ordered)"], 60, 300, OURS, 380)
aud = p.table("bots.audit", ["Audit protocol", "PgAudit, MemoryAudit"], 500, 110, DATA, 300)
vis = p.table("bots.vision", ["ClaudeComputerUse (computer toolset)", "StubVision (tests only)", "from_env()"], 500, 280, EXT, 300)
ses = p.table("bots.session.bot_run", ["browser, 1280x800, downloads", "dialogs accepted, page drift"], 500, 460, OURS, 300)
f1 = p.table("flows.invoices", ["login, read table, download"], 880, 110, OURS, 280)
f2 = p.table("flows.crm_update", ["search, edit, save, verify"], 880, 240, OURS, 280)
f3 = p.table("flows.case_form", ["CRM search guard, create form"], 880, 370, OURS, 280)
srv = p.table("flows.serve", ["3 Prefect deployments (cron)"], 880, 500, INFRA, 280)
for a, b in [(run, aud), (run, vis), (ses, run), (f1, ses), (f2, ses), (f3, ses), (srv, f1)]:
    p.arrow(a, b, "")
p.arrow(run, tgt, "")
pages.append(p)

# ---------- 8. ERD ----------
p = Page("erd", "8 ERD", 1500, 650)
p.title("Audit database")
runs = p.table("runs", ["<b>id</b> uuid", "flow", "started_at, finished_at", "status (running|succeeded|failed|partial)", "stats jsonb"], 60, 110, DATA, 330)
steps_ = p.table("steps", ["<b>id</b>", "<i>run_id</i>", "item_key, name, attempt", "status (ok|retry|failed|fallback|skipped)", "locator, detail, screenshot", "duration_ms, at"], 520, 110, DATA, 330)
done = p.table("done_items", ["<b>flow, item_key</b> (PK)", "<i>run_id</i>", "result jsonb (file, sha256 / case id ...)", "done_at"], 980, 110, DATA, 330)
rel = f"edgeStyle=entityRelationEdgeStyle;html=1;endArrow=ERmandOne;startArrow=ERzeroToMany;strokeColor={GREY};"
p.add(rel, edge=True, src=steps_, tgt=runs)
p.add(rel, edge=True, src=done, tgt=runs)
p.text("done_items makes reruns skip finished work; steps answer 'what happened to item X' with a screenshot per attempt.", 60, 480, 1300, 24, 11)
pages.append(p)

# ---------- 9. States ----------
p = Page("st", "9 State machines", 1500, 720)
p.title("State machines", "Top: one step. Bottom: one business item across runs")
s0 = p.dot(40, 165)
att = p.state("attempt n", 100, 150)
ok = p.state("ok", 360, 60, DATA)
rty = p.state("retry<br>(wait 1 s, 2 s)", 360, 240, EXT)
fb = p.state("fallback click<br>(vision)", 620, 150, EXT)
fl = p.state("failed", 880, 240, RED)
rj = p.state("rejected<br>(no retry)", 880, 60, RED)
p.arrow(s0, att)
p.arrow(att, ok, "done", points=[(175, 85)])
p.arrow(att, rty, "error, n < 3", points=[(175, 265)])
p.arrow(rty, att, "", dashed=True, points=[(290, 265), (290, 190)])
p.arrow(att, fb, "selectors missed")
p.arrow(fb, ok, "click worked", points=[(695, 85)])
p.arrow(rty, fl, "n = 3")
p.arrow(att, rj, "validation error", color=RED, points=[(230, 30), (955, 30)])
i0 = p.dot(40, 495)
new = p.state("new item", 100, 480)
prog = p.state("in progress", 360, 480, OURS)
dn = p.state("done<br>(done_items)", 620, 480, DATA)
fi = p.state("failed this run", 620, 600, RED)
sk = p.state("skipped next run", 880, 480, INFRA)
p.arrow(i0, new)
p.arrow(new, prog, "run picks it")
p.arrow(prog, dn, "")
p.arrow(prog, fi, "", points=[(435, 625)])
p.arrow(fi, prog, "next run retries", dashed=True, points=[(560, 625), (560, 530)])
p.arrow(dn, sk, "")
p.legend(1200, 420)
pages.append(p)

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text('<mxfile host="generate_diagrams.py">' + "".join(pg.xml() for pg in pages) + "</mxfile>\n", encoding="utf-8")
print(f"wrote {OUT} ({len(pages)} pages)")

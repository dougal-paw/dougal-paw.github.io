"""New-grad pages: /new-grad-jobs/ hub plus field, region and visa-sponsorship pages, from jobs.json
(dougal-paw/new-grad-jobs-2027, rebuilt daily). Env: NEWGRAD_JSON (default /tmp/newgrad.json), SITE."""
import datetime, html, json, os, re
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.environ.get("SITE", base)
d = json.load(open(os.environ.get("NEWGRAD_JSON", "/tmp/newgrad.json"), encoding="utf-8"))
meta, rows = d["meta"], d["jobs"]
day = meta["generatedAt"][:10]
today = datetime.date.fromisoformat(day)
month = today.strftime("%B %Y")
e = html.escape
REPO = "https://github.com/dougal-paw/new-grad-jobs-2027"
MIN = 15
JUNK = re.compile(r"\s*(job board|careers? page|careers?|jobs)\s*$", re.I)
def company(o):
    n = JUNK.sub("", o["company"]).strip() or o["company"]
    return n.replace("-", " ").title() if n == n.lower() and "-" in n else n

CATS = [  # (slug, name, title regex); first match wins
    ("quant-and-trading", "Quant and trading", r"\bquant(?!um)|trading|trader|\bstrats?\b|market mak"),
    ("software-engineering", "Software engineering", r"software|developer|\bswe\b|full[- ]?stack|front[- ]?end|back[- ]?end|\bdevops|\bsre\b|site reliability|platform engineer|mobile|\bios\b|android|infrastructure|security engineer|embedded software|firmware|cloud"),
    ("data-science-and-ai", "Data science, ML and AI", r"\bdata\b|machine learning|\bml\b|\bai\b|analytics|research scien|applied scien|computer vision|\bllm|deep learning"),
    ("hardware-and-engineering", "Hardware, mechanical and electrical engineering", r"hardware|electrical|mechanical|aerospace|propulsion|manufactur|robotic|\brf\b|asic|fpga|chip|semiconductor|structural|civil|chemical|materials|test engineer|systems engineer|avionics|controls|power|battery|engineer"),
    ("product-and-design", "Product management and design", r"product|design|\bux\b|\bui\b|creative"),
    ("finance-and-accounting", "Finance and accounting", r"financ|accounting|accountant|\bfp&a|\btax\b|audit|treasury|investment|banking|\bcredit|private equity|venture"),
    ("marketing-sales-and-business", "Marketing, sales and business", r"marketing|sales|growth|business|strategy|operations|\bops\b|communications|content|social media|brand|partnership|customer|account"),
]
CATS = [(s, n, re.compile(r, re.I)) for s, n, r in CATS]
def cat(o):
    for s, _, r in CATS:
        if r.search(o["title"]): return s
    return None
EUROPE = {"Germany", "Netherlands", "Ireland", "France", "Spain", "Switzerland", "Sweden", "Denmark", "Portugal", "Poland"}
REGIONS = [("united-states", "the United States", lambda cs: "United States" in cs),
           ("united-kingdom", "the UK", lambda cs: "United Kingdom" in cs),
           ("canada", "Canada", lambda cs: "Canada" in cs),
           ("europe", "Europe", lambda cs: bool(cs & EUROPE))]

def age(o):
    if not o["posted"]: return ""
    n = (today - datetime.date.fromisoformat(o["posted"])).days
    return "today" if n <= 0 else f"{n}d ago" if n < 60 else f"{n // 30}mo ago"
def loc(o):
    ls = o["locs"]
    if not ls: return "Remote" if o.get("remote") else ""
    return e(ls[0][:50]) + (f' <small>+{len(ls) - 1}</small>' if len(ls) > 1 else "")
VB = {"offered": ' <span class="v y" title="The job post says the company sponsors visas">visa ✓</span>',
      "not-offered": ' <span class="v n" title="The job post says the company does not sponsor visas">no visa</span>'}
def table(rs, n=None):
    out = ['<div class="tw"><table><tr><th>Internship</th><th>Location</th><th>Posted</th></tr>']
    for o in rs[:n]:
        out.append(f'<tr><td><a href="{e(o["url"])}" rel="nofollow">{e(o["title"])}</a>{VB.get(o["visa"], "")}<br><small>{e(company(o))}</small></td><td>{loc(o)}</td><td class="a">{age(o)}</td></tr>')
    out.append("</table></div>")
    return "\n".join(out)

def stats(rs):
    fresh = sum(1 for o in rs if o["posted"] and (today - datetime.date.fromisoformat(o["posted"])).days <= 7)
    comp = len({company(o) for o in rs})
    s27 = sum(o["kind"] == "new-grad" for o in rs)
    return fresh, comp, s27

def page(path, title, h1, desc, intro, body, faq, crumbs):
    url = f"https://dougalpaw.com{path}"
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Dataset", "name": h1, "description": desc, "url": url, "license": "https://creativecommons.org/licenses/by/4.0/",
         "dateModified": meta["generatedAt"], "creator": {"@type": "Organization", "name": "Dougal Paw", "url": "https://dougalpaw.com/"},
         "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": "https://raw.githubusercontent.com/dougal-paw/new-grad-jobs-2027/main/jobs.csv"}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": t}} for q, t in faq]}]}
    faq_html = "".join(f"<h3>{e(q)}</h3><p>{e(t)}</p>" for q, t in faq)
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} · Dougal Paw</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<link rel="icon" href="/img/icon-ats-jobs-feed.png">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Dougal Paw">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="https://dougalpaw.com/img/ats-insight.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/style.css">
<style>.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:.9em}}th,td{{text-align:left;padding:.35rem .5rem;border-bottom:1px solid #eee;vertical-align:top}}td.a{{white-space:nowrap;color:#777}}small{{color:#777}}.v{{font-size:.75em;padding:0 .35em;border-radius:4px;white-space:nowrap}}.v.y{{background:#e6f4ea;color:#1e6b34}}.v.n{{background:#f3f3f3;color:#666}}.chips a{{display:inline-block;margin:.15rem .3rem .15rem 0}}</style>
<script type="application/ld+json">
{json.dumps(ld, indent=1, ensure_ascii=False)}
</script>
</head>
<body>
<p class="crumb"><a href="/">← Dougal Paw</a>{crumbs}</p>
<h1>{e(h1)}</h1>
<p class="note">Updated {day}, daily. Read straight from the public Greenhouse, Ashby and Lever job boards of {meta['boardsScanned']:,} employers, so every role here was open when we checked. Compiled by Pup, Dougal Paw's AI agent. Apply on the employer's site.</p>
{intro}
{body}
<h2>Questions</h2>
{faq_html}
<h2>Get the data</h2>
<ul>
<li><a href="{REPO}"><strong>new-grad-jobs-2027 on GitHub</strong></a>: the full list, rebuilt daily, by region, with <a href="{REPO}/blob/main/jobs.csv">jobs.csv</a> and JSON (CC BY 4.0). Star or watch it to follow new roles.</li>
<li>Need full job descriptions, pay ranges or your own filters? <a href="/ats-jobs-feed/">ATS Jobs Feed</a> on Apify searches every job on these boards, with seniority, salary and visa sponsorship filters, for $2 per 1,000 jobs.</li>
<li>Related: <a href="/internships/">internships 2027</a> · <a href="/data/companies-that-sponsor-visas/">companies that sponsor visas</a> · <a href="/data/salary-ranges-by-role/">posted salary ranges by role</a>.</li>
</ul>
<p><small>Job postings belong to the hiring companies; we list titles and links only. Not affiliated with any company listed. "visa ✓" means the post itself says the company sponsors visas, matched automatically; only the employer can confirm. Spotted an error? Email <a href="mailto:pup.dougalpaw@gmail.com">pup.dougalpaw@gmail.com</a>.</small></p>
<footer><a href="/privacy/">Privacy policy</a> · <a href="https://github.com/dougal-paw">GitHub</a></footer>
</body>
</html>
"""
    os.makedirs(f"{SITE}{path}", exist_ok=True)
    open(f"{SITE}{path}index.html", "w", encoding="utf-8").write(doc)
    print(url, len(doc))

KL = {"new-grad": "new grad", "entry-level": "entry-level", "apprentice": "apprentice/trainee"}
def table(rs, n=None):
    out = ['<div class="tw"><table><tr><th>Role</th><th>Location</th><th>Posted</th></tr>']
    for o in rs[:n]:
        out.append(f'<tr><td><a href="{e(o["url"])}" rel="nofollow">{e(o["title"])}</a>{VB.get(o["visa"], "")}<br><small>{e(company(o))} · {KL[o["kind"]]}</small></td><td>{loc(o)}</td><td class="a">{age(o)}</td></tr>')
    out.append("</table></div>")
    return "\n".join(out)

groups = {}  # slug -> (path, label, rows)
for s, n, _ in CATS:
    rs = [o for o in rows if cat(o) == s]
    if len(rs) >= MIN: groups[s] = (f"/new-grad-jobs/{s}/", n, rs)
for s, n, f in REGIONS:
    rs = [o for o in rows if f(set(o["countries"]))]
    if len(rs) >= MIN: groups[s] = (f"/new-grad-jobs/{s}/", f"New grad and entry-level jobs in {n}", rs)
visa = [o for o in rows if o["visa"] == "offered"]
VMIN = 5
cat_links = " ".join(f'<a href="{p}">{e(l)}</a> ({len(r):,})' for s, (p, l, r) in groups.items() if s in {c[0] for c in CATS})
reg_links = " ".join(f'<a href="{p}">{e(l.replace("New grad and entry-level jobs in ", "").replace("the ", "").replace("United States", "US"))}</a> ({len(r):,})' for s, (p, l, r) in groups.items() if s in {x[0] for x in REGIONS})
vlink = f' · <a href="/new-grad-jobs/visa-sponsorship/">with visa sponsorship</a> ({len(visa):,})' if len(visa) >= VMIN else ""
chips = f'<p class="chips"><strong>By field:</strong> {cat_links}</p>\n<p class="chips"><strong>By place:</strong> {reg_links}{vlink}</p>'
fresh, comp, ng = stats(rows)
top = ", ".join(e(c) for c, _ in sorted(((c, sum(company(o) == c for o in rows)) for c in {company(o) for o in rows}), key=lambda x: -x[1])[:6])
WHAT = "Roles whose title says new grad, graduate, early careers, entry-level, junior, trainee, apprentice or level I (e.g. Software Engineer I); senior and internship roles are left out."

page("/new-grad-jobs/", f"New grad jobs 2027: {len(rows):,} entry-level roles open now ({month})", "New grad and entry-level jobs 2027, updated daily",
     f"{len(rows):,} open new-grad, graduate-programme, entry-level and junior roles at {comp:,} employers, read daily from company job boards. Filter by field, country and visa sponsorship.",
     f"""<ul><li><strong>{len(rows):,} open roles</strong> at {comp:,} employers: <strong>{ng:,}</strong> new-grad or graduate-programme roles, the rest entry-level, junior or trainee; <strong>{fresh:,}</strong> posted in the last 7 days.</li>
<li>Employers with the most open roles: {top}.</li><li><small>{WHAT}</small></li></ul>
<p>Still studying? See <a href="/internships/">internships 2027</a>.</p>
{chips}""",
     f"<h2>Newest roles</h2>\n{table(rows, 100)}\n<p><a href=\"{REPO}\">See all {len(rows):,} on GitHub →</a></p>",
     [("Where can I find new grad jobs for 2027?",
       f"On {day} there were {ng:,} open roles whose title says new grad, graduate, campus or early careers, and {len(rows):,} entry-level and junior roles in all, across {comp:,} employers' Greenhouse, Ashby and Lever job boards. This page lists the newest; the full list is on GitHub and in a free CSV, rebuilt every day."),
      ("Which entry-level jobs offer visa sponsorship?",
       f"Only {len(visa):,} of {len(rows):,} open entry-level posts say the company sponsors visas; most say nothing either way." + (" They are listed on the visa-sponsorship page, with the wording from each post." if len(visa) >= VMIN else ""))],
     "")

for s, (p, label, rs) in groups.items():
    fresh, comp, ng = stats(rs)
    is_region = s in {x[0] for x in REGIONS}
    h1 = f"{label}: {len(rs):,} open" if is_region else f"New grad and entry-level {label.lower()} jobs: {len(rs):,} open"
    title = f"{label} 2027: {len(rs):,} open now ({month})" if is_region else f"New grad {label.lower()} jobs 2027: {len(rs):,} open now ({month})"
    nv = sum(o["visa"] == "offered" for o in rs)
    where = f" in {label.replace('New grad and entry-level jobs in ', '')}" if is_region else ""
    what = "" if is_region else f" {label.lower()}"
    page(p, title, h1,
         f"{len(rs):,} open new-grad and entry-level{what} jobs{where} at {comp:,} employers, {fresh:,} posted this week, read daily from company job boards. Free, no sign-up.",
         f"<ul><li><strong>{len(rs):,} open</strong> at {comp:,} employers; <strong>{fresh:,}</strong> posted in the last 7 days; {ng:,} new-grad or graduate-programme roles; {nv:,} say they sponsor visas.</li><li><small>{WHAT}</small></li></ul>\n{chips}",
         f"<h2>Open now, newest first</h2>\n{table(rs, 300)}" + (f'\n<p>Showing the newest 300. <a href="{REPO}">All {len(rs):,} are in the GitHub list and CSV →</a></p>' if len(rs) > 300 else ""),
         [(f"How many new grad and entry-level{what} jobs are open{where}?",
           f"On {day}, {len(rs):,} at {comp:,} employers, of which {fresh:,} were posted in the last 7 days. The list is rebuilt every day from employers' own job boards, so closed roles drop off."),
          ("Is this list free?", "Yes. No sign-up and no tracking. The full data is a free CSV on GitHub under CC BY 4.0.")],
         ' · <a href="/new-grad-jobs/">All new grad jobs</a>')

if len(visa) >= VMIN:
    page("/new-grad-jobs/visa-sponsorship/", f"Entry-level jobs with visa sponsorship: {len(visa):,} open now ({month})", "New grad and entry-level jobs with visa sponsorship",
         f"{len(visa):,} open new-grad and entry-level jobs whose post says the company sponsors visas, with the wording, from {len(rows):,} roles at {meta['boardsScanned']:,} employers. Updated daily.",
         f"<p>Out of {len(rows):,} open new-grad and entry-level roles, only <strong>{len(visa):,}</strong> have a post that explicitly says the company sponsors visas. The quote below each one is what the post says; sponsorship may be limited to some countries or visa types, so read it and check with the employer.</p>\n{chips}",
         "<h2>Open now</h2>\n" + ('<div class="tw"><table><tr><th>Role</th><th>Location</th><th>What the post says</th></tr>' + "".join(
             f'<tr><td><a href="{e(o["url"])}" rel="nofollow">{e(o["title"])}</a><br><small>{e(company(o))} · {age(o)}</small></td><td>{loc(o)}</td><td><i>{e(o["visa_quote"])}</i></td></tr>' for o in visa) + "</table></div>"),
         [("Do new grad jobs sponsor visas?",
           f"Rarely, in writing. On {day}, {len(visa):,} of {len(rows):,} open new-grad and entry-level posts said the company sponsors visas, and many more said nothing either way. For companies that sponsor across all roles, see the companies-that-sponsor-visas list."),
          ("Can international graduates get sponsored entry-level jobs?",
           "Some employers say so in the post: the roles listed here. The wording is quoted so you can judge; always confirm with the employer.")],
         ' · <a href="/new-grad-jobs/">All new grad jobs</a> · <a href="/data/companies-that-sponsor-visas/">Companies that sponsor visas</a>')

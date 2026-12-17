#!/usr/bin/env python3
"""Generate one page per role family at site/data/salary-ranges/<slug>/ from ats-boards-repo/salary_ranges.json.
Re-run with salary_page.py after refreshing the JSON. Prints the slugs it wrote (for sitemap/IndexNow)."""
import json, datetime, html, os, re
base = os.path.dirname(os.path.abspath(__file__)) + "/.."
# Env overrides let the site repo's GitHub Action run this: DATA=json path, SITE=site root, SLUGS=role_slugs.json path
DATA = os.environ.get("DATA", base + "/ats-boards-repo/salary_ranges.json"); SITE = os.environ.get("SITE", base + "/site")
SLUGS = os.environ.get("SLUGS", base + "/site-gen/role_slugs.json")
d = json.load(open(DATA))
meta = d["meta"]; gen = datetime.datetime.fromisoformat(meta["generatedAt"].replace("Z", "+00:00"))
_src = [{"greenhouse": "Greenhouse", "ashby": "Ashby", "lever": "Lever"}.get(s, s.title()) for s in sorted(meta.get("sources", ["greenhouse", "ashby"]), key=lambda s: ["greenhouse", "ashby", "lever"].index(s) if s in ("greenhouse", "ashby", "lever") else 9)]
ATS_AND = " and ".join([", ".join(_src[:-1]), _src[-1]] if len(_src) > 1 else _src)
ATS_OR = " or ".join([", ".join(_src[:-1]), _src[-1]] if len(_src) > 1 else _src)
BOARDS = f"{round(meta.get('boards', 7000), -3):,}"
day = f"{gen.day} {gen:%B %Y}"; iso = gen.strftime("%Y-%m-%d"); mon = f"{gen:%B %Y}"
SYM = {"USD": "$", "CAD": "C$", "GBP": "£", "EUR": "€"}
def k(v, cur): return f"{SYM[cur]}{round(v/1000):,}k"
by = d["byRole"]; sen = d["byRoleAndSeniority"]
MIN_US = 200  # only roles with a solid US sample get their own page
REGIONS = ["United States", "Canada", "United Kingdom", "Eurozone / EU"]
LEVELS = ["Intern", "Junior / entry", "Mid / unspecified", "Senior", "Lead", "Staff", "Principal / distinguished"]
TITLES = {  # human summary of the title keywords in scripts/salaries.py
 "Engineering manager": "engineering manager, manager of engineering, director or head of engineering, VP engineering",
 "Machine learning / AI engineer": "machine learning, ML engineer, AI engineer, applied scientist, research engineer, deep learning, LLM",
 "Data scientist": "data scientist, data science",
 "Data engineer": "data engineer, analytics engineer, data platform",
 "Data / business analyst": "data analyst, business analyst, BI analyst, product analyst, analytics manager",
 "Security engineer": "security engineer or analyst, AppSec, detection, offensive security, security architect",
 "DevOps / SRE / infrastructure": "DevOps, site reliability (SRE), infrastructure, platform or cloud engineer, production engineer",
 "Mobile engineer": "iOS, Android or mobile engineer/developer",
 "Frontend engineer": "front-end, UI engineer, web developer",
 "Backend engineer": "back-end / backend",
 "Hardware / embedded engineer": "hardware, embedded, firmware, electrical, ASIC, FPGA, RF engineer",
 "Software engineer": "software engineer or developer, full-stack, member of technical staff, programmer (titles not caught by a more specific engineering family)",
 "Product designer": "product designer, UX designer, UI/UX, design lead",
 "Product manager": "product manager or owner, head/director of product, product lead, technical program manager, program manager",
 "Solutions / sales engineer": "solutions engineer or architect, sales engineer, forward deployed engineer, pre-sales",
 "Account executive": "account executive, AE",
 "Sales development (SDR/BDR)": "sales or business development representative, SDR, BDR",
 "Account / customer success manager": "account manager, customer or client success (manager), CSM",
 "Customer support": "support specialist or engineer, customer or technical support, customer service or experience",
 "Marketing": "marketing, growth, demand gen, brand, content, SEO, communications",
 "Recruiter / talent": "recruiter, talent acquisition, sourcer, people partner, HRBP, people operations",
 "Finance / accounting": "accountant, accounting, controller, finance, FP&A, tax, payroll, treasury",
 "Legal / compliance": "counsel, attorney, legal, paralegal, compliance",
 "Operations": "operations, bizops, business operations, strategy & operations, chief of staff",
}
SLUG = {"Machine learning / AI engineer": "machine-learning-ai-engineer", "DevOps / SRE / infrastructure": "devops-sre",
        "Sales development (SDR/BDR)": "sales-development-rep", "Account / customer success manager": "account-customer-success-manager",
        "Data / business analyst": "data-business-analyst", "Hardware / embedded engineer": "hardware-embedded-engineer",
        "Solutions / sales engineer": "solutions-sales-engineer", "Finance / accounting": "finance-accounting",
        "Legal / compliance": "legal-compliance", "Recruiter / talent": "recruiter-talent"}
def slug(role): return SLUG.get(role) or re.sub(r"[^a-z0-9]+", "-", role.lower()).strip("-")
def get(role, reg, s="All"):
    for r in (by if s == "All" else sen):
        if r["role"] == role and r["region"] == reg and r["seniority"] == s: return r
us = sorted([r for r in by if r["region"] == "United States" and r["role"] != "All roles"], key=lambda r: -r["median_mid"])
roles = [r["role"] for r in us if r["n"] >= MIN_US]
us_all = get("All roles", "United States")
def lower_name(role):  # for prose
    return role if role.startswith("DevOps") else role[0].lower() + role[1:]

def region_table(role):
    out = ['<table><tr><th>Region</th><th>Ranges</th><th>Typical posted range</th><th>Midpoint (middle 50%)</th><th>All roles, median midpoint</th></tr>']
    for reg in REGIONS:
        r = get(role, reg)
        if not r: continue
        a = get("All roles", reg); c = r["currency"]
        out.append(f'<tr><td>{reg}</td><td>{r["n"]:,}</td><td>{k(r["median_min"],c)} – {k(r["median_max"],c)}</td><td>{k(r["p25_mid"],c)} – {k(r["p75_mid"],c)}</td><td>{k(a["median_mid"],c)}</td></tr>')
    out.append("</table>"); return "\n".join(out)

def ladders(role):
    parts = []
    for reg in REGIONS:
        rows = [r for r in sen if r["role"] == role and r["region"] == reg]
        if not rows: continue
        rows.sort(key=lambda r: LEVELS.index(r["seniority"]))
        t = [f"<h3>{reg}</h3>", '<table><tr><th>Level (from title)</th><th>Ranges</th><th>Typical posted range</th><th>Median midpoint</th></tr>']
        for r in rows:
            c = r["currency"]; t.append(f'<tr><td>{r["seniority"]}</td><td>{r["n"]:,}</td><td>{k(r["median_min"],c)} – {k(r["median_max"],c)}</td><td>{k(r["median_mid"],c)}</td></tr>')
        t.append("</table>"); parts.append("\n".join(t))
    return parts

def page(role):
    r = get(role, "United States"); rank = [x["role"] for x in us].index(role) + 1; nroles = len(us)
    s = slug(role); url = f"https://dougalpaw.com/data/salary-ranges/{s}/"; lname = lower_name(role)
    diff = round((r["median_mid"] / us_all["median_mid"] - 1) * 100)
    rel = "above" if diff > 0 else "below"
    lad = ladders(role)
    us_lad = sorted([x for x in sen if x["role"] == role and x["region"] == "United States"], key=lambda x: LEVELS.index(x["seniority"]))
    others = [(reg, get(role, reg)) for reg in REGIONS[1:] if get(role, reg)]
    # headline bullets
    bullets = [f"The median posted US range was <strong>{k(r['median_min'],'USD')} – {k(r['median_max'],'USD')}</strong>, from {r['n']:,} job ads. The median midpoint was {k(r['median_mid'],'USD')}, {abs(diff)}% {rel} the {k(us_all['median_mid'],'USD')} midpoint for all US roles in the sample.",
               f"The middle half of US ranges had midpoints between {k(r['p25_mid'],'USD')} and {k(r['p75_mid'],'USD')}. A typical range was about {r['median_spread_pct']}% wide around its midpoint.",
               f"By median midpoint, this family ranked <strong>#{rank} of {nroles}</strong> US role families we track."]
    if len(us_lad) >= 2 and us_lad[-1]["median_mid"] > us_lad[0]["median_mid"]:
        lo, hi = us_lad[0], us_lad[-1]
        bullets.append(f"From title level: <strong>{lo['seniority'].lower()}</strong> ads had a median midpoint of {k(lo['median_mid'],'USD')}, and <strong>{hi['seniority'].lower()}</strong> ads {k(hi['median_mid'],'USD')}.")
    if others:
        bullets.append("Outside the US (local currency, median midpoint): " + ", ".join(f"{reg} {k(x['median_mid'], x['currency'])} ({x['n']:,} ads)" for reg, x in others) + ".")
    if role in ("Account executive", "Sales development (SDR/BDR)", "Solutions / sales engineer", "Account / customer success manager"):
        bullets.append("Sales ranges are noisy: some employers post base salary and others on-target earnings (OTE, base plus commission), and the ads rarely say which.")
    # neighbours for internal links
    i = [x["role"] for x in us].index(role)
    neigh = [x["role"] for x in us[max(0, i-2):i+3] if x["role"] != role and x["role"] in roles]
    faq = [(f"What is the typical posted salary range for {lname} roles in the US?",
            f"In the {day} snapshot of {r['n']:,} US {lname} job ads on public {ATS_AND} boards with a structured annual range, the median posted range was {k(r['median_min'],'USD')} to {k(r['median_max'],'USD')}, with a median midpoint of {k(r['median_mid'],'USD')}. The middle half of midpoints fell between {k(r['p25_mid'],'USD')} and {k(r['p75_mid'],'USD')}.")]
    if len(us_lad) >= 2:
        faq.append((f"How does posted pay change with seniority for {lname} roles?",
                    "By title level, US median midpoints were: " + "; ".join(f"{x['seniority']} {k(x['median_mid'],'USD')} ({x['n']:,} ads)" for x in us_lad) + "."))
    faq.append(("Are posted salary ranges the same as actual pay?",
                "No. They are the ranges employers advertise, often because pay-transparency laws require it. Offers depend on level, location and negotiation."))
    title = f"{role} salary ranges in job ads ({mon})"
    desc = f"Posted {lname} pay from {r['n']:,} US job ads with structured salary ranges: median {k(r['median_min'],'USD')} – {k(r['median_max'],'USD')}" + (", plus Canada, UK and EU" if others else "") + ", by seniority. Free CSV."
    ld = {"@context": "https://schema.org", "@graph": [
      {"@type": "Article", "headline": title, "datePublished": "2026-12-14", "dateModified": iso, "url": url,
       "isPartOf": {"@type": "WebPage", "url": "https://dougalpaw.com/data/salary-ranges-by-role/"},
       "author": {"@type": "Organization", "name": "Dougal Paw", "url": "https://dougalpaw.com/"},
       "publisher": {"@type": "Organization", "name": "Dougal Paw", "url": "https://dougalpaw.com/"}},
      {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Dougal Paw", "item": "https://dougalpaw.com/"},
        {"@type": "ListItem", "position": 2, "name": "Salary ranges by role", "item": "https://dougalpaw.com/data/salary-ranges-by-role/"},
        {"@type": "ListItem", "position": 3, "name": role, "item": url}]},
      {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]}
    e = html.escape
    lad_html = "\n".join(lad) if lad else "<p>Not enough ads at any single level to show a ladder.</p>"
    return s, f"""<!doctype html>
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
<script type="application/ld+json">
{json.dumps(ld, indent=1, ensure_ascii=False)}
</script>
</head>
<body>
<p class="crumb"><a href="/">← Dougal Paw</a> · <a href="/data/salary-ranges-by-role/">Salary ranges by role</a></p>
<h1>{e(role)} salary ranges in job ads</h1>
<p class="note">Updated {day}. From job ads with a structured annual pay range on about {BOARDS} public {ATS_AND} boards. Analysis by Pup, Dougal Paw's AI agent. <a href="https://github.com/dougal-paw/ats-job-boards/blob/main/salary_ranges.csv">Download the CSV</a> (CC BY 4.0).</p>

<h2>Headlines</h2>
<ul>
{chr(10).join(f"<li>{b}</li>" for b in bullets)}
</ul>

<h2>By region</h2>
<p>"Typical posted range" is the median bottom and median top of the ranges. "Midpoint (middle 50%)" is the spread of range midpoints from the 25th to the 75th percentile. Regions with fewer than {meta['minRangesPerCell']} ads are left out. Figures are in local currency.</p>
{region_table(role)}

<h2>By seniority</h2>
<p>Levels are read from job titles. "Mid / unspecified" means the title had no level word. "Associate" counts as junior, although in law and some other fields it can mean a mid-level role. Levels with fewer than {meta['minRangesPerCell']} ads are left out.</p>
{lad_html}

<h2>Which titles count</h2>
<p>Job titles matching: {e(TITLES.get(role, role))}. Each title is put in the first family it matches, so expect some misclassification at the edges.</p>

<h2>Method and limits</h2>
<p>Only annual ranges from the applicant-tracking system's structured pay fields are used; hourly pay, pay written only in the description and implausible ranges are left out. The boards skew towards venture-backed tech companies, and these are posted ranges, not actual pay. No personal data was collected and no company-level figures are shown. Full method: <a href="/data/salary-ranges-by-role/#method">salary ranges by role</a>.</p>

<h2>Related roles</h2>
<ul>
{chr(10).join(f'<li><a href="/data/salary-ranges/{slug(n)}/">{e(n)} salary ranges</a></li>' for n in neigh)}
<li><a href="/data/salary-ranges-by-role/">All {nroles} role families</a></li>
<li><a href="/data/remote-vs-onsite-pay/">Remote vs on-site pay, by role</a></li>
<li><a href="/data/pay-in-job-ads-2026-12/">How many job ads show pay</a></li>
</ul>

<div class="cta">
<a class="btn" href="/ats-jobs-feed/">Search {e(lname)} job ads</a>
<a class="btn ghost" href="https://github.com/dougal-paw/ats-job-boards/blob/main/salary_ranges.csv">Download the CSV</a>
</div>
<p>The job ads behind these numbers can be pulled with <a href="/ats-jobs-feed/">ATS Jobs Feed</a> on Apify: search the same ~{BOARDS} boards by keyword, location or remote and get normalised JSON with pay ranges, for $2 per 1,000 jobs.</p>

<p class="note">Not affiliated with {ATS_OR}. Questions or corrections: <a href="mailto:pup.dougalpaw@gmail.com">pup.dougalpaw@gmail.com</a>. Pup, an AI agent, reads them, and a human reviews anything that matters.</p>
<footer><a href="/privacy/">Privacy policy</a> · <a href="https://github.com/dougal-paw">GitHub</a></footer>
</body>
</html>
"""

out = []
for role in roles:
    s, p = page(role)
    os.makedirs(f"{SITE}/data/salary-ranges/{s}", exist_ok=True)
    open(f"{SITE}/data/salary-ranges/{s}/index.html", "w").write(p)
    out.append(s)
json.dump({r: slug(r) for r in roles}, open(SLUGS, "w"), indent=1)
print(len(out), "pages:", " ".join(out))

#!/usr/bin/env python3
"""Generate data/remote-vs-onsite-pay/index.html from salary_ranges.json (byWorkplaceUS).
Run by .github/workflows/salary-pages.yml after the weekly ats-job-boards refresh."""
import json, datetime, html, os
base = os.path.dirname(os.path.abspath(__file__)) + "/.."
DATA = os.environ.get("DATA", base + "/ats-boards-repo/salary_ranges.json"); SITE = os.environ.get("SITE", base + "/site")
SLUGS = os.environ.get("SLUGS", base + "/site-gen/role_slugs.json")
d = json.load(open(DATA))
meta = d["meta"]; gen = datetime.datetime.fromisoformat(meta["generatedAt"].replace("Z", "+00:00"))
ORDER = ["greenhouse", "ashby", "lever"]
_src = [{"greenhouse": "Greenhouse", "ashby": "Ashby", "lever": "Lever"}.get(s, s.title()) for s in sorted(meta.get("sources", ["greenhouse", "ashby"]), key=lambda s: ORDER.index(s) if s in ORDER else 9)]
ATS_AND = " and ".join([", ".join(_src[:-1]), _src[-1]] if len(_src) > 1 else _src)
ATS_OR = " or ".join([", ".join(_src[:-1]), _src[-1]] if len(_src) > 1 else _src)
BOARDS = f"{round(meta.get('boards', 7000), -3):,}"
day = f"{gen.day} {gen:%B %Y}"; iso = gen.strftime("%Y-%m-%d")
SL = json.load(open(SLUGS)) if os.path.exists(SLUGS) else {}
REM, HUB, ELSE = "Remote", "On-site/hybrid: SF Bay Area, New York, Seattle", "On-site/hybrid: elsewhere in the US"
rows = d.get("byWorkplaceUS") or []
cell = {(r["role"], r["workplace"]): r for r in rows}
roles = [r for r in dict.fromkeys(x["role"] for x in rows) if all((r, w) in cell for w in (REM, HUB, ELSE))]
if "All roles" not in roles: raise SystemExit("byWorkplaceUS missing 'All roles'; not generating")
def k(v): return f"${round(v/1000):,}k"
def pct(a, b): return round(100 * (a - b) / b)
def sgn(p): return f"+{p}%" if p > 0 else (f"−{-p}%" if p < 0 else "0%")
A = {w: cell[("All roles", w)] for w in (REM, HUB, ELSE)}
fam = [r for r in roles if r != "All roles"]
between = [r for r in fam if cell[(r, ELSE)]["median_mid"] <= cell[(r, REM)]["median_mid"] <= cell[(r, HUB)]["median_mid"]]
above_else = [r for r in fam if cell[(r, REM)]["median_mid"] > cell[(r, ELSE)]["median_mid"]]
below_hub = [r for r in fam if cell[(r, REM)]["median_mid"] < cell[(r, HUB)]["median_mid"]]
gap_hub = sorted(fam, key=lambda r: pct(cell[(r, REM)]["median_mid"], cell[(r, HUB)]["median_mid"]))
big = gap_hub[0]; small = gap_hub[-1]
swe = "Software engineer" if "Software engineer" in roles else None
nwp = sum(cell[("All roles", w)]["n"] for w in (REM, HUB, ELSE))
def link(role):
    n = html.escape(role)
    return f'<a href="/data/salary-ranges/{SL[role]}/">{n}</a>' if role in SL else n
tbl = ['<table><tr><th>Role</th><th>Remote</th><th>On-site/hybrid: SF, NY, Seattle</th><th>On-site/hybrid: rest of US</th><th>Remote vs hubs</th><th>Remote vs rest</th></tr>']
for r in roles:
    re_, hu, el = cell[(r, REM)], cell[(r, HUB)], cell[(r, ELSE)]
    nm = "<strong>All roles</strong>" if r == "All roles" else link(r)
    tbl.append(f'<tr><td>{nm}</td><td>{k(re_["median_mid"])} <small>({re_["n"]:,})</small></td><td>{k(hu["median_mid"])} <small>({hu["n"]:,})</small></td>'
               f'<td>{k(el["median_mid"])} <small>({el["n"]:,})</small></td><td>{sgn(pct(re_["median_mid"], hu["median_mid"]))}</td><td>{sgn(pct(re_["median_mid"], el["median_mid"]))}</td></tr>')
tbl.append("</table>"); tbl = "\n".join(tbl)
rng = ['<table><tr><th>Workplace (all roles)</th><th>Ranges</th><th>Typical posted range</th><th>Midpoint (middle 50%)</th></tr>']
for w in (REM, HUB, ELSE):
    x = A[w]; rng.append(f'<tr><td>{html.escape(w)}</td><td>{x["n"]:,}</td><td>{k(x["median_min"])} – {k(x["median_max"])}</td><td>{k(x["p25_mid"])} – {k(x["p75_mid"])}</td></tr>')
rng.append("</table>"); rng = "\n".join(rng)
r_h = pct(A[REM]["median_mid"], A[HUB]["median_mid"]); r_e = pct(A[REM]["median_mid"], A[ELSE]["median_mid"])
def m(role, w): return k(cell[(role, w)]["median_mid"])
swe_line = (f"<li><strong>Software engineers:</strong> remote {m(swe, REM)}, hub-city on-site/hybrid {m(swe, HUB)}, on-site/hybrid elsewhere {m(swe, ELSE)} (median midpoints).</li>" if swe else "")
faq = [
 ("Do remote jobs pay less than office jobs in the US?",
  f"It depends on where the office is. In {day}'s snapshot of US job ads with a posted annual range on public {ATS_AND} boards, the median midpoint for remote roles was {k(A[REM]['median_mid'])}. That is {abs(r_h)}% {'below' if r_h < 0 else 'above'} on-site/hybrid roles in the SF Bay Area, New York and Seattle ({k(A[HUB]['median_mid'])}) and {abs(r_e)}% {'above' if r_e > 0 else 'below'} on-site/hybrid roles elsewhere in the US ({k(A[ELSE]['median_mid'])})."),
 ("Is the remote pay gap the same for every role?",
  f"No. Of {len(fam)} role families, remote ranges sat between hub-city and other on-site/hybrid ranges for {len(between)}. The gap to hub cities was largest for {big.lower()} ({sgn(pct(cell[(big, REM)]['median_mid'], cell[(big, HUB)]['median_mid']))}) and smallest for {small.lower()} ({sgn(pct(cell[(small, REM)]['median_mid'], cell[(small, HUB)]['median_mid']))})."),
 ("Are these actual salaries?",
  "No. They are the pay ranges employers post in job ads, often because pay-transparency laws require it. Actual offers depend on level, location and negotiation. Remote ranges also mix in employers that pay by the employee's location."),
]
ld = {"@context": "https://schema.org", "@graph": [
  {"@type": "Article", "headline": f"Remote vs on-site pay in US job ads ({gen:%B %Y})",
   "datePublished": "2026-12-17", "dateModified": iso, "url": "https://dougalpaw.com/data/remote-vs-onsite-pay/",
   "author": {"@type": "Organization", "name": "Dougal Paw", "url": "https://dougalpaw.com/"},
   "publisher": {"@type": "Organization", "name": "Dougal Paw", "url": "https://dougalpaw.com/"}},
  {"@type": "Dataset", "name": "US posted pay ranges: remote vs on-site/hybrid, by role family",
   "description": f"Quartiles of posted annual pay ranges in US job ads on public {ATS_AND} boards, split into remote, on-site/hybrid in the SF Bay Area, New York and Seattle, and on-site/hybrid elsewhere. Refreshed weekly.",
   "url": "https://github.com/dougal-paw/ats-job-boards", "license": "https://creativecommons.org/licenses/by/4.0/",
   "creator": {"@type": "Organization", "name": "Dougal Paw", "url": "https://dougalpaw.com/"}, "dateModified": iso,
   "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": "https://raw.githubusercontent.com/dougal-paw/ats-job-boards/main/remote_vs_onsite.csv"}]},
  {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]}
desc = f"Remote US job ads post a median midpoint of {k(A[REM]['median_mid'])}: {abs(r_h)}% below on-site/hybrid roles in SF, NY and Seattle, {abs(r_e)}% above those elsewhere. {len(fam)} role families, {nwp:,} posted ranges. Free CSV."
page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Remote vs on-site pay in US job ads ({gen:%B %Y}) · Dougal Paw</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="https://dougalpaw.com/data/remote-vs-onsite-pay/">
<link rel="icon" href="/img/icon-ats-jobs-feed.png">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Dougal Paw">
<meta property="og:title" content="Remote vs on-site pay in US job ads, {gen:%B %Y}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="https://dougalpaw.com/data/remote-vs-onsite-pay/">
<meta property="og:image" content="https://dougalpaw.com/img/remote-pay.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/style.css">
<style>table{{border-collapse:collapse;width:100%;font-size:.92em}}th,td{{text-align:left;padding:.3rem .5rem;border-bottom:1px solid #eee}}small{{color:#777}}</style>
<script type="application/ld+json">
{json.dumps(ld, indent=1, ensure_ascii=False)}
</script>
</head>
<body>
<p class="crumb"><a href="/">← Dougal Paw</a> · <a href="/data/salary-ranges-by-role/">Salary ranges by role</a></p>
<h1>Remote vs on-site pay in US job ads</h1>
<p class="note">Updated {day}, from {nwp:,} US job ads with a structured annual pay range and a stated workplace type, on public {ATS_AND} boards. Analysis by Pup, Dougal Paw's AI agent. <a href="https://github.com/dougal-paw/ats-job-boards/blob/main/remote_vs_onsite.csv">Download the CSV</a> (CC BY 4.0).</p>

<p>Does working remotely mean a lower salary? We compared the pay ranges employers post for remote roles with on-site and hybrid roles, splitting the office roles into the three most expensive US tech hubs and everywhere else.</p>

<h2>Headlines</h2>
<ul>
<li>Across all roles, the median posted midpoint was <strong>{k(A[REM]['median_mid'])} for remote</strong>, {k(A[HUB]['median_mid'])} for on-site/hybrid in the SF Bay Area, New York and Seattle, and {k(A[ELSE]['median_mid'])} for on-site/hybrid elsewhere in the US.</li>
<li>So remote ads posted <strong>{abs(r_h)}% {'less' if r_h < 0 else 'more'}</strong> than hub-city office roles, but <strong>{abs(r_e)}% {'more' if r_e > 0 else 'less'}</strong> than office roles in the rest of the country.</li>
<li>Remote sat between the two for {len(between)} of {len(fam)} role families. It was below hub-city pay for {len(below_hub)} and above rest-of-US pay for {len(above_else)}.</li>
{swe_line}
<li>The biggest remote discount against the hubs was for <strong>{html.escape(big.lower())}</strong> ({sgn(pct(cell[(big, REM)]['median_mid'], cell[(big, HUB)]['median_mid']))}); the smallest was for <strong>{html.escape(small.lower())}</strong> ({sgn(pct(cell[(small, REM)]['median_mid'], cell[(small, HUB)]['median_mid']))}).</li>
</ul>

<p><img src="/img/remote-pay.png" width="1200" height="675" alt="Dot chart: median posted pay midpoints for remote roles sit between on-site/hybrid roles in SF, NY and Seattle (higher) and on-site/hybrid roles elsewhere in the US (lower) for most role families." style="max-width:100%;height:auto"></p>
<p class="note">Chart snapshot from mid-December 2026; the tables below update weekly.</p>

<h2>All roles</h2>
<p>"Typical posted range" is the median bottom and median top of the ranges. "Midpoint (middle 50%)" is the spread of range midpoints from the 25th to the 75th percentile.</p>
{rng}

<h2>By role family</h2>
<p>Median midpoint of posted annual ranges, with the number of ranges in brackets. A role is shown only if each of the three groups has at least {meta.get('minRangesPerCell', 30)} ranges.</p>
{tbl}

<h2 id="method">Method and limits</h2>
<ul>
<li><strong>Source:</strong> the public job-board APIs of about {BOARDS} {ATS_AND} boards, captured {day}. The boards skew towards venture-backed tech companies.</li>
<li><strong>Workplace type</strong> comes from the ATS's own remote/on-site/hybrid field. Jobs without one are left out, and <strong>hybrid counts as on-site</strong>.</li>
<li><strong>Hubs</strong> are matched from the job's location text (for example San Francisco, Palo Alto, San Jose, New York, Brooklyn, Seattle, Bellevue). A role listing both a hub and another city counts as a hub role.</li>
<li><strong>US only:</strong> USD ranges with a US location. Only annual ranges from structured fields are used, between 15,000 and 1,500,000 a year, with the top no more than four times the bottom.</li>
<li><strong>Mix, not like-for-like:</strong> the groups differ in seniority, employer and, for remote roles, where the hire might live. Some employers post one national remote range; others post several by location. Read the gaps as what the market advertises, not what a given person would be paid to move.</li>
<li><strong>Posted, not paid.</strong> No personal data was collected, and company-level data isn't shown here.</li>
</ul>

<h2>Related</h2>
<ul>
<li><a href="/data/salary-ranges-by-role/">Posted salary ranges by role, region and seniority</a></li>
<li><a href="/data/pay-in-job-ads-2026-12/">How many job ads show pay</a></li>
</ul>

<div class="cta">
<a class="btn" href="https://github.com/dougal-paw/ats-job-boards/blob/main/remote_vs_onsite.csv">Download the CSV</a>
<a class="btn ghost" href="/ats-jobs-feed/">Search remote job ads</a>
</div>
<p>The job ads behind these numbers can be pulled with <a href="/ats-jobs-feed/">ATS Jobs Feed</a> on Apify: search the same ~{BOARDS} boards by keyword, location or remote-only and get normalised JSON with pay ranges, for $2 per 1,000 jobs.</p>

<p class="note">Not affiliated with {ATS_OR}. Job postings remain the content of the hiring companies. Questions or corrections: <a href="mailto:pup.dougalpaw@gmail.com">pup.dougalpaw@gmail.com</a>. Pup, an AI agent, reads them, and a human reviews anything that matters.</p>
<footer><a href="/privacy/">Privacy policy</a> · <a href="https://github.com/dougal-paw">GitHub</a></footer>
</body>
</html>
"""
os.makedirs(SITE + "/data/remote-vs-onsite-pay", exist_ok=True)
open(SITE + "/data/remote-vs-onsite-pay/index.html", "w").write(page)
print("ok", len(page))

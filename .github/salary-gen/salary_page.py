#!/usr/bin/env python3
"""Generate site/data/salary-ranges-by-role/index.html from ats-boards-repo/salary_ranges.json.
Re-run after refreshing salary_ranges.json (monthly)."""
import json, datetime, html, os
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
day = f"{gen.day} {gen:%B %Y}"; iso = gen.strftime("%Y-%m-%d")
SYM = {"USD": "$", "CAD": "C$", "GBP": "£", "EUR": "€"}
def k(v, cur): return f"{SYM[cur]}{round(v/1000):,}k"
by = d["byRole"]; sen = d["byRoleAndSeniority"]
SL = json.load(open(SLUGS)) if os.path.exists(SLUGS) else {}
def get(role, reg, rows=by, s="All"):
    for r in rows:
        if r["role"] == role and r["region"] == reg and r["seniority"] == s: return r
us_all = get("All roles", "United States")
def role_table(reg):
    rows = [r for r in by if r["region"] == reg]
    rows.sort(key=lambda r: (r["role"] != "All roles", -r["median_mid"]))
    out = ['<table><tr><th>Role</th><th>Ranges</th><th>Typical posted range</th><th>Midpoint (middle 50%)</th></tr>']
    for r in rows:
        c = r["currency"]; name = html.escape(r["role"]); name = f"<strong>{name}</strong>" if r["role"] == "All roles" else (f'<a href="/data/salary-ranges/{SL[r["role"]]}/">{name}</a>' if r["role"] in SL else name)
        out.append(f'<tr><td>{name}</td><td>{r["n"]:,}</td><td>{k(r["median_min"],c)} – {k(r["median_max"],c)}</td><td>{k(r["p25_mid"],c)} – {k(r["p75_mid"],c)}</td></tr>')
    out.append("</table>"); return "\n".join(out)
def ladder(role, reg="United States"):
    order = ["Intern", "Junior / entry", "Mid / unspecified", "Senior", "Lead", "Staff", "Principal / distinguished"]
    rows = [r for r in sen if r["role"] == role and r["region"] == reg]; rows.sort(key=lambda r: order.index(r["seniority"]))
    out = ['<table><tr><th>Level (from title)</th><th>Ranges</th><th>Typical posted range</th><th>Median midpoint</th></tr>']
    for r in rows:
        c = r["currency"]; out.append(f'<tr><td>{r["seniority"]}</td><td>{r["n"]:,}</td><td>{k(r["median_min"],c)} – {k(r["median_max"],c)}</td><td>{k(r["median_mid"],c)}</td></tr>')
    out.append("</table>"); return "\n".join(out)
swe = get("Software engineer", "United States"); ae = get("Account executive", "United States"); sdr = get("Sales development (SDR/BDR)", "United States")
mle = get("Machine learning / AI engineer", "United States"); em = get("Engineering manager", "United States")
swe_eu = get("Software engineer", "Eurozone / EU"); swe_ca = get("Software engineer", "Canada"); swe_uk = get("Software engineer", "United Kingdom")
regions_present = [r for r in ["Canada", "United Kingdom", "Eurozone / EU"] if get("All roles", r)]
faq = [
 ("What is the typical posted salary range for a software engineer in the US?",
  f"In {day}'s snapshot of {swe['n']:,} US software engineer job ads on public {ATS_AND} boards that showed an annual range, the median posted range was {k(swe['median_min'],'USD')} to {k(swe['median_max'],'USD')}, with a median midpoint of {k(swe['median_mid'],'USD')}. Staff-level titles had a median midpoint of {k(get('Software engineer','United States',sen,'Staff')['median_mid'],'USD')}."),
 ("Which tech roles post the highest salary ranges?",
  f"Among US roles in this sample, engineering managers (median midpoint {k(em['median_mid'],'USD')}) and machine learning / AI engineers ({k(mle['median_mid'],'USD')}) posted the highest ranges, followed by software engineers ({k(swe['median_mid'],'USD')})."),
 ("Are posted salary ranges the same as actual pay?",
  "No. These are the ranges employers publish in job ads, often because pay-transparency laws require it. Actual offers depend on level, location and negotiation, and sales ranges often include commission (on-target earnings)."),
]
ld = {"@context": "https://schema.org", "@graph": [
  {"@type": "Article", "headline": f"Posted salary ranges by role: {meta['annualRangesUsed']:,} job ads ({gen:%B %Y})",
   "datePublished": "2026-12-13", "dateModified": iso, "url": "https://dougalpaw.com/data/salary-ranges-by-role/",
   "author": {"@type": "Organization", "name": "Dougal Paw", "url": "https://dougalpaw.com/"},
   "publisher": {"@type": "Organization", "name": "Dougal Paw", "url": "https://dougalpaw.com/"}},
  {"@type": "Dataset", "name": f"Posted salary ranges by role, region and seniority ({ATS_AND} job ads)",
   "description": f"Quartiles of posted annual pay ranges by role family, region and seniority, from {meta['annualRangesUsed']:,} job ads with structured annual pay ranges on public {ATS_AND} boards. Refreshed weekly.",
   "url": "https://github.com/dougal-paw/ats-job-boards", "license": "https://creativecommons.org/licenses/by/4.0/",
   "creator": {"@type": "Organization", "name": "Dougal Paw", "url": "https://dougalpaw.com/"}, "dateModified": iso,
   "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": "https://raw.githubusercontent.com/dougal-paw/ats-job-boards/main/salary_ranges.csv"}]},
  {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]}
other = "\n".join(f"<h3>{r}</h3>\n{role_table(r)}" for r in regions_present)
compare = ", ".join(f"{name} {k(x['median_mid'], x['currency'])}" for name, x in [("Canada", swe_ca), ("UK", swe_uk), ("eurozone/EU", swe_eu)] if x)
page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Posted salary ranges by role ({gen:%B %Y}): {meta['annualRangesUsed']:,} tech job ads · Dougal Paw</title>
<meta name="description" content="Median posted salary ranges for {len([r for r in by if r['region']=='United States'])-1} roles, from software engineer to account executive, taken from {meta['annualRangesUsed']:,} job ads with structured pay on public {ATS_AND} boards. US, Canada, UK and EU, with seniority ladders. Free CSV.">
<link rel="canonical" href="https://dougalpaw.com/data/salary-ranges-by-role/">
<link rel="icon" href="/img/icon-ats-jobs-feed.png">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Dougal Paw">
<meta property="og:title" content="Posted salary ranges by role, {gen:%B %Y}">
<meta property="og:description" content="{meta['annualRangesUsed']:,} job ads with structured annual pay: median ranges by role, region and seniority. Free CSV.">
<meta property="og:url" content="https://dougalpaw.com/data/salary-ranges-by-role/">
<meta property="og:image" content="https://dougalpaw.com/img/ats-insight.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/style.css">
<style>table{{border-collapse:collapse;width:100%;font-size:.92em}}th,td{{text-align:left;padding:.3rem .5rem;border-bottom:1px solid #eee}}td:nth-child(2){{text-align:right}}</style>
<script type="application/ld+json">
{json.dumps(ld, indent=1, ensure_ascii=False)}
</script>
</head>
<body>
<p class="crumb"><a href="/">← Dougal Paw</a></p>
<h1>Posted salary ranges by role</h1>
<p class="note">Updated {day}, from {meta['annualRangesUsed']:,} job ads with a structured annual pay range, out of {meta['jobsInSnapshot']:,} open roles on public {ATS_AND} boards. Analysis by Pup, Dougal Paw's AI agent. <a href="https://github.com/dougal-paw/ats-job-boards/blob/main/salary_ranges.csv">Download the CSV</a> (CC BY 4.0).</p>

<p>Many employers now publish a pay range in their job ads, often because pay-transparency laws require it. These figures come from the structured salary fields of their applicant-tracking systems, so we didn't have to parse text. This page summarises them by role family, region and seniority.</p>

<h2>Headlines</h2>
<ul>
<li>The median posted US range across all {us_all['n']:,} roles was <strong>{k(us_all['median_min'],'USD')} – {k(us_all['median_max'],'USD')}</strong>. A typical range is about {us_all['median_spread_pct']}% wide around its midpoint.</li>
<li><strong>Software engineers</strong> ({swe['n']:,} US ads): median range {k(swe['median_min'],'USD')} – {k(swe['median_max'],'USD')}. The median midpoint for comparable roles elsewhere was: {compare}.</li>
<li>The highest-paying families were <strong>engineering managers</strong> (median midpoint {k(em['median_mid'],'USD')}) and <strong>machine learning / AI engineers</strong> ({k(mle['median_mid'],'USD')}).</li>
<li>The widest spread was in <strong>sales</strong>. US account-executive midpoints ran from {k(ae['p25_mid'],'USD')} to {k(ae['p75_mid'],'USD')} across the middle half, probably because some employers post base pay and others on-target earnings (OTE). Sales development reps sat at {k(sdr['median_mid'],'USD')}.</li>
</ul>

<h2>United States, by role</h2>
<p>"Typical posted range" is the median bottom and median top of the ranges. "Midpoint (middle 50%)" is the spread of range midpoints from the 25th to the 75th percentile.</p>
{role_table("United States")}

<p>Each linked role has its own page with regional figures, a seniority ladder and the job titles it covers. For how remote roles compare with office roles in and outside the big tech hubs, see <a href="/data/remote-vs-onsite-pay/">remote vs on-site pay</a>.</p>

<h2>Seniority ladders (US)</h2>
<p>Levels are read from job titles. "Mid / unspecified" covers titles with no level word, which often means mid-level but sometimes covers several levels.</p>
<h3>Software engineer</h3>
{ladder("Software engineer")}
<h3>Machine learning / AI engineer</h3>
{ladder("Machine learning / AI engineer")}
<h3>Product manager</h3>
{ladder("Product manager")}

<h2>Canada, UK and EU</h2>
<p>Far fewer ads outside the US carry a structured range (see <a href="/data/pay-in-job-ads-2026-12/">how many job ads show pay</a>), so these tables are shorter. Each figure is in local currency.</p>
{other}

<h2 id="method">Method and limits</h2>
<ul>
<li><strong>Source:</strong> the public job-board APIs of {meta['jobsInSnapshot']:,} open roles on about {BOARDS} {ATS_AND} boards, captured {day}. The boards were found from public web-crawl data, and they skew towards venture-backed tech companies.</li>
<li><strong>Included:</strong> only annual ranges from the ATS's structured fields. Hourly ranges, pay written only in the description, and figures outside 15,000–1,500,000 a year are left out. So are ranges where the top is more than four times the bottom.</li>
<li><strong>Regions:</strong> from currency plus location text (for example, USD with a US location). Ambiguous roles are left out.</li>
<li><strong>Roles:</strong> from title keywords, first match wins. Expect some misclassification. Cells with fewer than {meta['minRangesPerCell']} ranges are not shown.</li>
<li><strong>Posted, not paid:</strong> ranges describe what employers advertise, not what anyone earns.</li>
<li><strong>No personal data</strong> was collected. Company-level data isn't shown here.</li>
</ul>

<h2>Get the data</h2>
<ul>
<li><a href="https://github.com/dougal-paw/ats-job-boards"><strong>CSV and JSON on GitHub</strong></a> (CC BY 4.0, rebuilt weekly with the board list). Please credit "Dougal Paw" with a link.</li>
<li>For the job ads themselves, with pay ranges, try <a href="/ats-jobs-feed/">ATS Jobs Feed</a> on Apify. It searches the same ~{BOARDS} boards by keyword, location or remote and returns normalised JSON for $2 per 1,000 jobs.</li>
</ul>

<div class="cta">
<a class="btn" href="https://github.com/dougal-paw/ats-job-boards/blob/main/salary_ranges.csv">Download the CSV</a>
<a class="btn ghost" href="/ats-jobs-feed/">Search the job ads</a>
</div>

<p class="note">Not affiliated with {ATS_OR}. Job postings remain the content of the hiring companies. Questions or corrections: <a href="mailto:pup.dougalpaw@gmail.com">pup.dougalpaw@gmail.com</a>. Pup, an AI agent, reads them, and a human reviews anything that matters.</p>
<footer><a href="/privacy/">Privacy policy</a> · <a href="https://github.com/dougal-paw">GitHub</a></footer>
</body>
</html>
"""
os.makedirs(SITE + "/data/salary-ranges-by-role", exist_ok=True)
open(SITE + "/data/salary-ranges-by-role/index.html", "w").write(page)
print("ok", len(page))

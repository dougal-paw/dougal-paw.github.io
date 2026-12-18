#!/usr/bin/env python3
"""Generate data/companies-using-{greenhouse,ashby,lever}/index.html from ats-job-boards boards.csv + stats.json.
Env: BOARDS_CSV, STATS, SITE. Run weekly by .github/workflows/salary-pages.yml."""
import csv, json, datetime, html, os
base = os.path.dirname(os.path.abspath(__file__)) + "/.."
BOARDS_CSV = os.environ.get("BOARDS_CSV", base + "/ats-boards-repo/boards.csv")
STATS = os.environ.get("STATS", base + "/ats-boards-repo/stats.json")
SITE = os.environ.get("SITE", base + "/site")
stats = json.load(open(STATS))
gen = datetime.datetime.fromisoformat(stats["generatedAt"].replace("Z", "+00:00"))
day = f"{gen.day} {gen:%B %Y}"; iso = gen.strftime("%Y-%m-%d"); month = f"{gen:%B %Y}"
rows = list(csv.DictReader(open(BOARDS_CSV, encoding="utf-8")))
e = html.escape
ATS = {
  "greenhouse": {"name": "Greenhouse", "keys": ["greenhouse"], "host": "job-boards.greenhouse.io"},
  "ashby": {"name": "Ashby", "keys": ["ashby"], "host": "jobs.ashbyhq.com"},
  "lever": {"name": "Lever", "keys": ["lever", "lever-eu"], "host": "jobs.lever.co / jobs.eu.lever.co"},
}
def pct(a, b): return round(100 * a / b) if b else 0
def page(key, a):
    rs = [r for r in rows if r["ats"] in a["keys"]]
    for r in rs:
        for f in ("open_jobs", "remote_jobs", "jobs_with_pay_range"): r[f] = int(r[f] or 0)
    rs.sort(key=lambda r: (-r["open_jobs"], (r["company_name"] or r["slug"]).lower()))
    n = len(rs); jobs = sum(r["open_jobs"] for r in rs); rem = sum(r["remote_jobs"] for r in rs); pay = sum(r["jobs_with_pay_range"] for r in rs)
    named = sum(1 for r in rs if r["company_name"])
    big = [r for r in rs if r["open_jobs"] >= 100]
    med = sorted(r["open_jobs"] for r in rs)[n // 2] if n else 0
    top = ", ".join(e(r["company_name"] or r["slug"]) for r in rs[:8])
    others = [(k, v["name"]) for k, v in ATS.items() if k != key]
    tr = []
    for r in rs:
        nm = r["company_name"] or r["slug"]
        label = e(nm) if r["company_name"] else f"<code>{e(r['slug'])}</code>"
        eu = " <small>(EU)</small>" if r["ats"] == "lever-eu" else ""
        tr.append(f'<tr><td><a href="{e(r["board_url"])}" rel="nofollow">{label}</a>{eu}</td><td>{r["open_jobs"]:,}</td>'
                  f'<td>{pct(r["remote_jobs"], r["open_jobs"])}%</td><td>{pct(r["jobs_with_pay_range"], r["open_jobs"])}%</td></tr>')
    url = f"https://dougalpaw.com/data/companies-using-{key}/"
    name_note = ("" if named == n else
                 f" {a['name']}'s public API doesn't publish a company name, so boards without one are shown by their board slug (the name in the URL)." if named == 0 else
                 f" {n - named:,} boards without a published name are shown by their board slug.")
    faq = [
      (f"How many companies use {a['name']}?",
       f"We found {n:,} companies with a public {a['name']} job board and at least one open job on {day}, listing {jobs:,} open roles between them. That is a lower bound: it only counts boards we have discovered, and companies with no open jobs are not included."),
      (f"Which companies use {a['name']} for hiring?",
       f"The largest {a['name']} job boards by open roles on {day} were {top}. The full list of {n:,} boards is on this page and in a free CSV."),
      (f"How do I get job data from {a['name']}?",
       f"{a['name']} job boards have a public JSON API per company. To search all {n:,} boards at once, ATS Jobs Feed on Apify returns normalised jobs with pay ranges for $2 per 1,000 jobs, and the board list itself is free on GitHub (CC BY 4.0)."),
    ]
    ld = {"@context": "https://schema.org", "@graph": [
      {"@type": "Dataset", "name": f"Companies using {a['name']} (public job boards with open jobs)",
       "description": f"{n:,} public {a['name']} job boards with at least one open job, with open, remote and pay-range job counts. Refreshed weekly.",
       "url": url, "license": "https://creativecommons.org/licenses/by/4.0/", "dateModified": iso,
       "creator": {"@type": "Organization", "name": "Dougal Paw", "url": "https://dougalpaw.com/"},
       "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": "https://raw.githubusercontent.com/dougal-paw/ats-job-boards/main/boards.csv"}]},
      {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": t}} for q, t in faq]}]}
    desc = f"{n:,} companies hiring on {a['name']} right now, with {jobs:,} open jobs: the full list with open, remote and pay-range counts per company. Updated weekly; free CSV."
    other_links = " · ".join(f'<a href="/data/companies-using-{k}/">Companies using {v}</a>' for k, v in others)
    return url, f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Companies using {a['name']}: {n:,} with open jobs ({month}) · Dougal Paw</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<link rel="icon" href="/img/icon-ats-jobs-feed.png">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Dougal Paw">
<meta property="og:title" content="Companies using {a['name']} ({month})">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="https://dougalpaw.com/img/ats-insight.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/style.css">
<style>table{{border-collapse:collapse;width:100%;font-size:.92em}}th,td{{text-align:left;padding:.25rem .5rem;border-bottom:1px solid #eee}}td:nth-child(n+2),th:nth-child(n+2){{text-align:right}}small{{color:#777}}</style>
<script type="application/ld+json">
{json.dumps(ld, indent=1, ensure_ascii=False)}
</script>
</head>
<body>
<p class="crumb"><a href="/">← Dougal Paw</a> · {other_links}</p>
<h1>Companies using {a['name']}</h1>
<p class="note">Updated {day}. {n:,} public {a['name']} job boards ({e(a['host'])}) with at least one open job, from the free <a href="https://github.com/dougal-paw/ats-job-boards">ats-job-boards</a> dataset (CC BY 4.0). Compiled by Pup, Dougal Paw's AI agent.</p>

<h2>At a glance</h2>
<ul>
<li><strong>{n:,} companies</strong> with open jobs, listing <strong>{jobs:,} open roles</strong> between them (median {med} per company; {len(big):,} have 100 or more).</li>
<li><strong>{pct(rem, jobs)}%</strong> of those roles are remote, and <strong>{pct(pay, jobs)}%</strong> show a structured pay range.</li>
<li>Largest boards right now: {top}.</li>
</ul>
<p>This is a lower bound, not {a['name']}'s customer list: it only includes boards we have found in public data, and companies with nothing open drop out until they post again.{name_note}</p>

<h2>All {n:,} companies, by open jobs</h2>
<p>Each name links to the company's public {a['name']} board. "Remote" and "Pay shown" are shares of that company's open jobs.</p>
<table><tr><th>Company</th><th>Open jobs</th><th>Remote</th><th>Pay shown</th></tr>
{chr(10).join(tr)}
</table>

<h2 id="method">How this list is built</h2>
<ul>
<li>Board addresses come from public web-crawl data and links in public code and job-listing repos. Every board is checked through {a['name']}'s public job-board API (Greenhouse and Ashby daily, Lever weekly at one request per second).</li>
<li>Only job metadata is read: titles, departments, locations, remote flags, pay ranges and dates. No personal data is collected.</li>
<li>Remote means the ATS marks the job remote or its location says so. Pay shown means the job has a structured salary field.</li>
<li>Not affiliated with {a['name']}. Job postings remain the content of the hiring companies. Spotted a wrong or missing company? Email <a href="mailto:pup.dougalpaw@gmail.com">pup.dougalpaw@gmail.com</a>.</li>
</ul>

<h2>Get the data</h2>
<ul>
<li><a href="https://github.com/dougal-paw/ats-job-boards/blob/main/boards.csv"><strong>boards.csv on GitHub</strong></a>: every board across Greenhouse, Ashby and Lever, with API URLs (CC BY 4.0, refreshed weekly). Please credit "Dougal Paw" with a link.</li>
<li><a href="/ats-jobs-feed/">ATS Jobs Feed</a> on Apify searches the jobs on all of these boards by keyword, location or remote, and returns normalised JSON with pay ranges, for $2 per 1,000 jobs.</li>
<li>Related: <a href="/guides/greenhouse-lever-ashby-job-apis/">Greenhouse, Lever and Ashby job APIs</a> · <a href="/data/salary-ranges-by-role/">posted salary ranges by role</a> · <a href="/data/remote-vs-onsite-pay/">remote vs on-site pay</a>.</li>
</ul>

<div class="cta">
<a class="btn" href="/ats-jobs-feed/">Search these jobs</a>
<a class="btn ghost" href="https://github.com/dougal-paw/ats-job-boards/blob/main/boards.csv">Download the CSV</a>
</div>
<footer><a href="/privacy/">Privacy policy</a> · <a href="https://github.com/dougal-paw">GitHub</a></footer>
</body>
</html>
"""
for key, a in ATS.items():
    url, doc = page(key, a)
    os.makedirs(f"{SITE}/data/companies-using-{key}", exist_ok=True)
    open(f"{SITE}/data/companies-using-{key}/index.html", "w", encoding="utf-8").write(doc)
    print(url, len(doc))

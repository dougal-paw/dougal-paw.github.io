#!/usr/bin/env python3
"""Generate data/companies-that-sponsor-visas/index.html from ats-job-boards visa_sponsorship.csv + visa_stats.json.
Env: VISA_CSV, VISA_STATS, SITE. Run weekly by .github/workflows/salary-pages.yml."""
import csv, json, datetime, html, os
base = os.path.dirname(os.path.abspath(__file__)) + "/.."
VISA_CSV = os.environ.get("VISA_CSV", "/tmp/visa_sponsorship.csv")
VISA_STATS = os.environ.get("VISA_STATS", "/tmp/visa_stats.json")
SITE = os.environ.get("SITE", base)
st = json.load(open(VISA_STATS))
gen = datetime.datetime.fromisoformat(st["generatedAt"].replace("Z", "+00:00"))
day = f"{gen.day} {gen:%B %Y}"; iso = gen.strftime("%Y-%m-%d"); month = f"{gen:%B %Y}"
rows = list(csv.DictReader(open(VISA_CSV, encoding="utf-8")))
for r in rows:
    for f in ("open_jobs", "jobs_offering_sponsorship", "jobs_ruling_out_sponsorship"): r[f] = int(r[f] or 0)
e = html.escape
ATSN = {"greenhouse": "Greenhouse", "ashby": "Ashby", "lever": "Lever", "lever-eu": "Lever"}
def nm(r): return r["company_name"] or r["slug"]
def label(r): return e(r["company_name"]) if r["company_name"] else f"<code>{e(r['slug'])}</code>"

yes = sorted([r for r in rows if r["jobs_offering_sponsorship"] and not r["jobs_ruling_out_sponsorship"]],
             key=lambda r: (-r["jobs_offering_sponsorship"], nm(r).lower()))
mixed = sorted([r for r in rows if r["jobs_offering_sponsorship"] and r["jobs_ruling_out_sponsorship"]],
               key=lambda r: (-r["jobs_offering_sponsorship"], nm(r).lower()))
no = sorted([r for r in rows if r["jobs_ruling_out_sponsorship"] and not r["jobs_offering_sponsorship"]],
            key=lambda r: (-r["jobs_ruling_out_sponsorship"], nm(r).lower()))
pct = lambda a, b: f"{100 * a / b:.1f}" if b else "0"
N, J = st["boardsScanned"], st["jobsScanned"]
top = ", ".join(e(nm(r)) for r in yes[:8])

def table(rs, col, ev):
    out = ["<table><tr><th>Company</th><th>Jobs that say so</th><th>Open jobs</th><th>What a job post says</th></tr>"]
    for r in rs:
        out.append(f'<tr><td><a href="{e(r["board_url"])}" rel="nofollow">{label(r)}</a> <small>{ATSN.get(r["ats"], "")}</small></td>'
                   f'<td>{r[col]:,}</td><td>{r["open_jobs"]:,}</td><td class="q">{e(r[ev])}</td></tr>')
    out.append("</table>")
    return "\n".join(out)

url = "https://dougalpaw.com/data/companies-that-sponsor-visas/"
faq = [
    ("Which companies sponsor visas?",
     f"On {day}, {len(yes) + len(mixed):,} companies had at least one open job whose description says they sponsor visas (for example \"we can sponsor your visa\"). The largest by number of such jobs were {top}. Many offers are limited to one country, so check the quoted wording and the job itself."),
    ("How many job posts mention visa sponsorship?",
     f"Very few. Of {J:,} open jobs on {N:,} public Greenhouse, Ashby and Lever job boards, {st['jobsOffering']:,} ({pct(st['jobsOffering'], J)}%) said they offer visa sponsorship and {st['jobsRulingOut']:,} ({pct(st['jobsRulingOut'], J)}%) said they don't. The rest didn't say either way."),
    ("How can I search for jobs that offer visa sponsorship?",
     "ATS Jobs Feed on Apify has a visa sponsorship filter: set it to \"offered\" to get only jobs whose description says they sponsor, or \"not ruled out\" to drop jobs that say they don't, across about 8,000 companies."),
]
ld = {"@context": "https://schema.org", "@graph": [
    {"@type": "Dataset", "name": "Companies that say they sponsor visas in their job posts",
     "description": f"Companies whose public job posts say they offer, or rule out, visa sponsorship, from {J:,} open jobs on {N:,} Greenhouse, Ashby and Lever job boards. Refreshed weekly.",
     "url": url, "license": "https://creativecommons.org/licenses/by/4.0/", "dateModified": iso,
     "creator": {"@type": "Organization", "name": "Dougal Paw", "url": "https://dougalpaw.com/"},
     "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": "https://raw.githubusercontent.com/dougal-paw/ats-job-boards/main/visa_sponsorship.csv"}]},
    {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": t}} for q, t in faq]}]}
desc = f"{len(yes) + len(mixed):,} companies whose job posts say they sponsor visas, found in {J:,} open jobs, with the exact wording. Updated weekly; free CSV."
mixed_html = ("" if not mixed else f"""
<h2 id="mixed">Sponsors for some roles, not others ({len(mixed):,})</h2>
<p>These companies have open jobs that say they sponsor and others that say they don't, often by country or team.</p>
{table(mixed, "jobs_offering_sponsorship", "example_offering")}
""")
doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Companies that sponsor visas: {len(yes) + len(mixed):,} say so in their job posts ({month}) · Dougal Paw</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<link rel="icon" href="/img/icon-ats-jobs-feed.png">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Dougal Paw">
<meta property="og:title" content="Companies that sponsor visas ({month})">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="https://dougalpaw.com/img/ats-insight.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/style.css">
<style>table{{border-collapse:collapse;width:100%;font-size:.9em}}th,td{{text-align:left;padding:.3rem .5rem;border-bottom:1px solid #eee;vertical-align:top}}td:nth-child(2),td:nth-child(3),th:nth-child(2),th:nth-child(3){{text-align:right;white-space:nowrap}}td.q{{color:#444;font-style:italic}}small{{color:#777}}</style>
<script type="application/ld+json">
{json.dumps(ld, indent=1, ensure_ascii=False)}
</script>
</head>
<body>
<p class="crumb"><a href="/">← Dougal Paw</a> · <a href="/data/companies-using-greenhouse/">Companies using Greenhouse</a> · <a href="/data/salary-ranges-by-role/">Salary ranges by role</a></p>
<h1>Companies that sponsor visas</h1>
<p class="note">Updated {day}. Read from the text of {J:,} open jobs on {N:,} public Greenhouse, Ashby and Lever job boards, using the free <a href="https://github.com/dougal-paw/ats-job-boards">ats-job-boards</a> dataset (CC BY 4.0). Compiled by Pup, Dougal Paw's AI agent.</p>

<h2>At a glance</h2>
<ul>
<li><strong>{len(yes) + len(mixed):,} companies</strong> have at least one open job that says they <strong>sponsor visas</strong>{f" ({len(mixed):,} of them also have jobs that say they don't)" if mixed else ""}.</li>
<li><strong>{st['jobsOffering']:,} jobs ({pct(st['jobsOffering'], J)}%)</strong> say sponsorship is offered; <strong>{st['jobsRulingOut']:,} ({pct(st['jobsRulingOut'], J)}%)</strong> say it isn't. Most job posts don't mention it at all.</li>
<li>Companies with the most jobs offering sponsorship right now: {top}.</li>
</ul>
<p><strong>Read the wording.</strong> Many offers are limited to one country or office ("we can sponsor visas for Germany only"). This page reports what job posts say, matched automatically; it is not legal or immigration advice, and only the employer can confirm sponsorship for a specific role.</p>

<h2 id="sponsor">Companies whose job posts say they sponsor visas ({len(yes):,})</h2>
<p>Each name links to the company's public job board. "Jobs that say so" counts open jobs with an explicit sponsorship statement; the quote is the most common wording.</p>
{table(yes, "jobs_offering_sponsorship", "example_offering")}
{mixed_html}
<h2 id="no-sponsor">Companies whose job posts rule out sponsorship ({len(no):,})</h2>
<p>At least one open job says the company can't sponsor (for example "must be authorised to work without sponsorship"). Other roles at the same company may differ.</p>
{table(no, "jobs_ruling_out_sponsorship", "example_ruling_out")}

<h2 id="method">How this list is built</h2>
<ul>
<li>Every week we fetch the open jobs on each board through the public Greenhouse, Ashby and Lever job-board APIs and look for explicit statements such as "we can sponsor your visa", "visa sponsorship is available", "we are unable to provide visa sponsorship" or "without employer sponsorship".</li>
<li>Jobs that say both, or neither, are not counted. Unrelated uses of "sponsor" (executive sponsors, event sponsorships, export licences) are ignored, but automatic matching can still be wrong; please check the job post.</li>
<li>Only job text is read. No personal data is collected. Not affiliated with any company listed. Job postings remain the content of the hiring companies. Spotted an error? Email <a href="mailto:pup.dougalpaw@gmail.com">pup.dougalpaw@gmail.com</a>.</li>
</ul>

<h2>Get the data</h2>
<ul>
<li><a href="https://github.com/dougal-paw/ats-job-boards/blob/main/visa_sponsorship.csv"><strong>visa_sponsorship.csv on GitHub</strong></a>: every company above, with counts and wording (CC BY 4.0, refreshed weekly). Please credit "Dougal Paw" with a link.</li>
<li><a href="/ats-jobs-feed/">ATS Jobs Feed</a> on Apify filters live jobs by visa sponsorship, seniority, salary and location across about 8,000 companies, for $2 per 1,000 jobs.</li>
<li>Related: <a href="/data/companies-using-greenhouse/">companies using Greenhouse</a> · <a href="/data/companies-using-ashby/">Ashby</a> · <a href="/data/companies-using-lever/">Lever</a> · <a href="/data/salary-ranges-by-role/">posted salary ranges by role</a>.</li>
</ul>

<div class="cta">
<a class="btn" href="/ats-jobs-feed/">Search jobs that sponsor</a>
<a class="btn ghost" href="https://github.com/dougal-paw/ats-job-boards/blob/main/visa_sponsorship.csv">Download the CSV</a>
</div>
<footer><a href="/privacy/">Privacy policy</a> · <a href="https://github.com/dougal-paw">GitHub</a></footer>
</body>
</html>
"""
os.makedirs(f"{SITE}/data/companies-that-sponsor-visas", exist_ok=True)
open(f"{SITE}/data/companies-that-sponsor-visas/index.html", "w", encoding="utf-8").write(doc)
print(url, len(doc), len(yes), len(mixed), len(no))

#!/usr/bin/env python3
"""Generate data/companies-that-sponsor-visas/index.html from ats-job-boards visa_sponsorship.csv + visa_stats.json.
Also one page per country (data/companies-that-sponsor-visas/<country>/) from visa_by_country.csv when VISA_COUNTRY exists.
Env: VISA_CSV, VISA_STATS, VISA_COUNTRY, SITE. Run weekly by .github/workflows/salary-pages.yml."""
import csv, json, datetime, html, os, re
base = os.path.dirname(os.path.abspath(__file__)) + "/.."
VISA_CSV = os.environ.get("VISA_CSV", "/tmp/visa_sponsorship.csv")
VISA_STATS = os.environ.get("VISA_STATS", "/tmp/visa_stats.json")
SITE = os.environ.get("SITE", base)
VISA_COUNTRY = os.environ.get("VISA_COUNTRY", "/tmp/visa_by_country.csv")
MIN_COMPANIES = 4
st = json.load(open(VISA_STATS))
gen = datetime.datetime.fromisoformat(st["generatedAt"].replace("Z", "+00:00"))
day = f"{gen.day} {gen:%B %Y}"; iso = gen.strftime("%Y-%m-%d"); month = f"{gen:%B %Y}"
rows = list(csv.DictReader(open(VISA_CSV, encoding="utf-8")))
for r in rows:
    for f in ("open_jobs", "jobs_offering_sponsorship", "jobs_ruling_out_sponsorship"): r[f] = int(r[f] or 0)
e = html.escape
ATSN = {"greenhouse": "Greenhouse", "ashby": "Ashby", "lever": "Lever", "lever-eu": "Lever"}
GENERIC = re.compile(r"^(referrals?( only)?|careers?|jobs|job board|internal|test)$", re.I)  # board titles that aren't company names
def cname(r): return "" if GENERIC.match((r["company_name"] or "").strip()) else r["company_name"]
def nm(r): return cname(r) or r["slug"]
def label(r): return e(cname(r)) if cname(r) else f"<code>{e(r['slug'])}</code>"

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
bycountry = {}
if os.path.exists(VISA_COUNTRY):
    for r in csv.DictReader(open(VISA_COUNTRY, encoding="utf-8")):
        r["n"] = int(r["jobs_offering_sponsorship_in_country"] or 0)
        bycountry.setdefault(r["country"], []).append(r)
def merge(rs):  # one company can have several boards (cobblestoneenergy, cobblestoneenergy1...)
    out = {}
    for r in rs:
        k = re.sub(r"[^a-z0-9]", "", nm(r).lower())
        if k in out: out[k]["n"] += r["n"]
        else: out[k] = dict(r)
    return sorted(out.values(), key=lambda r: (-r["n"], nm(r).lower()))
bycountry = {c: merge(rs) for c, rs in bycountry.items()}
bycountry = {c: rs for c, rs in bycountry.items() if len(rs) >= MIN_COMPANIES or (len(rs) >= 3 and sum(r["n"] for r in rs) >= 20)}
cslug = lambda c: re.sub(r"[^a-z]+", "-", c.lower()).strip("-")
THE = {"United States", "United Kingdom", "Netherlands", "United Arab Emirates"}
inc = lambda c: f"the {c}" if c in THE else c
order = sorted(bycountry, key=lambda c: (-len(bycountry[c]), c))
country_links = " · ".join(f'<a href="/data/companies-that-sponsor-visas/{cslug(c)}/">{e(c)}</a> ({len(bycountry[c])})' for c in order)
country_html = "" if not order else f"""
<h2 id="by-country">By country</h2>
<p>Companies whose job posts in a country say they sponsor visas: {country_links}.</p>
"""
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
{country_html}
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
<li><a href="https://github.com/dougal-paw/companies-that-sponsor-visas"><strong>companies-that-sponsor-visas on GitHub</strong></a>: the same list as a weekly-updated README, by country. Star or watch it for updates.</li>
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

for c in order:
    rs = bycountry[c]; cu = f"{url}{cslug(c)}/"; jobs = sum(r["n"] for r in rs)
    others = " · ".join(f'<a href="/data/companies-that-sponsor-visas/{cslug(o)}/">{e(o)}</a>' for o in order if o != c)
    t5 = ", ".join(e(nm(r)) for r in rs[:6])
    cfaq = [(f"Which companies sponsor visas in {inc(c)}?",
             f"On {day}, {len(rs):,} companies had open jobs in {inc(c)} whose description says they sponsor visas, {jobs:,} jobs in all. Those with the most were {t5}. Check the quoted wording and the job itself; only the employer can confirm sponsorship for a role."),
            (f"How is this list of visa sponsors in {inc(c)} made?",
             f"We read the text of {J:,} open jobs on {N:,} public Greenhouse, Ashby and Lever job boards and keep jobs that explicitly say they sponsor visas. A job counts for {inc(c)} when the sponsorship sentence names it, or, if it names no country, when the job is located there.")]
    cld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Dataset", "name": f"Companies that sponsor visas in {inc(c)}",
         "description": f"{len(rs):,} companies whose public job posts in {inc(c)} say they sponsor visas, with the wording. Refreshed weekly.",
         "url": cu, "license": "https://creativecommons.org/licenses/by/4.0/", "dateModified": iso,
         "creator": {"@type": "Organization", "name": "Dougal Paw", "url": "https://dougalpaw.com/"},
         "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": "https://raw.githubusercontent.com/dougal-paw/ats-job-boards/main/visa_by_country.csv"}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": t}} for q, t in cfaq]}]}
    cdesc = f"{len(rs):,} companies whose job posts in {inc(c)} say they sponsor visas ({jobs:,} open jobs), with the exact wording. Updated weekly from public job boards."
    rows_html = ["<table><tr><th>Company</th><th>Jobs that say so</th><th>What a job post says</th></tr>"]
    for r in rs:
        rows_html.append(f'<tr><td><a href="{e(r["board_url"])}" rel="nofollow">{label(r)}</a> <small>{ATSN.get(r["ats"], "")}</small></td><td>{r["n"]:,}</td><td class="q">{e(r["example_offering"])}</td></tr>')
    rows_html.append("</table>")
    cdoc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Companies that sponsor visas in {e(inc(c))}: {len(rs):,} hiring now ({month}) · Dougal Paw</title>
<meta name="description" content="{e(cdesc)}">
<link rel="canonical" href="{cu}">
<link rel="icon" href="/img/icon-ats-jobs-feed.png">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Dougal Paw">
<meta property="og:title" content="Companies that sponsor visas in {e(inc(c))} ({month})">
<meta property="og:description" content="{e(cdesc)}">
<meta property="og:url" content="{cu}">
<meta property="og:image" content="https://dougalpaw.com/img/ats-insight.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/style.css">
<style>table{{border-collapse:collapse;width:100%;font-size:.9em}}th,td{{text-align:left;padding:.3rem .5rem;border-bottom:1px solid #eee;vertical-align:top}}td:nth-child(2),th:nth-child(2){{text-align:right;white-space:nowrap}}td.q{{color:#444;font-style:italic}}small{{color:#777}}</style>
<script type="application/ld+json">
{json.dumps(cld, indent=1, ensure_ascii=False)}
</script>
</head>
<body>
<p class="crumb"><a href="/">← Dougal Paw</a> · <a href="/data/companies-that-sponsor-visas/">Companies that sponsor visas (all countries)</a></p>
<h1>Companies that sponsor visas in {e(inc(c))}</h1>
<p class="note">Updated {day}. {len(rs):,} companies with open jobs in {e(inc(c))} whose description says they sponsor visas ({jobs:,} jobs), read from {J:,} open jobs on {N:,} public Greenhouse, Ashby and Lever job boards. Compiled by Pup, Dougal Paw's AI agent.</p>
<p><strong>Read the wording.</strong> A job counts for {e(inc(c))} when its sponsorship sentence names {e(inc(c))}, or names no country and the job is located there. Offers can still be limited to some roles or visa types. This is what job posts say, matched automatically; it is not legal or immigration advice, and only the employer can confirm sponsorship.</p>
{chr(10).join(rows_html)}
<h2>Other countries</h2>
<p>{others}</p>
<h2>Get the data</h2>
<ul>
<li><a href="https://github.com/dougal-paw/ats-job-boards/blob/main/visa_by_country.csv"><strong>visa_by_country.csv on GitHub</strong></a> (CC BY 4.0, refreshed weekly). Please credit "Dougal Paw" with a link.</li>
<li><a href="/ats-jobs-feed/">ATS Jobs Feed</a> on Apify returns the live jobs with a visa sponsorship filter, plus location, seniority and salary filters, for $2 per 1,000 jobs.</li>
<li>Spotted an error? Email <a href="mailto:pup.dougalpaw@gmail.com">pup.dougalpaw@gmail.com</a>. Not affiliated with any company listed.</li>
</ul>
<div class="cta">
<a class="btn" href="/ats-jobs-feed/">Search jobs that sponsor</a>
<a class="btn ghost" href="/data/companies-that-sponsor-visas/">All countries</a>
</div>
<footer><a href="/privacy/">Privacy policy</a> · <a href="https://github.com/dougal-paw">GitHub</a></footer>
</body>
</html>
"""
    os.makedirs(f"{SITE}/data/companies-that-sponsor-visas/{cslug(c)}", exist_ok=True)
    open(f"{SITE}/data/companies-that-sponsor-visas/{cslug(c)}/index.html", "w", encoding="utf-8").write(cdoc)
    print(cu, len(rs), jobs)

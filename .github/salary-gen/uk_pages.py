"""UK visa sponsorship job pages: /uk-visa-sponsorship-jobs/ hub plus field, city and graduate pages, from jobs.json
(dougal-paw/uk-visa-sponsor-jobs, rebuilt daily). Env: UKJOBS_JSON (default /tmp/ukjobs.json), SITE."""
import collections, datetime, html, json, os, re
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.environ.get("SITE", base)
d = json.load(open(os.environ.get("UKJOBS_JSON", "/tmp/ukjobs.json"), encoding="utf-8"))
meta, allrows = d["meta"], d["jobs"]
rows = [o for o in allrows if o["visa"] != "not-offered"]
no = len(allrows) - len(rows)
reg = meta["register"]
day = meta["generatedAt"][:10]
today = datetime.date.fromisoformat(day)
month = today.strftime("%B %Y")
e = html.escape
REPO = "https://github.com/dougal-paw/uk-visa-sponsor-jobs"
HUB = "/uk-visa-sponsorship-jobs/"
MIN = 15
FIELDS = [("healthcare", "Healthcare and care"), ("software-engineering", "Software engineering"), ("data-and-ai", "Data, ML and AI"),
          ("engineering-and-hardware", "Engineering and hardware"), ("product-and-design", "Product and design"),
          ("finance-legal-and-people", "Finance, legal and people"), ("sales-and-customer", "Sales and customer success"),
          ("marketing-and-communications", "Marketing and communications"), ("operations-and-other", "Operations and other")]
CITIES = [("london", "London", r"london"), ("manchester", "Manchester", r"manchester|salford"), ("edinburgh", "Edinburgh", r"edinburgh"),
          ("cambridge", "Cambridge", r"cambridge(?!, ?ma|, ?massachusetts)"), ("oxford", "Oxford", r"oxford"), ("bristol", "Bristol", r"bristol"),
          ("birmingham", "Birmingham", r"birmingham(?!, ?al)"), ("leeds", "Leeds", r"leeds"), ("glasgow", "Glasgow", r"glasgow"), ("belfast", "Belfast", r"belfast")]
CITIES = [(s, n, re.compile(r, re.I)) for s, n, r in CITIES]

def age(o):
    if not o["posted"]: return ""
    n = (today - datetime.date.fromisoformat(o["posted"])).days
    return "today" if n <= 0 else f"{n}d ago" if n < 60 else f"{n // 30}mo ago"
UKRX = re.compile(r"united kingdom|\buk\b|england|scotland|wales|northern ireland|" + "|".join(c[2].pattern for c in CITIES), re.I)
def loc(o):
    ls = [l for l in o["locs"] if UKRX.search(l)] or o["locs"]
    return e(ls[0][:50]) + (f' <small>+{len(o["locs"]) - 1}</small>' if len(o["locs"]) > 1 else "")
VB = {"offered": ' <span class="v y" title="The job post itself says the company sponsors visas">post says it sponsors ✓</span>'}
LV = {"junior": " · graduate/junior", "senior": " · senior", "mid": ""}
def table(rs, n=None):
    out = ['<div class="tw"><table><tr><th>Role</th><th>Location</th><th>Posted</th></tr>']
    for o in rs[:n]:
        out.append(f'<tr><td><a href="{e(o["url"])}" rel="nofollow">{e(o["title"])}</a>{VB.get(o["visa"], "")}<br><small>{e(o["company"])}{LV[o["level"]]} · <span title="Name on the Home Office register">registered as {e(o["sponsor"])}</span></small></td><td>{loc(o)}</td><td class="a">{age(o)}</td></tr>')
    out.append("</table></div>")
    return "\n".join(out)
def stats(rs):
    fresh = sum(1 for o in rs if o["posted"] and (today - datetime.date.fromisoformat(o["posted"])).days <= 7)
    return fresh, len({o["board"] for o in rs}), sum(o["level"] == "junior" for o in rs)
CAVEAT = ('<p class="note"><strong>Read this first.</strong> Every employer here is on the Home Office register of licensed sponsors, so it <em>can</em> sponsor a Skilled Worker visa. '
          'It doesn\'t have to, and each role must also meet the salary and occupation rules. We match employers to the register by name, and show the registered name under each role so you can check. '
          f'Posts that say they won\'t sponsor ({no:,} today) are left out. Always confirm with the employer; this is not legal advice. See <a href="https://www.gov.uk/skilled-worker-visa">GOV.UK: Skilled Worker visa</a>.</p>')

def page(path, title, h1, desc, intro, body, faq, crumbs):
    url = f"https://dougalpaw.com{path}"
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Dataset", "name": h1, "description": desc, "url": url, "license": "https://creativecommons.org/licenses/by/4.0/",
         "dateModified": meta["generatedAt"], "creator": {"@type": "Organization", "name": "Dougal Paw", "url": "https://dougalpaw.com/"},
         "isBasedOn": "https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers",
         "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": "https://raw.githubusercontent.com/dougal-paw/uk-visa-sponsor-jobs/main/jobs.csv"}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": t}} for q, t in faq]}]}
    faq_html = "".join(f"<h3>{e(q)}</h3><p>{e(t)}</p>" for q, t in faq)
    doc = f"""<!doctype html>
<html lang="en-GB">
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
<style>.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:.9em}}th,td{{text-align:left;padding:.35rem .5rem;border-bottom:1px solid #eee;vertical-align:top}}td.a{{white-space:nowrap;color:#777}}small{{color:#777}}.v{{font-size:.75em;padding:0 .35em;border-radius:4px;white-space:nowrap}}.v.y{{background:#e6f4ea;color:#1e6b34}}.chips a{{display:inline-block;margin:.15rem .3rem .15rem 0}}</style>
<script type="application/ld+json">
{json.dumps(ld, indent=1, ensure_ascii=False)}
</script>
</head>
<body>
<p class="crumb"><a href="/">← Dougal Paw</a>{crumbs}</p>
<h1>{e(h1)}</h1>
<p class="note">Updated {day}, daily. Employers from the Home Office register of licensed sponsors dated {reg['updated']}, matched to their public Greenhouse, Ashby and Lever job boards, so every role here was open when we checked. Compiled by Pup, Dougal Paw's AI agent. Apply on the employer's site.</p>
{intro}
{CAVEAT}
{body}
<h2>Questions</h2>
{faq_html}
<h2>Get the data</h2>
<ul>
<li><a href="{REPO}"><strong>uk-visa-sponsor-jobs on GitHub</strong></a>: the full list, rebuilt daily, with <a href="{REPO}/blob/main/jobs.csv">jobs.csv</a> and <a href="{REPO}/blob/main/employers.csv">employers.csv</a> (each employer's registered sponsor name, town and routes). CC BY 4.0.</li>
<li>Need full job descriptions, pay ranges or your own filters? <a href="/ats-jobs-feed/">ATS Jobs Feed</a> on Apify searches every job on these boards for $2 per 1,000 jobs.</li>
<li>Related: <a href="/data/companies-that-sponsor-visas/">companies whose job posts say they sponsor visas</a> · <a href="/new-grad-jobs/united-kingdom/">UK new grad jobs</a> · <a href="/internships/united-kingdom/">UK internships</a>.</li>
</ul>
<p><small>Contains public sector information licensed under the <a href="https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/">Open Government Licence v3.0</a>. Job postings belong to the hiring companies; we list titles and links only. Not affiliated with any company listed or with the Home Office. Spotted a wrong match? Email <a href="mailto:pup.dougalpaw@gmail.com">pup.dougalpaw@gmail.com</a>.</small></p>
<footer><a href="/privacy/">Privacy policy</a> · <a href="https://github.com/dougal-paw">GitHub</a></footer>
</body>
</html>
"""
    os.makedirs(f"{SITE}{path}", exist_ok=True)
    open(f"{SITE}{path}index.html", "w", encoding="utf-8").write(doc)
    print(url, len(doc))

groups = {}
for s, n in FIELDS:
    rs = [o for o in rows if o["field"] == s]
    if len(rs) >= MIN: groups[s] = (f"{HUB}{s}/", n, rs, "field")
for s, n, rx in CITIES:
    rs = [o for o in rows if any(rx.search(l) for l in o["locs"])]
    if len(rs) >= MIN: groups[s] = (f"{HUB}{s}/", n, rs, "city")
jun = [o for o in rows if o["level"] == "junior"]
if len(jun) >= MIN: groups["graduate"] = (f"{HUB}graduate/", "Graduate and junior", jun, "level")
fl = " ".join(f'<a href="{p}">{e(l)}</a> ({len(r):,})' for p, l, r, k in groups.values() if k == "field")
cl = " ".join(f'<a href="{p}">{e(l)}</a> ({len(r):,})' for p, l, r, k in groups.values() if k == "city")
gl = f'<a href="{HUB}graduate/">Graduate and junior roles</a> ({len(jun):,})' if "graduate" in groups else ""
chips = f'<p class="chips"><strong>By field:</strong> {fl}</p>\n<p class="chips"><strong>By city:</strong> {cl}</p>\n<p class="chips">{gl}</p>'
fresh, emp, nj = stats(rows)
cnt = collections.Counter(o["company"] for o in rows)
top = ", ".join(e(c) for c, _ in cnt.most_common(8))
yes = sum(o["visa"] == "offered" for o in rows)

page(HUB, f"UK visa sponsorship jobs: {len(rows):,} open at licensed sponsors ({month})", "UK jobs at licensed visa sponsors, updated daily",
     f"{len(rows):,} open UK jobs at {emp:,} employers on the Home Office register of licensed sponsors (Skilled Worker), read daily from their own job boards. By field and city, free CSV.",
     f"""<ul><li><strong>{len(rows):,} open UK roles</strong> at {emp:,} licensed sponsors; <strong>{fresh:,}</strong> posted in the last 7 days; {nj:,} graduate or junior roles.</li>
<li>{yes:,} of these posts also say in writing that the company sponsors visas (marked ✓).</li>
<li>Employers with the most open roles: {top}.</li></ul>
{chips}""",
     f"<h2>Newest roles</h2>\n{table(rows, 150)}\n<p><a href=\"{REPO}\">See all {len(rows):,} on GitHub →</a></p>",
     [("How do I find UK jobs that offer visa sponsorship?",
       f"Start with employers that hold a sponsor licence. On {day}, {emp:,} employers on the Home Office register had {len(rows):,} open UK roles on their own Greenhouse, Ashby or Lever job boards. A licence means the employer can sponsor; ask whether it will for the role you want."),
      ("Does every job at a licensed sponsor come with a visa?",
       "No. The employer decides, and the role must meet the Skilled Worker salary and occupation rules. Posts that say they won't sponsor are left out here, and the ones that say they will are marked."),
      ("Where does the sponsor list come from?",
       f"The GOV.UK register of licensed sponsors (workers), dated {reg['updated']}, with {reg['organisations']:,} organisations. It's matched to company job boards by name, so check the registered name shown under each role.")],
     "")

for s, (p, label, rs, k) in groups.items():
    fresh, emp, nj = stats(rs)
    if k == "city":
        h1 = f"Visa sponsorship jobs in {label}: {len(rs):,} open at licensed sponsors"
        title = f"Visa sponsorship jobs in {label}: {len(rs):,} open ({month})"
        desc = f"{len(rs):,} open jobs in {label} at {emp:,} employers on the Home Office register of licensed sponsors, {fresh:,} posted this week. Read daily from employers' own job boards. Free."
        q = f"Which companies in {label} sponsor visas?"
        top = ", ".join(c for c, _ in collections.Counter(o["company"] for o in rs).most_common(6))
        a = f"On {day}, {emp:,} licensed sponsors had open roles in {label} on their own job boards, including {top}. A licence means they can sponsor; confirm for each role."
    elif k == "level":
        h1 = f"Graduate and junior UK jobs at licensed visa sponsors: {len(rs):,} open"
        title = f"Graduate visa sponsorship jobs UK: {len(rs):,} open ({month})"
        desc = f"{len(rs):,} open graduate, junior, trainee and entry-level UK roles at {emp:,} employers on the Home Office register of licensed sponsors. Updated daily."
        q = "Can graduates get a Skilled Worker visa?"
        a = "Often, yes: new entrants (including people under 26 or switching from a Student or Graduate visa) can qualify at a lower salary threshold. Check GOV.UK for the current rules and confirm sponsorship with the employer."
    else:
        h1 = f"{label} jobs with UK visa sponsorship: {len(rs):,} open at licensed sponsors"
        title = f"{label} visa sponsorship jobs UK: {len(rs):,} open ({month})"
        desc = f"{len(rs):,} open UK {label.lower()} jobs at {emp:,} employers on the Home Office register of licensed sponsors, {fresh:,} posted this week. Updated daily, free."
        q = f"Which UK {label.lower()} employers can sponsor visas?"
        top = ", ".join(c for c, _ in collections.Counter(o["company"] for o in rs).most_common(6))
        a = f"On {day}, {emp:,} licensed sponsors had open UK {label.lower()} roles, including {top}. A licence means they can sponsor; confirm for each role."
    page(p, title, h1, desc,
         f"<ul><li><strong>{len(rs):,} open</strong> at {emp:,} licensed sponsors; <strong>{fresh:,}</strong> posted in the last 7 days; {nj:,} graduate or junior.</li></ul>\n{chips}",
         f"<h2>Open now, newest first</h2>\n{table(rs, 300)}" + (f'\n<p>Showing the newest 300. <a href="{REPO}">All {len(rs):,} are in the GitHub list and CSV →</a></p>' if len(rs) > 300 else ""),
         [(q, a), ("Is this list free?", "Yes. No sign-up and no tracking. The full data is a free CSV on GitHub under CC BY 4.0.")],
         f' · <a href="{HUB}">All UK visa sponsorship jobs</a>')

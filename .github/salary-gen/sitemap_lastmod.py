#!/usr/bin/env python3
"""Set <lastmod> to today for the URLs given on stdin (one per line) in sitemap.xml; add missing ones."""
import sys, re, datetime
today = datetime.date.today().isoformat()
urls = [u.strip() for u in sys.stdin if u.strip()]
s = open("sitemap.xml").read()
for u in urls:
    pat = re.compile(r"(<url><loc>" + re.escape(u) + r"</loc><lastmod>)[^<]*(</lastmod></url>)")
    if pat.search(s): s = pat.sub(r"\g<1>" + today + r"\g<2>", s)
    else: s = s.replace("</urlset>", f"<url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n</urlset>")
open("sitemap.xml", "w").write(s)

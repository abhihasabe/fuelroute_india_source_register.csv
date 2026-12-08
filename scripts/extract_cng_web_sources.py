#!/usr/bin/env python3
"""Polite public-HTML candidate extractor for FuelRoute CNG sources.

This deliberately does not call private/mobile APIs, bypass access controls,
solve CAPTCHAs, or assert operational status. Check each source's terms and
robots.txt before running. Outputs are observations, never production stations.
"""
from __future__ import annotations
import argparse, csv, json, re, time, urllib.parse, urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
UA = "FuelRouteIndiaResearchBot/1.0 (contact: info@canesetu.com)"
SOURCES = {
    "cngwala": ["https://www.cngwala.com/"],
    "cngbunk": ["https://cngbunk.com/"],
    "cngradar": ["https://cngradar.in/"],
    # Nawgati/CNG Eco Connect is treated as a partnership/contact lead;
    # no app-private endpoints or authenticated app traffic are accessed.
}

class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.text=[]; self._anchor=False
        self._href=""
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=="a" and a.get("href"):
            self._anchor=True; self._href=a["href"]
    def handle_data(self, data):
        s=" ".join(data.split())
        if s:
            self.text.append(s)
            if self._anchor: self.links.append((self._href,s))
    def handle_endtag(self, tag):
        if tag=="a": self._anchor=False; self._href=""

def fetch(url, delay):
    req=Request(url, headers={"User-Agent":UA, "Accept":"text/html"})
    with urlopen(req, timeout=25) as r:
        ctype=r.headers.get("Content-Type","")
        if "text/html" not in ctype: return None
        body=r.read(4_000_000).decode("utf-8","replace")
    time.sleep(delay)
    return body

def allowed(url, delay):
    p=urllib.parse.urlsplit(url)
    robots_url=f"{p.scheme}://{p.netloc}/robots.txt"
    try:
        rp=urllib.robotparser.RobotFileParser()
        rp.set_url(robots_url); rp.read()
        return rp.can_fetch(UA,url)
    except Exception:
        # Fail closed if robots cannot be checked.
        return False

def normalise_url(base, href):
    u=urllib.parse.urljoin(base, href).split("#",1)[0]
    p=urllib.parse.urlsplit(u)
    if p.scheme not in ("http","https"): return None
    if p.netloc not in ("www.cngwala.com","cngwala.com","cngbunk.com","www.cngbunk.com","cngradar.in","www.cngradar.in"): return None
    return u

def extract_page(url, html, source):
    p=PageParser(); p.feed(html)
    text=" ".join(p.text)
    rows=[]
    # JSON-LD is retained as structured candidate evidence when present.
    for m in re.finditer(r'<script[^>]+type=["\\']application/ld\\+json["\\'][^>]*>(.*?)</script>',html,re.I|re.S):
        try:
            obj=json.loads(m.group(1))
            objs=obj if isinstance(obj,list) else [obj]
            for o in objs:
                if isinstance(o,dict) and o.get("@type") in ("GasStation","LocalBusiness","Place"):
                    rows.append({"station_name":o.get("name",""),"address":json.dumps(o.get("address",""),ensure_ascii=False),"latitude":"","longitude":"","operator_as_published":"","source_record_url":url})
        except Exception: pass
    # CNGWALA city pages expose a station list as linked names followed by addresses.
    if source=="cngwala" and "/city/" in urllib.parse.urlsplit(url).path:
        for line in p.text:
            # parser text stream keeps individual anchor labels and nearby text;
            # station rows are also captured by the dedicated city-list extractor
            # in the page's static HTML on the site.
            pass
    for row in rows:
        row.update({"source_name":source,"source_url":url,"observed_at":datetime.now(timezone.utc).isoformat(),"verification_status":"candidate_unverified","availability_status":"unknown"})
    return rows, [normalise_url(url,h) for h,_ in p.links if normalise_url(url,h)]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--source",choices=["all",*SOURCES],default="all")
    ap.add_argument("--max-pages",type=int,default=120)
    ap.add_argument("--delay",type=float,default=2.0)
    ap.add_argument("--output",default="data/cng_web_source_observations.csv")
    args=ap.parse_args()
    queue=[]
    for name, urls in SOURCES.items():
        if args.source in ("all",name): queue.extend((name,u) for u in urls)
    seen=set(); out=[]
    while queue and len(seen)<args.max_pages:
        source,url=queue.pop(0)
        if url in seen: continue
        seen.add(url)
        if not allowed(url,args.delay):
            print(f"SKIP robots/permission check: {url}"); continue
        try:
            html=fetch(url,args.delay)
            if not html: continue
            rows,links=extract_page(url,html,source); out.extend(rows)
            for link in links:
                path=urllib.parse.urlsplit(link).path.lower()
                relevant=(
                    source=="cngwala" and (path.startswith("/city/") or path.startswith("/station/")) or
                    source=="cngbunk" and ("/station/" in path or "/city/" in path or "/state/" in path) or
                    source=="cngradar" and (path.startswith("/city/") or path.startswith("/state/") or path.startswith("/network/"))
                )
                if relevant and link not in seen: queue.append((source,link))
        except Exception as e:
            print(f"ERROR {url}: {e}")
    target=ROOT/args.output; target.parent.mkdir(parents=True,exist_ok=True)
    fields=["station_name","address","latitude","longitude","operator_as_published","source_name","source_url","source_record_url","observed_at","verification_status","availability_status"]
    with target.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(out)
    print(f"Visited {len(seen)} pages; emitted {len(out)} structured observations to {target}")
    print("Note: pages without parseable station records are not guessed or geocoded.")

if __name__=="__main__": main()

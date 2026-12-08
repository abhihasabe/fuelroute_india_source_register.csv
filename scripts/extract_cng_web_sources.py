#!/usr/bin/env python3
"""Polite public-HTML CNG candidate extractor for FuelRoute India.

Only public HTML pages are fetched. The tool does not call private/mobile APIs,
bypass authentication, defeat CAPTCHAs, or infer station coordinates/status.
Review each publisher's terms and obtain permission before bulk reuse.
All output is candidate evidence, not a production station inventory.
"""
from __future__ import annotations
import argparse, csv, json, re, time, urllib.parse, urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
UA = "FuelRouteIndiaResearchBot/1.0 (contact: info@canesetu.com)"
HOSTS = {
    "cngwala": {"www.cngwala.com", "cngwala.com"},
    "cngbunk": {"www.cngbunk.com", "cngbunk.com"},
    "cngradar": {"www.cngradar.in", "cngradar.in"},
}
SEEDS = {
    "cngwala": "https://www.cngwala.com/",
    "cngbunk": "https://cngbunk.com/",
    "cngradar": "https://cngradar.in/",
}

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]; self.text=[]; self.raw=[]; self.in_h1=False; self.h1=[]
        self._href=None; self._anchor_text=[]
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag=="h1": self.in_h1=True
        if tag=="a" and attrs.get("href"):
            self._href=attrs["href"]; self._anchor_text=[]
    def handle_data(self, data):
        s=" ".join(data.split())
        if s:
            self.text.append(s)
            if self.in_h1: self.h1.append(s)
            if self._href is not None: self._anchor_text.append(s)
    def handle_endtag(self, tag):
        if tag=="h1": self.in_h1=False
        if tag=="a" and self._href is not None:
            self.links.append((self._href," ".join(self._anchor_text)))
            self._href=None; self._anchor_text=[]

def get_html(url, timeout=25):
    req=Request(url, headers={"User-Agent":UA,"Accept":"text/html"})
    with urlopen(req,timeout=timeout) as response:
        if "text/html" not in response.headers.get("Content-Type","").lower():
            return None
        return response.read(5_000_000).decode("utf-8","replace")

def robots_allow(url):
    parts=urllib.parse.urlsplit(url)
    robots=f"{parts.scheme}://{parts.netloc}/robots.txt"
    try:
        rp=urllib.robotparser.RobotFileParser(robots)
        rp.read()
        return rp.can_fetch(UA,url)
    except Exception:
        return False  # fail closed if robots cannot be checked

def safe_url(base, href, source):
    url=urllib.parse.urljoin(base,href).split("#",1)[0]
    parts=urllib.parse.urlsplit(url)
    if parts.scheme not in ("http","https") or parts.netloc not in HOSTS[source]:
        return None
    return url

def first_match(pattern, text, flags=re.I):
    m=re.search(pattern,text,flags)
    return m.group(1).strip(" \t\r\n•|") if m else ""

def parse_observation(url, source, parser):
    text="\n".join(parser.text)
    path=urllib.parse.urlsplit(url).path.lower()
    if source=="cngwala" and "/station/" not in path: return None
    if source=="cngbunk" and "/station/" not in path: return None
    if source=="cngradar" and not ("/station/" in path or "/city/" in path): return None

    name=""
    # H1 is first substantive title; strip status emoji/marketing suffix later.
    name=" ".join(parser.h1).strip() or (parser.text[0] if parser.text else "")
    name=re.sub(r"^[^A-Za-z0-9]+","",name)
    name=re.sub(r"\s*[—–-]\s*(Live Queue|Live Map|Live Status|Live Queue & Price).*$","",name,flags=re.I)

    address=first_match(r"(?:Address:\s*|📍\s*)([^\n]+)",text)
    if not address:
        # CNGbunk pages put the address directly below the H1.
        for item in parser.text:
            if re.search(r",\s*(India|Maharashtra|Telangana|Gujarat|Karnataka|Delhi|Haryana|Uttar Pradesh)",item,re.I) and len(item)>18:
                address=item; break
    operator=first_match(r"(?:Operator|Authorized CGD Operator)\s*[:：]?\s*([^\n]+)",text)
    coords=first_match(r"(?:GPS coordinates|Exact GPS Coordinates)\s*[:：]?\s*([0-9.]+\s*,\s*[0-9.]+)",text)
    lat=lon=""
    if coords:
        parts=[x.strip() for x in coords.split(",")]
        if len(parts)==2: lat,lon=parts
    hours=first_match(r"(?:Operating Hours|Hours)\s*[:：]?\s*([^\n]+)",text)
    reported=first_match(r"(?:Live Driver Status|Live Status)\s*[:：]?\s*([^\n]+)",text)
    if not name or not address: return None
    return {
        "station_name":name,"address":address,"operator_as_published":operator,
        "latitude":lat,"longitude":lon,"hours_as_published":hours,
        "status_as_published":reported,"source_name":source,
        "source_url":SEEDS[source],"source_record_url":url,
        "observed_at":datetime.now(timezone.utc).isoformat(),
        "verification_status":"candidate_unverified","availability_status":"unknown"
    }

def relevant_link(source, url):
    path=urllib.parse.urlsplit(url).path.lower()
    if source=="cngwala":
        return path.startswith(("/city/","/station/"))
    if source=="cngbunk":
        return "/station/" in path or path.startswith(("/city/","/cities","/state/","/states"))
    return path.startswith(("/city/","/state/","/states","/network/","/networks")) or "/station/" in path

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--source",choices=["all",*SEEDS],default="all")
    ap.add_argument("--max-pages",type=int,default=500)
    ap.add_argument("--delay",type=float,default=2.0)
    ap.add_argument("--output",default="data/cng_web_source_observations.csv")
    args=ap.parse_args()
    queue=[(name,seed) for name,seed in SEEDS.items() if args.source in ("all",name)]
    seen=set(); observations=[]
    while queue and len(seen)<args.max_pages:
        source,url=queue.pop(0)
        if url in seen: continue
        seen.add(url)
        if not robots_allow(url):
            print(f"SKIP (robots.txt disallows or unavailable): {url}")
            continue
        try:
            html=get_html(url)
            if not html: continue
            page=Page(); page.feed(html)
            item=parse_observation(url,source,page)
            if item: observations.append(item)
            for href,_label in page.links:
                nxt=safe_url(url,href,source)
                if nxt and relevant_link(source,nxt) and nxt not in seen:
                    queue.append((source,nxt))
            time.sleep(max(args.delay,1.0))
        except Exception as exc:
            print(f"ERROR {url}: {exc}")
    fields=["station_name","address","operator_as_published","latitude","longitude",
            "hours_as_published","status_as_published","source_name","source_url",
            "source_record_url","observed_at","verification_status","availability_status"]
    target=ROOT/args.output
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("w",newline="",encoding="utf-8") as stream:
        writer=csv.DictWriter(stream,fieldnames=fields)
        writer.writeheader(); writer.writerows(observations)
    print(f"Visited {len(seen)} pages; wrote {len(observations)} candidate observations: {target}")
    print("No source claim is promoted to verified or operational status.")

if __name__=="__main__":
    main()

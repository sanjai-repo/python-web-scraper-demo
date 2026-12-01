#!/usr/bin/env python3
"""
Book catalogue scraper -> CSV / Excel
Target: https://books.toscrape.com (a public sandbox site built for scraping practice)

Features: pagination, detail pages, retries with backoff, polite delay,
de-duplication, clean numeric fields, CSV + optional Excel output.

Usage:
    pip install -r requirements.txt
    python scraper.py --max-pages 2 --out books.csv
    python scraper.py --out books.csv --xlsx books.xlsx        # all 50 pages (1,000 books)
"""
import argparse
import csv
import logging
import re
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

START_URL = "https://books.toscrape.com/catalogue/page-1.html"
HEADERS = {"User-Agent": "Mozilla/5.0 (portfolio-scraper demo)"}
RATING = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
FIELDS = ["title", "price_gbp", "rating", "in_stock", "category", "upc", "description", "url"]


def fetch(session: requests.Session, url: str, retries: int = 3) -> str:
    for attempt in range(1, retries + 1):
        try:
            resp = session.get(url, headers=HEADERS, timeout=20)
            resp.raise_for_status()
            resp.encoding = "utf-8"
            return resp.text
        except requests.RequestException as exc:
            logging.warning("Attempt %d/%d failed for %s: %s", attempt, retries, url, exc)
            time.sleep(2 * attempt)
    raise RuntimeError(f"Giving up on {url}")


def parse_listing(html: str, page_url: str):
    soup = BeautifulSoup(html, "html.parser")
    links = [urljoin(page_url, a["href"]) for a in soup.select("article.product_pod h3 a")]
    nxt = soup.select_one("li.next a")
    return links, (urljoin(page_url, nxt["href"]) if nxt else None)


def to_number(text: str):
    cleaned = re.sub(r"[^\d.]", "", text or "")
    return float(cleaned) if cleaned else None


def parse_book(html: str, url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    info = {
        tr.th.get_text(strip=True): tr.td.get_text(strip=True)
        for tr in soup.select("table.table tr")
        if tr.th and tr.td
    }
    rating_tag = soup.select_one("p.star-rating")
    rating = None
    if rating_tag:
        rating = next((RATING[c] for c in rating_tag.get("class", []) if c in RATING), None)

    stock = re.search(r"\((\d+) available\)", info.get("Availability", ""))
    crumbs = soup.select("ul.breadcrumb li a")
    desc = soup.select_one("#product_description ~ p")
    title = soup.select_one("div.product_main h1")

    return {
        "title": title.get_text(strip=True) if title else "",
        "price_gbp": to_number(info.get("Price (incl. tax)", "")),
        "rating": rating,
        "in_stock": int(stock.group(1)) if stock else 0,
        "category": crumbs[2].get_text(strip=True) if len(crumbs) >= 3 else "",
        "upc": info.get("UPC", ""),
        "description": desc.get_text(strip=True) if desc else "",
        "url": url,
    }


def scrape(max_pages: int, delay: float) -> list:
    session = requests.Session()
    rows, seen = [], set()
    page_url, page_no = START_URL, 0
    while page_url and page_no < max_pages:
        page_no += 1
        logging.info("Listing page %d: %s", page_no, page_url)
        links, page_url = parse_listing(fetch(session, page_url), page_url)
        for link in links:
            if link in seen:
                continue
            seen.add(link)
            rows.append(parse_book(fetch(session, link), link))
            time.sleep(delay)
    return rows


def save_csv(rows: list, path: str):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig opens cleanly in Excel
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def save_xlsx(rows: list, path: str):
    import pandas as pd  # optional dependency

    pd.DataFrame(rows, columns=FIELDS).to_excel(path, index=False)


def main():
    ap = argparse.ArgumentParser(description="Scrape books.toscrape.com to CSV/Excel")
    ap.add_argument("--max-pages", type=int, default=50)
    ap.add_argument("--delay", type=float, default=0.3, help="seconds between detail requests")
    ap.add_argument("--out", default="books.csv")
    ap.add_argument("--xlsx", default="", help="optional Excel output path")
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    rows = scrape(args.max_pages, args.delay)
    save_csv(rows, args.out)
    if args.xlsx:
        save_xlsx(rows, args.xlsx)
    logging.info("Done: %d books -> %s %s", len(rows), args.out, args.xlsx)


if __name__ == "__main__":
    main()

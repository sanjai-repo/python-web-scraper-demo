# Python Web Scraper → CSV / Excel

This scraper collects all **1,000 products** from a 50-page catalogue, including detail pages. It uses [books.toscrape.com](https://books.toscrape.com), a public practice site.

**Fields:** title, price, star rating (1–5), stock count, category, UPC, description, URL

## Features
- Follows pagination automatically and visits every product page
- Retries with backoff and a polite delay between requests
- De-duplicates rows and cleans numbers (prices become floats, so "In stock (22 available)" becomes 22)
- CSV output that opens in Excel without broken characters, plus optional `.xlsx`

## Run it
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python scraper.py --max-pages 2 --out sample.csv          # quick test (40 books)
python scraper.py --out books.csv --xlsx books.xlsx       # full run (~1,000 books, ~6–8 min)
```

## Adapting it for a client
Change `START_URL`, the CSS selectors in `parse_listing()` and `parse_book()`, and `FIELDS`. The structure stays the same.

*I build custom scrapers for public data. Contact me on Upwork/Fiverr.*

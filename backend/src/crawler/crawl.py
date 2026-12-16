"""CampusVoice web crawler for the official SMVITM website.

Run from the backend folder (needs internet):

    python -m src.crawler.crawl --dry-run        # look, change nothing
    python -m src.crawler.crawl                  # update the database

What it does
  * follows internal links of the college site only (and obeys robots.txt),
  * removes menus, headers, footers, sidebars and blocks repeated on many pages,
  * splits each page into passages by heading,
  * reads faculty names from department pages,
  * replaces the old rows of a page ONLY after that page was read successfully;
    the old rows are moved to *_archive tables, never thrown away,
  * backs up the database before writing.
"""
from __future__ import annotations

import argparse
import re
import sqlite3
import sys
import time
from collections import Counter, deque
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

from ..database import db_setup
from ..database.migrate import DB_PATH, DEPARTMENT_NAMES, backup, migrate, now, text_hash
from ..nlu.college_search import guess_category

START_URL = "https://smvitm.sode-edu.in/"
USER_AGENT = "CampusVoiceKioskBot/1.0 (student project; polite crawler)"
MAX_BYTES = 3_000_000
CHUNK_CHARS = 900

SKIP_EXT = re.compile(r"\.(html?|php|pdf|jpe?g|png|gif|svg|webp|zip|rar|docx?|xlsx?|pptx?|mp4|mp3|css|js|xml|json)$", re.I)
SKIP_PATH = re.compile(r"/(wp-admin|wp-login|wp-json|wp-content|feed|tag|author|login|cart|comments|uploads|"
                       r"google-login)(/|\.|$)|grievance-form|/page/\d+/|/attachment/|"
                       r"/(meems|cisc)\d{4}(/|$)", re.I)
# Old news and individual profiles make poor kiosk answers.
# (the real site keeps events in /sode_events/ and /event-academics/, and conference microsites separately)
SKIP_CONTENT = re.compile(r"/(news|news-2|events?|sode_events|event-academics|accomplishments|scroll|faculties|"
                          r"category|gallery|audit_report|study-material)(/|$)|/\d{4}/\d{2}/", re.I)
NOISE_SELECTORS = [
    "script", "style", "noscript", "iframe", "form", "button", "svg", "nav", "header", "footer", "aside",
    "[role=navigation]", "[role=banner]", "[role=contentinfo]", ".menu", ".navbar", ".nav-menu",
    ".breadcrumb", ".breadcrumbs", ".sidebar", ".widget", ".widget-area", "#secondary", "#masthead",
    "#colophon", ".site-header", ".site-footer", ".elementor-location-header", ".elementor-location-footer",
    ".social", ".share", ".advertisement", ".ads", ".popup", ".cookie", ".pagination", ".comments-area",
]
BOILERPLATE_HEADINGS = re.compile(r"^(quick links|useful info|follow us|recent posts|related posts|"
                                  r"general enquiry|admission enquiry|leave a reply|categories|archives)\b", re.I)
PERSON = re.compile(r"^(dr|mr|mrs|ms|prof|lt|capt|er)\b\.?\s*\S+", re.I)
DESIGNATION = re.compile(r"professor|lecturer|head|hod|principal|dean|faculty|instructor", re.I)
DEPARTMENT_URLS = {
    "computer-science": "cse", "artificial-intelligence-and-machine": "aiml",
    "artificial-intelligence-and-data": "aids", "electronics": "ece", "mechanical": "mech",
    "civil": "civil", "business-administration": "mba",
}


def normalise_url(url: str, base: str = START_URL) -> str | None:
    """Absolute, clean form of a link, or None if it should not be visited."""
    parts = urlsplit(urljoin(base, url.strip()))
    start = urlsplit(START_URL)
    if parts.scheme not in ("http", "https"):
        return None
    if parts.netloc.lower() != start.netloc.lower():
        return None                                  # external website
    path = re.sub(r"/{2,}", "/", parts.path or "/")
    if SKIP_EXT.search(path) or SKIP_PATH.search(path):
        return None
    if not path.endswith("/") and "." not in path.rsplit("/", 1)[-1]:
        path += "/"
    # keep only page-selecting parameters (WordPress ?p= / ?page_id= / paging)
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query) if k in ("p", "page_id", "paged")])
    return urlunsplit((start.scheme, start.netloc, path, query, ""))


class Fetcher:
    def __init__(self, delay: float = 1.0, timeout: float = 15, retries: int = 2):
        self.delay, self.timeout, self.retries = delay, timeout, retries
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self.robots = RobotFileParser()
        try:
            r = self.session.get(urljoin(START_URL, "/robots.txt"), timeout=timeout)
            self.robots.parse(r.text.splitlines() if r.status_code == 200 else [])
        except requests.RequestException:
            self.robots.parse([])

    def get(self, url: str):
        """(final_url, html) or (None, reason)."""
        if not self.robots.can_fetch(USER_AGENT, url):
            return None, "blocked by robots.txt"
        reason = "failed"
        for attempt in range(self.retries + 1):
            time.sleep(self.delay * (attempt + 1))
            try:
                r = self.session.get(url, timeout=self.timeout, stream=True)
                if r.status_code >= 500 or r.status_code == 429:
                    reason = f"HTTP {r.status_code}"
                    continue
                if r.status_code != 200:
                    return None, f"HTTP {r.status_code}"
                if "html" not in r.headers.get("Content-Type", ""):
                    return None, "not an HTML page"
                body = b""
                for block in r.iter_content(65536):
                    body += block
                    if len(body) > MAX_BYTES:
                        return None, "page too large"
                final = normalise_url(r.url)
                if not final:
                    return None, "redirected outside the college site"
                return final, body.decode(r.encoding or "utf-8", errors="replace")
            except requests.RequestException as error:
                reason = type(error).__name__
        return None, reason


# lines that are only a news date or a button label
JUNK_LINE = re.compile(r"^(\w+ \d{1,2}(st|nd|rd|th)?, \d{4}|view (document|fullscreen|more)|latest updates|"
                       r"download|click here|know more|read more)$", re.I)


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_page(html: str):
    """(title, [(section heading, [lines])]) with menus and footers removed."""
    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.find("h1")
    title = clean(h1.get_text(" ")) if h1 else ""
    if not title and soup.title:
        title = clean(soup.title.get_text().split("|")[0].split("–")[0])
    for selector in NOISE_SELECTORS:
        for tag in soup.select(selector):
            if tag.name not in ("html", "body", "main"):
                tag.decompose()
    root = (soup.select_one("main") or soup.select_one("#primary") or soup.select_one(".entry-content")
            or soup.select_one("article") or soup.body or soup)

    sections: list[tuple[str, list[str]]] = [(title or "General", [])]
    wanted = ["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "tr", "div", "span", "td"]
    for tag in root.find_all(wanted):
        name = tag.name
        if name in ("div", "span"):
            # only loose text that is not inside another block we already read
            if tag.find(wanted) or tag.find_parent(["p", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6"]):
                continue
        elif name in ("p", "li") and tag.find_parent(["li", "tr"]):
            continue
        elif name == "td":
            continue
        if name == "tr":
            text = " - ".join(t for t in (clean(c.get_text(" ")) for c in tag.find_all(["td", "th"])) if t)
        else:
            text = clean(tag.get_text(" "))
        if not text or JUNK_LINE.match(text.strip("• ")):
            continue
        if name[0] == "h" and len(text) < 120:
            if text != sections[-1][0] or sections[-1][1]:
                sections.append((text, []))
        else:
            sections[-1][1].append(("• " if name == "li" else "") + text)
    return title, sections


def links_in(html: str, base: str):
    soup = BeautifulSoup(html, "html.parser")
    for a in soup.find_all("a", href=True):
        url = normalise_url(a["href"], base)
        if url:
            yield url


def make_chunks(sections, keep_contacts=False):
    """Split long sections on line boundaries; drop empty / boilerplate ones."""
    for heading, lines in sections:
        if BOILERPLATE_HEADINGS.match(heading) and not (keep_contacts and "enquiry" in heading.lower()):
            continue
        current = []
        for line in lines:
            if current and sum(map(len, current)) + len(line) > CHUNK_CHARS:
                yield heading, "\n".join(current)
                current = []
            current.append(line[:CHUNK_CHARS])
        text = "\n".join(current)
        if len(text) >= 40 or (text and re.search(r"\d{5}|@|\bDr\b|\bMr\b|\bMs\b", text)):
            yield heading, text


def extract_faculty(url: str, sections):
    """[(name, designation)] from a department page's person cards."""
    code = next((c for key, c in DEPARTMENT_URLS.items() if key in url), None)
    if "/departments/" not in url or not code:
        return None, []
    people = {}
    in_head_block = False
    for heading, lines in sections:
        low = heading.lower()
        if low.startswith("head of"):
            in_head_block = True
            continue
        name = heading.strip()
        if PERSON.match(name) and len(name) < 60:
            role = next((l for l in lines[:2] if DESIGNATION.search(l) and len(l) < 100), "")
            if role:
                if in_head_block and not re.search(r"head|hod", role, re.I):
                    role += " & Head"
                key = re.sub(r"[^a-z]", "", name.lower())
                if key not in people or re.search(r"head|hod", role, re.I):
                    people[key] = (name, role)
        in_head_block = False
    return DEPARTMENT_NAMES[code], list(people.values())


def crawl(fetcher: Fetcher, max_pages: int = 250, log=print):
    """Return ({url: (title, sections)}, {url: reason})."""
    queue, seen = deque([START_URL]), {START_URL}
    pages, failed = {}, {}
    while queue and len(pages) < max_pages:
        url = queue.popleft()
        final, html = fetcher.get(url)
        if final is None:
            failed[url] = html
            log(f"  skipped {url} ({html})")
            continue
        if final != url and final in pages:
            continue
        seen.add(final)
        if not SKIP_CONTENT.search(urlsplit(final).path):
            title, sections = parse_page(html)
            pages[final] = (title, sections)
            log(f"  read    {final}")
        for link in links_in(html, final):
            if link not in seen and not SKIP_CONTENT.search(urlsplit(link).path):
                seen.add(link)
                queue.append(link)
    return pages, failed


def build_records(pages):
    """Turn parsed pages into database rows, dropping repeated blocks."""
    # A line (phone number, menu word, banner) found on many pages is page furniture, not content.
    # Faculty lines are read from the untouched pages below, so they are not affected.
    line_pages = Counter(h for _, secs in pages.values()
                         for h in {text_hash(l) for _, lines in secs for l in lines})
    furniture = max(4, len(pages) // 8)
    cleaned = {url: [(h, [l for l in lines if line_pages[text_hash(l)] <= furniture])
                     for h, lines in secs] for url, (_, secs) in pages.items()}
    raw = {url: list(make_chunks(secs, "contact" in url)) for url, secs in cleaned.items()}
    # Text that shows up on many pages is a footer or banner, not page content.
    repeats = Counter(h for chunks in raw.values() for h in {text_hash(t) for _, t in chunks})
    limit = max(3, len(pages) // 10)
    records, faculty, seen = {}, {}, set()
    for url, chunks in raw.items():
        title = pages[url][0] or "College Information"
        department, people = extract_faculty(url, pages[url][1])
        if people:
            faculty[url] = (department, people)
        rows = []
        for heading, text in chunks:
            key = text_hash(text)
            if repeats[key] > limit or key in seen:
                continue
            if department and any(heading == name for name, _ in people):
                continue                              # stored in the faculty table
            seen.add(key)
            category = guess_category(title, heading, urlsplit(url).path)
            if "/departments/" in url:
                category = "department"               # keeps "Sports Lab" out of sports etc.
            rows.append((title, heading, text, url, category, key))
        if rows:
            records[url] = rows
    return records, faculty


def url_variants(url: str):
    """Addresses under which an older crawler or the seed may have stored a page."""
    path = urlsplit(url).path
    hosts = ["https://smvitm.sode-edu.in", "http://smvitm.sode-edu.in",
             "https://sode-edu.in/smvitm", "http://sode-edu.in/smvitm"]
    return sorted({h + p for h in hosts for p in (path, path.rstrip("/"))} | {url})


def save(records, faculty, db_path: str = DB_PATH):
    """Write to SQLite in one transaction.  Unchanged pages are not touched."""
    stats = {"pages_added_or_updated": 0, "pages_unchanged": 0, "chunks_written": 0, "faculty_written": 0}
    con = sqlite3.connect(db_path)
    try:
        with con:
            for url, rows in records.items():
                variants = url_variants(url)
                marks = ",".join("?" * len(variants))
                old = con.execute(f"SELECT content_hash, origin FROM college_chunks WHERE source_url IN ({marks})",
                                  variants).fetchall()
                if old and all(o == "crawl" for _, o in old) and \
                        sorted(h for h, _ in old) == sorted(r[5] for r in rows):
                    stats["pages_unchanged"] += 1
                    continue
                if old:
                    cols = ("topic, section, text, source_url, category, content_hash, origin, "
                            "updated_at, text_kn, text_tu")
                    con.execute(f"INSERT INTO college_chunks_archive ({cols}) SELECT {cols} FROM college_chunks "
                                f"WHERE source_url IN ({marks})", variants)
                    con.execute(f"DELETE FROM college_chunks WHERE source_url IN ({marks})", variants)
                con.executemany(
                    "INSERT INTO college_chunks (topic, section, text, source_url, category, content_hash,"
                    " origin, updated_at) VALUES (?,?,?,?,?,?,'crawl',?)", [r + (now(),) for r in rows])
                stats["pages_added_or_updated"] += 1
                stats["chunks_written"] += len(rows)

            for url, (department, people) in faculty.items():
                old = con.execute("SELECT name, designation, origin FROM college_faculty WHERE department=?",
                                  (department,)).fetchall()
                if sorted((n, d) for n, d, o in old if o == "crawl") == sorted(people) and len(old) == len(people):
                    continue
                # A sudden big drop usually means the page layout changed: keep the old list.
                if len(old) >= 4 and len(people) < len(old) / 2:
                    print(f"  WARNING: only {len(people)} of {len(old)} faculty found for {department}; kept old list")
                    continue
                cols = "department, name, designation, source_url, origin, updated_at"
                con.execute(f"INSERT INTO college_faculty_archive ({cols}) SELECT {cols} FROM college_faculty "
                            "WHERE department=?", (department,))
                con.execute("DELETE FROM college_faculty WHERE department=?", (department,))
                con.executemany(f"INSERT INTO college_faculty ({cols}) VALUES (?,?,?,?,'crawl',?)",
                                [(department, n, d, url, now()) for n, d in people])
                stats["faculty_written"] += len(people)
    finally:
        con.close()
    return stats


def main(argv=None):
    global START_URL
    ap = argparse.ArgumentParser(description="Crawl the SMVITM website into the kiosk database.")
    ap.add_argument("--start", default=START_URL, help="first page to read")
    ap.add_argument("--db", default=DB_PATH)
    ap.add_argument("--max-pages", type=int, default=250)
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between requests")
    ap.add_argument("--dry-run", action="store_true", help="show what was found, write nothing")
    args = ap.parse_args(argv)
    START_URL = args.start

    print(f"Crawling {START_URL} (at most {args.max_pages} pages)")
    pages, failed = crawl(Fetcher(delay=args.delay), args.max_pages)
    records, faculty = build_records(pages)
    chunks = sum(map(len, records.values()))
    print(f"\nRead {len(pages)} pages, {len(failed)} could not be read, {chunks} passages found.")
    for department, people in faculty.values():
        print(f"  faculty: {department}: {len(people)}")
    by_category = Counter(r[4] for rows in records.values() for r in rows)
    print("  passages by topic:", dict(by_category))
    missing = [c for c in ("courses", "admissions", "hostel", "placements", "scholarship", "contact")
               if not by_category[c]]
    if missing:
        print("  WARNING: nothing found for:", ", ".join(missing))

    if not records:
        print("Nothing useful was read, so the database was NOT changed.")
        return 1
    if args.dry_run:
        for url, rows in list(records.items())[:5]:
            print(f"\n--- {url}")
            for row in rows[:2]:
                print(f"[{row[4]}] {row[1]}: {row[2][:200]}")
        print("\nDry run: database not changed.")
        return 0

    db_setup.ensure(args.db)
    migrate(args.db)
    print("Backup written:", backup(args.db))
    print("Saved:", save(records, faculty, args.db))
    return 0


if __name__ == "__main__":
    sys.exit(main())

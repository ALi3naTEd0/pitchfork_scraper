#!/usr/bin/env python3
"""
Pitchfork New Album Releases Scraper
Extracts upcoming album releases organized by date from Pitchfork
"""

import requests
from datetime import datetime
import re


def fetch_releases():
    url = "https://pitchfork.com/news/new-album-releases/"
    headers = {'User-Agent': 'Mozilla/5.0'}
    
    print("Downloading...")
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Error: {e}")
        return None
    
    # Try HTML parsing with BeautifulSoup first (more robust)
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(response.text, 'html.parser')
    except Exception:
        soup = None

    date_re = re.compile(r'^(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}(?:,\s*\d{4})?$', re.IGNORECASE)
    releases = {}

    if soup:
        # Headings (<h2> / <h3>) on the page contain the dates; following siblings contain the releases
        for h in soup.find_all(['h2', 'h3']):
            text = h.get_text(separator=' ', strip=True)
            if date_re.match(text):
                current = date_re.match(text).group().strip()
                releases[current] = []
                sib = h.find_next_sibling()
                while sib and sib.name not in ('h2', 'h3'):
                    txt = sib.get_text(separator=' ', strip=True)
                    if txt:
                        txt = re.sub(r'\s+', ' ', txt).strip()
                        # Accept lines that either contain a colon or bracketed label
                        if ':' in txt or re.search(r'\[.*\]', txt):
                            fmt = re.sub(r':\s*', ': ', txt)
                            fmt = re.sub(r'\s*\[', ' [', fmt)
                            releases[current].append(fmt)
                    sib = sib.find_next_sibling()
        if releases:
            return {k: v for k, v in releases.items() if v}

    # Fallback: text-based parsing (improved)
    print("Parsing releases (fallback)...")
    text = re.sub(r'<script.*?>.*?</script>', '', response.text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<style.*?>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)
    # Replace tags with newlines to better preserve logical grouping
    text = re.sub(r'<[^>]+>', '\n', text)
    import html as _html
    text = _html.unescape(text)
    lines = [l.strip() for l in text.splitlines() if l.strip()]

    # Merge lines where artist ends with ':' and the next line is the title
    merged = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.endswith(':') and i + 1 < len(lines) and ':' not in lines[i + 1]:
            merged.append(line + ' ' + lines[i + 1])
            i += 2
        else:
            merged.append(line)
            i += 1

    current = None
    release_re = re.compile(r'^.+?:\s*.+?(?:\s*\[.*\])?$', re.IGNORECASE)

    for line in merged:
        if date_re.match(line):
            current = date_re.match(line).group().strip()
            releases.setdefault(current, [])
            continue
        if current and release_re.match(line):
            fmt = re.sub(r':\s*', ': ', line)
            fmt = re.sub(r'\s*\[', ' [', fmt)
            releases[current].append(fmt)

    return {k: v for k, v in releases.items() if v}
    # Extract only the block containing releases
    match = re.search(r'December \d+.*?March \d+[^"]*', response.text, re.DOTALL)
    if not match:
        return None
    
    block = match.group()
    lines = block.split(r'\n')
    
    releases = {}
    current = None
    date_re = re.compile(r'^(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}$')
    release_re = re.compile(r'^.+:.+\[.+\]$')
    
    for line in lines:
        line = line.strip()
        if date_re.match(line):
            current = line
            releases[current] = []
        elif current and release_re.match(line):
            # Format with spaces
            fmt = re.sub(r':(\S)', r': \1', line)
            fmt = re.sub(r'(\S)\[', r'\1 [', fmt)
            releases[current].append(fmt)
    
    return {k: v for k, v in releases.items() if v}


def save_to_file(releases, filename="pitchfork_releases.txt"):
    if not releases:
        print("No releases found.")
        return False

    from pathlib import Path
    p = Path(filename)
    backup_dir = p.parent / "backup"
    # Ensure backup directory exists
    backup_dir.mkdir(parents=True, exist_ok=True)
    # If file exists, move it into the backup directory with a timestamped name
    if p.exists():
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup_name = backup_dir / f"{p.stem}-{ts}{p.suffix}"
        p.rename(backup_name)
        print(f"⚠️ Existing file moved to {backup_name.relative_to(p.parent)}")

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(f"PITCHFORK RELEASES - {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write("=" * 50 + "\n")
        
        for date, items in releases.items():
            f.write(f"\n📅 {date}\n")
            for r in items:
                f.write(f"  • {r}\n")
    
    total = sum(len(v) for v in releases.values())
    print(f"✅ Saved to {filename} ({total} releases)")
    return True


def main():
    print("🎵 Pitchfork Scraper")
    releases = fetch_releases()
    if releases:
        save_to_file(releases)
    else:
        print("❌ No releases found.")


if __name__ == "__main__":
    main()

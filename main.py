#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Scraper for ARAM / WebARAM collection:
Sayat Nova
https://webaram.com/en/thematique-musique/sayat-nova

Output:
- CSV
- JSONL

Kept columns:
title
item_url
description
translated_title
year
format
face
editor
styles
musicians
instruments
duration
audio_url
"""

import csv
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://webaram.com"
START_URL = "https://webaram.com/en/thematique-musique/sayat-nova"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; OpenDataArmenia/1.0; +https://github.com/)"
}

OUTPUT_CSV = "webaram_sayat_nova.csv"
OUTPUT_JSONL = "webaram_sayat_nova.jsonl"

FIELDS = [
    "title",
    "item_url",
    "description",
    "translated_title",
    "year",
    "format",
    "face",
    "editor",
    "styles",
    "musicians",
    "instruments",
    "duration",
    "audio_url",
]


def clean_text(value):
    if value is None:
        return ""
    value = value.replace("\xa0", " ")
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def get_soup(url, session):
    r = session.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return BeautifulSoup(r.text, "html.parser")


def parse_archive_page(soup):
    items = []
    seen = set()

    for h3 in soup.select("h3"):
        a = h3.find("a", href=True)
        if not a:
            continue

        href = urljoin(BASE_URL, a["href"])
        title = clean_text(a.get_text(" ", strip=True))

        if not title:
            continue
        if "/en/biblio/" not in href:
            continue

        if href not in seen:
            seen.add(href)
            items.append({
                "title": title,
                "item_url": href,
            })

    return items


def find_next_page(soup):
    next_link = soup.select_one('a[rel="next"]')
    if next_link and next_link.get("href"):
        return urljoin(BASE_URL, next_link["href"])

    current = soup.select_one(".current")
    if current:
        nxt = current.find_next("a", href=True)
        if nxt:
            return urljoin(BASE_URL, nxt["href"])

    for a in soup.select("a[href]"):
        href = a.get("href", "")
        text = clean_text(a.get_text(" ", strip=True))
        if "/page/" in href and text in {"»", "›", "2", "Next"}:
            return urljoin(BASE_URL, href)

    return None


def parse_info_block(soup):
    result = {
        "translated_title": "",
        "year": "",
        "format": "",
        "face": "",
        "editor": "",
        "styles": "",
        "musicians": "",
        "instruments": "",
        "duration": "",
    }

    description = ""
    h1 = soup.find("h1")
    if h1:
        for sib in h1.find_all_next():
            name = getattr(sib, "name", None)
            if name == "h3" and "Informations" in sib.get_text(" ", strip=True):
                break
            if name == "p":
                txt = clean_text(sib.get_text(" ", strip=True))
                if txt:
                    description = txt
                    break

    info_heading = None
    for tag in soup.find_all(["h2", "h3", "h4", "strong"]):
        txt = clean_text(tag.get_text(" ", strip=True)).lower()
        if "information" in txt:
            info_heading = tag
            break

    if info_heading:
        current_label = None

        for el in info_heading.find_all_next():
            if el == info_heading:
                continue

            if getattr(el, "name", None) in {"h2", "h3"}:
                txt = clean_text(el.get_text(" ", strip=True)).lower()
                if (
                    "dans la même thématique" in txt
                    or "same thématique" in txt
                    or "same thematic" in txt
                ):
                    break

            txt = clean_text(el.get_text(" ", strip=True))
            if not txt:
                continue

            if "your browser does not support the audio element" in txt.lower():
                continue

            lower = txt.lower()

            if lower == "translated title":
                current_label = "translated_title"
                continue
            elif lower == "year":
                current_label = "year"
                continue
            elif lower == "format":
                current_label = "format"
                continue
            elif lower == "face (vinyl)":
                current_label = "face"
                continue
            elif lower == "editor":
                current_label = "editor"
                continue
            elif lower == "styles":
                current_label = "styles"
                continue
            elif lower == "musicians":
                current_label = "musicians"
                continue
            elif lower == "instruments":
                current_label = "instruments"
                continue
            elif lower == "duration":
                current_label = "duration"
                continue
            elif lower in {"thèmes", "themes"}:
                current_label = None
                continue

            if current_label:
                if getattr(el, "name", None) == "ul":
                    values = [
                        clean_text(a.get_text(" ", strip=True))
                        for a in el.select("a")
                        if clean_text(a.get_text(" ", strip=True))
                    ]
                    result[current_label] = "; ".join(values)
                    current_label = None
                    continue

                if not result[current_label]:
                    result[current_label] = txt
                    if current_label not in {"styles", "musicians", "instruments"}:
                        current_label = None

    return description, result


def parse_audio_url(soup, page_url):
    audio = soup.find("audio")
    if audio and audio.get("src"):
        return urljoin(page_url, audio["src"])

    source = soup.find("source")
    if source and source.get("src"):
        return urljoin(page_url, source["src"])

    return ""


def parse_detail_page(url, session):
    soup = get_soup(url, session)

    title_tag = soup.find("h1")
    title = clean_text(title_tag.get_text(" ", strip=True)) if title_tag else ""

    description, meta = parse_info_block(soup)
    audio_url = parse_audio_url(soup, url)

    row = {
        "title": title,
        "item_url": url,
        "description": description,
        "translated_title": meta["translated_title"],
        "year": meta["year"],
        "format": meta["format"],
        "face": meta["face"],
        "editor": meta["editor"],
        "styles": meta["styles"],
        "musicians": meta["musicians"],
        "instruments": meta["instruments"],
        "duration": meta["duration"],
        "audio_url": audio_url,
    }

    return row


def crawl_collection(start_url):
    session = requests.Session()
    session.headers.update(HEADERS)

    archive_urls = []
    current_url = start_url
    seen_pages = set()

    while current_url and current_url not in seen_pages:
        print(f"[ARCHIVE] {current_url}")
        seen_pages.add(current_url)
        archive_urls.append(current_url)

        soup = get_soup(current_url, session)
        next_page = find_next_page(soup)
        current_url = next_page
        time.sleep(1)

    all_items = []
    seen_items = set()

    for archive_url in archive_urls:
        soup = get_soup(archive_url, session)
        items = parse_archive_page(soup)
        for item in items:
            if item["item_url"] not in seen_items:
                seen_items.add(item["item_url"])
                all_items.append(item)
        time.sleep(1)

    print(f"[INFO] Found {len(all_items)} item pages")

    rows = []
    for i, item in enumerate(all_items, 1):
        print(f"[ITEM {i}/{len(all_items)}] {item['item_url']}")
        try:
            row = parse_detail_page(item["item_url"], session)
            rows.append(row)
        except Exception as e:
            print(f"[ERROR] {item['item_url']} -> {e}")
        time.sleep(1)

    return rows


def write_csv(rows, path):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in FIELDS})


def write_jsonl(rows, path):
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps({k: row.get(k, "") for k in FIELDS}, ensure_ascii=False) + "\n")


def main():
    rows = crawl_collection(START_URL)

    dedup = {}
    for row in rows:
        dedup[row["item_url"]] = row
    rows = list(dedup.values())

    def sort_key(r):
        year = r.get("year", "")
        year_num = int(year) if year.isdigit() else 9999
        return (year_num, r.get("title", "").lower())

    rows.sort(key=sort_key)

    write_csv(rows, OUTPUT_CSV)
    write_jsonl(rows, OUTPUT_JSONL)

    print("\nDone.")
    print(f"Saved CSV:   {Path(OUTPUT_CSV).resolve()}")
    print(f"Saved JSONL: {Path(OUTPUT_JSONL).resolve()}")
    print(f"Rows: {len(rows)}")


if __name__ == "__main__":
    main()
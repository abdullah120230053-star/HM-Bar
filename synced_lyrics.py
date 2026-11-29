"""Find and parse real timestamped lyrics for the current recording."""

import re
from math import isfinite

import requests


LRC_STAMP = re.compile(r"\[(\d+):(\d{1,2}(?:\.\d+)?)\]")
HEADERS = {"User-Agent": "HM-Bar/1.1.0 (https://github.com/abdullah120230053-star/HM-Bar)"}


def parse_lrc(value):
    offset = re.search(r"\[offset:\s*([+-]?\d+)\s*\]", value, re.IGNORECASE)
    shift = int(offset[1]) / 1000 if offset else 0
    lines = {}
    for line in value.splitlines():
        matches = list(LRC_STAMP.finditer(line))
        if matches:
            text = line[matches[-1].end():].strip()
            for stamp in matches:
                minute, second = int(stamp[1]), float(stamp[2])
                if second < 60:
                    lines[minute * 60 + second - shift] = text
    return sorted(lines.items())


def normalize(text):
    return " ".join(re.findall(r"[^\W_]+", text.casefold()))


def matching_lyrics(records, artist, title, duration):
    matches = []
    for item in records:
        if not isinstance(item, dict) or not isinstance(item.get("syncedLyrics"), str):
            continue
        if (normalize(item.get("trackName") or "") != normalize(title)
                or normalize(item.get("artistName") or "") != normalize(artist)):
            continue
        length = item.get("duration")
        if not isinstance(length, (int, float)) or not isfinite(length) or abs(length - duration) > 2:
            continue
        lines = parse_lrc(item["syncedLyrics"])
        if any(text for _, text in lines):
            matches.append((abs(length - duration), lines))
    return min(matches, key=lambda match: match[0])[1] if matches else []


def fetch_synced_lyrics(artist, title, duration):
    if not artist or not title or not duration:
        return []
    identity = {"artist_name": artist, "track_name": title}
    for endpoint, query in (("get", {**identity, "duration": round(duration)}), ("search", identity)):
        try:
            response = requests.get(f"https://lrclib.net/api/{endpoint}", params=query, headers=HEADERS, timeout=5)
            if response.ok:
                data = response.json()
                if isinstance(data, (dict, list)):
                    lines = matching_lyrics(data if isinstance(data, list) else [data], artist, title, duration)
                    if lines:
                        return lines
        except (requests.RequestException, ValueError, TypeError):
            continue
    return []

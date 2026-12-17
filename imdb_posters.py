"""IMDb public title suggestions for poster thumbnails."""
from functools import lru_cache
from urllib.parse import quote
import requests


@lru_cache(maxsize=512)
def imdb_search(title):
    """Search IMDb suggestions for films and return app movie records."""
    query = str(title).strip().casefold().replace(" ", "_")
    if not query:
        return []
    slug = quote(query, safe="")
    try:
        response = requests.get(
            f"https://v3.sg.media-imdb.com/suggestion/{slug[0].lower()}/{slug}.json",
            headers={"User-Agent": "Mozilla/5.0"}, timeout=12)
        response.raise_for_status()
        rows = response.json().get("d", [])
    except (requests.RequestException, ValueError):
        return []
    return [{"id": "imdb:" + row["id"], "imdb_id": row["id"],
             "title": row.get("l", ""), "year": str(row.get("y", "")),
             "poster": (row.get("i") or {}).get("imageUrl", ""),
             "source": "imdb", "genres": [], "overview": ""}
            for row in rows if row.get("qid") in ("movie", "tvMovie", "short")
            and str(row.get("id", "")).startswith("tt")]


@lru_cache(maxsize=4096)
def imdb_poster(title, year="", imdb_id=""):
    """Return a matching IMDb image URL, or an empty string when unavailable."""
    query = str(imdb_id or title).strip()
    if not query:
        return ""
    slug = quote(query.casefold().replace(" ", "_"), safe="")
    try:
        response = requests.get(
            f"https://v3.sg.media-imdb.com/suggestion/{slug[0].lower()}/{slug}.json",
            headers={"User-Agent": "Mozilla/5.0"}, timeout=12)
        response.raise_for_status()
        rows = response.json().get("d", [])
    except (requests.RequestException, ValueError):
        return ""
    def normalize(value):
        return " ".join(str(value).casefold().split())
    for row in rows:
        if row.get("qid") not in ("movie", "tvMovie", "short", "tvMiniSeries", "tvSeries"):
            continue
        if imdb_id and row.get("id") != imdb_id:
            continue
        if not imdb_id and normalize(row.get("l", "")) != normalize(title):
            continue
        if year and str(row.get("y", "")) != str(year):
            continue
        image = row.get("i") or {}
        url = image.get("imageUrl", "")
        if url.startswith("https://"):
            return url
    return ""

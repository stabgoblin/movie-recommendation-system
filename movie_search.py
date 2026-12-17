"""Movie discovery via TMDB, with an offline catalog fallback."""
import os
from functools import lru_cache
from urllib.parse import quote
import requests

BASE = "https://api.themoviedb.org/3"
WIKI = "https://www.wikidata.org/w/api.php"


@lru_cache(maxsize=1024)
def _wiki_request(**params):
    try:
        response = requests.get(WIKI, params={"format": "json", **params},
                                headers={"User-Agent": "CineMatch/1.0 (film discovery application)"}, timeout=8)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        return {}


def _entity(qid):
    data = _wiki_request(action="wbgetentities", ids=qid, props="labels|descriptions|claims", languages="en")
    return data.get("entities", {}).get(qid, {})


def _claim_values(entity, prop):
    values = []
    for claim in entity.get("claims", {}).get(prop, []):
        value = claim.get("mainsnak", {}).get("datavalue", {}).get("value")
        if value is not None:
            values.append(value)
    return values


def _wiki_movie(entity):
    labels = entity.get("labels", {}).get("en", {}).get("value", "")
    desc = entity.get("descriptions", {}).get("en", {}).get("value", "")
    ids = _claim_values(entity, "P4947")
    images = _claim_values(entity, "P3383") or _claim_values(entity, "P18")
    dates = _claim_values(entity, "P577")
    year = dates[0].get("time", "")[1:5] if dates and isinstance(dates[0], dict) else ""
    poster = "https://commons.wikimedia.org/wiki/Special:FilePath/" + quote(images[0].replace(" ", "_"), safe="") + "?width=500" if images else ""
    return {"id": "tmdb:" + str(ids[0]) if ids else "wiki:" + entity.get("id", ""),
            "wiki_id": entity.get("id", ""),
            "title": labels, "year": year, "poster": poster, "overview": desc,
            "genres": [], "source": "wikidata"}


@lru_cache(maxsize=256)
def _wiki_search(query):
    data = _wiki_request(action="wbsearchentities", search=query, language="en", limit=20)
    candidates = [r["id"] for r in data.get("search", [])
                  if any(word in r.get("description", "").lower() for word in ("film", "movie"))]
    if not candidates:
        return []
    entities = _wiki_request(action="wbgetentities", ids="|".join(candidates),
                             props="labels|descriptions|claims", languages="en").get("entities", {})
    return [_wiki_movie(entities[q]) for q in candidates if q in entities
            and _claim_values(entities[q], "P31") and
            any(isinstance(v, dict) and v.get("id") == "Q11424" for v in _claim_values(entities[q], "P31"))]


def _credential(key):
    return key or os.getenv("TMDB_API_KEY") or os.getenv("TMDB_READ_TOKEN")


def _get(path, key, **params):
    token = _credential(key)
    if not token:
        return None
    headers = {}
    if token.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {token}"
    else:
        params["api_key"] = token
    try:
        response = requests.get(BASE + path, params=params, headers=headers, timeout=8)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        return None


def _movie(row):
    poster = row.get("poster_path")
    return {
        "id": f"tmdb:{row['id']}",
        "title": row.get("title") or row.get("original_title", ""),
        "year": (row.get("release_date") or "")[:4],
        "poster": f"https://image.tmdb.org/t/p/w500{poster}" if poster else "",
        "overview": row.get("overview") or "",
        "genres": [g["name"] for g in row.get("genres", [])],
        "source": "tmdb",
        "rating": row.get("vote_average", 0),
    }


def search_movies(query, api_key=None, local_movies=None, allow_wiki=True):
    """Search TMDB for a title, merging matching local records when available."""
    query = (query or "").strip()
    if not query:
        return []
    data = _get("/search/movie", api_key, query=query, include_adult="false")
    results = [_movie(row) for row in (data or {}).get("results", []) if "id" in row]
    if not data and allow_wiki:
        exact_local = any(str(r.get("title", "")).casefold() == query.casefold() for r in (local_movies or []))
        if not exact_local:
            results.extend(_wiki_search(query))
    seen = {(r["title"].casefold(), str(r["year"])) for r in results}
    seen_ids = {r["id"] for r in results}
    for row in local_movies or []:
        if row.get("id") in seen_ids:
            continue
        title = str(row.get("title") or row.get("name") or "")
        if query.casefold() not in title.casefold():
            continue
        year = str(row.get("year") or "")
        if (title.casefold(), year) in seen:
            continue
        results.append({**row, "title": title, "year": year, "source": "local"})
        seen.add((title.casefold(), year))
    normalized = query.casefold()
    # Prefer exact titles, keeping provider order for other matches.
    results.sort(key=lambda r: r["title"].casefold() != normalized)
    return results[:40]


@lru_cache(maxsize=1024)
def enrich_movie(movie_id, title, year=""):
    """Find a Wikimedia image for a local film, matching the TMDB ID where possible."""
    for candidate in _wiki_search(title):
        if candidate["id"] == movie_id:
            return candidate
        if candidate["title"].casefold() == title.casefold() and year and candidate["year"] == str(year):
            return candidate
    return None


def movie_details(movie_id, api_key=None):
    """Fetch credits, genres, keywords and production details for a TMDB result."""
    if str(movie_id).startswith("wiki:"):
        entity = _entity(str(movie_id).split(":", 1)[1])
        return _wiki_details(entity) if entity else None
    raw = str(movie_id).removeprefix("tmdb:")
    if not raw.isdigit():
        return None
    data = _get(f"/movie/{raw}", api_key, append_to_response="credits,keywords")
    if not data:
        return None
    result = _movie(data)
    credits = data.get("credits") or {}
    result.update({
        "actors": [p["name"] for p in credits.get("cast", [])[:12]],
        "directors": [p["name"] for p in credits.get("crew", []) if p.get("job") == "Director"],
        "cinematographers": [p["name"] for p in credits.get("crew", []) if p.get("job") == "Director of Photography"],
        "film_type": data.get("type") or "Movie",
        "keywords": [k["name"] for k in (data.get("keywords") or {}).get("keywords", [])],
        "runtime": data.get("runtime"),
    })
    return result


def _wiki_details(entity):
    result = _wiki_movie(entity)
    fields = {"genres": ("P136", 5), "directors": ("P57", 3),
              "actors": ("P161", 8), "cinematographers": ("P344", 3)}
    ids = {field: [v["id"] for v in _claim_values(entity, prop)
                   if isinstance(v, dict) and "id" in v][:limit]
           for field, (prop, limit) in fields.items()}
    all_ids = sorted({qid for group in ids.values() for qid in group})
    labels = {}
    if all_ids:
        labels = _wiki_request(action="wbgetentities", ids="|".join(all_ids),
                               props="labels", languages="en").get("entities", {})
    for field, group in ids.items():
        result[field] = [labels[q].get("labels", {}).get("en", {}).get("value", "")
                         for q in group if q in labels]
        result[field] = [name for name in result[field] if name]
    return result

"""Local TMDB metadata snapshot from the Kaggle Movies Dataset."""
import json
from pathlib import Path

_ROOT = Path(__file__).parent
CATALOG = json.loads((_ROOT / "tmdb_catalog.json").read_text(encoding="utf-8"))
_TOP = json.loads((_ROOT / "letterboxd_top500.json").read_text(encoding="utf-8-sig"))
_TOP_IDS = {str(row["id"]) for row in _TOP}
_UNAVAILABLE = set(json.loads((_ROOT / "unavailable_posters.json").read_text(encoding="utf-8"))) if (_ROOT / "unavailable_posters.json").exists() else set()
_VALID = set(json.loads((_ROOT / "valid_poster_ids.json").read_text(encoding="utf-8"))) if (_ROOT / "valid_poster_ids.json").exists() else set()
_IMDB = json.loads((_ROOT / "imdb_poster_catalog.json").read_text(encoding="utf-8")) if (_ROOT / "imdb_poster_catalog.json").exists() else {}


def poster_for(movie_id):
    key = str(movie_id).removeprefix("tmdb:")
    return _IMDB.get(key) or ("" if key in _UNAVAILABLE else CATALOG.get(key, {}).get("poster", ""))


def enrich_movie(movie):
    result = dict(movie)
    key = str(result.get("id", "")).removeprefix("tmdb:")
    entry = dict(CATALOG.get(key, {}))
    if key in _UNAVAILABLE:
        entry.pop("poster", None)
    for field, value in entry.items():
        if value and not result.get(field):
            result[field] = value
    poster = _IMDB.get(key)
    if poster:
        result["poster"] = poster
        result["poster_url"] = poster
    elif (key in _UNAVAILABLE or
          (key in _TOP_IDS and key not in _VALID)) and not str(result.get("poster", "")).startswith("https://m.media-amazon.com/"):
        result.pop("poster", None)
        result.pop("poster_url", None)
    if not result.get("poster_url") and result.get("poster"):
        result["poster_url"] = result["poster"]
    return result


def featured_movies(limit=10):
    picks = []
    for rank, row in enumerate(_TOP, 1):
        movie = enrich_movie({"id": "tmdb:" + str(row["id"]), "title": row["title"],
            "year": row.get("release_year", ""), "letterboxd_rank": rank,
            "letterboxd_url": "https://letterboxd.com" + row["clean_title"], "source": "local"})
        if movie.get("poster_url") or limit >= 500:
            picks.append(movie)
        if len(picks) >= limit:
            break
    return picks

"""Rank films from a Letterboxd Top 500 snapshot using TMDB metadata."""
import json
from pathlib import Path
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
from movie_search import _get, movie_details
from catalog_data import CATALOG

_LIST = json.loads(Path(__file__).with_name("letterboxd_top500.json").read_text(encoding="utf-8-sig"))

@lru_cache(maxsize=2048)
def _details(movie_id, api_key):
    return movie_details(movie_id, api_key)

def _terms(movie, field):
    return {str(v).casefold().strip() for v in movie.get(field, []) if v}

def _overlap(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0

def recommend_movie(movie, api_key=None, limit=10):
    """Return ranked Letterboxd list entries with score, reason and rank."""
    if limit <= 0:
        return []
    live_target = _details(str(movie.get("id", "")), api_key)
    target = live_target or movie
    target_id = str(movie.get("id", "")).removeprefix("tmdb:")
    if not live_target:
        return _offline_recommend(target_id, limit, target)
    genres = _terms(target, "genres")
    keywords = _terms(target, "keywords")
    directors = _terms(target, "directors")
    actors = _terms(target, "actors")
    cinematographers = _terms(target, "cinematographers")
    # Fetch a bounded candidate pool. Genre discovery brings relevant films
    # forward while the snapshot supplies the actual Letterboxd membership.
    genre_map = {"action":28,"adventure":12,"animation":16,"comedy":35,"crime":80,
        "documentary":99,"drama":18,"family":10751,"fantasy":14,"history":36,
        "horror":27,"music":10402,"mystery":9648,"romance":10749,"science fiction":878,
        "thriller":53,"war":10752,"western":37}
    gids = [str(genre_map[g]) for g in sorted(genres) if g in genre_map]
    discovered = set()
    if gids:
        for page in range(1, 4):
            data = _get("/discover/movie", api_key, with_genres="|".join(gids),
                        sort_by="vote_average.desc", **{"vote_count.gte": 100, "page": page})
            discovered.update(str(x["id"]) for x in (data or {}).get("results", []) if "id" in x)
    entries = [(i, row) for i, row in enumerate(_LIST, 1)
               if row.get("id") and str(row["id"]) != target_id and not row.get("adult")]
    entries.sort(key=lambda item: (str(item[1]["id"]) not in discovered, item[0]))
    entries = entries[:max(60, limit * 5)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        details = list(pool.map(lambda pair: _details("tmdb:" + str(pair[1]["id"]), api_key), entries))
    ranked = []
    for (rank, row), detail in zip(entries, details):
        if not detail:
            continue
        g = _overlap(genres, _terms(detail, "genres"))
        k = _overlap(keywords, _terms(detail, "keywords"))
        d = bool(directors & _terms(detail, "directors"))
        a = _overlap(actors, _terms(detail, "actors"))
        c = bool(cinematographers & _terms(detail, "cinematographers"))
        score = 0.34*g + 0.30*k + 0.18*d + 0.10*a + 0.08*c
        if score <= 0:
            continue
        reason = "Same director" if d else "Same cinematographer" if c else "Shared themes" if k else "Shared genres" if g else "Shared cast"
        ranked.append({**detail, "score": round(score*100, 1), "reason": reason,
                       "letterboxd_rank": rank,
                       "letterboxd_url": "https://letterboxd.com" + row["clean_title"]})
    return sorted(ranked, key=lambda r: (-r["score"], r["letterboxd_rank"]))[:limit]

@lru_cache(maxsize=1)
def _offline_tags():
    import pickle
    with Path(__file__).with_name("movies_dict.pkl").open("rb") as f:
        data = pickle.load(f)
    return {str(movie_id): set(str(data["tags"].get(i, "")).lower().split())
            for i, movie_id in data["id"].items()}

def _offline_recommend(target_id, limit, movie=None):
    tags = _offline_tags()
    target_movie = CATALOG.get(target_id, movie or {})
    target = tags.get(target_id, set()) or _words(target_movie)
    target_genres = _terms(target_movie, "genres")
    results = []
    for rank, row in enumerate(_LIST, 1):
        mid = str(row.get("id", ""))
        if mid == target_id or row.get("adult"):
            continue
        metadata = CATALOG.get(mid, {})
        other = tags.get(mid, set()) or _words(metadata)
        shared_genres = _overlap(target_genres, _terms(metadata, "genres"))
        score = 0.6 * _overlap(target, other) + 0.4 * shared_genres
        if score:
            results.append({**metadata, "id": "tmdb:" + mid, "title": row["title"],
                "year": row.get("release_year", ""),
                "source": "local", "score": round(score*100, 1),
                "reason": "Shared genres and themes" if shared_genres else "Shared film tags", "letterboxd_rank": rank,
                "letterboxd_url": "https://letterboxd.com" + row["clean_title"]})
    return sorted(results, key=lambda r: (-r["score"], r["letterboxd_rank"]))[:limit]


def _words(movie):
    import re
    stop = {"the", "and", "for", "with", "that", "this", "from", "into", "her", "his", "are", "who", "when", "their"}
    text = " ".join(str(movie.get(k) or "") for k in ("title", "overview", "keywords", "directors"))
    return {w for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in stop}

import json
import pickle
from pathlib import Path

import streamlit as st
from movie_search import search_movies, movie_details, enrich_movie as wiki_lookup
from recommendations import recommend_movie
from ui import inject_styles, hero, movie_grid, navbar
from catalog_data import featured_movies, enrich_movie, CATALOG
from imdb_posters import imdb_search

ROOT = Path(__file__).parent
st.set_page_config(page_title="CineMatch | Film discovery", page_icon="🎬", layout="wide")
inject_styles()
view = navbar()

@st.cache_data
def local_catalog():
    with (ROOT / "movies_dict.pkl").open("rb") as f:
        data = pickle.load(f)
    rows = [{"id": f"tmdb:{data['id'][i]}", "title": title, "tags": data["tags"].get(i, ""),
             "year": "", "source": "local"} for i, title in data["title"].items()]
    known = {r["id"] for r in rows}
    top = json.loads((ROOT / "letterboxd_top500.json").read_text(encoding="utf-8-sig"))
    rows.extend({"id": f"tmdb:{r['id']}", "title": r["title"], "year": r.get("release_year", ""),
                 "source": "local"} for r in top if f"tmdb:{r.get('id')}" not in known)
    combined = {r["id"]: r for r in rows}
    for row in CATALOG.values():
        combined[row["id"]] = {**combined.get(row["id"], {}), **row}
    return list(combined.values())

@st.cache_data(ttl=3600, show_spinner=False)
def search(query):
    local = search_movies(query, local_movies=local_catalog(), allow_wiki=False)
    imdb = imdb_search(query)
    by_id = {m["imdb_id"]: m for m in imdb if m.get("imdb_id")}
    for row in local:
        match = by_id.get(row.get("imdb_id"))
        if not match:
            match = next((m for m in imdb if m["title"].casefold() == row["title"].casefold()
                          and str(m["year"]) == str(row.get("year"))), None)
        if match and match.get("poster"):
            row["poster"] = match["poster"]
            row["poster_url"] = match["poster"]
            row["imdb_id"] = match["imdb_id"]
    seen = {r.get("imdb_id") for r in local if r.get("imdb_id")}
    local.extend(m for m in imdb if m.get("imdb_id") not in seen
                 and not any(r["title"].casefold() == m["title"].casefold()
                             and str(r.get("year")) == str(m["year"]) for r in local))
    if not local:
        return search_movies(query, local_movies=local_catalog())
    return sorted(local, key=lambda r: r["title"].casefold() != query.casefold())[:20]

@st.cache_data(ttl=3600, show_spinner=False)
def complete(movie):
    return enrich_movie(movie)

@st.cache_data(ttl=3600, show_spinner=False)
def similar(movie):
    return recommend_movie(movie)

@st.cache_data(ttl=3600, show_spinner=False)
def film_details(movie):
    full = movie_details(movie.get("id", ""))
    if full:
        return {**movie, **{k: v for k, v in full.items() if v}}
    found = wiki_lookup(movie.get("id", ""), movie.get("title", ""), movie.get("year", ""))
    if found and found.get("wiki_id"):
        full = movie_details("wiki:" + found["wiki_id"])
        if full:
            return {**movie, **{k: v for k, v in full.items() if v and k not in ("poster", "id")}}
    return movie

def open_movie(movie):
    if st.session_state.get("show_movie") and st.session_state.get("active_movie"):
        st.session_state.setdefault("movie_stack", []).append(st.session_state.active_movie)
    else:
        st.session_state.movie_stack = []
    st.session_state.active_movie = movie
    st.session_state.previous_view = view
    st.session_state.show_movie = True
    st.rerun()

def watchlist():
    return st.session_state.setdefault("watchlist", {})

def render_grid(movies, prefix):
    selected = movie_grid(movies, key_prefix=prefix)
    if selected:
        open_movie(selected)

if st.session_state.get("show_movie"):
    with st.spinner("Loading film details…"):
        movie = film_details(complete(st.session_state.active_movie))
    if not (movie.get("poster") or movie.get("poster_url")):
        found = wiki_lookup(movie.get("id", ""), movie.get("title", ""), movie.get("year", ""))
        if found:
            movie = {**movie, **{k: v for k, v in found.items() if v}}
    wiki_id = movie.get("wiki_id")
    if wiki_id and not movie.get("directors"):
        @st.cache_data(ttl=3600, show_spinner=False)
        def wiki_details(qid):
            return movie_details("wiki:" + qid)
        movie = {**movie, **(wiki_details(wiki_id) or {})}
    if st.button("← Back to browsing"):
        stack = st.session_state.get("movie_stack", [])
        if stack:
            st.session_state.active_movie = stack.pop()
            st.session_state.movie_stack = stack
        else:
            st.session_state.show_movie = False
        st.rerun()
    left, right = st.columns([1, 3])
    with left:
        poster = movie.get("poster") or movie.get("poster_url")
        if poster:
            st.image(poster, use_container_width=True)
        if movie.get("poster_source"):
            st.link_button("Poster source ↗", movie["poster_source"])
    with right:
        st.title(movie.get("title", "Film"))
        st.caption(" · ".join(str(x) for x in [movie.get("year"), movie.get("film_type"), movie.get("runtime") and f"{movie['runtime']} min"] if x))
        st.write(movie.get("overview") or "Synopsis unavailable.")
        for label, key in [("Genres", "genres"), ("Director", "directors"), ("Cast", "actors"), ("Cinematography", "cinematographers"), ("Themes", "keywords")]:
            if movie.get(key):
                st.write(f"**{label}** · {', '.join(movie[key])}")
        mid = str(movie.get("id"))
        if mid in watchlist():
            if st.button("✓ Remove from watchlist"):
                del watchlist()[mid]
                st.rerun()
        elif st.button("+ Add to watchlist", type="primary"):
            watchlist()[mid] = movie
            st.rerun()
        from urllib.parse import quote
        st.link_button("Find on Letterboxd ↗", movie.get("letterboxd_url") or "https://letterboxd.com/search/" + quote(movie.get("title", "")) + "/")
    st.subheader("Similar films")
    with st.spinner("Finding similar films…"):
        recs = similar(movie)
        recs = [complete(r) for r in recs]
    if recs:
        render_grid(recs, "similar")
    else:
        st.info("No matching films in the current Letterboxd catalog.")
elif view == "watchlist":
    st.title("Your watchlist")
    saved = list(watchlist().values())
    if saved:
        render_grid(saved, "saved")
    else:
        st.info("Open a film and add it to your watchlist.")
elif view == "top":
    st.title("Letterboxd Top 500")
    count = st.session_state.get("top_count", 20)
    rows = featured_movies(500)
    render_grid([complete(m) for m in rows[:count]], "top")
    if count < len(rows) and st.button("Load more"):
        st.session_state.top_count = count + 20
        st.rerun()
else:
    hero()
    with st.form("search"):
        query = st.text_input("Search films", placeholder="Search by movie title")
        submitted = st.form_submit_button("Search", type="primary")
    if submitted:
        st.session_state.search_query = query.strip()
    query = st.session_state.get("search_query", "")
    if query:
        st.subheader(f"Results for {query}")
        with st.spinner("Searching films…"):
            matches = [complete(m) for m in search(query)]
            matches = [complete(m) for m in matches[:20]]
        if matches:
            render_grid(matches, "results")
        else:
            st.info("No films found. Try a different title.")
    else:
        st.subheader("Explore the Letterboxd Top 500")
        render_grid([complete(m) for m in featured_movies(12)], "featured")

st.caption("Film information from the available movie data providers. Letterboxd list snapshot.")

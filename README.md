# CineMatch

A film discovery app with a searchable catalog, poster grids, film pages, Letterboxd Top 500 recommendations, and a session watchlist.

## Run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

On macOS/Linux activate with `source .venv/bin/activate`.

No API key is required for the bundled catalog or IMDb suggestion lookup. An optional `TMDB_API_KEY` or `TMDB_READ_TOKEN` environment variable enables live TMDB search and richer credits. Without it, film details can use Wikidata where available. Network access is required to display remote poster images and search IMDb. IMDb suggestions are an undocumented public endpoint and may change or be unavailable.

## Discovery

Search results and recommendations appear as poster grids. Open a film to see details, find similar films, and save it to the session watchlist. The Top 500 page browses the Letterboxd snapshot. Offline matching uses genres and text tags. Live TMDB matching also uses keywords, directors, cast and cinematographers. Cinematographer overlap is a proxy for visual style.

## Sources

- [Letterboxd Top 500](https://letterboxd.com/official/list/letterboxds-top-500-films/) snapshot via [Sternpaul/letterboxd-lists](https://github.com/Sternpaul/letterboxd-lists).
- Bundled metadata from [The Movies Dataset](https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset), a historical TMDB-derived dataset. Poster availability can change.
- IMDb suggestions provide poster URLs. Wikidata provides optional film credits.
- This product uses the TMDB API when configured and is not endorsed or certified by TMDB.

## Tests

```bash
python -m unittest discover -s tests
```

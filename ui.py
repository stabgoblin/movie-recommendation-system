from html import escape
import streamlit as st


def inject_styles():
    st.markdown("""<style>
    .stApp {background:#10151c;color:#e8edf2}
    .block-container {max-width:1500px;padding-top:2rem}
    header[data-testid="stHeader"] {background:transparent;height:1.5rem}
    [data-testid="stToolbar"],footer {display:none}
    .cine-logo {margin-bottom:.6rem}
    .cine-nav {display:flex;align-items:center;gap:1.5rem;border-bottom:1px solid #303b45;
      padding:.8rem 0 1rem;margin-bottom:1.5rem;flex-wrap:wrap}
    .cine-logo {font-weight:850;letter-spacing:.12em;color:#67e1ad;font-size:1.18rem;margin-right:auto}
    .cine-nav a {color:#b9c7d3;text-decoration:none;font-size:.93rem;font-weight:600}
    .cine-nav a:hover,.cine-nav a.active {color:#67e1ad}
    .cine-hero {padding:clamp(1rem,2.5vw,2rem);margin:.5rem 0 1rem;border-radius:20px;
      background:radial-gradient(ellipse at 90% 15%,#346359 0%,transparent 45%),
      linear-gradient(120deg,#203744,#17222d);border:1px solid #384b54}
    .cine-kicker {font-size:.74rem;font-weight:800;letter-spacing:.2em;color:#67e1ad}
    .cine-hero h1 {font-size:clamp(2.2rem,5vw,4.3rem);letter-spacing:-.055em;
      line-height:1.08;margin:.65rem 0;color:#f7faf8}
    .cine-hero p {color:#b8cad4;font-size:1.12rem;margin:.8rem 0 0}
    .cine-card img {width:100%;aspect-ratio:2/3;object-fit:cover;border-radius:12px;
      border:1px solid #34434e;display:block;box-shadow:0 7px 22px #0005;transition:transform .2s}
    .cine-card img:hover {transform:translateY(-4px)}
    .cine-placeholder {aspect-ratio:2/3;border-radius:12px;background:linear-gradient(145deg,#30474b,#19232e);
      display:grid;place-items:center;color:#9bb3bd;font-size:2rem}
    .cine-title {font-weight:700;font-size:1.04rem;line-height:1.28;margin:.65rem 0 .25rem;color:#eef4f7}
    .cine-meta {font-size:.83rem;color:#a7bbc7;margin-bottom:.45rem}
    .cine-score {color:#f6c96e}
    div[data-testid="stRadio"] label:has(input) {border:1px solid #394b53;border-radius:20px;padding:.3rem .75rem}
    div[data-testid="stRadio"] label:has(input:checked) {background:#203d35;border-color:#67e1ad}
    .st-key-navbar {border-bottom:1px solid #34434e;padding-bottom:.7rem}
    .st-key-navbar div[data-testid="stHorizontalBlock"] {flex-direction:row!important;flex-wrap:nowrap!important;gap:.5rem!important}
    .st-key-navbar div[data-testid="stColumn"] {min-width:0!important;flex:1 1 0!important}
    .st-key-navbar button {font-size:.9rem!important;padding:.35rem .4rem!important}
    div[data-testid="stHorizontalBlock"]:has(.cine-card) {
      flex-direction:row!important;flex-wrap:nowrap!important;gap:1rem!important}
    div[data-testid="stHorizontalBlock"]:has(.cine-card) > div[data-testid="stColumn"] {
      flex:1 1 0!important;min-width:0!important;width:0!important}
    @media(max-width:800px) {
      div[data-testid="stHorizontalBlock"]:has(.cine-card) {flex-wrap:wrap!important}
      div[data-testid="stHorizontalBlock"]:has(.cine-card) > div[data-testid="stColumn"] {
        flex:0 0 calc((100% - 2rem)/3)!important;width:calc((100% - 2rem)/3)!important}
    }
    div.stButton>button {border:1px solid #42545c;border-radius:9px;color:#dcece6;background:#20332f}
    div.stButton>button:hover {border-color:#67e1ad;color:#67e1ad}
    @media(max-width:700px) {.cine-nav {gap:.8rem}.block-container {padding-top:1rem}}
    </style>""", unsafe_allow_html=True)


def navbar():
    current = st.session_state.get("view", "discover")
    with st.container(key="navbar"):
        st.markdown('<div class="cine-logo">◉ CINEMATCH</div>', unsafe_allow_html=True)
        for col, (key, label) in zip(st.columns(3), [("discover", "Discover"), ("top", "Letterboxd Top 500"), ("watchlist", "Watchlist")]):
            with col:
                if st.button(label, key="nav_" + key, type="primary" if current == key else "secondary", use_container_width=True):
                    st.session_state.view = key
                    st.session_state.show_movie = False
                    st.rerun()
    return current


def hero():
    st.markdown("""<div class="cine-hero"><div class="cine-kicker">THE FILM DISCOVERY CLUB</div>
    <h1>Find your next favorite film.</h1>
    <p>Search a movie you love. Explore the films it leads you to.</p></div>""", unsafe_allow_html=True)


def movie_grid(movies, key_prefix="rec"):
    selected = None
    for start in range(0, len(movies), 6):
        row = movies[start:start + 6]
        cols = st.columns(6)
        for i, (col, movie) in enumerate(zip(cols, row)):
            with col:
                title = escape(str(movie.get("title") or "Untitled"))
                poster = str(movie.get("poster_url") or movie.get("poster") or "")
                year = escape(str(movie.get("year") or ""))
                rating = escape(str(movie.get("rating") or ""))
                image = ('<img src="' + escape(poster, quote=True) + '" alt="' + title + ' poster">') if poster.startswith("https://") else '<div class="cine-placeholder">◉</div>'
                st.markdown(f'<div class="cine-card">{image}<div class="cine-title">{title}</div><div class="cine-meta">{year} &nbsp; <span class="cine-score">{("★ " + rating) if rating else ""}</span></div></div>', unsafe_allow_html=True)
                if movie.get("reason"):
                    st.caption(f"{movie['reason']} · Top 500 #{movie.get('letterboxd_rank', '—')}")
                if st.button("Explore", key=f"{key_prefix}_{start+i}"):
                    selected = movie
    return selected

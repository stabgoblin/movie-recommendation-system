import streamlit as st
import pickle
import pandas as pd
import requests

# Set page configuration with a premium dark theme feel
st.set_page_config(
    page_title="CineMatch | AI Movie Recommender",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Inject custom Google Font and custom CSS styles for glassmorphism
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap');

    /* Global styling */
    html, body, [class*="css"], .stApp {
        font-family: 'Outfit', sans-serif;
        background-color: #0d0e12;
        color: #f3f4f6;
    }
    
    /* Header styling */
    .header-container {
        text-align: center;
        padding: 2rem 0 3rem 0;
        background: linear-gradient(135deg, #1e1b4b 0%, #0f172a 100%);
        border-radius: 20px;
        margin-bottom: 2.5rem;
        border: 1px solid rgba(255, 255, 255, 0.05);
        box-shadow: 0 10px 30px rgba(0,0,0,0.5);
    }
    .main-title {
        font-size: 3.5rem;
        font-weight: 800;
        background: linear-gradient(to right, #a855f7, #6366f1, #3b82f6);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
        letter-spacing: -0.05em;
    }
    .main-title:hover {
        cursor: default;
    }
    .sub-title {
        font-size: 1.2rem;
        color: #94a3b8;
        font-weight: 300;
    }

    /* Selectbox styling */
    .stSelectbox label {
        color: #e2e8f0 !important;
        font-size: 1.1rem !important;
        font-weight: 600 !important;
        margin-bottom: 0.5rem !important;
    }
    div[data-baseweb="select"] {
        background-color: #1e293b !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 10px !important;
        color: white !important;
    }
    
    /* Global button styling */
    div.stButton > button {
        background: linear-gradient(135deg, #8b5cf6 0%, #6366f1 100%) !important;
        color: white !important;
        border: none !important;
        padding: 0.75rem 2.5rem !important;
        font-weight: 600 !important;
        font-size: 1.1rem !important;
        border-radius: 12px !important;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
        box-shadow: 0 4px 15px rgba(99, 102, 241, 0.4) !important;
        width: 100%;
    }
    div.stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 25px rgba(99, 102, 241, 0.6) !important;
        border-color: transparent !important;
    }
    div.stButton > button:active {
        transform: translateY(1px) !important;
    }

    /* Make the entire movie card clickable by overlaying an invisible button */
    div[data-testid="stColumn"]:has(.movie-card) {
        position: relative !important;
    }
    div[data-testid="stColumn"]:has(.movie-card) div[data-testid="stButton"] button {
        position: absolute !important;
        top: 0 !important;
        left: 0 !important;
        width: 100% !important;
        height: 100% !important;
        opacity: 0 !important;
        z-index: 10 !important;
        cursor: pointer !important;
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        padding: 0 !important;
        margin: 0 !important;
    }

    /* Movie card glassmorphism styling */
    .movie-card {
        background: rgba(30, 41, 59, 0.45);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 12px;
        text-align: center;
        transition: all 0.4s cubic-bezier(0.165, 0.84, 0.44, 1);
        box-shadow: 0 8px 30px rgba(0, 0, 0, 0.3);
        height: 100%;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .movie-card:hover {
        transform: translateY(-8px);
        border-color: rgba(139, 92, 246, 0.4);
        box-shadow: 0 15px 35px rgba(139, 92, 246, 0.25);
        background: rgba(30, 41, 59, 0.6);
        cursor: pointer;
    }
    .movie-poster-img {
        width: 100%;
        border-radius: 12px;
        aspect-ratio: 2/3;
        object-fit: cover;
        margin-bottom: 12px;
    }
    .movie-title-text {
        font-size: 1rem;
        font-weight: 600;
        color: #f8fafc;
        margin: 8px 0;
        display: -webkit-box;
        -webkit-line-clamp: 2;
        -webkit-box-orient: vertical;
        overflow: hidden;
        height: 2.4rem;
        line-height: 1.2rem;
    }
    .movie-rating {
        font-size: 0.9rem;
        font-weight: 600;
        color: #fbbf24;
        background: rgba(251, 191, 36, 0.12);
        padding: 4px 12px;
        border-radius: 20px;
        display: inline-flex;
        align-items: center;
        gap: 4px;
        margin-top: 8px;
        align-self: center;
        border: 1px solid rgba(251, 191, 36, 0.2);
    }
</style>
""", unsafe_allow_html=True)

# Fetch basic movie poster and rating from TMDB API for initial search
def fetch_movie_details(movie_id):
    try:
        url = "https://api.themoviedb.org/3/movie/{}?api_key=8265bd1679663a7ea12ac168da84d2e8&language=en-US".format(movie_id)
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            data = response.json()
            poster_path = data.get('poster_path')
            vote_average = data.get('vote_average')
            
            poster_url = "https://image.tmdb.org/t/p/w500" + poster_path if poster_path else "https://images.unsplash.com/photo-1594909122845-11baa439b7bf?q=80&w=500&auto=format&fit=crop"
            rating = f"{vote_average:.1f}" if vote_average is not None else "N/A"
            return poster_url, rating
    except Exception:
        pass
    return "https://images.unsplash.com/photo-1594909122845-11baa439b7bf?q=80&w=500&auto=format&fit=crop", "N/A"

# Fetch full info for the detailed modal window
def fetch_full_details(movie_id):
    try:
        url = "https://api.themoviedb.org/3/movie/{}?api_key=8265bd1679663a7ea12ac168da84d2e8&language=en-US".format(movie_id)
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            data = response.json()
            poster_path = data.get('poster_path')
            poster_url = "https://image.tmdb.org/t/p/w500" + poster_path if poster_path else "https://images.unsplash.com/photo-1594909122845-11baa439b7bf?q=80&w=500&auto=format&fit=crop"
            rating = f"{data.get('vote_average', 0.0):.1f}"
            genres = [g['name'] for g in data.get('genres', [])]
            runtime = data.get('runtime', 0)
            release_date = data.get('release_date', 'N/A')
            overview = data.get('overview', 'No overview available.')
            imdb_id = data.get('imdb_id')
            
            # Fetch providers
            providers_url = "https://api.themoviedb.org/3/movie/{}/watch/providers?api_key=8265bd1679663a7ea12ac168da84d2e8".format(movie_id)
            rp = requests.get(providers_url, timeout=5)
            providers = []
            if rp.status_code == 200:
                p_data = rp.json().get('results', {})
                # Get streaming platforms from standard regions
                for country in ['US', 'IN', 'GB', 'CA']:
                    country_data = p_data.get(country, {})
                    flatrate = country_data.get('flatrate', [])
                    if flatrate:
                        providers = [item['provider_name'] for item in flatrate]
                        break
            
            return {
                'poster_url': poster_url,
                'rating': rating,
                'genres': genres,
                'runtime': runtime,
                'release_date': release_date,
                'overview': overview,
                'imdb_id': imdb_id,
                'providers': providers
            }
    except Exception:
        pass
    
    return {
        'poster_url': "https://images.unsplash.com/photo-1594909122845-11baa439b7bf?q=80&w=500&auto=format&fit=crop",
        'rating': "N/A",
        'genres': [],
        'runtime': 0,
        'release_date': 'N/A',
        'overview': 'No overview available.',
        'imdb_id': None,
        'providers': []
    }

# Cache loaded data to prevent slow page reloads
@st.cache_resource
def load_data():
    movies_dict = pickle.load(open('movies_dict.pkl', 'rb'))
    similarity = pickle.load(open('similarity.pkl', 'rb'))
    movies = pd.DataFrame(movies_dict).reset_index(drop=True) # Reset index to align with similarity matrix perfectly
    return movies, similarity

movies, similarity = load_data()

# Hero Header
st.markdown("""
<div class="header-container">
    <div class="main-title">🎬 CineMatch AI</div>
    <div class="sub-title">Discover your next favorite movie powered by advanced content filtering</div>
</div>
""", unsafe_allow_html=True)

# Dialog Modal definition
@st.dialog("Movie Details", width="large")
def show_movie_info(movie_id, similarity_score, movie_title):
    with st.spinner('Loading movie information...'):
        details = fetch_full_details(movie_id)
        
        col1, col2 = st.columns([1, 2])
        with col1:
            st.image(details['poster_url'], use_container_width=True)
            
        with col2:
            st.subheader(movie_title)
            
            # Display Similarity Score Badge & Rating Badge
            st.markdown(f"""
            🎯 **Match Similarity**: `{similarity_score:.1f}%`  
            ⭐ **TMDB Rating**: `{details['rating']}/10`  
            📅 **Release Date**: `{details['release_date']}` | ⏱️ **Runtime**: `{details['runtime']} mins`
            """)
            
            if details['genres']:
                st.markdown(f"🏷️ **Genres**: {', '.join(details['genres'])}")
                
            st.markdown("### Overview")
            st.markdown(details['overview'])
            
            # Watch Providers
            st.markdown("### 📺 Where to Stream (US/Global)")
            if details['providers']:
                providers_str = ", ".join(details['providers'])
                st.markdown(f"Available on: **{providers_str}**")
            else:
                st.markdown("No active streaming subscription plans found. Check [JustWatch](https://www.justwatch.com) for rent/buy links.")
            
            # External IMDb / Letterboxd links
            st.markdown("### External Database Links")
            col_imdb, col_lb = st.columns(2)
            with col_imdb:
                if details['imdb_id']:
                    st.link_button("IMDb Profile 🔗", f"https://www.imdb.com/title/{details['imdb_id']}", use_container_width=True)
                else:
                    st.button("IMDb Profile (Not Found)", disabled=True, use_container_width=True)
            with col_lb:
                search_query = movie_title.replace(" ", "+")
                st.link_button("Letterboxd Search 🔗", f"https://letterboxd.com/search/{search_query}/", use_container_width=True)

def recommend(movie):
    # Retrieve the precise index matching the similarity matrix
    movie_index = movies[movies['title'] == movie].index[0]
    distances = similarity[movie_index]
    # Sort and pick top 10 recommendations (skipping the query movie itself at index 0)
    movies_list = sorted(list(enumerate(distances)), reverse=True, key=lambda x: x[1])[1:11]
    
    recommended_movies = []
    recommended_movies_posters = []
    recommended_movies_ratings = []
    recommended_movies_ids = []
    recommended_movies_similarities = []
    
    for i in movies_list:
        movie_variable = movies.iloc[i[0]].id
        recommended_movies.append(movies.iloc[i[0]].title)
        recommended_movies_ids.append(movie_variable)
        recommended_movies_similarities.append(i[1] * 100) # Convert to percentage
        
        poster_url, rating = fetch_movie_details(movie_variable)
        recommended_movies_posters.append(poster_url)
        recommended_movies_ratings.append(rating)
        
    return recommended_movies, recommended_movies_posters, recommended_movies_ratings, recommended_movies_ids, recommended_movies_similarities

# Initialize session state for recommendation persistence
if 'recommendations' not in st.session_state:
    st.session_state.recommendations = None

# Search UI layout
col_left, col_mid, col_right = st.columns([1, 4, 1])

with col_mid:
    selected_movie_name = st.selectbox(
        'Choose a movie you love:',
        movies['title'].values
    )
    
    recommend_button = st.button('Find Recommendations')

# Handle recommendation computation and state storage
if recommend_button:
    with st.spinner('Curating recommendations...'):
        rec_names, rec_posters, rec_ratings, rec_ids, rec_sims = recommend(selected_movie_name)
        st.session_state.recommendations = (rec_names, rec_posters, rec_ratings, rec_ids, rec_sims)

st.markdown("<br><br>", unsafe_allow_html=True)

# Render recommendations if they exist in session state
if st.session_state.recommendations is not None:
    rec_names, rec_posters, rec_ratings, rec_ids, rec_sims = st.session_state.recommendations
    
    # Display layout with gorgeous custom HTML cards in grid of 5 columns
    cols_per_row = 5
    num_recommendations = len(rec_names)
    
    for row_idx in range(0, num_recommendations, cols_per_row):
        cols = st.columns(cols_per_row)
        for col_idx in range(cols_per_row):
            idx = row_idx + col_idx
            if idx < num_recommendations:
                with cols[col_idx]:
                    # Styled card markup
                    card_html = f"""
                    <div class="movie-card">
                        <img class="movie-poster-img" src="{rec_posters[idx]}" alt="{rec_names[idx]}">
                        <div class="movie-title-text">{rec_names[idx]}</div>
                        <div class="movie-rating">⭐ {rec_ratings[idx]}</div>
                    </div>
                    """
                    st.markdown(card_html, unsafe_allow_html=True)
                    
                    # Transparent overlay button covering the card area
                    if st.button("", key=f"info_overlay_{idx}"):
                        show_movie_info(rec_ids[idx], rec_sims[idx], rec_names[idx])
        st.markdown("<br>", unsafe_allow_html=True)
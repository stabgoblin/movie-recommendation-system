# 🎬 CineMatch AI | Movie Recommendation System

CineMatch AI is a premium, content-based movie recommender web application built with Streamlit. It uses a Natural Language Processing (NLP) pipeline to recommend movies based on thematic similarity, visual styling, and genres.

Featuring a beautiful **dark glassmorphic user interface**, CineMatch AI loads metadata instantly (via Streamlit caching) and queries live movie resources in real time.

---

## ✨ Features

- **Content-Based Filtering**: Matches user queries against a dataset of 4,800+ movies using a custom `CountVectorizer` model and **Cosine Similarity**.
- **Instantaneous Load Times**: Implements Streamlit resource caching (`@st.cache_resource`) to keep the similarity matrix in memory, enabling instantaneous recommendation generation.
- **Modern Glassmorphic UI**: Powered by custom HSL gradients, custom Outfit typography, and responsive flex-cards with smooth hover-scale transitions.
- **Live Ratings & Metadata**: Automatically fetches the latest official movie ratings and poster designs dynamically from the **TMDb API**.
- **Interactive Modals**: Clicking on any movie card brings up a detail window displaying:
  - The precise **Similarity Match %** relative to your search.
  - Detailed metadata (overview, runtime, release date, and genres).
  - External links directly pointing to the movie's profiles on **IMDb** and **Letterboxd**.
  - **Live Streaming Channels**: Lists active streaming providers (e.g., Netflix, Hulu, Disney+) where the movie is currently available to watch.

---

## 🛠️ Installation & Setup

### Prerequisites
- **Python 3.10+** (Fully compatible up to **Python 3.14+**)

### 1. Clone the Repository
```bash
git clone https://github.com/stabgoblin/movie-recommendation-system.git
cd movie-recommendation-system
```

### 2. Set Up a Virtual Environment
**Windows (PowerShell/CMD):**
```powershell
python -m venv venv
.\venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Generate the Similarity Matrix
To run recommendations, you need the cosine similarity matrix file `similarity.pkl`. If it is missing from the directory, regenerate it using this quick command:
```bash
python -c "import pickle; import pandas as pd; from sklearn.feature_extraction.text import CountVectorizer; from sklearn.metrics.pairwise import cosine_similarity; m = pickle.load(open('movies_dict.pkl', 'rb')); df = pd.DataFrame(m); cv = CountVectorizer(max_features=5000, stop_words='english'); vec = cv.fit_transform(df['tags']).toarray(); sim = cosine_similarity(vec); pickle.dump(sim, open('similarity.pkl', 'wb')); print('Generated similarity.pkl successfully!')"
```
*(Note: `similarity.pkl` is excluded from Git to prevent exceeding GitHub's 100MB file limit).*

### 5. Launch the Application
```bash
streamlit run app.py
```

---

## 🧠 How it Works

1. **Tag Processing**: Movie metadata (cast, crew, keywords, genres, overview) is tokenized and stemmed to create a consolidated `tags` string for each movie.
2. **Text Vectorization**: A `CountVectorizer` translates these tag strings into 5,000-dimensional numerical vectors.
3. **Similarity Analysis**: The system computes the **Cosine Similarity** between these vectors, producing a $4806 \times 4806$ matrix that represents the similarity score between every pair of movies.
4. **Recommendation Retrieval**: When a movie is searched, the app retrieves its vector, sorts the similarity scores, and fetches the top 10 closest matches.

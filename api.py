from winreg import QueryValue

from fastapi import FastAPI,Query,HTTPException
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
from scipy.sparse import save_npz, load_npz
import joblib

app = FastAPI(title="Movie Recommendation API")

# Загружаем данные
movies = pd.read_csv("data/movies.csv")   # movieId,title,genres
ratings = pd.read_csv("data/ratings.csv") # userId,movieId,rating,timestamp
popularite = pd.read_csv("data/popularite.csv")
users_pivot = pd.read_parquet("data/users_pivot.parquet").astype("float32")
sparse_matrix = load_npz("data/user_movie_matrix.npz")

# ---- 1. Топ-10 фильмов (взвешенный рейтинг)
@app.get("/top10")
def get_top10(m_quantile: float = 0.9):
    v = popularite["count_rating"]
    R = popularite["avg_rating"]
    m = v.quantile(0.90)
    c = R.mean()
    popularite['w_score'] = ((v * R) + (m * c)) / (v + m)
    pop_sort = popularite.sort_values('w_score', ascending=False).head(10)
    return pop_sort["title_x"].tolist()

# ---- 2. Рекомендации по жанру
@app.get("/recommend/genre")
def recommend_by_genre(genre: str, top_n: int = 10):
    filtered = movies[movies["genres"].str.contains(genre, case=False, na=False)]
    return filtered.head(top_n).to_dict(orient="records")

# ---- 3. Content-based (по названию)
@app.get("/recommend/content_title")
def recommend_by_title(title: str, top_n: int = 10):
    users_vote_film = users_pivot[title]
    similar_with = users_pivot.corrwith(users_vote_film)
    similar_with = pd.DataFrame(similar_with, columns=['correlation']).drop(labels=title)
    print(similar_with)
    df = similar_with.sort_values('correlation', ascending=False).head(10)
    return df

# ---- 4. Collaborative Filtering (item-item)
@app.get("/recommend/collaborative")
def recommend_collaborative(
    movie_id: int = Query(..., description="ID фильма для поиска похожих"),
    top_n: int = Query(10, description="Сколько фильмов рекомендовать"),
):
    model_knn = joblib.load("model_knn.pkl")
    movieId_to_index = {m: i for i, m in enumerate(sparse_matrix.columns)}
    index_to_movieId = {i: m for i, m in enumerate(sparse_matrix.columns)}
    try:
        if movie_id not in movieId_to_index:
            return {"error": f"Фильм с id={movie_id} не найден (мало оценок или отсутствует)"}

        idx = movieId_to_index[movie_id]
        distances, indices = model_knn.kneighbors(
            sparse_matrix.T[idx], n_neighbors=top_n + 1
        )


        recommended_ids = [index_to_movieId[i] for i in indices.flatten()[1:]]
        result = movies[movies["movieId"].isin(recommended_ids)][["movieId", "title", "genres"]]

        return result.to_dict(orient="records")
    except Exception as e:
        return {"error": str(e)}

# ---- 5. Help
@app.get("/help")
def help_info():
    return {
        "/top10": "Топ-10 фильмов (взвешенный рейтинг)",
        "/recommend/genre?genre=Comedy": "10 фильмов по жанру",
        "/recommend/content_title?title=Toy Story": "10 похожих фильмов по названию/жанру",
        "/recommend/collab?movie_id=1": "10 фильмов по коллаборативной фильтрации",
    }

@app.get("/genres")
def get_genres():
    all_genres = set()
    for g in movies["genres"].dropna():
        for genre in g.split("|"):
            all_genres.add(genre)
    return sorted(list(all_genres))

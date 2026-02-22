import streamlit as st
import requests
import pandas as pd

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="🎬 Movie Recsys", layout="centered")
st.title("🎬 Movie Recommendation System")

choice = st.sidebar.radio(
    "Выберите режим:",
    ["Топ-10", "По жанру", "Content-based (по названию)", "Коллаборативная фильтрация", "Help"]
)

def show_movies(data):

    if isinstance(data, dict) and "error" in data:
        st.error(data["error"])
    elif isinstance(data, list) and len(data) > 0:
        df = pd.DataFrame(data)

        if "weighted" in df.columns:
            df = df.rename(columns={"weighted": "Рейтинг"})
            st.table(df[["title", "genres", "Рейтинг"]])
        else:
            st.table(df[["title", "genres"]])
    else:
        st.warning("Ничего не найдено.")

# --- Топ-10 фильмов
if choice == "Топ-10":
    resp = requests.get("http://127.0.0.1:8000/top10")
    movies = resp.json()  # тут уже список срок`

    st.subheader("🔥 Топ-10 фильмов")
    for i, title in enumerate(movies, start=1):
        st.write(f"{i}. {title}")

# --- Рекомендации по жанру
elif choice == "По жанру":
    st.subheader("Рекомендации по жанру")
    genres_resp = requests.get(f"{API_URL}/genres")
    if genres_resp.status_code == 200:
        genres = genres_resp.json()
        genre = st.selectbox("Выберите жанр:", genres)
        if st.button("Показать фильмы"):
            resp = requests.get(f"{API_URL}/recommend/genre", params={"genre": genre})
            show_movies(resp.json())
    else:
        st.error("Не удалось загрузить список жанров")

# --- Content-based (по названию)
elif choice == "Content-based (по названию)":
    st.subheader("Похожие фильмы по названию")

    movies_resp = requests.get(f"{API_URL}/top10")
    if movies_resp.status_code == 200:

        title = st.text_input("Введите название фильма:", "Toy Story")
        if st.button("Показать похожие"):
            resp = requests.get(f"{API_URL}/recommend/content_title", params={"title": title})
            show_movies(resp.json())
    else:
        st.error("Не удалось загрузить список фильмов")

# --- Коллаборативная фильтрация
elif choice == "Коллаборативная фильтрация":
    st.subheader("Рекомендации по коллаборативной фильтрации")
    movie_id = st.number_input("Введите movieId:", min_value=1, value=1)
    if st.button("Показать рекомендации"):
        resp = requests.get(f"{API_URL}/recommend/collab", params={"movie_id": movie_id})
        show_movies(resp.json())

# --- Help
elif choice == "Help":
    st.subheader("Справка по API")
    resp = requests.get(f"{API_URL}/help")
    st.json(resp.json())

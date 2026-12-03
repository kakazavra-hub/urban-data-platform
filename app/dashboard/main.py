import os
from datetime import datetime

import httpx
import pandas as pd
import plotly.express as px
import pydeck as pdk
import streamlit as st

API_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
CATEGORY_NAMES = {
    "hospital": "Больницы", "clinic": "Поликлиники", "school": "Школы",
    "university": "Университеты", "library": "Библиотеки", "park": "Парки",
    "police": "Отделения полиции", "fire_station": "Пожарные части",
    "bus_station": "Автовокзалы", "marketplace": "Рынки", "station": "Транспортные станции",
    "platform": "Транспортные платформы", "bus_stop": "Остановки транспорта",
}

st.set_page_config(page_title="Городская аналитическая платформа | Челябинск", page_icon="🏙️", layout="wide")
st.markdown("""
<style>
  .block-container {padding-top: 1.8rem; padding-bottom: 2rem;}
  [data-testid="stMetric"] {background: #f5f7fb; padding: 16px; border-radius: 12px;}
  .muted {color: #6b7280;}
</style>
""", unsafe_allow_html=True)


def api_get(path: str, params: dict | None = None):
    response = httpx.get(f"{API_URL}{path}", params=params, timeout=20)
    response.raise_for_status()
    return response.json()


def api_post(path: str, params: dict | None = None):
    response = httpx.post(f"{API_URL}{path}", params=params, timeout=120)
    response.raise_for_status()
    return response.json()


st.title("🏙️ Городская аналитическая платформа")
st.caption("Urban Data Platform · Челябинск")

with st.sidebar:
    st.header("Управление данными")
    st.write("Обновление данных из внешних источников")
    if st.button("↻ Запустить загрузку", use_container_width=True, type="primary"):
        with st.spinner("Получаем данные. Это может занять несколько минут..."):
            try:
                result = api_post("/api/v1/ingestion/run", {"source": "all"})
                st.success("Загрузка завершена")
                st.json(result)
                st.cache_data.clear()
            except httpx.HTTPError as exc:
                st.error(f"Не удалось обновить данные: {exc}")
    st.divider()
    st.caption("Источники: Open-Meteo и OpenStreetMap")
    st.caption(f"Последнее открытие: {datetime.now().astimezone():%d.%m.%Y %H:%M}")


@st.cache_data(ttl=60)
def load_data():
    summary = api_get("/api/v1/summary")
    weather = api_get("/api/v1/weather", {"days": 7})
    objects = api_get("/api/v1/objects", {"limit": 10000})
    runs = api_get("/api/v1/ingestion/runs", {"limit": 10})
    return summary, pd.DataFrame(weather), pd.DataFrame(objects), pd.DataFrame(runs)


try:
    summary, weather_df, objects_df, runs_df = load_data()
except (httpx.HTTPError, ValueError) as exc:
    st.error("Не удалось связаться с сервером данных. Убедитесь, что все сервисы запущены.")
    st.code(str(exc))
    st.stop()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Город", summary["city"])
m2.metric("Записей погоды", f"{summary['weather_records']:,}".replace(",", " "))
m3.metric("Городских объектов", f"{summary['city_objects']:,}".replace(",", " "))
temp = summary.get("latest_temperature_c")
m4.metric("Последнее значение температуры", f"{temp:.1f} °C" if temp is not None else "Нет данных")

st.divider()
left, right = st.columns([1.7, 1])
with left:
    st.subheader("Погодная динамика")
    if not weather_df.empty:
        weather_df["observed_at"] = pd.to_datetime(weather_df["observed_at"])
        fig = px.line(weather_df, x="observed_at", y="temperature_c", markers=False,
                      labels={"observed_at": "Дата и время", "temperature_c": "Температура, °C"},
                      title="Температура воздуха: история и прогноз")
        fig.update_layout(height=360, margin=dict(l=10, r=10, t=55, b=10), hovermode="x unified")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Погодных данных пока нет. Запустите загрузку в боковой панели.")
with right:
    st.subheader("Городская инфраструктура")
    category_data = pd.DataFrame(summary.get("objects_by_category", []))
    if not category_data.empty:
        category_data["category_ru"] = category_data["category"].map(CATEGORY_NAMES).fillna(category_data["category"])
        fig = px.pie(category_data, names="category_ru", values="count", hole=0.55,
                     title="Объекты по категориям")
        fig.update_layout(height=360, margin=dict(l=5, r=5, t=55, b=5), legend_title="Категория")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Данные об объектах пока не загружены.")

st.divider()
st.subheader("Карта городской инфраструктуры")
if not objects_df.empty:
    objects_df = objects_df.dropna(subset=["latitude", "longitude"])
    categories = sorted(objects_df["category"].dropna().unique().tolist())
    selected = st.multiselect("Категории объектов", categories, default=categories[:8],
                              format_func=lambda value: CATEGORY_NAMES.get(value, value))
    map_df = objects_df[objects_df["category"].isin(selected)].copy()
    if not map_df.empty:
        map_df["tooltip_name"] = map_df["name"].fillna("Без названия")
        map_df["category_ru"] = map_df["category"].map(CATEGORY_NAMES).fillna(map_df["category"])
        layer = pdk.Layer("ScatterplotLayer", data=map_df, get_position="[longitude, latitude]",
                          get_radius=65, get_fill_color=[30, 116, 190, 180], pickable=True, auto_highlight=True)
        view = pdk.ViewState(latitude=summary["city_latitude"], longitude=summary["city_longitude"], zoom=10, pitch=0)
        st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view,
                                 tooltip={"text": "{tooltip_name}\nКатегория: {category_ru}"}),
                       use_container_width=True)
    else:
        st.info("Для выбранных категорий объектов нет.")
else:
    st.info("Карта появится после первой загрузки объектов OpenStreetMap.")

with st.expander("Последние запуски загрузки"):
    if not runs_df.empty:
        runs_df["source"] = runs_df["source"].map({
            "open-meteo": "Погода (Open-Meteo)",
            "openstreetmap": "Инфраструктура (OpenStreetMap)",
        }).fillna(runs_df["source"])
        runs_df["status"] = runs_df["status"].map({
            "success": "Успешно", "failed": "Ошибка", "running": "Выполняется",
        }).fillna(runs_df["status"])
        display_runs = runs_df[["id", "source", "status", "records_received", "records_upserted", "started_at"]]
        display_runs.columns = ["№", "Источник", "Статус", "Получено записей", "Обработано записей", "Начало"]
        st.dataframe(display_runs, use_container_width=True, hide_index=True)
    else:
        st.write("Запусков пока нет.")

st.caption("Данные носят информационный характер. Покрытие OpenStreetMap зависит от полноты картографирования.")
st.caption("Данные карты: © OpenStreetMap contributors · Лицензия ODbL · https://www.openstreetmap.org/copyright")

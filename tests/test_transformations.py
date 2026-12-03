from app.ingestion.openstreetmap import transform_objects
from app.ingestion.weather import transform_weather


def test_transform_weather_creates_hourly_records():
    payload = {
        "hourly": {
            "time": ["2026-12-01T00:00", "2026-12-01T01:00"],
            "temperature_2m": [-8.2, -8.5],
            "apparent_temperature": [-12.0, -12.4],
            "precipitation": [0.0, 0.2],
            "wind_speed_10m": [9.0, 10.0],
            "relative_humidity_2m": [75, 77],
            "weather_code": [3, 3],
        }
    }
    rows = transform_weather(payload)
    assert len(rows) == 2
    assert rows[0]["temperature_c"] == -8.2
    assert rows[1]["precipitation_mm"] == 0.2
    assert rows[0]["city"] == "Челябинск"


def test_transform_weather_handles_missing_optional_values():
    rows = transform_weather({"hourly": {"time": ["2026-12-01T00:00"]}})
    assert len(rows) == 1
    assert rows[0]["temperature_c"] is None


def test_transform_objects_handles_nodes_and_ways():
    payload = {"elements": [
        {"type": "node", "id": 11, "lat": 55.1, "lon": 61.4,
         "tags": {"amenity": "school", "name": "Школа"}},
        {"type": "way", "id": 22, "center": {"lat": 55.2, "lon": 61.5},
         "tags": {"leisure": "park"}},
        {"type": "relation", "id": 33, "tags": {"amenity": "library"}},
    ]}
    rows = transform_objects(payload)
    assert len(rows) == 2
    assert rows[0]["category"] == "school"
    assert rows[1]["latitude"] == 55.2
    assert rows[1]["name"] is None


def test_transform_objects_maps_bus_stop_category():
    payload = {"elements": [{"type": "node", "id": 44, "lat": 55.1, "lon": 61.4,
                              "tags": {"highway": "bus_stop", "name": "Остановка"}}]}
    rows = transform_objects(payload)
    assert rows[0]["category"] == "bus_stop"


def test_transform_weather_rejects_empty_response():
    try:
        transform_weather({"hourly": {"time": []}})
    except ValueError as error:
        assert "пустой" in str(error)
    else:
        raise AssertionError("Expected ValueError for empty weather series")

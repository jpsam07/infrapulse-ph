SELECT
    region_key,
    hub_city,
    weather_date,
    EXTRACT(YEAR FROM weather_date)::INTEGER AS weather_year,
    precipitation_mm,
    rain_mm,
    temp_max_c,
    (precipitation_mm >= 50.0) AS is_heavy_rain_day
FROM {{ source('infrapulse_main', 'bronze_weather_daily') }}

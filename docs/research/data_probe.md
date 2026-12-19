# Acik Veri Kaynagi Erisim Testi (canli HTTP probe)

*Uretim zamani (UTC): 2026-12-19T16:09:36.076667+00:00*

| Kaynak | SKA | HTTP | Sure | Durum | Ornek |
|---|---|---|---|---|---|
| Open-Meteo Air Quality API (PM2.5 / PM10) | 11.6.2 | 200 | 0.87s | ERISILEBILIR | `{"latitude": 37.7, "longitude": 30.3, "generationtime_ms": 0.1233816146850586, "utc_offset_seconds": 10800, "timezone": "Europe/Istanbul", "` |
| Open-Meteo Historical Archive API (sicaklik, yagis) | 11.5 / 11.b | 200 | 0.41s | ERISILEBILIR | `{"latitude": 37.71529, "longitude": 30.320856, "generationtime_ms": 0.12814998626708984, "utc_offset_seconds": 10800, "timezone": "Europe/Is` |
| World Bank API — PM2.5 (EN.ATM.PM25.MC.M3), TUR | 11.6.2 | 502 | 0.39s | BASARISIZ (HTTP 502) | `` |
| World Bank API — kentsel nufus orani (SP.URB.TOTL.IN.ZS), TUR | 11.1 / 11.3 | 502 | 0.27s | BASARISIZ (HTTP 502) | `` |
| OpenStreetMap Overpass API — nokta sayimi (Burdur) | 11.2 / 11.7 | None | 40.01s | BASARISIZ (<urlopen error timed out>) | `` |
| TUIK Veri Portali ana sayfa erisimi | 11.6.1 / 11.1.1 | 200 | 0.4s | ERISILEBILIR | `<!doctype html> <html lang="tr">  <head>   <meta charset="UTF-8" />   <link rel="icon" type="image/x-icon" href="/favicon.ico" />   <meta na` |
| Copernicus CDS API (API anahtari gerekir — erisim testi) | 11.6.2 / 11.b | 202 | 0.73s | ERISILEBILIR | `{"message":"Welcome to the Climate Data Store API root endpoint","detail":"If you are using the standard cdsapi Python library, this is the ` |

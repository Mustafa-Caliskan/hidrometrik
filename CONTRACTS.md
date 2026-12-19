# YokKota — Shared Contracts (Single Source of Truth)

> **Kural:** Bu dosya 3 ajanın ortak sözleşmesidir. İlk 30 dakikada doldurulup kilitlenir.
> Değişiklik yapmadan önce `manage_claim(action="claim", path="CONTRACTS.md")` çağır, güncelledikten sonra `upsert_contract` ile canlı panoya da yansıt.

## 1. Mimari Kararlar (Locked Decisions)
- **Tema:** Yeşil Rota – Sürdürülebilir Gelecek İçin Kod
- **Frontend:** *(ör. Next.js / Vite React, port 3000)*
- **Backend:** *(ör. FastAPI, port 8000)*
- **Veritabanı:** *(ör. SQLite WAL)*
- **AI / Veri Katmanı:** *(ör. Python modülü / API)*

## 2. Ortam Değişkenleri (`.env`)
```env
API_BASE_URL=http://localhost:8000
```

## 3. API Endpoint Sözleşmeleri

### `GET /api/health`
```json
{ "status": "ok" }
```

### `POST /api/v1/example`
- **Request:**
```json
{
  "input": "string"
}
```
- **Response (`200 OK`):**
```json
{
  "result": "string",
  "score": 0.95
}
```

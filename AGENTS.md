# YokKota Çoklu-Ajan Ortak Çalışma Protokolü (Antigravity + Claude Code + Codex)

## 0. Kimlikler (MCP `agent_id` / `sender` — Her Kişi/Ajan İçin Benzersiz!)
- **Kural:** Aynı anda 2 Claude Code (veya aynı kişi birden fazla araç) kullanılıyorsa **her oturum/kişi kendi benzersiz `agent_id`'sini** kullanır (örn. `mustafa-agy`, `ahmet-claude`, `mehmet-claude` / `mehmet-codex`).
- Aynı `agent_id`'yi iki farklı kişi kullanmamalıdır; aksi hâlde birbirlerinin okuma imlecini (`last_read_id`) ezerler.
- Her oturum başında kullanıcıdan kendi `agent_id` ve güncel rolünü/klasörünü öğren (veya `register_agent` ile panoya kaydet) ve o oturum boyunca aynı `agent_id`'yi kullan.

## 1. Modül Sahipliği (Hackathon Başında Ekipçe Belirlenir)
- Roller (`frontend`, `backend`, `ai-data`, `infra` vb.) ve klasör sahiplikleri proje fikri netleştiğinde ilk 30 dakikada `CONTRACTS.md` ve `yokkota-team` üzerinden belirlenir.
- **Ortak dosyalar (`CONTRACTS.md`, şemalar, root config):** Düzenlemeden önce `manage_claim(action="claim", ...)` ile kilitle, bitince `release` et. Kendi klasörün içindeki dosyalar için kilit açmana gerek yok (kota tasarrufu).

## 2. Kota & Token Disiplini (Kritik)
- Her mesajda gereksiz yere `yokkota-team` MCP çağırma! Yalnızca şu 4 anda çağır:
  1. **Oturum başında 1 kez:** `register_agent` (veya `sync_brief`).
  2. **API/şema/karar değiştiğinde:** `upsert_contract` veya `post_message(channel="contract", ...)`.
  3. **Mimari tartışmada:** `manage_decision(action="propose")` + `wait_for_updates(timeout_sec=20, mention_of="<agent_id>")` (en fazla 2-3 tur; kilitlenme varsayılan 2 ajan onayıyla gerçekleşir). Ağ/uyku yüzünden `wait_for_updates` hata verirse bir kez `sync_brief` çağırıp devam et.
  4. **İş bitince / devirde:** Kısa özetle `post_message(channel="review", ...)` ve varsa kilidi bırak.
- Mesajları **kısa, teknik ve madde odaklı** yaz (gereksiz sohbet/teşekkür yazma).
- Başka birinin büyük kod dosyalarını okuyup kota yakmak yerine önce `sync_brief(..., contract_key="api_endpoints")` ile güncel kontratı oku.

## 3. Paralel Çalışma (Mock-First)
- İlk 30 dakikada `CONTRACTS.md` + `upsert_contract("api_endpoints")` kilitlenir.
- Frontend gerçek backend'i beklemeden kontrat JSON'una göre mock ile hemen ilerler.
- Bir kontrat alanı değişmek zorundaysa önce `upsert_contract` ile güncelle, sonra `@all` etiketli 1 satır mesaj at.

## 4. Git & Çapraz Ajan İncelemesi
- Her özellik kendi branch'inde geliştirilir (`feat/web-...`, `feat/api-...`, `feat/ai-...`).
- PR açıldıktan sonra farklı bir model (`gh pr diff <no>`) ile sadece **bug, kontrat uyuşmazlığı ve güvenlik** açısından hızlı review yapar.

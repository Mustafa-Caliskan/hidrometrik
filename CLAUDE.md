@AGENTS.md

## Claude Code Ek Kuralları (Pro Kota Koruması)
- **Benzersiz `agent_id`:** Birden fazla Claude Code çalıştığı için oturum başında kendi benzersiz `agent_id`'ni kullan (ör. `<isim>-claude` veya `claude-1` / `claude-2`); `register_agent` sırasında `role` alanını hackathon anında aldığın göreve göre yaz.
- Büyük klasör okumalarını engellemek için `.claude/settings.json` deny kuralları (`Read(./node_modules/**)` vb.) otomatik kurulur; `.claudeignore` yalnızca yardımcı dokümandır.
- Uzun test/build çıktılarını ham olarak yorumlama; mümkünse `rtk` (Rust Token Killer) veya `--tb=short -q` kullan.
- Bir özellik tamamlanıp commit/PR atıldığında ve `handoff` mesajı `yokkota-team`'e bırakıldığında yeni göreve temiz bağlamla (`/clear`) geç.
- Büyük dosya aramalarında `node_modules`, `.venv`, `dist` ve büyük veri dosyalarını tarama (`.claude/settings.json` deny kuralları bunu engeller).

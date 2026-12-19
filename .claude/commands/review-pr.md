PR Numarası / Branch: $ARGUMENTS

Başka bir ajanın açtığı değişikliği çapraz model gözüyle hızlıca denetle:
1. `gh pr diff $ARGUMENTS` çalıştır (çok büyükse önce `gh pr diff $ARGUMENTS --stat` bakıp kritik dosyaları oku).
2. Sadece şu 3 şeye odaklan (stil/kozmetik yorumu yapma):
   - `CONTRACTS.md` / paylaşımlı API şemasıyla uyuşmazlık var mı?
   - Çalışma zamanı hatası, edge-case bug veya güvenlik açığı var mı?
   - Başka modülü kıracak değişiklik var mı?
3. Kısa sonucu `post_message(channel="review", thread_id="PR-$ARGUMENTS")` ile panoya yaz ve istersen `gh pr review` bırak.

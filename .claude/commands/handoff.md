Mevcut görevimi bitirdim. Minimum token harcayarak temiz bir devir (handoff) yap:

1. `git status -s` ve `git diff --stat` ile ne değiştirdiğimi kısaca kontrol et.
2. Üzerimde aktif dosya kilidi varsa `manage_claim(action="release", ...)` ile bırak.
3. API/şema değişikliği yaptıysam `upsert_contract` ile güncelle.
4. `post_message(channel="review", mentions=["all"])` ile en fazla 4 satırlık teknik özet bırak: ne bitti, hangi branch/PR açıldı, diğer ekip arkadaşlarının bilmesi gereken nokta ne?
5. Bana "Devir tamamlandı, istersen `/clear` ile temiz bağlama geçebilirsin" bilgisini ver.

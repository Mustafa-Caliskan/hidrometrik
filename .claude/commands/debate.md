Konu: $ARGUMENTS

1. Önce `sync_brief(channel="debate")` ile açık bir tartışma var mı kontrol et.
2. Eğer bu konuda açık bir karar yoksa `manage_decision(action="propose", title=..., proposal=...)` ile kısa, net teknik öneri aç (en fazla 4 cümle, artı/eksi belirt; kilitlenmek için varsayılan olarak 2 farklı ajan onayı gerekir).
3. Eğer açık karar zaten varsa, öneriyi teknik açıdan değerlendir ve `post_message(channel="debate", thread_id="D<id>", mentions=["all"])` ile kısa itiraz/ekleme yaz.
4. Ardından 1 kez `wait_for_updates(channel="debate", mention_of="<agent_id>", timeout_sec=20)` çağırarak diğer ajanların yanıtını bekle. Wi-Fi/uyku nedeniyle bağlantı hatası alırsan tekrar bekleme açmadan `sync_brief` ile devam et.
5. Yanıt gelirse bana özetle; konsensüs oluştuysa `manage_decision(action="approve", decision_id=..., resolution=...)` ile oy ver/kilitle.

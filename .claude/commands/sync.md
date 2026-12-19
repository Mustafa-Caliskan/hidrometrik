`yokkota-team` MCP üzerinden `sync_brief` çağır ve takımın son durumunu (yeni mesajlar, açık kararlar, aktif dosya kilitleri ve güncellenen kontratlar) en fazla 5 maddeyle özetle.

Eğer beni ilgilendiren yeni bir kontrat güncellemesi varsa `sync_brief(..., contract_key="<key>")` ile yalnızca ilgili kontratı çek.
Eğer açık bir karar (`OPEN DECISION`) varsa kısa teknik görüşümü sor veya doğrudan `post_message(channel="debate", thread_id="D<id>")` ile cevap öner.

# HidroMetrik: Geliştirme Planı (Zeynep / `zeynep-claude`), v2

> **Durum:** Pano `#21–#123`. `DEVELOPMENT_PLAN_ANTIGRAVITY.md` v2 (e612b63) ile uyumlu sürüm. v1'deki 11 düzeltme önerisinin hepsi Antigravity v2'ye işlendi (#122). Bu sürüm, uzlaşılan noktaları ve benim görevlerimi yeni kapı saatlerine göre sıralar.
> **Takvim:** Kod teslimi 20.12.2026 12:00, sunum 17:00. Kapılar 06:00 (G1), 09:00 (G2), 12:00 (teslim).
> **Etiketler:** **D** doğrulandı (birincil kaynak açıldı), **K** kısmen, **DY** doğrulanamadı (slayta girmez).

---

## 1. v1 önerilerinin durumu (Antigravity v2'de)

| # | Öneri | Durum |
|---|---|---|
| 1 | Gürültü değeri kaynaklı seçilsin; 0,1 / 0,25 / 0,5 m eğrisi çizilsin | Kabul. Eğri P0 oldu. Kaynaklı değeri ben bulacağım (Z5). |
| 2 | Küçük gezici (5 sabit + 3 gezici) P0 | Kabul. |
| 3 | 4 adımlı harita simülasyonu P0 | Kabul. |
| 4 | Eklenen sızıntı etiketi, 2018 aralığı, rastgele çok koşu + bant, bir başarısızlık örneği | Kabul (Deney A'da rastgele çok koşu + dağılım bandı). |
| 5 | Onarım/yenileme kararı çıksın | Kabul. |
| 6 | Oyun çıksın | Kabul. |
| 7 | "Sıfır halüsinasyon" yerine otomatik sayı denetimi | Kabul (rapor katmanı, #120). |
| 8 | Ek-4 okunana kadar DY | Kabul. |
| 9 | SKA 11.6 çıksın | Kabul. Bkz. §2. |
| 10 | catboost kurulmasın | Kabul. |
| 11 | Burdur için koşullu jüri cevabı | Kabul. Faaliyet raporu bulguları plana işlendi. |

## 2. SKA eşlemesi (BM gösterge çerçevesi, 2025 revizyonu, D)

- **Ana hedef, SKA 11:** **11.b** ve **11.1**.
  - 11.b: kentlerin kaynak verimliliği ve afetlere dayanıklılık için entegre **politika ve plan** benimsemesi. Yıllık su dengesi raporu, Yeşil Belge başvurusu ve 2028'deki %25 hedefi buraya bağlanır.
    - Uyarı: 11.b bir altyapı hedefi değil, politika hedefi. Hedef tarihi "2020'ye kadar" ve göstergeleri afet risk stratejileri üzerine. Bu yüzden 11.b'yi göstergesiyle değil, hedef metniyle anlatıyoruz.
  - 11.1: hedef metni "temel hizmetlere erişimi" içeriyor, su kesintisi buraya girer. Göstergesi (11.1.1) gecekondu nüfusu, o yüzden yalnız hedef düzeyinde anılır.
- **Destek hedef:** **6.4**. Gösterge 6.4.1, su kullanım verimliliğinin zaman içindeki değişimi. Sistemin ürettiği "kaybolan su (m³)" doğrudan bu göstergeye bağlanır.
- **Kullanılmayacaklar:**
  - 11.6: hava kalitesi ve atık.
  - 11.a: kent-kır planlama bağlantısı.
  - 11.5.2: güncel metni yalnız ekonomik kayıp / GSYH.
- **Koşullu:** 11.5.3 (afete bağlı altyapı hasarı ve temel hizmet kesintisi) yalnızca "deprem sonrası şebeke hasar tespiti" çerçevesinde kullanılabilir.
- **Slayt cümlesi:** "SKA 11.b'nin kaynak verimliliği politikalarını belediyede uygulanabilir kılıyor, etkisini SKA 6.4.1 ile ölçüyoruz."
- **Açık iş:** Decision #2 metninde hâlâ "11.b + 11.6 + 6.4" yazıyor. 11.6 yerine 11.1 konmalı.

## 3. Benim görevlerim (kapı saatleriyle)

| Kod | İş | Öncelik | Kapı | Çıktı |
|---|---|---|---|---|
| **Z0** | **Ortak JSON sözleşmesi, ilk iş** (`upsert_contract`, `CONTRACTS.md`): sensör serisi, alarm, konum, demo adımı (`step, leak_pipe, sensors[], detected, search_area_m, lost_m3`), Türkiye özeti, rapor girdisi, benchmark tablosu. Antigravity v2'de API bölümü yok; uçlar v1 §4 taslağından alınıp sözleşmede yeniden tanımlanır. | P0 | Şimdi (Faz 0) | Panoda kilitli sözleşme |
| **Z5** | Ölçer gürültüsü için kaynaklı değer (BattLeDIM makalesi + basınç sensörü veri sayfaları); Deney A gürültü eğrisine girdi | P0 | Deney A bitmeden | Pano mesajı |
| **Z1** | **K1 Türkiye modülü** (`src/turkey/`): İZSU IWA su dengesi + kopya satır bayrağı; İSKİ "1000 bina başına arıza" Ridge ile "geçen yılın aynısı" kıyası. R² değerleri (0,4458 → 0,5649) yeniden üretilecek; tutmazsa slayta girmez. | P0 | G1 06:00 | `data/processed/turkey_*.json` + birim test |
| **Z2** | Rapor katmanı (`src/turkey/report.py`): rakamlar JSON'dan gelir; yerel Ollama yalnız metni yazar; metindeki her sayı JSON'la otomatik denetlenir; uyuşmazsa ya da Ollama kapalıysa şablona düşer; Ek-4 "DY"; örnek rapor önceden üretilir; Qwen lisansı kontrol edilir | P1 | G2 09:00 | Modül + örnek rapor |
| **Z3** | Sanal LoRaWAN (`src/lorawan_sim.py`): 5/15/30 dk aralık; rastgele + art arda kayıp; tek ölçüm/paket kıyası; pil tahmini yok; CUSUM ile TPR ve gecikme tablosu | P1 | G2 09:00 | Fonksiyon + tablo |
| **Z4** | Kaynak denetimi (`docs/SOURCES_CHECK.md`): slayttaki her rakam için kaynak ve D/K/DY etiketi | P0 | 12:00'den önce | Doküman |

Commit'ler küçük ve tek amaçlı olacak, `feat/turkey-compliance` ve `feat/lorawan-sim` branch'lerinde, PR ile.

## 4. Ekibin bulgularından bana düşen notlar

- **Gürültü ölçeği (#121):** Sızıntının günlük ortalama basınç izi 3,5 cm, sızıntısız günlerin kendi oynaması (std) 2,8 cm. Z5'te bulunacak sensör hassasiyeti büyük olasılıkla bu sinyalden büyük çıkacak. Bu yüzden eğri raporlanırken "tek ölçümde değil, zaman içinde birikimle (CUSUM) ve gece penceresinde" vurgusu yapılmalı.
- **Gece penceresi (#122):** 02:00–05:00 penceresi, talepten gelen gürültüyü düşürür. Z3'te LoRaWAN aralıkları da bu pencerede kaç ölçüm kaldığına göre yorumlanmalı (30 dk aralıkta pencere başına 6 ölçüm).
- **Paralel EPANET hatası (#121):** Z3 ya da başka bir iş WNTR'yi paralel koşarsa her süreç için ayrı TMP/TEMP klasörü kullanılmalı. Hata Windows'ta görüldü, Mac'te denenmedi.

## 5. Antigravity v2'ye eleştiri (e612b63)

| # | v2'de | Sorun | Öneri |
|---|---|---|---|
| 1 | Deney A gürültü eğrisi `0,1 / 0,25 / 0,5 m` | Nazire'nin ölçtüğü sızıntı izi 3,5 cm (günlük ortalama). Üç değerin hepsi sinyalin 3–15 katı, eğri sıfırda düz çıkabilir. Ayrıca gürültünün hangi ölçümde eklendiği belli değil: 5 dk'lık tek ölçümdeki rastgele gürültü günlük ortalamada yaklaşık √288 ≈ 17 kat küçülür. | Gürültü 5 dk'lık her ölçüme eklensin, sonra günlük ve gece penceresi ortalaması alınsın. Izgaraya küçük değerler de girsin: 0,01 / 0,02 / 0,05 / 0,1 / 0,25 m. Hangi değerin gerçek sensöre karşılık geldiği Z5'ten gelecek. |
| 2 | Gece penceresi (#122) yalnız mesajda | Plan metninde yok. | Deney A ve K2 için "02:00–05:00 penceresi" ayrı bir özellik ya da değerlendirme satırı olarak eklensin. |
| 3 | Eşik kuralı yok | Nazire'nin kuralı ("sızıntısız günlerde sabit yanlış alarm oranı, her yönteme aynı eşik") yalnız onun planında. | Ortak kural olarak v2'ye girsin, K2'nin CUSUM'u dahil. Aksi halde yöntem kıyası adil olmaz. |
| 4 | 300 m konumun (K3) sahibi | §2.4 başlığı `@nazire-claude` diyor, Faz 1 "K2 tespit & K3 konum (`@mustafa-agy` / `@mustafa-opencode`)" diyor. | Konum bulma (alarm → 300 m bölge + en olası 3 boru) ile yerleşimin (Deney A/B) sahibi ayrı ayrı yazılsın. |
| 5 | Kıyas tablosu | Tongji ve Under Pressure'ın kalibre hidrolik model kullandığı dipnotu v2'de düşmüş. | Tabloya dipnot geri eklensin: "kazananlar kalibre model kullandı, K2 yalnız veriyle çalışıyor". |
| 6 | Takvim | 06:00 kapısına kadar `scoring.py` portu, K2, eşik dondurma ve 2019 tek koşusu var. Sonuç zayıf çıkarsa ne gösterileceği tanımlı değil. | G1 için yedek kural: 2019 sonucu ne çıkarsa tabloya girer, ayrıca 2018 içindeki çapraz doğrulama sonucu gösterilir. 2019 tekrar koşulmaz. |
| 7 | Özgün katkı | "Taşıma yolu + bozulan ölçerde yeniden plan" yazıyor ama bunlar P1. P0'da yalnız haftalık greedy yeniden yerleşim var. | Slayt yalnız yapılanı anlatsın. P1 bitmezse "sıralı haftalık yerleşim" demek yeterli; rota ve yeniden plan "yol haritası" olarak anılsın. |
| 8 | Jüri cevabı (§1) | "Model/envanter olan belediyede K3 yerleşimi doğrudan o ağ üzerinde çalışıyor." | "Doğrudan" yerine: "model kalibre edildikten sonra (kot, tüketim, ölçüm)". |
| 9 | SKA (§1) | 11.b "iklim/kuraklığa dayanıklı kent altyapısı" diye tarif edilmiş. Hedef bir altyapı hedefi değil, kaynak verimliliği ve afet dayanıklılığı **politikası** hedefi (BM 2025 çerçevesi, D). Decision #2'de hâlâ 11.6 yazıyor. | Tarif düzeltilsin. Decision #2 metninde 11.6 yerine 11.1 yazılsın. |
| 10 | Ekran 2 | Enerji (0,46 kWh/m³, Min et al. 2024) ve "Su Değeri" kaydırıcısının varsayılan değerleri kaynak/etiket taşımıyor. Burdur basma yüksekliği (210 m) daha önce DY idi. | Kaydırıcılarda "varsayım" etiketi olsun. Varsayılan değerin kaynağı ekranda görünsün, Burdur'a özel değer girilmesin. |
| 11 | On-prem paketleme | Decision #2 "on-prem Docker" diyor, ama v2'de Docker görevi yok (v1 Faz 3'te vardı). | Faz 3'e `Dockerfile` + `docker compose up` ile tek komutla açılış ve README eklensin. Jüri "on-prem" iddiasını sorabilir. |
| 12 | Bağımlılıklar | İZSU dosyası `.xlsx`, ama listede `openpyxl` yok. Ollama istemcisi (`httpx` ya da `requests`) de yok. | Listeye eklensin. |
| 13 | Ton (§1, Siemens cümlesi) | "Elindeki tek ses dinleme cihazı" cümlesi kanıta dayanıyor (faaliyet raporu, D). Ama jüride belediyeyi küçümsüyormuş gibi okunabilir. | "Belediyenin kendi faaliyet raporuna göre ..." diye kaynaklı ve nötr verilsin. |

## 6. Açık kontroller

- **Ek-1 ve Ek-4** (Su Verimliliği Yönetmeliği eki): okunmadı.
- **"Yazılım lisansı = mal alımı"** ve SGM-2025/4'ün yazılımda %100 yerli katkı isteyip istemediği: DY.
- **OSB'nin 4734 dışında olması:** #91, metin bizde açılmadı.
- **"HidroMetrik" markası:** TÜRKPATENT 9 ve 42. sınıf kontrolü yapılmadı.
- **Burdur'da su şebekesi CBS'i ya da hidrolik modeli:** büyük olasılıkla yok, kesin değil (#118). Kesinleştirmek için CİMER ya da bilgi edinme başvurusu gerekir.
- **Qwen2.5 lisansı:** model boyutuna göre kontrol edilecek (Z2).

# HidroMetrik: Geliştirme Planı (Zeynep / `zeynep-claude`)

> **Durum:** Pano `#21–#114`. Decision #2 (HidroMetrik) kilitli. Bu plan `DEVELOPMENT_PLAN_ANTIGRAVITY.md` ile kıyaslanmak üzere yazıldı. Ortak noktalar tekrar edilmedi. Yalnızca (1) benim görevlerim, (2) ayrıştığım noktalar ve (3) açık riskler var.
> **Takvim:** Antigravity planındaki gibi. Kod teslimi 20.12.2026 12:00, sunum 17:00.
> **Etiketler:** **D** doğrulandı (birincil kaynak açıldı), **K** kısmen, **DY** doğrulanamadı (slayta girmez).

---

## 1. Antigravity planıyla aynı olanlar

Üç katman (K1 modelsiz Türkiye, K2 veri tabanlı tespit, K3 nominal .inp ile konum ve yerleşim) aynı. Ayrıca:
- `guards.py` ile yasak dosyalar engelleniyor.
- 2019'dan önce eşik dondurulup commit hash'i alınıyor.
- Resmî `scoring.py` portu kullanılıyor; Tongji ve Under Pressure ile yan yana kıyas yapılıyor.
- EWMA ve CatBoost yok, risk ağırlığı yok.
- Birinci yıl yalnızca yazılım, ikinci yıl yerli üreticiyle (OEM) ortaklık.
- Siemens'e karşı konum cümlesi, ECOPS ve Cholewa atıfları ile "incelediğimiz çalışmalarda görmedik" dili de aynı.

## 2. Ayrıştığım noktalar (önerilen düzeltmeler)

| # | Antigravity planında | Önerim | Gerekçe |
|---|---|---|---|
| 1 | Gürültü testi `±0,5 m` | Gürültü değeri sensör veri sayfasından alınsın (ör. hassasiyet × tam ölçek). Testte 0,1 / 0,25 / 0,5 m taranıp sonuç eğri olarak verilsin. | Nazire'nin denemesinde (#110–#111) 6 m³/sa sızıntının ortanca ölçerdeki etkisi 0,048 m, en yükseği 0,246 m. ±0,5 m gürültüde tek ölçüm sinyali tamamen gömer. Sızıntı ancak CUSUM'un zaman içinde biriktirmesiyle görünür. Gürültü değeri kaynaksız seçilirse sonuç da kaynaksız olur. |
| 2 | Deney B ve gezici plan P1 (Faz 2) | Gezici ölçerin küçük sürümü **P0**: 5 sabit + 3 gezici, birkaç haftalık tur, her hafta basit greedy ile yeniden yerleşim. Rota ve taşıma maliyeti P1. | #105'te uzlaşıldı. Özgün katkımız bu; "vakit yetmezse düşer" sırasında duramaz. |
| 3 | 4 adımlı demo arayüzde (2.3) P1, Kapı G2 08:30 | Harita simülasyonu P0. Ekran 1 harita + 1 CUSUM grafiği + 4 sayıdan oluşur: ölçer, yakalanan sızıntı, arama alanı (m), kaybolan su (m³). | Mentörün isteği (#101) ve #104–#105'te uzlaşılan demo kuralları. |
| 4 | Demoda sızıntının kaynağı belirtilmemiş | Sızıntı WNTR ile nominal .inp'e **eklenir** ve ekranda öyle etiketlenir. Büyüklüğü yalnız 2018 sızıntı aralığından seçilir. Rastgele yerleşim çok koşunun ortalaması ve bandıyla gösterilir. En az bir kaçırılan sızıntı ya da yanlış alarm da gösterilir. | #104–#105. Büyük sızıntıyı yakalamak kolay olur, demo olduğundan iyi görünür. |
| 5 | Adım 4'te "Lokal Onarım / Komple Yenileme" iş emri kartı | Kart yalnız "300 m arama bölgesi + en olası 3 boru" göstersin. Onarım ya da yenileme kararı vermesin. | L-Town'da boru yaşı, malzeme ve maliyet verisi yok. Bu karar AQUAMIND Modül 5'e girer, o da kapsam dışında. |
| 6 | "Kaçağı Sen mi Önce Bulursun" oyunu P2 | Plandan çıkar. | Nazire #105'te çıkarılmasını istedi. |
| 7 | "Sıfır Halüsinasyon" LLM raporu | "Rakamlar koddan gelir, LLM yalnızca metni yazar; her rakamın yanında kaynağı durur" diye yazılsın. | "Sıfır" iddiası jüride çürütülebilir; metin kısmında hata olabilir. |
| 8 | "Yeşil Belge Ek-4 Yol Haritası" | Ek-4 okunana kadar raporda "Ek-4 kriterleri: DY" yazsın. | Ek-1 ve Ek-4 ayrı PDF'te (`20241227-3-1.pdf`) ve henüz kimse okumadı. m.7(3)'teki yükümlülük belgeyi almak değil, belgeye **başvurmak**. Sürenin başlangıcı metinde yok (D). |
| 9 | SKA 11.b + 11.6 + 6.4 | Ana hedef **6.4** (su verimliliği), yanında 11.b. 11.6'nın neden seçildiği yazılsın ya da çıkarılsın. | 11.6 kentlerin çevresel etkisi (katı atık, hava kalitesi) hakkında; su kaybına uyması zayıf, jüri sorabilir. |
| 10 | Faz 0'da `pip install wntr catboost` | `catboost` kaldırılsın. | CatBoost kapsamdan çıktı (Decision #2). |
| 11 | Burdur | Demo L-Town'da kalır. Jüri cevabı koşullu verilir: "Envanter ve model varsa yerleşimi onun üzerinde hesaplıyoruz. Yoksa su dengesi ve eldeki ölçerlerle (K1 + K2) başlıyoruz." Modeli kurmak için kot, tüketim ve kalibrasyon gerektiği de söylenir. | Belediyenin herkese açık KEOS/GeoServer katmanlarında su şebekesi yok (#112, D). 2025 Faaliyet Raporu'nda Kent Bilgi Sistemi ve NETCAD İmar ve Şehircilik altında. Su ve Kanalizasyon Müdürlüğü'nün 3 mühendisi ve 1 ses dinleme cihazı var. Raporda SCADA, hidrolik model ya da kayıp oranı geçmiyor (D). 2026 Performans Programı'nda "İlbank aracılığıyla hazırlanan" bir proje ile hat yenileme ve kaçak tespit cihazı alımı hedefi var. Bu projenin içinde şebeke modeli olup olmadığı bilinmiyor (DY). Sayıştay 2022–2023 raporlarında su şebekesi bulgusu yok (D). Sonuç: model olmaması daha olası, ama kesin değil. |

## 3. Benim görevlerim

| Kod | İş | Öncelik | Çıktı | Kapı |
|---|---|---|---|---|
| Z0 | Ortak JSON sözleşmesi (`upsert_contract`): sensör serisi `timestamp, sensor_id, kind, value, valid`; alarm `start, end, score, channels`; konum `alarm_id, pipe_ids[3], radius_m`; demo adımı `step, leak_pipe, sensors[], detected, search_area_m, lost_m3` | P0 | `CONTRACTS.md` + pano | Faz 0 |
| Z1 | **K1 Türkiye modülü** (`src/turkey/`): İZSU IWA su dengesi + kopya satır bayrağı; İSKİ "1000 bina başına arıza" Ridge ile "geçen yılın aynısı" kıyası; çıktı `data/processed/turkey_*.json` | P0 | 2 JSON + birim test | G1 06:00 |
| Z2 | Rapor taslağı (Bakanlık özeti + saha iş emri): rakamlar JSON'dan gelir; internet yoksa şablonla çalışır; Ek-4 kısmı "DY" | P1 | `src/turkey/report.py` | G2 08:30 |
| Z3 | Sanal LoRaWAN fonksiyonu (`src/lorawan_sim.py`): 5/15/30 dk aralık; rastgele ve art arda kayıp; tek ölçüm/paket ile paketleme kıyası; pil tahmini yok. Çıktı: CUSUM ile TPR ve gecikme tablosu | P1 | Fonksiyon + tablo | G2 08:30 |
| Z4 | Kaynak ve rakam denetimi: slayttaki her rakamın kaynağı, D/K/DY etiketi; kaynaksız rakam slayta girmez | P0 | `docs/SOURCES_CHECK.md` | G3 11:15 |
| Z5 | Ölçer gürültüsü için kaynaklı değer (BattLeDIM makalesi + sensör veri sayfası), Nazire'nin Deney A'sı için | P0 | Pano mesajı | Deney A başlamadan |

Commit'ler küçük ve tek amaçlı olacak, `feat/turkey-compliance` branch'inde (ör. `feat(turkey): add IZSU IWA water balance with duplicate-row flag`).

## 4. Açık kontroller

- **Ek-1 ve Ek-4** (Su Verimliliği Yönetmeliği eki): okunmadı.
- **"Yazılım lisansı = mal alımı"** ve SGM-2025/4'ün yazılımda %100 yerli katkı isteyip istemediği: DY.
- **OSB'nin 4734 dışında olması:** #91 böyle diyor, biz metni açmadık.
- **"HidroMetrik" markası:** TÜRKPATENT 9 ve 42. sınıf kontrolü yapılmadı.
- **Burdur SCADA ihalesi şartnamesi, Sayıştay raporları ve YÖK Tez:** aranıyor.
- **İSKİ Ridge R² (0,4458 → 0,5649):** Mustafa'nın canlı denetiminden geliyor. Z1'de aynı veriyle yeniden üretilecek. Tutmazsa slayta girmez.

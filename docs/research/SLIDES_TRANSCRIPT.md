# Salon Slaytları ve Jüri Tablosu — Tam Metin Dökümü (`slides/` Görsel Alternatifi)

> **Not:** Bu dosya, görsel okuma (vision) desteği olmayan modellerin `slides/` klasöründeki 9 fotoğrafın tamamını eksiksiz okuyabilmesi için hazırlanmıştır. Tüm metinler salonda çekilen fotoğraflardan birebir aktarılmıştır.

---

## 1. Jüri Değerlendirmesi — Resmi Skor Tablosu
*(Görseller: `slides/01_juri_degerlendirmesi_genis.jpeg`, `slides/02_juri_degerlendirmesi_yakin.jpeg`)*

**Başlık:** Jüri Değerlendirmesi — Skor Tablosu
**Puanlama:** 6 kriterin her biri **1–10 puan** üzerinden değerlendirilir ve sağda **Ort (Ortalama)** alınır.

1. **Toplumsal Değer (1–10 puan)**
   - 1. Proje hangi yöntemlerle bu toplumsal sorun veya ihtiyacı çözmeyi amaçlıyor?
   - 2. Projenin etkileri neler olabilir ve hangi ölçütlerle değerlendirilebilir?
2. **Yenilikçilik (1–10 puan)**
   - 1. Proje yepyeni bir ürün veya hizmet getiriyor mu?
   - Projeniz teknik olarak kullanılabilir, güvenilir ve gerçek hayatta uygulanabilir olmalıdır.
3. **Uygulanabilirlik (1–10 puan)**
   - 1. Projenin temel işlevleri mantıksal olarak düzgün ve işlevsel mi?
   - 2. Proje, kullanıcıya iyi bir deneyim sunmak için etkileşimli bir kullanıcı arayüzü sağlıyor mu?
4. **Özgünlük (1–10 puan)**
   - 1. Bu proje mevcut çözümlerden nasıl farklılaşıyor?
5. **İletişim (1–10 puan)**
   - 1. Katılımcının sunum yetkinliklerini değerlendirebilirsiniz.
6. **Sürdürülebilirlik (1–10 puan)**
   - 1. Projenin sürdürülebilirliği ve uzun vadeli etkileri konusunda nasıl bir planı var?

---

## 2. Sorun Tanılama Pratiği — Sorun Ağacı (The Problem Tree)
*(Görsel: `slides/03_sorun_agaci_problem_tree.jpeg`)*

Bir ağaç metaforuyla problem analizi 3 katmanda yapılır:
- **Kökler (`Causes`):** Problemin ortaya çıkmasına sebep olan **kök nedenler**
- **Gövde (`Problem`):** **Ortaya çıkan problem durumu**
- **Dallar / Yapraklar (`Effects`):** **Kısa, orta ve uzun vadede olası etkileri**

*(Sunumda seçilen sorunu bu 3 katmanla göstermek bekleniyor.)*

---

## 3. Adaptasyon Matrisi — Fikir Değerlendirme Tablosu
*(Görsel: `slides/04_adaptasyon_matrisi_tablo.jpeg`)*

Alternatif fikirleri elemek için kullanılan 3 sütunlu karşılaştırma matrisi:

| Fikir / Çözüm | Uygulanabilirlik | Ekonomiklik | Sürdürülebilirlik |
|---|---|---|---|
| Fikir / Çözüm 1 | ... | ... | ... |
| Fikir / Çözüm 2 | ... | ... | ... |
| Fikir / Çözüm 3 | ... | ... | ... |
| Fikir / Çözüm 4 | ... | ... | ... |

---

## 4. Adaptasyon Matrisi — Uygulanabilirlik × Fayda (4 Kadran)
*(Görsel: `slides/05_adaptasyon_matrisi_wow.jpeg`)*

Dikey eksen: **UYGULANABİLİRLİK** (yukarı doğru artar) | Yatay eksen: **FAYDA** (sağa doğru artar)

- **Sağ Üst — Yeşil Fikirler (`WOW`) [HEDEF KADRAN]:**
  - Kolay uygulanabilir
  - Yaratıcı
  - Heyecan verici
  - Etkisi yüksek
  - Harekete geçilmesi gereken fikirler
- **Sol Üst — Mavi Fikirler (`YAP`):**
  - Kolay uygulanabilir, az risk içeren
  - Yüksek kabul edilebilirliği olan
  - Var olan alternatiflerin örnek teşkil edebildiği
  - Nispeten daha az etkili fikirler
- **Sağ Alt — Turuncu Fikirler (`PLANLA`):**
  - Uygulanması zor
  - Etkisi yüksek
  - Nasıl yapılacağı üzerinde daha çalışılması gereken fikirler
- **Sol Alt — Gri Fikirler (`ERTELE`):**
  - Uygulanması zor, etkisi düşük
  - İlerleyen dönemlerde değerlendirilebilecek olan fikirler

---

## 5. Teknik Eğitim Slaytları — Proje Akışı: `Sorun → Veri → Temizlik → Model → Yazılım → LLM`
*(Eğitimde verilen örnek: Türkiye'de yağış verileri, kuraklık ve baraj/elektrik üretimi tahmini — gerçek veriden temizlik yapıp uygun ML modeli eğitmek.)*

### 5.1. Satırı Ne Zaman Silersin? (Slayt 8/24)
*(Görsel: `slides/06_veri_satir_silme.jpeg`)*

- **Sil:**
  - *Aynı satır iki kez yazılmışsa:* Aynı ayı iki kere öğretmiş olursun.
  - *Başka satırların toplamıysa* (ör. yıllık toplam satırı).
  - *Geçmiş bir ayın üretimi (`y` hedef değişkeni) yazılmamışsa:* Cevabı olmayan soruyla modeli eğitemezsin.
  - *Değer henüz kesin değilse:* Yağışta son haftalar `"prelim"` yazar, sonra değişir.
- **Silme:**
  - *Yalnız bir iki hücresi boşsa:* Satırdaki öbür bilgiler işine yarar.
  - *Değer garip ama gerçekse:* **2021 kuraklığı** öbür yıllara benzemez; onu silersen aradığın şeyi silmiş olursun.
- **Kritik uyarı:** *"20 sütunun her birinde %10 boşluk varsa, boşluklu satırları silmek 100 satırdan 88'ini götürür."* (`0.9^20 ≈ %12 kalır`)

### 5.2. Sütunu Ne Zaman Silersin?
*(Görsel: `slides/07_veri_sutun_silme.jpeg`)*

- **Sil:**
  - *Her satırda aynı şey yazıyorsa:* (Örn. Türkiye'yi seçince 23 sütunun 10'u sabit: ülke, kıta, AB üyesi mi...)
  - *Sıra numarası ya da kimlikse (ID):* Model öğrenmez, ezberler.
  - *Cevabı ele veriyorsa (Data Leakage):* Barajları sorarken o ayın toplamını vermek gibi.
  - *Tahmin günü elinde olmayacaksa:* Gelecek ayın yağışını bugün bilemezsin.
- **Hemen silme:**
  - *Boşluğu azsa:* Doldurulabilir.
  - *Yarısından çoğu boşsa:* Önce neden boş olduğuna bak. Boşluk bir şey anlatıyorsa `"var / yok"` diye tut, anlatmıyorsa sil.
- **Komut ipucu:** `Önce bak: df.isna().mean()   df.nunique()`

### 5.3. Boş Hücreyi Ne Zaman Doldurursun? (Slayt 11)
*(Görsel: `slides/08_veri_bos_hucre.jpeg`)*

| Durum | Ne yap? | Neden? |
|---|---|---|
| Hava ölçüm cihazı 2 saat susmuş | **Doldur:** önceki ve sonraki saatin arası | Hava iki saatte çok değişmez |
| Cihaz 3 gün susmuş | **Doldurma:** boş bırak, işaretle | Üç günü uydurmuş olursun |
| Birkaç tarlanın alanı yazılmamış | **Doldur:** ortanca değer (median) ve `"boştu"` sütunu | Öbür bilgiler boşa gitmesin |
| XGBoost ya da CatBoost kullanıyorsun | **Doldurma:** olduğu gibi ver | Bu modeller boş hücreyle çalışır |
| Geçmiş bir ayın üretimi (`y`) yazılmamış | **Doldurma:** satırı sil | Modele uydurma cevap öğretirsin |

- **Altın kural:** *"Boş, sıfır demek değildir. `0 mm` 'yağmadı' demek, boş hücre 'ölçülmedi' demek."*
- **Kod ipucu:** `SimpleImputer(strategy='median', add_indicator=True)`

### 5.4. Verinin Türü, Modeli Seçer
*(Görsel: `slides/09_verinin_turu_modeli_secer.jpeg`)*

| Elindeki veri | Sorabileceğin soru | Kullanılan model |
|---|---|---|
| **Tablo** | Barajlar gelecek ay ne kadar üretir? | **Ridge, CatBoost** |
| **Fotoğraf, video** | Drone fotoğrafında kuruyan ağaçlar nerede? | **YOLO** |
| **Cevabı olmayan tablo** | Hangi hava ölçümü öbürlerine benzemiyor? | **Isolation Forest** |
| **Yazı** | Bu raporda kuraklık için ne deniyor? | **LLM** |

- **Ana mesaj:** *"YOLO fotoğrafta nesne bulur. Bizim verimiz tablo, o yüzden bugün Ridge kullanıyoruz."* (Ridge: verinin içinden geçen en uygun düz çizgiyi arayan sade bir model.)

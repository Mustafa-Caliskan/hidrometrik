import urllib.error

import pytest

from src.turkey import report


def izsu_fixture():
    base = {"system_input_m3": 1264525, "revenue_m3": 500000, "unbilled_authorized_m3": 10000,
            "physical_m3": 600000, "apparent_m3": 104498, "quality_flag": None,
            "balance_issues": []}
    return {"districts": [
        {**base, "district": "KINIK", "year": 2022, "loss_m3": 700000, "loss_pct": 56.5,
         "gap_to_25pct": 31.5},
        {**base, "district": "KINIK", "year": 2023, "loss_m3": 704498, "loss_pct": 55.71,
         "gap_to_25pct": 30.71},
        {**base, "district": "ÇEŞME", "year": 2023, "loss_m3": 200000, "loss_pct": 19.7,
         "gap_to_25pct": -5.3},
        {**base, "district": "URLA", "year": 2021, "loss_m3": 2000000, "loss_pct": 28.9,
         "gap_to_25pct": 3.9, "quality_flag": "duplicate_row_2019_2020",
         "balance_issues": [{"identity": "loss=physical+apparent", "gap_m3": 1836858.0}]},
    ]}


FIELD = {"alarm_id": "A-017", "pipe_ids": ["p257", "p261", "p430"], "radius_m": 300}


@pytest.fixture
def inp():
    return report.build_input(izsu_fixture(), "KINIK", 2023, FIELD)


def test_fmt_and_parse_roundtrip():
    assert report.fmt_tr(1264525) == "1.264.525"
    assert report.fmt_tr(55.71, 1) == "55,7"
    for text, value in [("1.264.525", 1264525), ("55,7", 55.7), ("46.3", 46.3),
                        ("1,264,525", 1264525), ("1.234,5", 1234.5), ("300", 300)]:
        assert report.parse_tr(text) == value


def test_extract_skips_identifiers_and_headings():
    text = "1. Su dengesi\nAlarm A-017: borular p257, p261; debi m³/sa; kayıp 2,1 milyon m³, 300 m."
    values = [v for _, v, _ in report.extract_numbers(text)]
    assert values == [2_100_000, 300]


def test_build_input_contract_fields(inp):
    assert next(iter(inp)) == "meta"
    assert inp["municipality"] == "Kınık (İZSU verisi)"
    assert inp["ek4_status"] == "D"
    assert inp["numbers"]["prev_loss_pct"] == 56.5
    assert inp["field_order"] == FIELD
    with pytest.raises(KeyError):
        report.build_input(izsu_fixture(), "YOK", 2023)


def test_template_passes_number_check(inp):
    out = report.generate(inp)
    assert out["generator"] == "template"
    assert out["numbers_checked"] is True and out["unverified_numbers"] == []
    assert "%55,7" in out["text"] and "1.264.525 m³" in out["text"]
    assert "30,7 puan" in out["text"] and "p257, p261, p430" in out["text"]
    # Ek-4 ≤%25 is a water-utility (metropolitan/province) criterion, not a single-district one
    assert "Ek-4 ilk kriteri (büyükşehir/il idaresi ≤%25)" in out["text"]
    assert "tek bir ilçeye değil" in out["text"]
    assert "büyükşehir hedefinin üstünde" in out["text"]
    assert "bu ilçe bu kriteri karşılamıyor" not in out["text"]
    assert "envanter formlarının yerine geçmez" in out["text"]


def test_template_below_target_and_quality_notes():
    data = izsu_fixture()
    below = report.generate(report.build_input(data, "ÇEŞME", 2023))
    assert "altında (5,3 puan)" in below["text"] and below["numbers_checked"]
    assert "Ek-4 ilk kriteri (büyükşehir/il idaresi ≤%25)" in below["text"]
    assert "büyükşehir hedefinin içinde" in below["text"]
    assert "bu ilçe bu kriteri karşılıyor" not in below["text"]
    urla = report.generate(report.build_input(data, "URLA", 2021))
    assert "birebir aynı" in urla["text"]
    assert "1.836.858 m³" in urla["text"] and "toplamı toplam kayıpla tutmuyor" in urla["text"]
    assert urla["numbers_checked"]
    assert "Saha iş emri" not in urla["text"]   # no field order given


def test_check_numbers_flags_invented_number(inp):
    ok, bad = report.check_numbers("Kayıp oranı %55,7; tasarruf 3,2 milyon TL.", inp)
    assert not ok and bad == ["3,2 milyon"]


def test_ollama_good_text_is_used(inp):
    good = "Kınık 2023: kayıp oranı %55,7, hedefin 30,7 puan üstünde; yaklaşık 0,7 milyon m³ kayıp."
    out = report.generate(inp, use_ollama=True, llm=lambda _: good)
    assert out["generator"] == "ollama" and out["numbers_checked"]
    assert out["text"].startswith(good)
    # #209: Veri kalitesi + Not always come deterministically from render_template
    assert "3. Veri kalitesi" in out["text"] and "\nNot\n" in out["text"]
    assert "Ek-4 ilk kriteri (büyükşehir/il idaresi ≤%25)" in out["text"]


def test_ollama_prompt_omits_ek4_sentence(inp):
    prompt = report._ollama_prompt(inp)
    assert "Ek-4" not in prompt
    assert "YAZMA" in prompt


def test_ollama_written_veri_kalitesi_and_not_are_replaced_by_deterministic(inp):
    raw = ("Kınık 2023: kayıp oranı %55,7, hedefin 30,7 puan üstünde; yaklaşık 0,7 milyon m³ kayıp.\n\n"
           "3. Veri kalitesi\nUydurma veri kalitesi metni.\n\n"
           "Not\nEk-4 kriteri uydurma cümle.")
    out = report.generate(inp, use_ollama=True, llm=lambda _: raw)
    assert out["generator"] == "ollama" and out["numbers_checked"]
    assert "Uydurma veri kalitesi" not in out["text"]
    assert "uydurma cümle" not in out["text"]
    assert out["text"].count("3. Veri kalitesi") == 1
    assert "Ek-4 ilk kriteri (büyükşehir/il idaresi ≤%25)" in out["text"]


def test_ollama_field_order_saha_is_emri_not_duplicated(inp):
    """#224: with Ollama on and field_order set, '4. Saha iş emri' must appear exactly once."""
    raw = ("1. Su dengesi\nKayıp oranı %55,7.\n\n"
           "2. 2028 hedefi\nHedefin 30,7 puan üstünde.\n\n"
           "4. Saha iş emri\nLLM'in kendi saha iş emri metni.\n\n"
           "3. Veri kalitesi\nLLM veri kalitesi metni.\n")
    out = report.generate(inp, use_ollama=True, llm=lambda _: raw)
    assert out["generator"] == "ollama" and out["numbers_checked"]
    assert out["text"].count("4. Saha iş emri") == 1
    assert "LLM'in kendi saha iş emri metni" not in out["text"]
    assert "LLM veri kalitesi metni" not in out["text"]
    assert "p257, p261, p430" in out["text"]  # deterministic field order (from template)
    assert out["text"].count("\nNot\n") == 1


def test_is_deterministic_heading_variants():
    for line in ("3. Veri kalitesi", "### 3. Veri kalitesi", "**Veri kalitesi**",
                 "4. Saha iş emri", "## 4. Saha iş emri", "**4. Saha iş emri**",
                 "Saha iş emri", "- Not", "**Not:**", "Not"):
        assert report._is_deterministic_heading(line), line
    for line in ("1. Su dengesi", "2. 2028 hedefi", "Notlar ve öneriler", "Saha ekibi önerisi"):
        assert not report._is_deterministic_heading(line), line


def test_ollama_hallucination_falls_back_to_template(inp):
    out = report.generate(inp, use_ollama=True, llm=lambda _: "Kayıp oranı %48 ve 12 mahalle etkilendi.")
    assert out["generator"] == "template" and out["numbers_checked"]
    assert "48" in out["fallback_reason"]


def test_ollama_down_falls_back_to_template(inp):
    def down(_):
        raise urllib.error.URLError("connection refused")
    out = report.generate(inp, use_ollama=True, llm=down)
    assert out["generator"] == "template"
    assert out["fallback_reason"] == "Ollama kullanılamadı: URLError"


def test_unverified_ek4_status_is_stated(inp):
    inp["ek4_status"] = "DY"
    out = report.generate(inp)
    assert "Ek-4) bu rapor için doğrulanmadı" in out["text"] and out["numbers_checked"]

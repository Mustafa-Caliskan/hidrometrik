"""Z2: template-first water-loss report with automatic number check (CONTRACTS.md §3.9).

Flow:
1. `build_input` turns one district-year of turkey_izsu.json into report_input (numbers only).
2. `generate` writes the text. The template is the default. With use_ollama=True a local
   Ollama model may write it instead, but every number in its text must be found in the
   input; otherwise, or if Ollama is unreachable, the template is used.
3. `check_numbers` extracts every number from a text and compares it with the input.

The LLM gets only report_input, never raw data.

CLI:
    python -m src.turkey.report --district KINIK --year 2023 [--ollama]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Iterable

from .common import PROCESSED_DIR, make_meta, write_json

TARGET_LOSS_PCT = 25.0
TARGET_YEAR = 2028
DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL = "qwen2.5:7b"
OLLAMA_TIMEOUT_S = 60
REL_TOL = 0.005          # 0,5 % for numbers written in full
REL_TOL_ROUNDED = 0.05   # 5 % for "2,1 milyon" style rounding

IDENTITY_TEXT = {
    "input=authorized+loss": "sisteme giren su = izinli tüketim + kayıp",
    "loss=physical+apparent": "kayıp = fiziki + idari kayıp",
    "authorized=billed+unbilled": "izinli tüketim = faturalanan + faturalanmayan",
    "input=revenue+non_revenue": "sisteme giren su = gelir getiren + getirmeyen su",
}


# ---------------------------------------------------------------- formatting / parsing

def fmt_tr(value: float, decimals: int = 0) -> str:
    """1264525 -> '1.264.525', 46.27 -> '46,3' (decimals=1)."""
    text = f"{value:,.{decimals}f}"
    return text.replace(",", "_").replace(".", ",").replace("_", ".")


_NUM = re.compile(r"(?<![\w\-/])(\d+(?:[.,]\d+)*)(?![\w\-/]|[.,]\d)(\s*(?:milyon|bin))?", re.IGNORECASE)


_LIST_MARKER = re.compile(r"^\s*\d+[.)](?=\s)", re.MULTILINE)


def title_tr(text: str) -> str:
    """Turkish-aware title case: KINIK -> Kınık, İZMİR -> İzmir."""
    lower = text.replace("I", "ı").replace("İ", "i").lower()
    return " ".join(w[:1].replace("i", "İ").replace("ı", "I").upper() + w[1:]
                    for w in lower.split(" "))


def parse_tr(token: str) -> float:
    """Parse Turkish or English number text."""
    if "," in token and "." in token:
        if token.rfind(",") > token.rfind("."):
            return float(token.replace(".", "").replace(",", "."))   # 1.234,5
        return float(token.replace(",", ""))                          # 1,234.5
    if "," in token:
        parts = token.split(",")
        if len(parts) > 2:
            return float(token.replace(",", ""))                      # 1,264,525
        return float(token.replace(",", "."))                         # 46,3
    if "." in token:
        parts = token.split(".")
        if len(parts) > 2 or len(parts[1]) == 3:
            return float(token.replace(".", ""))                      # 1.264.525
        return float(token)                                           # 46.3
    return float(token)


def extract_numbers(text: str) -> list[tuple[str, float, bool]]:
    """Return (raw text, value, is_rounded) for each standalone number.

    Digits glued to letters, '-' or '/' (p257, A-017, m³/sa) are identifiers, not numbers.
    """
    found = []
    text = _LIST_MARKER.sub(" ", text)  # "1. Su dengesi" heading numbers are not data
    for m in _NUM.finditer(text):
        value = parse_tr(m.group(1))
        scale = (m.group(2) or "").strip().lower()
        if scale == "milyon":
            value *= 1_000_000
        elif scale == "bin":
            value *= 1_000
        found.append((m.group(0).strip(), value, bool(scale)))
    return found


def _numeric_values(obj: Any) -> Iterable[float]:
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        yield float(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _numeric_values(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _numeric_values(v)


def allowed_numbers(inp: dict) -> list[float]:
    vals = set(_numeric_values(inp.get("numbers", {})))
    vals |= set(_numeric_values(inp.get("field_order") or {}))
    vals |= {abs(v) for v in vals}  # gaps are written without sign ("5,3 puan altında")
    vals |= {float(inp["year"]), TARGET_LOSS_PCT, float(TARGET_YEAR)}
    return sorted(vals)


def _matches(value: float, allowed: list[float], rounded: bool) -> bool:
    tol = REL_TOL_ROUNDED if rounded else REL_TOL
    for a in allowed:
        if a == value:
            return True
        if a != 0 and abs(value - a) / abs(a) <= tol:
            return True
        # one-decimal display of a value (46,27 shown as 46,3)
        if abs(value - a) <= 0.05 + 1e-9 and abs(a) < 1000:
            return True
    return False


def check_numbers(text: str, inp: dict) -> tuple[bool, list[str]]:
    allowed = allowed_numbers(inp)
    bad = [raw for raw, value, rounded in extract_numbers(text)
           if not _matches(value, allowed, rounded)]
    return not bad, bad


# ---------------------------------------------------------------- input

def load_izsu(path: Path | None = None) -> dict:
    return json.loads((path or PROCESSED_DIR / "turkey_izsu.json").read_text(encoding="utf-8"))


def build_input(izsu: dict, district: str, year: int, field_order: dict | None = None,
                ek4_status: str = "D") -> dict:
    rows = {(r["district"], r["year"]): r for r in izsu["districts"]}
    key = (district.strip().upper(), int(year))
    match = next((r for (d, y), r in rows.items() if d.upper() == key[0] and y == key[1]), None)
    if match is None:
        raise KeyError(f"{district} {year} not in turkey_izsu.json")
    prev = next((r for (d, y), r in rows.items() if d.upper() == key[0] and y == key[1] - 1), None)

    numbers = {
        "loss_pct": match["loss_pct"],
        "gap_to_25pct": match["gap_to_25pct"],
        "lost_m3": match["loss_m3"],
        "system_input_m3": match["system_input_m3"],
        "physical_m3": match["physical_m3"],
        "apparent_m3": match["apparent_m3"],
        "prev_loss_pct": prev["loss_pct"] if prev else None,
        "balance_gaps_m3": [i["gap_m3"] for i in match.get("balance_issues", [])],
    }
    return {
        "meta": make_meta(
            schema="report_input/v1",
            source=f"turkey_izsu.json ({match['district']} {year})",
            assumptions=[f"%{int(TARGET_LOSS_PCT)} hedefi ve {TARGET_YEAR} yılı yönetmelik "
                         "hedefi olarak alındı (Z4'te doğrulanacak)"],
        ),
        "municipality": f"{title_tr(match['district'])} (İZSU verisi)",
        "year": int(year),
        "numbers": numbers,
        "quality_flag": match.get("quality_flag"),
        "balance_issues": [i["identity"] for i in match.get("balance_issues", [])],
        "ek4_status": ek4_status,
        "field_order": field_order,
    }


# ---------------------------------------------------------------- template

def render_template(inp: dict) -> str:
    n = inp["numbers"]
    year = inp["year"]
    lines = [f"SU KAYBI DURUM RAPORU — {inp['municipality']}, {year}", ""]

    lines.append("1. Su dengesi")
    if n.get("loss_pct") is None:
        lines.append("Bu yıl için kayıp oranı hesaplanamadı: kaynak veride eksik alan var.")
    else:
        parts = [f"Sisteme giren su {fmt_tr(n['system_input_m3'])} m³, "
                 f"kayıp {fmt_tr(n['lost_m3'])} m³; kayıp oranı %{fmt_tr(n['loss_pct'], 1)}."]
        if n.get("physical_m3") is not None and n.get("apparent_m3") is not None:
            if "loss=physical+apparent" in inp.get("balance_issues", []):
                parts.append(f"Kaynakta fiziki kayıp {fmt_tr(n['physical_m3'])} m³, idari kayıp "
                             f"{fmt_tr(n['apparent_m3'])} m³ olarak raporlanmış; ikisinin "
                             "toplamı toplam kayıpla tutmuyor (bkz. Veri kalitesi).")
            else:
                parts.append(f"Kaybın {fmt_tr(n['physical_m3'])} m³'ü fiziki (sızıntı, patlak), "
                             f"{fmt_tr(n['apparent_m3'])} m³'ü idari (sayaç hatası, kaçak kullanım).")
        if n.get("prev_loss_pct") is not None:
            parts.append(f"Bir önceki yıl oran %{fmt_tr(n['prev_loss_pct'], 1)} idi.")
        lines.append(" ".join(parts))
    lines.append("")

    lines.append(f"2. {TARGET_YEAR} hedefi")
    gap = n.get("gap_to_25pct")
    if gap is None:
        lines.append("Hedefe uzaklık hesaplanamadı.")
    elif gap > 0:
        lines.append(f"Yönetmelikteki %{int(TARGET_LOSS_PCT)} hedefinin {fmt_tr(gap, 1)} puan "
                     "üstünde. Hedefe inmek için önce fiziki kaybın yoğun olduğu bölgeler "
                     "ölçülmeli ve sızıntı araması oraya yönlendirilmeli.")
    else:
        lines.append(f"Yönetmelikteki %{int(TARGET_LOSS_PCT)} hedefinin altında "
                     f"({fmt_tr(-gap, 1)} puan). Odak, bu düzeyi korumak ve idari kaybı düşürmek.")
    lines.append("")

    lines.append("3. Veri kalitesi")
    notes = []
    if inp.get("quality_flag") == "duplicate_row_2019_2020":
        notes.append("Bu ilçenin 2019 ve 2020 satırları kaynakta birebir aynı; "
                     "bu yılın verisi idareyle doğrulanmalı.")
    for identity, gap_m3 in zip(inp.get("balance_issues", []), n.get("balance_gaps_m3", [])):
        notes.append(f"Su dengesi tutmuyor ({IDENTITY_TEXT.get(identity, identity)}): "
                     f"fark {fmt_tr(abs(gap_m3))} m³.")
    lines.append(" ".join(notes) if notes else "Kaynak veride tutarsızlık bulunmadı.")
    lines.append("")

    fo = inp.get("field_order")
    if fo:
        lines.append("4. Saha iş emri")
        pipes = ", ".join(fo.get("pipe_ids", []))
        lines.append(f"Alarm {fo.get('alarm_id', '-')}: öncelikli borular {pipes}; "
                     f"arama yarıçapı {fmt_tr(fo.get('radius_m', 0))} m (boru ağı üzerinden).")
        lines.append("")

    lines.append("Not")
    if inp.get("ek4_status") == "D":
        loss = n.get("loss_pct")
        if loss is None:
            lines.append(f"Su Verimliliği Yönetmeliği Ek-4 ilk kriteri (büyükşehir/il idaresi "
                         f"≤%{int(TARGET_LOSS_PCT)}) su idaresinin tamamına uygulanır, tek bir ilçeye değil; "
                         f"bu ilçenin kayıp oranı hesaplanamadığı için hedefle karşılaştırılamadı.")
        else:
            cmp_txt = "üstünde" if loss > TARGET_LOSS_PCT else "içinde"
            lines.append(f"Su Verimliliği Yönetmeliği Ek-4 ilk kriteri (büyükşehir/il idaresi "
                         f"≤%{int(TARGET_LOSS_PCT)}) su idaresinin tamamına uygulanır, tek bir ilçeye değil; "
                         f"bu ilçenin kayıp oranı (%{fmt_tr(loss, 1)}) büyükşehir hedefinin {cmp_txt}.")
    else:
        lines.append("Yeşil Su Verimliliği Belgesi kriterleri (Ek-4) bu rapor için "
                     "doğrulanmadı.")
    lines.append("Bu rapor Bakanlığa gönderilen su kayıpları yıllık raporu ve envanter "
                 "formlarının yerine geçmez; ön bilgi amaçlıdır.")
    lines.append("Rakamlar İZSU açık verisinden otomatik alınmıştır; metindeki her sayı "
                 "kaynak veriyle karşılaştırılmıştır.")
    return "\n".join(lines)


# ---------------------------------------------------------------- ollama (optional, P2)

def _ollama_prompt(inp: dict) -> str:
    payload = {k: inp[k] for k in ("municipality", "year", "numbers", "quality_flag",
                                   "balance_issues", "ek4_status", "field_order")}
    return (
        "Bir belediye su idaresi için kısa, resmi ve sade Türkçe bir su kaybı durum raporu yaz. "
        "YALNIZCA aşağıdaki JSON'daki sayıları kullan; yeni sayı, tahmin ya da yüzde uydurma. "
        "Sayıları Türkçe biçimde yaz (1.264.525; %46,3). Yalnızca şu başlıkları yaz: 1. Su dengesi, "
        f"2. {TARGET_YEAR} hedefi (%{int(TARGET_LOSS_PCT)}). "
        "3. Veri kalitesi, 4. Saha iş emri (varsa) ve Not bölümlerini YAZMA; "
        "onlar sistem tarafından deterministik olarak eklenecek.\n\n"
        + json.dumps(payload, ensure_ascii=False)
    )


def call_ollama(inp: dict, url: str | None = None, model: str | None = None) -> str:
    url = (url or os.environ.get("OLLAMA_URL") or DEFAULT_OLLAMA_URL).rstrip("/")
    model = model or os.environ.get("OLLAMA_MODEL") or DEFAULT_OLLAMA_MODEL
    body = json.dumps({"model": model, "prompt": _ollama_prompt(inp), "stream": False,
                       "options": {"temperature": 0}}).encode("utf-8")
    req = urllib.request.Request(f"{url}/api/generate", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=OLLAMA_TIMEOUT_S) as resp:
        return json.loads(resp.read().decode("utf-8"))["response"].strip()


_TR_FOLD = str.maketrans({
    "İ": "i", "I": "i", "ı": "i", "Ş": "s", "ş": "s", "Ğ": "g", "ğ": "g",
    "Ü": "u", "ü": "u", "Ö": "o", "ö": "o", "Ç": "c", "ç": "c",
})
_DET_HEADING_RE = re.compile(r"^(veri\s+kalitesi|saha\s+is\s+emri|not)\b")


def _is_deterministic_heading(line: str) -> bool:
    """True for LLM-written headings of sections that must come from render_template.

    Covers '3. Veri kalitesi', '4. Saha iş emri' (and plain 'Saha iş emri') and 'Not',
    with optional markdown ('## ', '**', bullet).
    """
    s = line.strip()
    s = re.sub(r"^#{1,6}\s*", "", s)
    s = re.sub(r"^[\-\*\u2022]+\s*", "", s)
    s = s.strip("*_` ").translate(_TR_FOLD).lower()
    s = re.sub(r"^\d+\s*[.)]\s*", "", s).strip("*_` ")
    return bool(_DET_HEADING_RE.match(s))


def _deterministic_tail(inp: dict) -> str:
    """'3. Veri kalitesi' + (varsa) '4. Saha iş emri' + 'Not': always from render_template."""
    template = render_template(inp)
    marker = "3. Veri kalitesi"
    idx = template.find(marker)
    return template[idx:].strip("\n") if idx >= 0 else ""


def _strip_deterministic_sections(text: str) -> str:
    """Drop any Veri kalitesi / Saha iş emri / Not (and later) sections written by the LLM."""
    kept: list[str] = []
    for line in text.splitlines():
        if _is_deterministic_heading(line):
            break
        kept.append(line)
    return "\n".join(kept).rstrip()


def generate(inp: dict, use_ollama: bool = False, llm=call_ollama) -> dict:
    """Return {text, generator, numbers_checked, unverified_numbers, fallback_reason}.

    The '3. Veri kalitesi' and 'Not' sections always come from the deterministic
    template (even when the local LLM writes the rest of the report).
    """
    fallback_reason = None
    if use_ollama:
        try:
            raw_text = llm(inp)
            text = _strip_deterministic_sections(raw_text)
            tail = _deterministic_tail(inp)
            if tail:
                text = (text + "\n\n" + tail).strip()
            ok, bad = check_numbers(text, inp)
            if ok:
                return {"text": text, "generator": "ollama", "numbers_checked": True,
                        "unverified_numbers": [], "fallback_reason": None}
            fallback_reason = f"LLM metninde kaynakta olmayan sayı: {', '.join(bad[:5])}"
        except (urllib.error.URLError, OSError, KeyError, ValueError) as exc:
            fallback_reason = f"Ollama kullanılamadı: {type(exc).__name__}"
    text = render_template(inp)
    ok, bad = check_numbers(text, inp)
    return {"text": text, "generator": "template", "numbers_checked": ok,
            "unverified_numbers": bad, "fallback_reason": fallback_reason}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--district", default="KINIK")
    ap.add_argument("--year", type=int, default=2023)
    ap.add_argument("--ollama", action="store_true")
    args = ap.parse_args()
    field_order = {"alarm_id": "A-017", "pipe_ids": ["p257", "p261", "p430"], "radius_m": 300}
    inp = build_input(load_izsu(), args.district, args.year, field_order=field_order)
    inp["meta"]["assumptions"].append("field_order örnektir (L-Town simülasyonu), "
                                      "İzmir ilçesine ait değildir")
    out = generate(inp, use_ollama=args.ollama)
    write_json(inp, "report_input.json")
    write_json({"meta": make_meta("report_output/v1", "report_input.json",
                                  inp["meta"]["assumptions"]), **out}, "report_example.json")
    print(out["text"])
    print(f"\n[generator={out['generator']} numbers_checked={out['numbers_checked']} "
          f"unverified={out['unverified_numbers']} fallback={out['fallback_reason']}]")


if __name__ == "__main__":
    main()

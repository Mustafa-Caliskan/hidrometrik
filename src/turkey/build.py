"""Build K1 outputs: python -m src.turkey.build  (needs HIDROMETRIK_RAW_DIR)."""
from __future__ import annotations

from . import iski, izsu
from .common import write_json


def main() -> None:
    izsu_out = izsu.build(izsu.load())
    p1 = write_json(izsu_out, "turkey_izsu.json")
    s = izsu_out["summary"]
    print(f"{p1}: {len(izsu_out['districts'])} rows, duplicates={s['duplicate_districts']}, "
          f"balance issues={s['rows_with_balance_issues']}")
    for t in izsu_out["totals"]:
        print(f"  {t['year']}: loss {t['loss_pct']}% (without duplicates {t['loss_pct_without_duplicates']}%)")

    iski_out = iski.build(*iski.load_all())
    p2 = write_json(iski_out, "turkey_iski.json")
    m = iski_out["metrics"]
    print(f"{p2}: n={m['n']}, R2 naive={m['r2_naive']} ridge={m['r2_ridge']}, "
          f"MAE naive={m['mae_naive']} ridge={m['mae_ridge']}, matching={iski_out['matching']}")


if __name__ == "__main__":
    main()

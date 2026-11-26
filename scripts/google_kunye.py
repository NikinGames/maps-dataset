"""Google Maps (Apify compass/crawler-google-places) -> isletme rehberi (eSeans).

YALNIZ temel isletme bilgisi: ad, adres, sabit telefon, web, calisma saati,
kategori, kapanmis mi, konum. Yorum, puan, foto, kisi bilgisi ISTENMEZ ve
SAKLANMAZ. 05'li cep (KVKK) atilir. Cikti: out/places.jsonl (gizli arsive).
Tokenlar: APIFY_TOKENS (ortak hesaplar, engine ApifyRotation sirayla dener).

Kullanim (engine/ dizininden):
  python ../scripts/google_kunye.py "<Ilce, Il>" "kuafor,berber" <yer/sorgu> <out_dir>
"""
from __future__ import annotations

import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "engine"))
from pipeline.fetch.apify import ApifyRotation, ApifyError  # noqa: E402

ACTOR = "compass/crawler-google-places"


def sabit(tel: str | None) -> str | None:
    h = re.sub(r"\D", "", tel or "")
    if h.startswith("90") and len(h) == 12:
        h = h[2:]
    h = h.lstrip("0")
    return h if len(h) == 10 and not h.startswith("5") else None


def main(argv: list[str]) -> int:
    konum, sorgular, encok, out = argv[1], argv[2].split(","), int(argv[3]), Path(argv[4])
    out.mkdir(parents=True, exist_ok=True)
    apify = ApifyRotation()
    gorulen: dict[str, dict] = {}
    hata = 0
    for q in [s.strip() for s in sorgular if s.strip()]:
        girdi = {
            "searchStringsArray": [q], "locationQuery": konum,
            "maxCrawledPlacesPerSearch": encok, "language": "tr", "countryCode": "tr",
            "maxReviews": 0, "maxImages": 0, "scrapeReviewsPersonalData": False,
            "scrapeContacts": False, "scrapeDirectories": False, "skipClosedPlaces": False,
        }
        try:
            items = apify.run_actor_items(ACTOR, girdi, wait_s=900, limit=encok)
        except ApifyError as e:
            print(f"[google] '{q}' basarisiz: {e}"); hata += 1; continue
        eklendi = 0
        for p in items:
            pid = p.get("placeId")
            if not pid or pid in gorulen:
                continue
            loc = p.get("location") or {}
            gorulen[pid] = {
                "placeId": pid, "ad": p.get("title"), "kategori": p.get("categoryName"),
                "kategoriler": p.get("categories") or [], "adres": p.get("address"),
                "tel": sabit(p.get("phoneUnformatted") or p.get("phone")), "web": p.get("website"),
                "saat": p.get("openingHours") or [], "lat": loc.get("lat"), "lng": loc.get("lng"),
                "kapali": bool(p.get("permanentlyClosed") or p.get("temporarilyClosed")), "sorgu": q,
            }
            eklendi += 1
        print(f"[google] '{q}': +{eklendi}")
    with (out / "places.jsonl").open("w", encoding="utf-8") as fh:
        for v in gorulen.values():
            fh.write(json.dumps(v, ensure_ascii=False) + "\n")
    print(f"[google] toplam {len(gorulen)} yer, {hata} basarisiz sorgu")
    if not gorulen:
        raise SystemExit("hic yer toplanmadi (token/kota/girdi semasi?)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

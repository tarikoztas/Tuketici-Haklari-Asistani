"""Test senaryolarını tohumlu ve kategori orantılı olarak dev / test (held-out) bölümlerine ayırır.

Kural: toplam `TEST_SAYISI` senaryo test bölümüne gider. Her kategoriden en az 1 senaryo
test bölümündedir; kalan kontenjan en büyük kalan yöntemiyle orantılı dağıtılır, eşitlikler
tohumlu rastgelelikle bozulur. Aynı tohum her zaman aynı bölmeyi üretir.

Kullanım: python -m eval.senaryo_bol   (eval/test_senaryolari.json'u yerinde günceller)
"""
from __future__ import annotations

import json
import math
import random
import sys
from collections import defaultdict

from app import config

TEST_SAYISI = 12


def bol(senaryolar: list[dict], tohum: int, test_sayisi: int = TEST_SAYISI) -> dict[str, str]:
    """Senaryo kimliği → 'dev' | 'test' eşlemesi döndürür."""
    rng = random.Random(tohum)
    kategoriler: dict[str, list[str]] = defaultdict(list)
    for s in senaryolar:
        kategoriler[s["kategori"]].append(s["id"])
    toplam = len(senaryolar)
    paylar = {k: len(v) * test_sayisi / toplam for k, v in kategoriler.items()}
    kontenjan = {k: max(1, math.floor(p)) for k, p in paylar.items()}
    kalan = test_sayisi - sum(kontenjan.values())
    siralama = sorted(paylar, key=lambda k: (-(paylar[k] - math.floor(paylar[k])), rng.random()))
    for k in siralama[: max(0, kalan)]:
        kontenjan[k] += 1
    konu_of = {s["id"]: s.get("konu") for s in senaryolar}
    eslem = {}
    for k in sorted(kategoriler):
        idler = sorted(kategoriler[k])
        secilen = _katmanli_sec(idler, konu_of, kontenjan[k], rng)
        for i in idler:
            eslem[i] = "test" if i in secilen else "dev"
    return eslem


def _katmanli_sec(idler: list[str], konu_of: dict[str, str | None], n: int, rng: random.Random) -> set[str]:
    """Kategori içinde konulara göre katmanlı seçim: önce farklı konulardan birer vaka,
    kontenjan konu sayısını aşarsa kalanlar rastgele. Böylece bir konunun tüm vakaları
    test bölümüne düşüp dev bölümünü o konudan yoksun bırakmaz."""
    konular: dict[str | None, list[str]] = defaultdict(list)
    for i in idler:
        konular[konu_of.get(i)].append(i)
    konu_sirasi = sorted(konular, key=lambda x: (x is None, x or ""))
    rng.shuffle(konu_sirasi)
    secilen: list[str] = []
    for konu in konu_sirasi[:n]:
        secilen.append(rng.choice(sorted(konular[konu])))
    kalan = [i for i in idler if i not in secilen]
    secilen += rng.sample(kalan, max(0, n - len(secilen)))
    return set(secilen)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    veri = json.loads(config.SENARYOLAR.read_text(encoding="utf-8"))
    eslem = bol(veri["senaryolar"], veri["meta"]["seed"])
    for s in veri["senaryolar"]:
        s["bolum"] = eslem[s["id"]]
    config.SENARYOLAR.write_text(json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sayac: dict[tuple[str, str], int] = defaultdict(int)
    for s in veri["senaryolar"]:
        sayac[(s["kategori"], s["bolum"])] += 1
    for k in sorted({k for k, _ in sayac}):
        print(f"{k:<12} dev={sayac[(k, 'dev')]:>2} test={sayac[(k, 'test')]:>2}")
    print("toplam test:", sum(v for (k, b), v in sayac.items() if b == "test"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

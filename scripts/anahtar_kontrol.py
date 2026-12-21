#!/usr/bin/env python3
"""GEMINI_API_KEY'in tanımlı olup olmadığını kontrol eder.

Anahtarın değerini asla yazdırmaz; yalnızca "var" ya da "yok" yazar.
Çıkış kodu: 0 = var, 1 = yok.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent


def anahtar_var_mi() -> bool:
    """Ortam değişkenine ve .env dosyasına bakar, değeri dışarı vermez."""
    try:
        from dotenv import load_dotenv

        load_dotenv(KOK / ".env", override=False)
    except ImportError:
        pass
    deger = os.environ.get("GEMINI_API_KEY", "").strip()
    return bool(deger) and deger != "buraya_anahtarinizi_yazin"


def main() -> int:
    if anahtar_var_mi():
        print("var")
        return 0
    print("yok")
    return 1


if __name__ == "__main__":
    sys.exit(main())

"""Ortak test ayarları: testler hiçbir zaman gerçek API'yi çağırmaz (kota harcanmaz)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["MOCK_LLM"] = "1"
os.environ.setdefault("ISTEK_ARALIGI_SN", "0")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from app import llm  # noqa: E402


@pytest.fixture(autouse=True)
def sahte_istemci():
    """Her test temiz bir sahte istemciyle başlar."""
    istemci = llm.LLMIstemcisi(mock=True)
    llm.istemciyi_ayarla(istemci)
    try:
        from app import rag

        rag.indeksi_sifirla()
    except ImportError:
        pass
    yield istemci
    llm.istemciyi_ayarla(None)

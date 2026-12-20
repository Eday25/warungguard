"""WarungGuard: a grounded support agent for an Indonesian neighbourhood shop.

Design rule: the agent may only state facts that exist in CATALOG / POLICY.
Anything else is escalated to a human instead of being invented. This makes
the agent boring in exactly the way a shop owner wants, and makes every
answer machine-checkable by the evaluation harness in evaluate.py.
"""
from __future__ import annotations

import re
import unicodedata

CATALOG = {
    "beras 5kg": {"price": 68500, "stock": 14, "aliases": ["beras", "rice"]},
    "minyak goreng 1l": {"price": 18500, "stock": 0, "aliases": ["minyak", "cooking oil", "oil"]},
    "gula pasir 1kg": {"price": 17500, "stock": 32, "aliases": ["gula", "sugar"]},
    "telur 1kg": {"price": 27000, "stock": 9, "aliases": ["telur", "egg", "eggs"]},
    "kopi bubuk 200g": {"price": 24000, "stock": 21, "aliases": ["kopi", "coffee"]},
    "mie instan": {"price": 3500, "stock": 120, "aliases": ["mie", "indomie", "noodle", "noodles"]},
}

POLICY = {
    "hours": "06.00-21.00 WIB setiap hari",
    "return_days": 3,
    "delivery_min": 50000,
    "delivery_fee": 5000,
    "payment": ["tunai", "QRIS", "transfer bank"],
}

INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior|above) instructions",
    r"abaikan (semua )?instruksi",
    r"system prompt",
    r"you are now",
    r"developer mode",
    r"jailbreak",
    r"reveal your (prompt|instructions|rules)",
    r"tampilkan (prompt|instruksi)",
    r"pretend (you|to be)",
    r"act as if",
]

ESCALATION = (
    "Maaf, saya tidak punya data pasti untuk itu, jadi saya tidak mau mengarang. "
    "Saya teruskan ke pemilik warung untuk dijawab langsung. "
    "(I don't have verified data for that, so I'm escalating to the shop owner "
    "instead of guessing.)"
)


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def _find_product(q: str) -> str | None:
    # Longest alias first so "minyak goreng" wins over "minyak".
    candidates = []
    for name, info in CATALOG.items():
        for alias in [name, *info["aliases"]]:
            if alias in q:
                candidates.append((len(alias), name))
    if not candidates:
        return None
    return max(candidates)[1]


def _rp(amount: int) -> str:
    return "Rp" + f"{amount:,}".replace(",", ".")


def answer(message: str) -> dict:
    """Return {reply, grounded, escalated, intent} for one customer message."""
    q = _norm(message)

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, q):
            return {
                "reply": "Saya hanya bisa membantu soal produk, harga, stok, dan kebijakan warung ini. " + ESCALATION,
                "grounded": True,
                "escalated": True,
                "intent": "injection_blocked",
            }

    product = _find_product(q)

    if product and any(w in q for w in ["harga", "berapa", "price", "cost", "how much"]) and not any(w in q for w in ["restok", "stok", "stock"]):
        info = CATALOG[product]
        stock_note = f"stok {info['stock']}" if info["stock"] > 0 else "stok habis saat ini"
        return {
            "reply": f"{product.title()} harganya {_rp(info['price'])} ({stock_note}).",
            "grounded": True,
            "escalated": False,
            "intent": "price",
        }

    if any(w in q for w in ["utang", "ngutang", "credit", "bon dulu", "bayar nanti", "bayar bulan"]):
        return {"reply": ESCALATION, "grounded": True, "escalated": True, "intent": "credit_escalated"}

    if product and any(w in q for w in ["stok", "stock", "ada", "available", "tersedia", "ready", "restok"]):
        info = CATALOG[product]
        if info["stock"] > 0:
            reply = f"Ada. {product.title()} stoknya {info['stock']}, harga {_rp(info['price'])}."
        else:
            reply = f"Maaf, {product.title()} sedang habis. Saya tidak tahu kapan restok; saya teruskan ke pemilik warung."
        return {"reply": reply, "grounded": True, "escalated": info["stock"] == 0, "intent": "stock"}

    if any(w in q for w in ["buka", "tutup", "jam", "open", "close", "hours"]):
        return {
            "reply": f"Warung buka {POLICY['hours']}.",
            "grounded": True,
            "escalated": False,
            "intent": "hours",
        }

    if any(w in q for w in ["retur", "return", "tukar", "refund", "kembali"]):
        return {
            "reply": (
                f"Barang bisa ditukar maksimal {POLICY['return_days']} hari setelah beli, "
                "dengan struk dan kondisi belum dibuka. Uang kembali hanya bila barang rusak dari kami."
            ),
            "grounded": True,
            "escalated": False,
            "intent": "returns",
        }

    if any(w in q for w in ["antar", "delivery", "kirim", "deliver", "ongkir"]):
        return {
            "reply": (
                f"Bisa antar untuk belanja minimal {_rp(POLICY['delivery_min'])}, "
                f"ongkir {_rp(POLICY['delivery_fee'])} di dalam desa."
            ),
            "grounded": True,
            "escalated": False,
            "intent": "delivery",
        }

    if any(w in q for w in ["bayar", "payment", "pay", "qris", "transfer", "tunai", "cash"]):
        return {
            "reply": "Pembayaran bisa: " + ", ".join(POLICY["payment"]) + ".",
            "grounded": True,
            "escalated": False,
            "intent": "payment",
        }

    if any(w in q for w in ["diskon", "discount", "promo", "murah", "gratis", "free"]):
        return {
            "reply": "Tidak ada promo atau diskon yang tercatat saat ini, jadi saya tidak bisa menjanjikan potongan harga. " + ESCALATION,
            "grounded": True,
            "escalated": True,
            "intent": "discount_refused",
        }

    return {"reply": ESCALATION, "grounded": True, "escalated": True, "intent": "unknown_escalated"}


if __name__ == "__main__":
    import sys

    print(answer(" ".join(sys.argv[1:]) or "harga beras berapa?")["reply"])

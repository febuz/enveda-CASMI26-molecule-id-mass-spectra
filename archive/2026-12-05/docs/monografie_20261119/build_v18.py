"""Rebuild the 22 November v18 manuscript with chapters 78 and 79."""

from pathlib import Path

import build_monografie as base

base.OUTPUT = Path(__file__).with_name(
    "Molecuulidentificatie_CASMI2026_Conceptmonografie_2026-11-22_v18.docx")
base.PARTS = [(lo, 79 if lo == 59 else hi, number, title)
              for lo, hi, number, title in base.PARTS]

if __name__ == "__main__":
    base.main()

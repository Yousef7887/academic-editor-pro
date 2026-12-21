#!/usr/bin/env python3
"""Run Academic Editor Pro | المحرّر الأكاديمي (formerly Humanizer Academic Pro) from a source checkout or a skill bundle: python scripts/hap.py --help"""
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
for candidate in (here, here.parent / "src"):
    if (candidate / "humanizer_academic").is_dir():
        sys.path.insert(0, str(candidate))
        break

from humanizer_academic.cli import main  # noqa: E402

sys.exit(main())

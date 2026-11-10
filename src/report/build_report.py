"""Write report/main.tex from the template by placing each generated table inline.

    python -m src.report.build_report
"""
from __future__ import annotations

import re

from src.config import REPORT


def main() -> None:
    """Copy the LaTeX template to main.tex with each generated table pasted in, so main.tex stands alone on Overleaf."""
    template = (REPORT / "main.template.tex").read_text()
    inline = lambda m: (REPORT / m.group(1)).read_text().rstrip("\n")
    (REPORT / "main.tex").write_text(re.sub(r"\\input\{(tables/[^}]+)\}", inline, template))


if __name__ == "__main__":
    main()

"""Generate sample regulatory PDF documents for demo purposes."""

from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

BASE = Path(__file__).resolve().parent.parent / "data" / "regulations"

DOCUMENTS = {
    "port_regulations.pdf": {
        "title": "DEMO / SAMPLE REGULATION — Port Authority Maritime Code",
        "jurisdiction": "Port Authority",
        "clauses": [
            "Section 1: Port Authority regulations take precedence within designated port jurisdiction boundaries.",
            "Section 2: No Anchoring — Vessels shall not anchor within port limits without explicit permission from the Port Master.",
            "Section 3: Speed Limit — All vessels approaching port channels must not exceed 10 knots.",
            "Section 4: Port Entry Required — Commercial vessels must obtain port entry clearance before entering restricted waters.",
            "Section 5: In case of conflict between port regulations and regional transit rules, port authority jurisdiction prevails within port boundaries.",
        ],
    },
    "regional_maritime_code.pdf": {
        "title": "DEMO / SAMPLE REGULATION — Regional Maritime Council Code",
        "jurisdiction": "Regional Council",
        "clauses": [
            "Article 1: Regional Council establishes transit corridors for safe vessel passage.",
            "Article 2: Permitted Transit — Vessels may transit regional corridors at moderate speed without special clearance.",
            "Article 3: No Fishing — Commercial fishing is prohibited in designated marine reserves.",
            "Article 4: Regional rules apply outside port authority jurisdiction unless superseded by port regulations.",
            "Article 5: Seasonal validity — Restrictions may vary by season as published in regional notices.",
        ],
    },
    "un_maritime_convention.pdf": {
        "title": "DEMO / SAMPLE REGULATION — UN Maritime Convention Framework",
        "jurisdiction": "UN Convention",
        "clauses": [
            "Chapter 1: UN Convention establishes baseline maritime safety and environmental standards.",
            "Chapter 2: Restricted Zone — Member states may designate environmental protection zones.",
            "Chapter 3: Jurisdictional precedence — National and port authorities may impose stricter local regulations.",
            "Chapter 4: Environmental restrictions — Discharge and anchoring may be limited in sensitive areas.",
            "Chapter 5: Conflict resolution — When regulations overlap, the most specific applicable jurisdiction takes precedence.",
        ],
    },
}


def generate_pdf(path: Path, title: str, clauses: list[str]):
    path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(path), pagesize=letter)
    width, height = letter
    y = height - 72
    c.setFont("Helvetica-Bold", 14)
    c.drawString(72, y, title)
    y -= 30
    c.setFont("Helvetica-Oblique", 10)
    c.drawString(72, y, "THIS IS A DEMO/SAMPLE DOCUMENT — NOT OFFICIAL LEGAL ADVICE")
    y -= 40
    c.setFont("Helvetica", 11)
    for clause in clauses:
        lines = []
        words = clause.split()
        line = ""
        for word in words:
            test = f"{line} {word}".strip()
            if c.stringWidth(test, "Helvetica", 11) < width - 144:
                line = test
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
        for ln in lines:
            if y < 72:
                c.showPage()
                y = height - 72
                c.setFont("Helvetica", 11)
            c.drawString(72, y, ln)
            y -= 16
        y -= 10
    c.save()


def main():
    for filename, meta in DOCUMENTS.items():
        generate_pdf(BASE / filename, meta["title"], meta["clauses"])
        print(f"Generated {filename}")


if __name__ == "__main__":
    main()

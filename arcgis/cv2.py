#!/usr/bin/env python3
"""Print project information from the CSV produced by har2.py.
Usage: python3 cv2.py a.csv
"""
import csv
import sys

# Codurile sunt asociate titlurilor, nu poziției rândului în CSV.
PROJECT_CODES = {
	"Proiectare și Execuție Autostrada A8 Târgu Mureș - Târgu Neamț, Lot 1D Joseni - Ditrău": "A8_ML1D",
	"Proiectare și Execuție Autostrada Transilvania A3, Secțiunea 3C Suplacu de Barcău - Borș, Subsecțiunea 3C2 Chiribiș - Biharia": "A3_CB",
}

# Proiecte lăsate intenționat fără cod (titlurile exacte din CSV).
NELEGATE = {
	"Proiectare și Execuție extindere platformă Autostradă și Amenajare Spații de Servicii, Subsecțiunea 3C2 Chiribiș-Biharia",
	"Proiectare și Execuție Nod rutier A3 - DN1P (Spinuș), Secțiunea 3C Suplacu de Barcău - Borș, Subsecțiunea 3C2 Chiribiș-Biharia",
}


def main():
    if len(sys.argv) != 2:
        sys.exit(f"Usage: {sys.argv[0]} file.csv")

    csv_path = sys.argv[1]
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    required = {"title_clean", "completion_pct", "modified"}
    if rows:
        missing = required - rows[0].keys()
        if missing:
            sys.exit("Missing CSV columns: " + ", ".join(sorted(missing)))

    percentages = []
    fara_legatura = 0
    print(f"Proiecte: {len(rows)}\n")
    for i, row in enumerate(rows, start=1):
        title = row["title_clean"].strip()
        pct = row["completion_pct"].strip()
        modified = row["modified"].strip()
        code = PROJECT_CODES.get(title)
        if code is None:
            if title in NELEGATE:
                code = "nelegate"
            else:
                code = "(fără legătură)"
                fara_legatura += 1
        print(f"{i}. {title}")
        print(f"   Legătură: {code}")
        print(f"   Stadiu: {pct + '%' if pct else 'n/a'}")
        print(f"   Modificat: {modified or 'n/a'}")
        if pct:
            try:
                percentages.append(float(pct.replace(",", ".")))
            except ValueError:
                print(f"   Atenție: procent invalid ({pct!r})")

    if percentages:
        print(f"\nMedia stadiului: {sum(percentages) / len(percentages):.1f}%")
        print(f"Interval: {min(percentages):g}%–{max(percentages):g}%")
    else:
        print("\nNu există procente valide pentru calculul rezumatului.")

    # Fișier TSV pentru copiere/deschidere directă în OpenOffice Calc.
    tsv_rows = []
    for row in rows:
        title = row["title_clean"].strip()
        pct = row["completion_pct"].strip()
        code = PROJECT_CODES.get(title, "")
        if not pct or not code:
            continue
        try:
            pct_text = f"{float(pct.replace(',', '.')):.2f}".replace(".", ",")
        except ValueError:
            continue
        tsv_rows.append(f"{pct_text}%\t{code}")
    with open("a.txt", "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(tsv_rows) + "\n")
    print("Tabelul cu taburi -> a.txt")

    if fara_legatura:
        print(f"Proiecte fără legătură: {fara_legatura}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

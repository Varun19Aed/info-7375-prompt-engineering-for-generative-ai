import csv
from pathlib import Path

path = Path("reports/heldout.csv")

with path.open(newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    fields = reader.fieldnames
    rows = list(reader)

print("Enter one judgment per line.")
print("Format: number, verdict, reason")
print("Verdicts: 1, 0, u")
print("Enter DONE when finished.\n")

updates = {}

while True:
    line = input().strip()

    if line.upper() == "DONE":
        break

    try:
        number, verdict, reason = line.split(",", 2)
        index = int(number) - 1
        verdict = verdict.strip().lower()

        if not 0 <= index < len(rows):
            raise ValueError("Invalid posting number")

        if verdict not in ("0", "1", "u"):
            raise ValueError("Invalid verdict")

        if not reason.strip():
            raise ValueError("Missing reason")

        updates[index] = (
            "uncertain" if verdict == "u" else verdict,
            reason.strip()
        )

    except ValueError as e:
        print("Invalid entry:", e)

for index, (verdict, reason) in updates.items():
    rows[index]["human_relevant"] = verdict
    rows[index]["reason"] = reason

with path.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

completed = sum(
    bool(r["human_relevant"].strip())
    for r in rows
)

print(f"Saved {len(updates)} judgments.")
print(f"Completed: {completed}/{len(rows)}")

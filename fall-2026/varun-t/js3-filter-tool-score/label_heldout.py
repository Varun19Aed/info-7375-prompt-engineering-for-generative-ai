import csv
from pathlib import Path

path = Path("reports/heldout.csv")

with path.open(newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    fields = reader.fieldnames
    rows = list(reader)

def save():
    temp = path.with_suffix(".tmp")
    with temp.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)

for i, row in enumerate(rows, 1):
    if row.get("human_relevant", "").strip():
        continue

    print("\n" + "=" * 60)
    print(f"Posting {i}/{len(rows)}")
    print("Title:", row["title"])
    print("Location:", row["location"])
    print("\nDescription:")
    print(row.get("description") or "Not available")

    while True:
        verdict = input(
            "\n1=Relevant, 0=Irrelevant, U=Uncertain, Q=Quit: "
        ).strip().lower()

        if verdict in ("1", "0", "u", "q"):
            break

    if verdict == "q":
        break

    reason = ""
    while not reason:
        reason = input("Short reason: ").strip()

    row["human_relevant"] = (
        "uncertain" if verdict == "u" else verdict
    )
    row["reason"] = reason
    save()

    print("Saved.")

completed = sum(
    bool(r.get("human_relevant", "").strip())
    for r in rows
)

print(f"\nCompleted: {completed}/{len(rows)}")

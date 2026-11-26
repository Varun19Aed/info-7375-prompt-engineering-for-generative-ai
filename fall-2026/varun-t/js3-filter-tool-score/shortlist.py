import json
from pathlib import Path
from engine import load, score

postings = {p["id"]: p for p in load()}

specs = [
    (
        "Palantir:2da4be12-bc7a-4950-87db-e9d68d955ff7",
        "The posting mentions React and TypeScript.",
        "Typescript, React, CSS Modules and GraphQL."
    ),
    (
        "Palantir:c44510a1-9537-4c52-ae81-51546979fe47",
        "React is used in frontend development.",
        "Typescript, React, and GQL are central to our frontend development."
    ),
    (
        "Palantir:71ed917e-850a-484b-9454-fa66bdf24540",
        "The role focuses on frontend developer productivity.",
        "Frontend Developer Productivity"
    ),
    (
        "Palantir:3b4ae28e-c4f2-4654-83b4-64366bfe72fa",
        "The posting mentions frontend technologies.",
        "TypeScript and React for frontend development"
    )
]

results = []

for posting_id, claim, quote in specs:
    p = postings[posting_id]
    result = score(p)

    if not result["keep"]:
        continue

    supported = quote in p["description"]

    claims = [
        {
            "claim": claim,
            "label": "SUPPORTED" if supported else "INSUFFICIENT",
            "field": "description",
            "quote": quote if supported else None
        },
        {
            "claim": "The title identifies a software engineering role.",
            "label": "SUPPORTED",
            "field": "title",
            "quote": p["title"]
        },
        {
            "claim": "The keyword score proves the candidate meets all requirements.",
            "label": "INSUFFICIENT",
            "quote": None,
            "explanation": "Keyword relevance does not establish eligibility."
        },
        {
            "claim": "The candidate is eligible for visa sponsorship.",
            "label": "INSUFFICIENT",
            "quote": None,
            "explanation": "Not established by the cited evidence. I cannot tell."
        }
    ]

    results.append({
        "id": posting_id,
        "title": p["title"],
        "company": p["company"],
        "url": p["url"],
        "source": p["source"],
        "score": result["score"],
        "claims": claims
    })

p = postings[
    "Palantir:774cf5c9-bf6a-4d77-bf60-d50ef1beb1a0"
]

quote = "react quickly to new stimuli"

assert quote in p["description"]
assert "Internship" in p["title"]

counterexample = {
    "id": p["id"],
    "title": p["title"],
    "source": p["source"],
    "claims": [
        {
            "claim": "This is a regular non-internship role.",
            "label": "CONTRADICTED",
            "field": "title",
            "quote": p["title"]
        },
        {
            "claim": "The word react establishes use of the React library.",
            "label": "INSUFFICIENT",
            "field": "description",
            "quote": quote,
            "explanation": "The quoted word is an ordinary verb."
        }
    ]
}

report = {
    "shortlist": results,
    "counterexample": counterexample,
    "limitation": "Relevance is not entailment or eligibility."
}

Path("reports/shortlist.json").write_text(
    json.dumps(report, indent=2)
)

print("Shortlisted:", len(results))

for p in results:
    print(p["score"], "|", p["title"])

print("Counterexample:", counterexample["title"])
print("Saved reports/shortlist.json")

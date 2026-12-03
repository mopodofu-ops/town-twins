"""Build towns.json, questions.json and ground_truth.csv from real MA election data.

Sources (downloaded from electionstats.state.ma.us, Office of the MA Secretary of State):
  data/raw/bq_<id>.csv   - town-level results for 18 statewide ballot questions, 2016-2024
  data/raw/pres2024.csv  - town-level 2024 presidential results

Ground truth = Yes / (Yes + No) among residents who voted on the question, per town.
That is what real residents actually said, so we can score each town's AI against it.
Later, Berkshire Pulse panel results drop into the same ground_truth.csv schema.
"""
import csv
import json
from pathlib import Path

RAW = Path(__file__).parent / "raw"
OUT = Path(__file__).parent

# name in election CSV -> display name
BERKSHIRE = {
    "Adams": "Adams", "Alford": "Alford", "Becket": "Becket", "Cheshire": "Cheshire",
    "Clarksburg": "Clarksburg", "Dalton": "Dalton", "Egremont": "Egremont", "Florida": "Florida",
    "Great Barrington": "Great Barrington", "Hancock": "Hancock", "Hinsdale": "Hinsdale",
    "Lanesborough": "Lanesborough", "Lee": "Lee", "Lenox": "Lenox", "Monterey": "Monterey",
    "Mount Washington": "Mount Washington", "N. Adams": "North Adams", "New Ashford": "New Ashford",
    "New Marlborough": "New Marlborough", "Otis": "Otis", "Peru": "Peru", "Pittsfield": "Pittsfield",
    "Richmond": "Richmond", "Sandisfield": "Sandisfield", "Savoy": "Savoy", "Sheffield": "Sheffield",
    "Stockbridge": "Stockbridge", "Tyringham": "Tyringham", "W. Stockbridge": "West Stockbridge",
    "Washington": "Washington", "Williamstown": "Williamstown", "Windsor": "Windsor",
}

# Ballot-question id -> (year, plain-language survey wording, short label)
QUESTIONS = {
    7295: (2016, "Should Massachusetts allow one additional slot-machine gaming parlor license?", "Extra slot parlor"),
    7294: (2016, "Should Massachusetts allow up to 12 new or expanded charter schools per year?", "Expand charter schools"),
    7296: (2016, "Should Massachusetts ban the sale of eggs, pork and veal from animals confined in cages or crates too small to turn around?", "Cage-free farm animals"),
    7297: (2016, "Should recreational marijuana be legal, regulated and taxed for adults 21 and older?", "Legalize recreational marijuana"),
    7303: (2018, "Should the state set legal limits on how many patients a hospital nurse can be assigned at once?", "Nurse-patient limits"),
    7304: (2018, "Should Massachusetts create a citizens commission to push for a constitutional amendment overturning Citizens United (limiting corporate political spending)?", "Overturn Citizens United commission"),
    7305: (2018, "Should Massachusetts keep its law banning discrimination based on gender identity in public places such as restaurants and stores?", "Keep transgender protections"),
    7343: (2020, "Should car owners and independent repair shops get access to the wireless diagnostic data from vehicles (a 'right to repair' law)?", "Auto right-to-repair"),
    7344: (2020, "Should Massachusetts use ranked-choice voting for most state and federal elections?", "Ranked-choice voting"),
    7390: (2022, "Should Massachusetts add a 4% tax on household income above $1 million, earmarked for education and transportation?", "Millionaires tax"),
    7391: (2022, "Should dental insurers be required to spend at least 83% of premiums on patient care?", "Dental insurance rules"),
    7392: (2022, "Should the state raise the cap on beer and wine licenses a single store chain may hold, while phasing down full liquor licenses and banning self-checkout alcohol sales?", "Liquor license changes"),
    7393: (2022, "Should Massachusetts keep the law letting residents get a driver's license regardless of immigration status?", "Licenses regardless of immigration status"),
    11620: (2024, "Should the state auditor be allowed to audit the Massachusetts Legislature?", "Auditor can audit Legislature"),
    11621: (2024, "Should passing the MCAS test stop being a requirement for a high school diploma?", "Drop MCAS graduation requirement"),
    11622: (2024, "Should rideshare drivers (Uber, Lyft) be allowed to form a union and bargain collectively?", "Rideshare driver unions"),
    11623: (2024, "Should adults 21 and older be allowed to use certain natural psychedelics, such as psilocybin mushrooms, in supervised settings?", "Legalize natural psychedelics"),
    11624: (2024, "Should the minimum wage for tipped workers gradually rise to the full state minimum wage?", "Raise tipped minimum wage"),
}


def num(s):
    s = (s or "").replace(",", "").strip()
    return int(s) if s else 0


def main():
    towns = {}
    for row in csv.DictReader(open(RAW / "pres2024.csv")):
        name = row["City/Town"]
        if name not in BERKSHIRE:
            continue
        harris, trump = num(row["Harris/ Walz"]), num(row["Trump/ Vance"])
        towns[BERKSHIRE[name]] = {
            "name": BERKSHIRE[name],
            "votes_cast_2024": num(row["Total Votes Cast"]),
            "harris_share_2024": round(100 * harris / (harris + trump), 1),
        }
    assert len(towns) == 32, len(towns)

    rows, qlist = [], []
    for qid, (year, text, label) in QUESTIONS.items():
        qlist.append({"id": f"MA{year}-{qid}", "year": year, "text": text, "label": label,
                      "source": f"https://electionstats.state.ma.us/ballot_questions/view/{qid}/"})
        for r in csv.DictReader(open(RAW / f"bq_{qid}.csv")):
            name = r["Locality"]
            if name not in BERKSHIRE:
                continue
            yes, no = num(r["Yes"]), num(r["No"])
            rows.append({"town": BERKSHIRE[name], "question_id": f"MA{year}-{qid}",
                         "yes_pct": round(100 * yes / (yes + no), 2), "n": yes + no,
                         "source": "MA ballot result"})
    assert len(rows) == 32 * 18, len(rows)

    json.dump(sorted(towns.values(), key=lambda t: -t["votes_cast_2024"]),
              open(OUT / "towns.json", "w"), indent=1)
    json.dump(qlist, open(OUT / "questions.json", "w"), indent=1)
    with open(OUT / "ground_truth.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["town", "question_id", "yes_pct", "n", "source"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(towns)} towns, {len(qlist)} questions, {len(rows)} ground-truth rows")


if __name__ == "__main__":
    main()

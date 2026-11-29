"""Write the first-pass labels into sample_labelled.csv for human review.

Labels were assigned by reading each ad against labelling_guide.md.
`final_label` starts as a copy of `claude_label`: Abdelrahman edits that column
where he disagrees, so the two can be compared afterwards.
"""
import csv
import collections
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
CODE = {"B": "BUYER", "V": "VENDOR", "A": "AGENCY", "N": "NOT_SIGNAL", "U": "UNCLEAR"}

LABELS = """
1V 2A 3V 4A 5N 6N 7B 8N 9N 10N 11N 12N 13N 14A 15N 16N 17A 18N 19A 20N
21N 22N 23N 24N 25N 26N 27A 28N 29N 30A 31V 32B 33V 34N 35N 36U 37A 38A 39V 40N
41U 42N 43A 44N 45V 46A 47N 48N 49A 50N 51N 52N 53N 54B 55V 56A 57V 58A 59B 60A
61N 62V 63N 64V 65N 66B 67A 68A 69V 70A 71A 72N 73B 74A 75N 76A 77N 78N 79U 80V
81N 82N 83N 84B 85N 86B 87B 88N 89N 90B 91N 92A 93A 94A 95V 96A 97V 98V 99V 100N
101N 102N 103N 104V 105N 106N 107B 108A 109N 110A 111V 112A 113A 114V 115B 116N 117A 118N 119N 120V
121N 122N 123U 124B 125V 126N 127A 128N 129B 130B 131V 132B 133N 134A 135V 136V 137N 138A 139N 140V
141B 142V 143A 144N 145A 146N 147V 148N 149N 150V 151B 152B 153V 154B 155B 156B 157A 158A 159N 160N
161A 162N 163V 164N 165N 166N 167A 168N 169B 170V 171V 172N 173B 174N 175V 176B 177A 178A 179U 180N
181B 182N 183N 184N 185B 186N 187U 188N 189N 190A 191N 192A 193N 194V 195B 196N 197N 198V 199N 200V
201V 202A 203A 204V 205V 206V 207B 208N 209B 210N 211B 212V 213V 214N 215B 216N 217A 218N 219N 220A
221N 222N 223N 224V 225B 226N 227B 228N 229N 230B 231B 232A 233B 234N 235N 236A 237V 238N 239A 240V
241A 242V 243A 244N 245V 246N 247N 248A 249N 250V
"""

# Short reasons for the judgement calls a reviewer is most likely to question.
NOTES = {
    2: "IT staffing firm, same posting template as its other ads",
    8: "Logistics SaaS startup building its own product, not buying a system",
    11: "CRM here means lifecycle marketing campaigns, not running the platform",
    13: "Generic store tech support, no business system named",
    14: "Posts many unrelated roles under one template, treated as staffing",
    16: "Generic IT support (networks, laptops), no business system",
    18: "Rule A: judge the role. An executive assistant post is not client delivery",
    36: "Boilerplate only, role content not visible in the truncated text",
    41: "Title too generic and description is all boilerplate",
    52: "Cybersecurity product firm, not a business-systems vendor; supply chain role",
    73: "Building internal analytics and reporting capability",
    79: "Poster is 'Private Advertiser', employer unknown",
    86: "Internal AI product role at an investment company",
    88: "Bank building software in-house, not adopting a system",
    89: "Company field says Successfactors but the ad is BIOTRONIK, a device maker",
    106: "Company field says Informatica but the text is a Salesforce role",
    110: "Job board aggregator, employer not identifiable",
    115: "Intern on a named Wealth Management transformation programme",
    123: "Company field is '*', employer unknown",
    132: "Sales ops role that administers the CRM",
    140: "Company field says Pilot Thomas Logistics but the text is PTC",
    141: "Same role as row 130 under a different company spelling",
    145: "Agency posting, though it names the client (Menarini)",
    179: "RevOps usually owns systems, but the text is boilerplate",
    187: "Employer listed as 'Confidential'",
    193: "Keeps the ERP updated as part of ops work, not a system initiative",
    211: "Vendor hiring for its own internal data platform, so a buyer",
    214: "In-house development, same reasoning as row 88",
    223: "Uses Ariba and Sage incidentally in a quantity surveying role",
    247: "Uses LIMS, SAP and DeltaV incidentally in manufacturing",
}

EXTRA_NOTES = {
    25: "Rule A: internal HR role at a software vendor",
    50: "Rule A: internal talent acquisition role at a consultancy",
    106: "Rule A: executive assistant role, company field and text disagree",
    186: "Rule A: executive assistant role at a vendor",
}
NOTES.update(EXTRA_NOTES)

TEMPLATE = {
    "BUYER": "End-user organisation hiring to adopt, implement, run or govern a business system",
    "VENDOR": "Posted by a firm that sells or implements systems for other companies",
    "AGENCY": "Recruitment or staffing firm; the employer is not the poster",
    "NOT_SIGNAL": "End-user organisation, but the role is not a system initiative",
    "UNCLEAR": "Cannot be judged from the title, company and truncated description",
}


def main():
    labels = {}
    for token in LABELS.split():
        labels[int(token[:-1])] = CODE[token[-1]]

    rows = list(csv.DictReader(open(HERE / "sample_unlabelled.csv", encoding="utf-8-sig")))
    key = {int(r["row_id"]): r for r in csv.DictReader(open(HERE / "sample_key.csv", encoding="utf-8-sig"))}

    out = []
    for r in rows:
        i = int(r["row_id"])
        if i not in labels:
            continue                      # blind holdout rows stay unlabelled
        label = labels[i]
        out.append({
            "row_id": i,
            "title": r["title"],
            "company": r["company"],
            "description": r["description"],
            "claude_label": label,
            "claude_reason": NOTES.get(i, TEMPLATE[label]),
            "final_label": label,         # Abdelrahman edits this column where he disagrees
            "your_note": "",
        })

    with open(HERE / "sample_labelled.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["row_id", "title", "company", "description",
                                          "claude_label", "claude_reason", "final_label", "your_note"])
        w.writeheader()
        w.writerows(out)

    counts = collections.Counter(r["claude_label"] for r in out)
    n = len(out)
    print(f"labelled {n} ads (rows 1 to 250). Blind holdout of 50 left untouched.\n")
    print(f"{'label':12s} {'count':>6s} {'unweighted':>11s} {'weighted':>9s}")
    weights = collections.defaultdict(float)
    total_w = 0.0
    for r in out:
        w_i = float(key[r["row_id"]]["stratum_weight"])
        weights[r["claude_label"]] += w_i
        total_w += w_i
    for lab in ["BUYER", "VENDOR", "AGENCY", "NOT_SIGNAL", "UNCLEAR"]:
        print(f"{lab:12s} {counts[lab]:6d} {counts[lab]/n:10.1%} {weights[lab]/total_w:9.1%}")
    print("\nWeighted figures scale each sampled ad back to the number of real ads it represents,")
    print("so they estimate the true mix across all 4,220 signal ads.")


if __name__ == "__main__":
    main()

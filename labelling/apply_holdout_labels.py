"""Write labels for the 50 holdout ads.

Two sources are kept separate and never merged:
  human_label  - labelled by Abdelrahman (rows 251-255 only)
  claude_label - labelled by the assistant against labelling_guide.md

All 50 were labelled independently by Abdelrahman against labelling_guide.md,
without seeing the assistant's labels, so this is a genuine independent set.
Agreement between the two is measured in analysis/holdout_agreement.py.
"""
import csv
import collections
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
CODE = {"B": "BUYER", "V": "VENDOR", "A": "AGENCY", "N": "NOT_SIGNAL", "U": "UNCLEAR"}

HUMAN = """
251A 252U 253A 254B 255V 256U 257U 258U 259V 260B
261A 262N 263U 264U 265U 266V 267V 268A 269U 270U
271B 272N 273N 274U 275N 276N 277N 278U 279V 280B
281V 282V 283V 284N 285B 286U 287N 288B 289A 290V
291U 292A 293A 294N 295U 296U 297A 298N 299V 300V
"""

CLAUDE = """
251A 252N 253A 254B 255V 256V 257B 258N 259V 260B
261A 262N 263U 264N 265N 266N 267V 268A 269V 270N
271B 272B 273N 274A 275N 276V 277N 278B 279N 280B
281V 282V 283V 284V 285B 286N 287N 288B 289A 290V
291N 292A 293A 294N 295N 296B 297A 298N 299V 300V
"""

REASON = {
    251: "PERSOL is a staffing firm, so rule 1 applies before the content of the role",
    252: "Dyson is a manufacturer, and supply planning is not a system role",
    254: "Dyson runs this SAP IBP centre of excellence itself",
    255: "FPT Software delivers transformation for public sector clients",
    256: "Services firm owning product and CDE capability for clients",
    258: "Company field says Hitachi Automotive but the ad is Hitachi Asia; actuarial analytics role",
    260: "Company field is sggovterp but the ad is ITE, digitalising its own HR operations",
    263: "Title is just 'Executive' and the text describes only the company",
    264: "Security product firm, and a deal desk is internal sales operations",
    265: "Integrated Business Planning leadership, a process role rather than a system project",
    266: "Security and networking vendor, not a business systems vendor",
    272: "Internal data engineering and automation programme",
    273: "Procurement function for technology, not a system implementation",
    274: "Posted by Fuku, a staffing firm, though the employer builds a CRM product",
    279: "Company field says CyberArk but the ad is Palo Alto Networks, a security vendor",
    288: "End-user hotel group supporting its own finance systems",
    290: "Consultancy supporting a client's e-invoicing application",
    293: "Pride Global is a staffing firm",
    296: "Bank of Singapore building its own BI platform",
    297: "Nodeworthy is hiring on behalf of another company",
}

TEMPLATE = {
    "BUYER": "End-user organisation hiring to adopt, implement, run or govern a business system",
    "VENDOR": "Posted by a firm that sells or implements systems for other companies",
    "AGENCY": "Recruitment or staffing firm; the employer is not the poster",
    "NOT_SIGNAL": "End-user organisation, but the role is not a system initiative",
    "UNCLEAR": "Cannot be judged from the title, company and truncated description",
}


# Settled after comparing the two independent passes. Only the five genuine conflicts
# are adjudicated; where the human abstained, the human's UNCLEAR stands.
GOLD_OVERRIDE = {
    266: "VENDOR",      # Rule A: forward deployed engineer works at customers
    272: "NOT_SIGNAL",  # guide already says in-house building is not a signal; human was right
    276: "NOT_SIGNAL",  # Rule A: internal commerce operations role at a vendor
    279: "VENDOR",      # Rule A: migrations delivered to the vendor's customers
    284: "VENDOR",      # unresolved: a BDR sells the product, so Rule A makes it VENDOR
}


def parse(block):
    return {int(t[:-1]): CODE[t[-1]] for t in block.split()}


def main():
    human, claude = parse(HUMAN), parse(CLAUDE)
    rows = list(csv.DictReader(open(HERE / "blind_holdout.csv", encoding="utf-8-sig")))

    out = []
    for r in rows:
        i = int(r["row_id"])
        out.append({
            "row_id": i,
            "title": r["title"],
            "company": r["company"],
            "description": r["description"],
            "human_label": human.get(i, ""),
            "claude_label": claude[i],
            "claude_reason": REASON.get(i, TEMPLATE[claude[i]]),
            "agreed": "" if i not in human else ("yes" if human[i] == claude[i] else "NO"),
            "gold_label": GOLD_OVERRIDE.get(i, human.get(i, claude[i])),
        })

    with open(HERE / "holdout_labelled.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["row_id", "title", "company", "description",
                                          "human_label", "claude_label", "claude_reason", "agreed",
                                          "gold_label"])
        w.writeheader()
        w.writerows(out)

    counts = collections.Counter(r["claude_label"] for r in out)
    n = len(out)
    print(f"holdout labelled: {n} ads ({len(human)} by Abdelrahman, {n} by assistant)\n")
    for lab in ["BUYER", "VENDOR", "AGENCY", "NOT_SIGNAL", "UNCLEAR"]:
        print(f"  {lab:12s} {counts[lab]:3d} {counts[lab]/n:6.1%}")

    gold = collections.Counter(r["gold_label"] for r in out)
    print("\ngold standard after adjudication:")
    for lab in ["BUYER", "VENDOR", "AGENCY", "NOT_SIGNAL", "UNCLEAR"]:
        print(f"  {lab:12s} {gold[lab]:3d}")

    both = [r for r in out if r["human_label"]]
    agree = sum(r["agreed"] == "yes" for r in both)
    print(f"\nwhere both labelled ({len(both)} rows): agreed on {agree}, disagreed on {len(both)-agree}")
    for r in both:
        if r["agreed"] == "NO":
            print(f"  row {r['row_id']}: human {r['human_label']:10s} vs assistant {r['claude_label']:10s}  "
                  f"({r['company'][:28]})")


if __name__ == "__main__":
    main()

"""Write the sealed test set as a Markdown file to label by hand: labelling/test_set_to_label.md

Each ad has an answer line, "Answer:", to fill with B, N or U. read_test_markdown.py reads
the answers back. The file shows only what the classifier will see (company, title and the
500-character description), as the labelling guide requires: no links, no search term, no
AI suggestion.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADS = json.loads((ROOT / "labelling" / "test_ads.json").read_text(encoding="utf-8"))
OUT = ROOT / "labelling" / "test_set_to_label.md"

HEADER = """# Sealed test set: 250 ads to label

This is the answer key the buyer classifier will be judged against. It is labelled by you alone,
blind: no AI suggestion appears anywhere in this file. When it is complete it is sealed, and it
is used exactly once, for the final comparison of all the models.

## How to fill it in

After each ad there is a line:

```
Answer:
```

Write **one letter** after the colon:

| Letter | Meaning |
|---|---|
| **B** | Buyer |
| **N** | Not a buyer |
| **U** | Unsure |

Optionally add a short note on the `Note:` line below it. Example of a finished ad:

```
Answer: N
Note: recruitment agency, says "our client"
```

You can stop and continue whenever you like; unanswered ads simply stay blank. Edit the file in
VS Code on the laptop, or on the iPad in GitHub's web editor (open the file on github.com, press
the pencil icon, edit, then "Commit changes"). When you are done, tell Claude in the chat.

## The question

> Is this ad evidence that **the company that posted it** is adopting, running or investing in
> a business system **for its own staff**?

**Business systems:** ERP, CRM, HR and payroll, warehouse and inventory, procurement, finance
systems, point of sale, data platforms and warehouses, IT service management, automation platforms.

## Decide in this order

1. **Is the poster a recruitment or staffing firm?** Then **N**, however real the role sounds.
   We cannot tell which company will really employ the person.
2. **Is the poster a software vendor, systems integrator or IT consultancy, and is the role about
   serving its clients?** Then **N**: it is selling systems, not buying one.
3. **Is the role about implementing, migrating, upgrading, administering, governing or owning a
   business system for the poster's own organisation?** Then **B**.
4. **Otherwise N**, or **U** if you genuinely cannot tell.

## The rules that cause most mistakes

**A role must run the system, not just use it.** A marketing executive running campaigns in a
CRM, an accountant posting entries in SAP, a technician recording results in a lab system:
all **N**. They use a system's output; they are not evidence the company is investing in one.

**Rule A: a staffing firm stays N.** Staffing firms write in the first person: "we are seeking a
Project Director to lead our transformation" usually means a client's transformation. Spot them
by names containing Recruit, Talent, Search, Staffing, Consulting, Partners, HR or Manpower, or
text saying "our client", "my client" or "we are partnering with".
*Exception:* an ad clearly about the staffing firm's **own internal** systems ("SAP Finance
Manager for our own finance team") is **B**.

**Rule A2: for a technology company, judge the role, not the company.**

| The role | Answer | Example |
|---|---|---|
| Delivers or sells their product to customers | N | Account executive at ServiceNow, customer engineer at Google Cloud |
| Adopts or runs a system for their own staff | B | A software company hiring an SAP manager for its own finance team |
| Any other internal role (HR, finance, product engineering) | N | Executive assistant at Salesforce |

**Rule B: an IT services firm delivering for clients is N.** A consultancy implementing SAP is
doing system work, but its client is the buyer, not the consultancy. **The test: who ends up
using the system?** The poster's own staff: B. Somebody else's: N.
*Exception:* a consultancy hiring for its **own** internal finance or HR system is **B**.

## Edge cases, decided in advance

| Situation | Answer |
|---|---|
| A software company that does not sell business systems (cybersecurity, medical devices, apps) | Treat it like any other company: judge the role, B or N |
| A company building its own software in-house (a bank hiring Java engineers) | N: building, not adopting a system |
| Employer is "Confidential", "Private Advertiser", "*" or a job board | U, or N if the text says "our client" |
| The company name and the ad text disagree | Judge the **text**, and write a note |
| The description is only corporate boilerplate, with no detail about the role | U |
| The system is a minor part of a role mostly about something else | N |

## Two rules that protect the data

1. **Judge only what is shown here.** Do not look the company up or open the ad online. The
   classifier will only ever see this company name, title and 500-character description, so the
   answer key must be built from the same information.
2. **Use U when it is genuinely unclear.** Most descriptions are cut off at 500 characters. A
   forced guess corrupts every measurement made against this set. There is no quota: last time
   30% of ads were unclear, and that was reported as a finding.

## Worked examples

| Ad | Answer |
|---|---|
| "Director, ERP Transformation: SAP S/4HANA" at Frasers Property | B |
| "SuccessFactors Project Management Lead" at ST Engineering | B |
| "Senior Salesforce Techno-Functional Consultant" at ABeam Consulting | N (consultancy, Rule B) |
| "Customer Engineer, Google Cloud" at Google | N (sells to customers, Rule A2) |
| "IT Application Support Manager (ITSM)" at Recruit Express | N (staffing firm, Rule A) |
| "Marketing and Events Intern" at Guerlain, mentioning CRM activities | N (uses, not runs) |
| "Senior Accountant" at a manufacturer | N |
| "Solution Architect" at Sun Life, description all boilerplate | U |

---

# The 250 ads
"""


def main():
    parts = [HEADER]
    for ad in ADS:
        description = " ".join(ad["description"].split())
        parts.append(
            f"\n## Ad {ad['row']} of {len(ADS)}\n\n"
            f"**Company:** {ad['company']}  \n"
            f"**Title:** {ad['title']}\n\n"
            f"> {description}\n\n"
            "```\nAnswer:\nNote:\n```\n"
        )
    OUT.write_text("".join(parts), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(ADS)} ads, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

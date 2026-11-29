"""Write the five Hiresight report pages into a Power BI project (.pbip).

Power BI's report format (PBIR) stores every page and visual as a small JSON file, so
the pages in BUILD_GUIDE.md step E can be written by code instead of by hand. The
semantic model (tables, relationships, measures) is left as built in steps B to D.
Each page is embedded on its own website page (option B), so the website, not the
report, carries the navigation.

    python dashboard/build_report.py dashboard/hiresight.Report

Close Power BI Desktop first: it does not notice files changed under it, and saving
from an open copy would overwrite these pages. Then open hiresight.pbip again.
"""

import hashlib
import json
import shutil
import sys
from datetime import date
from pathlib import Path

W, H = 1280, 720
LEFT = 24                       # the website draws the sidebar, so pages use the full width
CONTENT_W = W - LEFT - 24       # 1232
TITLE_W = CONTENT_W - 200       # leaves the top right corner for "Powered by Adzuna"
BLUE, TEXT, MUTED, TINT = "#0F6CBD", "#242424", "#616161", "#EBF3FC"

DEFAULT_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
SCHEMAS = {
    "visual": f"{DEFAULT_SCHEMA}/visualContainer/2.14.0/schema.json",
    "page": f"{DEFAULT_SCHEMA}/page/2.1.0/schema.json",
    "pages": f"{DEFAULT_SCHEMA}/pagesMetadata/1.1.0/schema.json",
}


# --- Small builders for Power BI's expression language ---------------------------------

def lit(value):
    """A literal in Power BI's format: text in single quotes, numbers with a type suffix."""
    if isinstance(value, date):
        return {"expr": {"Literal": {"Value": f"datetime'{value.isoformat()}T00:00:00'"}}}
    if isinstance(value, bool):
        return {"expr": {"Literal": {"Value": "true" if value else "false"}}}
    if isinstance(value, int):
        return {"expr": {"Literal": {"Value": f"{value}L"}}}
    if isinstance(value, float):
        return {"expr": {"Literal": {"Value": f"{value}D"}}}
    return {"expr": {"Literal": {"Value": "'" + value.replace("'", "''") + "'"}}}


def colour(hex_code):
    return {"solid": {"color": lit(hex_code)}}


def props(**kwargs):
    """One formatting object: {"properties": {...}} with every value made a literal."""
    out = {}
    for key, value in kwargs.items():
        out[key] = colour(value) if key.lower().endswith("color") else lit(value)
    return [{"properties": out}]


def column(table, name):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}


def measure(table, name):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}


def projection(field, label=None):
    kind = "Measure" if "Measure" in field else "Column"
    ref = f"{field[kind]['Expression']['SourceRef']['Entity']}.{field[kind]['Property']}"
    out = {"field": field, "queryRef": ref, "nativeQueryRef": field[kind]["Property"]}
    if label:
        out["displayName"] = label
    return out


def name_for(*parts):
    """Stable names, so a rerun overwrites the same files instead of adding new ones."""
    return hashlib.sha1("/".join(parts).encode()).hexdigest()[:20]


# --- Filters ---------------------------------------------------------------------------

def _source(table):
    return [{"Name": "t", "Entity": table, "Type": 0}]


def _col_in_source(name):
    return {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": name}}


def filter_in(table, name, values):
    """Keep rows whose column is one of these values (a ticked list in the Filters pane)."""
    return {
        "name": name_for("filter", table, name, "in"),
        "field": column(table, name),
        "type": "Categorical",
        "filter": {"Version": 2, "From": _source(table), "Where": [{"Condition": {"In": {
            "Expressions": [_col_in_source(name)],
            "Values": [[{"Literal": lit(v)["expr"]["Literal"]}] for v in values]}}}]},
    }


def filter_compare(table, name, kind, value):
    """Advanced filtering: kind 0 equal, 1 greater than, 2 at least, 3 less than, 4 at most.
    A value of None with kind 0, negated, means 'is not blank'."""
    right = {"Literal": {"Value": "null"}} if value is None else lit(value)["expr"]
    condition = {"Comparison": {"ComparisonKind": kind, "Left": _col_in_source(name), "Right": right}}
    if value is None:
        condition = {"Not": {"Expression": condition}}
    return {
        "name": name_for("filter", table, name, str(kind), str(value)),
        "field": column(table, name),
        "type": "Advanced",
        "filter": {"Version": 2, "From": _source(table), "Where": [{"Condition": condition}]},
    }


def filter_top(table, name, by_column, n):
    """Top N: keep the n values of `name` with the largest total of `by_column`."""
    sub_col = {"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": name}}
    by = {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Source": "s"}},
                                                    "Property": by_column}}, "Function": 0}}
    return {
        "name": name_for("filter", table, name, "top", str(n)),
        "field": column(table, name),
        "type": "TopN",
        "filter": {"Version": 2, "From": [
            {"Name": "subquery", "Expression": {"Subquery": {"Query": {
                "Version": 2, "From": [{"Name": "s", "Entity": table, "Type": 0}],
                "Select": [dict(sub_col, Name="field")],
                "OrderBy": [{"Direction": 2, "Expression": by}],
                "Top": n}}}, "Type": 2},
            {"Name": "t", "Entity": table, "Type": 0}],
            "Where": [{"Condition": {"In": {"Expressions": [_col_in_source(name)],
                                            "Table": {"SourceRef": {"Source": "subquery"}}}}}]},
    }


# --- Visuals ---------------------------------------------------------------------------

class Page:
    def __init__(self, key, title, hidden=False):
        self.key, self.title, self.hidden = key, title, hidden
        self.visuals = []
        self.filters = []
        self.binding = None

    def add(self, key, visual_type, x, y, w, h, query=None, objects=None, container=None,
            filters=None, sort=None):
        visual = {"visualType": visual_type, "drillFilterOtherVisuals": True}
        if query:
            visual["query"] = {"queryState": {role: {"projections": items}
                                              for role, items in query.items()}}
            if sort:
                field, direction = sort
                visual["query"]["sortDefinition"] = {
                    "sort": [{"field": field, "direction": direction}], "isDefaultSort": False}
        if objects:
            visual["objects"] = objects
        visual["visualContainerObjects"] = container or {}
        out = {
            "$schema": SCHEMAS["visual"],
            "name": name_for(self.key, key),
            "position": {"x": x, "y": y, "z": len(self.visuals) * 1000, "width": w, "height": h,
                         "tabOrder": len(self.visuals) * 1000},
            "visual": visual,
        }
        if filters:
            out["filterConfig"] = {"filters": filters}
        self.visuals.append(out)


def plain(title=None, pad=4):
    """Container settings: no card frame, little padding; a title only when one is given.
    The theme's 12 to 14 pixels of padding suit charts but squeeze small visuals."""
    out = {"background": props(show=False), "border": props(show=False),
           "dropShadow": props(show=False),
           "padding": props(top=float(pad), bottom=float(pad), left=float(pad * 2),
                            right=float(pad * 2))}
    out["title"] = props(show=True, text=title) if title else props(show=False)
    return out


def framed(title):
    """Container settings for charts and tables: the theme's white card, with a title and
    without the automatic subtitle that repeats the field names."""
    return {"title": props(show=True, text=title), "subTitle": props(show=False)}


def text_box(page, key, x, y, w, h, runs, align=None):
    """runs: list of paragraphs, each a list of (text, font, size, colour[, link])."""
    paragraphs = []
    for para in runs:
        text_runs = []
        for text, font, size, col, *link in para:
            run = {"value": text, "textStyle": {"fontFamily": font, "fontSize": f"{size}pt",
                                                "color": col}}
            if link:
                run["url"] = link[0]
            text_runs.append(run)
        paragraph = {"textRuns": text_runs}
        if align:
            paragraph["horizontalTextAlignment"] = align
        paragraphs.append(paragraph)
    page.add(key, "textbox", x, y, w, h,
             objects={"general": [{"properties": {"paragraphs": paragraphs}}]},
             container=plain(pad=0))


def card(page, key, x, y, w, h, field, size=28, label=True, title=None, fill=None,
         font="Segoe UI Semibold", col=TEXT, pad=4):
    objects = {"labels": props(fontSize=float(size), color=col, fontFamily=font),
               "categoryLabels": props(show=label),
               "wordWrap": props(show=True)}
    container = plain(title, pad)
    if fill:
        container["background"] = [{"properties": {"show": lit(True), "color": colour(fill)}}]
    page.add(key, "card", x, y, w, h, query={"Values": [projection(field)]},
             objects=objects, container=container)


def slicer(page, key, x, y, w, h, field, header, single=False, selected=None, sort=None):
    """selected: the value ticked when the report opens; sort: (field, direction)."""
    objects = {"data": props(mode="Dropdown"),
               "header": props(show=True, text=header, fontColor=MUTED),
               "selection": props(singleSelect=single, selectAllCheckboxEnabled=not single)}
    if selected is not None:
        table_name = field["Column"]["Expression"]["SourceRef"]["Entity"]
        chosen = filter_in(table_name, field["Column"]["Property"], [selected])
        objects["general"] = [{"properties": {"filter": {"filter": chosen["filter"]}}}]
    page.add(key, "slicer", x, y, w, h, query={"Values": [projection(field)]},
             objects=objects, container=plain(pad=2), sort=sort)


def table(page, key, x, y, w, h, columns, title, filters=None, sort=None, url_icon=False,
          widths=None):
    """columns: (field, header) pairs; widths: pixel widths in the same order."""
    objects = {"values": props(wordWrap=True, urlIcon=url_icon),
               "columnHeaders": props(wordWrap=True),
               "total": props(totals=False)}
    if widths:
        objects["columnWidth"] = [
            {"properties": {"value": lit(float(px))},
             "selector": {"metadata": projection(f)["queryRef"]}}
            for (f, _), px in zip(columns, widths)]
    page.add(key, "tableEx", x, y, w, h,
             query={"Values": [projection(f, label) for f, label in columns]},
             objects=objects, container=framed(title), filters=filters, sort=sort)


def columns_across(n, gap=10, x=None, width=None):
    """Split a row into n equal boxes: [(x, width), ...]."""
    x = LEFT if x is None else x
    width = CONTENT_W if width is None else width
    box = (width - gap * (n - 1)) // n
    return [(x + i * (box + gap), box) for i in range(n)]


def header_and_footer(page):
    """The parts every page shares. The website around the report carries the navigation
    (option B, 1 Nov 2026), so a page has no sidebar: only the Adzuna credit, linked to
    Adzuna as their permission requires, freshness, and the full credit line."""
    text_box(page, "powered_by", W - 20 - 180, 16, 180, 26, [[
        ("Powered by Adzuna", "Segoe UI Semibold", 11, BLUE, "https://www.adzuna.sg")]],
        align="right")
    card(page, "refreshed", LEFT, H - 32, 600, 28, measure("Status", "Last refreshed"),
         size=9.0, label=False, font="Segoe UI", col=MUTED, pad=0)
    card(page, "credits", LEFT + 610, H - 32, CONTENT_W - 610, 28, measure("Status", "Credit line"),
         size=9.0, label=False, font="Segoe UI", col=MUTED, pad=0)


def page_title(page, text):
    text_box(page, "title", LEFT, 10, TITLE_W, 40, [[(text, "Segoe UI Semibold", 20, TEXT)]])


# --- The five pages (BUILD_GUIDE.md, step E) -------------------------------------------

def leads_page():
    p = Page("leads", "This week's leads")
    header_and_footer(p)
    card(p, "title", LEFT, 8, TITLE_W, 48, measure("Postings", "Leads title"),
         size=20.0, label=False)
    card(p, "reliability", LEFT, 58, CONTENT_W, 44, measure("Reliability", "Reliability note"),
         size=11.0, label=False, font="Segoe UI", fill=TINT)
    slicers = [
        ("week", column("Postings", "week_label"), "Week starting", True),
        ("system", column("PostingSystems", "system_family"), "System", False),
        ("industry", column("Companies", "industry"), "Industry", False),
        ("seniority", column("Postings", "seniority_band"), "Seniority", False),
        ("registry", column("Companies", "seller_evidence"), "Registry says", False),
    ]
    for (key, field, header, single), (x, w) in zip(slicers, columns_across(5)):
        if key == "week":       # opens on "Latest week"; newest first in the list
            slicer(p, f"slicer_{key}", x, 106, w, 64, field, header, single,
                   selected="Latest week", sort=(field, "Descending"))
        else:
            slicer(p, f"slicer_{key}", x, 106, w, 64, field, header, single)
    numbers = [("buyers", "Likely buyer companies"), ("new", "New this week"),
               ("waiting", "Waiting for AI")]
    for (key, name), (x, w) in zip(numbers, columns_across(3)):
        card(p, f"number_{key}", x, 176, w, 84, measure("Postings", name), pad=2)
    rank = column("Postings", "lead_rank_in_week")
    table(p, "leads", LEFT, 268, CONTENT_W, 410, [
        (rank, "#"),
        (column("Companies", "company_name"), "Company"),
        (column("Companies", "industry"), "Industry"),
        (column("Postings", "title"), "Role"),
        (column("Postings", "system_families"), "Systems"),
        (column("Postings", "ai_reason"), "Why a likely buyer"),
        (measure("Postings", "Seller warning"), "Registry"),
        (column("Postings", "posted_ago"), "Posted"),
        (column("Postings", "hiring_for"), "Hiring for"),
        (column("Postings", "ad_url"), "Ad"),
    ], "Likely buyers, best first (right-click a row, Drill through, Company)",
        filters=[filter_compare("Postings", "lead_rank_in_week", 0, None)],
        sort=(rank, "Ascending"), url_icon=True,
        widths=[36, 165, 130, 200, 120, 250, 95, 80, 80, 40])
    return p


def company_page():
    p = Page("company", "Company", hidden=True)
    header_and_footer(p)
    card(p, "name", LEFT, 8, TITLE_W, 52, column("Companies", "company_name"),
         size=20.0, label=False)
    facts = [("industry", column("Companies", "industry"), "Industry"),
             ("type", column("Companies", "company_type"), "Company type"),
             ("years", column("Companies", "years_registered"), "Years registered"),
             ("warning", measure("Postings", "Registry status"), "Registry"),
             ("bought", column("Companies", "gov_it_awards_bought"), "Government IT awards bought"),
             ("won", column("Companies", "gov_it_awards_won"), "Government IT awards won")]
    for (key, field, title), (x, w) in zip(facts, columns_across(6, gap=8)):
        card(p, f"fact_{key}", x, 68, w, 76, field, size=14.0, label=False, title=title)
    first_on = column("Postings", "first_posted_on")
    table(p, "postings", LEFT, 154, CONTENT_W, 522, [
        (column("Postings", "title"), "Role"),
        (first_on, "First posted"),
        (column("Postings", "ai_verdict"), "AI verdict"),
        (column("Postings", "ai_reason"), "Why"),
        (column("Postings", "posted_ago"), "Posted"),
        (column("Postings", "hiring_for"), "Hiring for"),
        (column("Postings", "ad_url"), "Ad"),
    ], "Every posting from this company, newest first", sort=(first_on, "Descending"),
        url_icon=True, widths=[360, 100, 95, 380, 100, 90, 40])
    drill = {"name": name_for("company", "drill filter"), "field": column("Companies", "company_name"),
             "type": "Categorical", "howCreated": "Drillthrough"}
    p.filters.append(drill)
    p.binding = {"name": name_for("company", "binding"), "type": "Drillthrough",
                 "parameters": [{"name": name_for("company", "parameter"),
                                 "boundFilter": drill["name"],
                                 "fieldExpr": column("Companies", "company_name")}]}
    return p


def market_page():
    p = Page("market", "Market")
    header_and_footer(p)
    page_title(p, "Which systems are in demand? Singapore only")
    text_box(p, "subtitle", LEFT, 48, TITLE_W, 28, [[(
        "Weekly totals also follow Adzuna's overall volume (finding F6)", "Segoe UI", 10, MUTED)]])
    first_full_week = date(2026, 10, 5)     # all 38 search terms from this week on (F6)
    p.add("trend", "lineChart", LEFT, 80, CONTENT_W, 294,
          query={"Category": [projection(column("MarketWeekly", "week_start"))],
                 "Y": [projection(measure("MarketWeekly", "Keyword postings"))],
                 "Series": [projection(column("MarketWeekly", "system_family"))]},
          objects={"categoryAxis": props(axisType="Categorical"),
                   "lineStyles": props(lineChartType="straight")},
          container=framed("Job postings mentioning each system, per week"),
          filters=[filter_compare("MarketWeekly", "week_start", 2, first_full_week)])
    (left_x, half), (right_x, _) = columns_across(2)
    buyers = measure("Postings", "Likely buyer postings")
    p.add("industries", "barChart", left_x, 384, half, 292,
          query={"Category": [projection(column("Companies", "industry"))],
                 "Y": [projection(buyers)],
                 "Tooltips": [projection(measure("Postings", "Share flagged"))]},
          container=framed("Likely buyer postings by industry"),
          filters=[filter_in("Postings", "is_singapore", [True]),
                   filter_compare("Companies", "industry", 0, None)],
          sort=(buyers, "Descending"))
    p.add("new_companies", "columnChart", right_x, 384, half, 292,
          query={"Category": [projection(column("Postings", "first_posted_week"))],
                 "Y": [projection(measure("Postings", "New this week"))]},
          objects={"labels": props(show=True), "categoryAxis": props(axisType="Categorical")},
          container=framed("New likely buyer companies each week"),
          filters=[filter_compare("Postings", "first_posted_week", 2, first_full_week)])
    return p


def partners_page():
    p = Page("partners", "Partners and public sector")
    header_and_footer(p)
    page_title(p, "Who builds these systems, and which agencies are buying")
    (left_x, half), (right_x, _) = columns_across(2)
    table(p, "firms", left_x, 60, half, 616, [
        (column("Companies", "company_name"), "Company"),
        (column("Companies", "seller_evidence"), "Registry says"),
        (column("Companies", "signal_postings_last_30_days"), "System postings, last 30 days"),
        (column("Companies", "system_families"), "Systems"),
    ], "Firms hiring most for system work (top 15)",
        filters=[filter_in("Companies", "seller_evidence",
                           ["IT vendor", "Consultancy", "Government IT supplier"]),
                 filter_top("Companies", "company_name", "signal_postings_last_30_days", 15)],
        sort=(column("Companies", "signal_postings_last_30_days"), "Descending"),
        widths=[165, 125, 85, 200])
    table(p, "agencies", right_x, 60, half, 616, [
        (column("Companies", "company_name"), "Agency"),
        (column("Companies", "ai_buyer_postings"), "Likely buyer postings"),
        (column("Companies", "gov_it_awards_bought"), "IT awards bought"),
        (column("Companies", "last_gov_it_award_bought"), "Last award"),
    ], "Government agencies hiring for systems",
        filters=[filter_in("Companies", "is_government_buyer", [True]),
                 filter_compare("Companies", "ai_buyer_postings", 1, 0)],
        sort=(column("Companies", "ai_buyer_postings"), "Descending"),
        widths=[250, 95, 90, 135])
    return p


def about_page():
    p = Page("about", "About this data")
    header_and_footer(p)
    page_title(p, "About this data")
    funnel_w = CONTENT_W * 6 // 10
    p.add("funnel", "funnel", LEFT, 60, funnel_w, 380,
          query={"Category": [projection(column("FunnelSteps", "step"))],
                 "Y": [projection(measure("FunnelSteps", "Funnel postings"))]},
          objects={"labels": props(labelDisplayUnits=1.0)},
          container=framed("From every job ad to likely buyers"))
    p.add("reliability", "barChart", LEFT + funnel_w + 10, 60, CONTENT_W - funnel_w - 10, 380,
          query={"Category": [projection(column("Reliability", "method"))],
                 "Y": [projection(measure("Reliability", "Confirmed share"))]},
          objects={"labels": props(show=True)},
          container=framed("Leads confirmed as real buyers"))
    text_box(p, "good_to_know", LEFT, 452, CONTENT_W, 120, [
        [("Good to know", "Segoe UI Semibold", 12, TEXT)],
        [("Check the ad before reaching out. We cannot tell whether an ad has closed, so look "
          "at how long ago it was posted. ⚠ marks companies the registers know as recruiters, "
          "vendors or consultancies. Market figures cover Singapore only.", "Segoe UI", 11, TEXT)]])
    card(p, "reliability_note", LEFT, 540, CONTENT_W, 60, measure("Reliability", "Reliability note"),
         size=11.0, label=False, font="Segoe UI", fill=TINT)
    return p


# --- Writing the files -----------------------------------------------------------------

def existing_schema(folder, filename, fallback):
    """Reuse the schema version Power BI Desktop itself wrote, when there is one."""
    for path in folder.rglob(filename):
        schema = json.loads(path.read_text(encoding="utf-8")).get("$schema")
        if schema:
            return schema
    return fallback


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main(report_folder):
    definition = report_folder / "definition"
    pages_dir = definition / "pages"
    if not (definition / "report.json").exists():
        sys.exit(f"No report definition in {report_folder}: save the report as a .pbip first")

    SCHEMAS["visual"] = existing_schema(pages_dir, "visual.json", SCHEMAS["visual"])
    SCHEMAS["page"] = existing_schema(pages_dir, "page.json", SCHEMAS["page"])
    SCHEMAS["pages"] = existing_schema(pages_dir, "pages.json", SCHEMAS["pages"])

    pages = [leads_page(), company_page(), market_page(), partners_page(), about_page()]

    shutil.rmtree(pages_dir)            # the hand-made page 1 is replaced as a whole
    for page in pages:
        page_name = name_for("page", page.key)
        body = {"$schema": SCHEMAS["page"], "name": page_name, "displayName": page.title,
                "displayOption": "FitToPage", "height": H, "width": W}
        if page.binding:
            body["pageBinding"] = page.binding
        if page.filters:
            body["filterConfig"] = {"filters": page.filters}
        if page.hidden:
            body["visibility"] = "HiddenInViewMode"
        write_json(pages_dir / page_name / "page.json", body)
        for visual in page.visuals:
            write_json(pages_dir / page_name / "visuals" / visual["name"] / "visual.json", visual)
    order = [name_for("page", p.key) for p in pages]
    write_json(pages_dir / "pages.json",
               {"$schema": SCHEMAS["pages"], "pageOrder": order, "activePageName": order[0]})

    # The theme registered inside the report is a copy taken at import: refresh it
    report = json.loads((definition / "report.json").read_text(encoding="utf-8"))
    for package in report.get("resourcePackages", []):
        for item in package.get("items", []):
            if item.get("type") == "CustomTheme":
                target = report_folder / "StaticResources" / package["name"] / item["path"]
                shutil.copyfile(Path(__file__).with_name("hiresight_theme.json"), target)

    print(f"{len(pages)} pages, {sum(len(p.visuals) for p in pages)} visuals written to {pages_dir}")
    for page in pages:
        print(f"  {page.title:<28} {len(page.visuals):>3} visuals{'  (hidden, drill-through)' if page.hidden else ''}")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "dashboard/hiresight.Report"))

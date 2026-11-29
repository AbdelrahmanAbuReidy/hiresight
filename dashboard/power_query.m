// Hiresight: how Power BI reads the data product (Power Query, the "M" language).
// Pasted into Power BI Desktop as described in dashboard/BUILD_GUIDE.md, part 3, step B.
//
// One parameter says where the files are; one function reads any file; seven one-line
// queries call it. To move from the laptop to the live website later, only the function
// changes (version 2 below), never the seven tables or anything built on them.
//
// WHAT THE MODEL USES NOW (2 Nov 2026): the live website. Parameter DataUrl =
// https://hiresight.pages.dev/data/ and each table has its own one-step query:
//
//   Postings = Parquet.Document(Web.Contents(DataUrl, [RelativePath = "postings.parquet"]))
//
// (and the same for the other six files). The shared function was dropped on 1 Nov: seven
// tables calling one function in parallel gave a "cyclic reference" error on refresh
// (BUILD_LOG step 35). The steps below are how the model was first built by hand.


// ---------------------------------------------------------------------------------------
// 1. Parameter DataFolder (created with Manage Parameters, not pasted):
//      Type: Text      Current value: <repository folder>\data\product\
//    (keep the backslash at the end)


// ---------------------------------------------------------------------------------------
// 2. Function GetProductTable: paste into a Blank query's Advanced Editor, then rename the
//    query GetProductTable.
//    File.Contents reads the file from the laptop's disk; Parquet.Document turns the Parquet
//    bytes into a table, with the column types the warehouse wrote (dates stay dates).

(name as text) as table =>
let
    Source = Parquet.Document(File.Contents(DataFolder & name & ".parquet"))
in
    Source


// ---------------------------------------------------------------------------------------
// 3. The seven tables: for each, a Blank query whose whole formula is one line, renamed as
//    shown. In the formula bar:
//
//    Query name        Formula
//    Postings          = GetProductTable("postings")
//    Companies         = GetProductTable("companies")
//    PostingSystems    = GetProductTable("posting_systems")
//    MarketWeekly      = GetProductTable("market_weekly")
//    FunnelSteps       = GetProductTable("funnel_steps")
//    Reliability       = GetProductTable("reliability")
//    Status            = GetProductTable("status")


// ---------------------------------------------------------------------------------------
// VERSION 2, only after Adzuna confirms public use in writing (DASHBOARD_PLAN, order of work 4).
// GitHub Actions will then put the same files on Cloudflare Pages, and Power BI's cloud reads
// them by web address, as proven with dummy files on 29 Oct 2026 (BUILD_LOG step 30).
//   a. New parameter DataUrl, Text: https://<the Pages address>/data/
//   b. Replace the function body with:
//
// (name as text) as table =>
// let
//     Source = Parquet.Document(Web.Contents(DataUrl, [RelativePath = name & ".parquet"]))
// in
//     Source
//
//   Why RelativePath: the Power BI service only refreshes a web source whose base address it
//   can read before running anything. DataUrl & name would build the address while running
//   (a "dynamic data source") and the scheduled refresh would refuse it.

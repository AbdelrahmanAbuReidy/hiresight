// The Power BI report the website embeds. Fill embedUrl with the "Publish to web" link
// (https://app.powerbi.com/view?r=...) once the report is published; until then every
// page shows a "not published yet" note instead of a broken frame.
window.HIRESIGHT = {
  embedUrl: "https://app.powerbi.com/view?r=eyJrIjoiNWQyMjczNDAtZDUzYi00NzBhLTkzM2YtNGE5MDQxM2YyZDdhIiwidCI6IjBmZWQwM2EzLTQwMmQtNDYzMy1hOGNkLThiMzA4ODIyMjUzZSIsImMiOjEwfQ%3D%3D",
  // Internal page names, from dashboard/build_report.py (hash of "page/<key>")
  pages: {
    leads: "18ab2421a87060aabe8b",
    market: "1020362f1027970ca536",
    partners: "68c273fca8fdb10efd8d",
    about: "c7d613e6ed75efe9af4c"
  }
};

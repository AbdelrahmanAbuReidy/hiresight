// Hiresight website: shows one view at a time under its own address (/, /market, /partners,
// /about), embeds each view's Power BI page, and keeps the other report pages loading in
// the background so switching between them is instant (option B, DASHBOARD_PLAN decision 7).
(function () {
  "use strict";

  var root = document.documentElement;
  var config = window.HIRESIGHT || { embedUrl: "", pages: {} };
  var PATHS = { leads: "/", market: "/market", partners: "/partners", about: "/about" };
  var TITLES = {
    leads: "This week's leads",
    market: "Market",
    partners: "Partners and public sector",
    about: "About this data",
    missing: "Page not found"
  };
  var SLOW_AFTER_MS = 20000;

  function viewFromPath(path) {
    var clean = path.replace(/\/index\.html$/, "/").replace(/\.html$/, "").replace(/\/+$/, "") || "/";
    for (var key in PATHS) {
      if (PATHS[key] === clean) return key;
    }
    return "missing";
  }

  function icon(name) {
    return '<svg class="icon" aria-hidden="true"><use href="#i-' + name + '"/></svg>';
  }

  // --- Sidebar: open, or a rail of icons ------------------------------------------------

  var toggle = document.querySelector("[data-nav-toggle]");

  function setCollapsed(collapsed, remember) {
    root.classList.toggle("nav-collapsed", collapsed);
    toggle.setAttribute("aria-expanded", collapsed ? "false" : "true");
    var label = collapsed ? "Expand navigation" : "Collapse navigation";
    toggle.setAttribute("aria-label", label);
    toggle.title = label + " ( [ )";
    if (remember) {
      try { localStorage.setItem("hiresight-nav", collapsed ? "collapsed" : "open"); } catch (e) {}
    }
  }

  setCollapsed(root.classList.contains("nav-collapsed"), false);
  toggle.addEventListener("click", function () {
    setCollapsed(!root.classList.contains("nav-collapsed"), true);
  });

  // "[" toggles the sidebar, as in many editors, unless the visitor is typing somewhere
  document.addEventListener("keydown", function (event) {
    if (event.key !== "[" || event.ctrlKey || event.metaKey || event.altKey) return;
    var target = event.target;
    if (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName)) return;
    setCollapsed(!root.classList.contains("nav-collapsed"), true);
  });

  // --- Reports ------------------------------------------------------------------------

  function reportUrl(key) {
    var page = config.pages[key];
    if (!config.embedUrl || !page) return "";
    var joiner = config.embedUrl.indexOf("?") === -1 ? "?" : "&";
    return config.embedUrl + joiner + "pageName=" + encodeURIComponent(page);
  }

  function showNotPublished(box) {
    var onAbout = box.dataset.report === "about";
    box.innerHTML =
      '<div class="report-stage"><div class="report-empty">' +
      "<strong>The live report is on its way</strong>" +
      "<p>The data is published and refreshed every day; the report that shows it is being " +
      "connected." +
      (onAbout ? "" : ' Meanwhile, <a href="/about" data-view-link="about">read how Hiresight works</a>.') +
      "</p></div></div>";
    var link = box.querySelector("[data-view-link]");
    if (link) link.addEventListener("click", followViewLink);
  }

  function loadReport(box) {
    if (box.dataset.loaded) return;
    box.dataset.loaded = "yes";
    var url = reportUrl(box.dataset.report);
    if (!url) {
      showNotPublished(box);
      return;
    }

    box.innerHTML =
      '<div class="expanded-bar">' +
        "<span>" + box.dataset.label.replace(/ report$/, "") + "</span>" +
        '<span class="expanded-bar-end">' +
          '<button class="button" type="button" data-collapse-report>' + icon("close") + "Exit full screen</button>" +
        "</span>" +
      "</div>" +
      '<div class="report-stage">' +
        '<div class="report-window"></div>' +
        '<div class="report-status" role="status">' +
          '<div class="loading-only"><p>Loading the report&hellip;</p><span class="loading-bar"></span></div>' +
          '<div class="slow-only">' +
            "<p><strong>The report is taking longer than usual.</strong> Power BI may be busy; " +
            "trying again usually helps.</p>" +
            '<button class="button" type="button" data-retry>Try again</button>' +
          "</div>" +
        "</div>" +
      "</div>" +
      '<p class="report-actions">' +
        '<button class="button" type="button" data-expand-report>' + icon("expand") + "Full screen</button>" +
        '<a class="text-link" href="' + url + '" target="_blank" rel="noopener">Open in Power BI' + icon("external") + "</a>" +
        '<span class="rotate-hint">On a phone, turn it sideways for a larger view.</span>' +
      "</p>";

    box.querySelector("[data-expand-report]").addEventListener("click", function () { expand(box); });
    box.querySelector("[data-collapse-report]").addEventListener("click", collapseExpanded);
    box.querySelector("[data-retry]").addEventListener("click", function () { startFrame(box, url); });
    startFrame(box, url);
  }

  // Creates (or recreates, on "Try again") the frame; if it has not loaded after 20 seconds,
  // the message changes from "Loading" to a way to retry
  function startFrame(box, url) {
    var win = box.querySelector(".report-window");
    win.innerHTML = "";
    var frame = document.createElement("iframe");
    frame.className = "report-frame";
    frame.title = box.dataset.label;
    frame.src = url;
    frame.allowFullscreen = true;
    box.classList.remove("is-slow");
    box.classList.add("is-loading");
    clearTimeout(box._slowTimer);
    box._slowTimer = setTimeout(function () {
      if (box.classList.contains("is-loading")) {
        box.classList.remove("is-loading");
        box.classList.add("is-slow");
      }
    }, SLOW_AFTER_MS);
    frame.addEventListener("load", function () {
      clearTimeout(box._slowTimer);
      box.classList.remove("is-loading", "is-slow");
      box.dispatchEvent(new Event("report-loaded"));
    });
    win.appendChild(frame);
  }

  // --- Full screen --------------------------------------------------------------------

  var expanded = null;
  var returnFocus = null;

  function expand(box) {
    expanded = box;
    returnFocus = document.activeElement;
    box.classList.add("is-expanded");
    root.classList.add("has-overlay");
    box.querySelector("[data-collapse-report]").focus();
    // The browser's own full screen where it exists (desktop browsers, Android, iPad);
    // on iPhone the overlay alone fills the window
    if (box.requestFullscreen && document.fullscreenEnabled) {
      box.requestFullscreen().catch(function () {});
    } else if (box.webkitRequestFullscreen) {
      box.webkitRequestFullscreen();
    }
  }

  function collapseExpanded() {
    if (!expanded) return;
    var box = expanded;
    expanded = null;
    box.classList.remove("is-expanded");
    root.classList.remove("has-overlay");
    if (document.fullscreenElement && document.exitFullscreen) {
      document.exitFullscreen().catch(function () {});
    } else if (document.webkitFullscreenElement && document.webkitExitFullscreen) {
      document.webkitExitFullscreen();
    }
    if (returnFocus) returnFocus.focus();
  }

  // Esc in browser full screen leaves it first; close the overlay with it
  function onFullscreenChange() {
    if (expanded && !document.fullscreenElement && !document.webkitFullscreenElement) collapseExpanded();
  }
  document.addEventListener("fullscreenchange", onFullscreenChange);
  document.addEventListener("webkitfullscreenchange", onFullscreenChange);
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && expanded) collapseExpanded();
  });

  // After the first report has loaded, start the others one by one in the background
  function preloadOthers(firstKey) {
    var queue = Array.prototype.filter.call(
      document.querySelectorAll("[data-report]"),
      function (box) { return box.dataset.report !== firstKey; }
    );
    function next() {
      var box = queue.shift();
      if (!box) return;
      loadReport(box);
      if (box.querySelector("iframe")) {
        box.addEventListener("report-loaded", next, { once: true });
      } else {
        next();
      }
    }
    next();
  }

  // --- Views --------------------------------------------------------------------------

  var views = document.querySelectorAll("[data-view]");
  var links = document.querySelectorAll("[data-view-link]");

  function show(key, moveFocus) {
    collapseExpanded();
    views.forEach(function (view) {
      var current = view.dataset.view === key;
      view.classList.toggle("is-current", current);
      view.toggleAttribute("inert", !current);
      view.setAttribute("aria-hidden", current ? "false" : "true");
    });
    document.querySelectorAll(".nav [data-view-link]").forEach(function (link) {
      if (link.dataset.viewLink === key) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    });
    document.title = (key === "leads" ? "Hiresight: " : TITLES[key] + " | Hiresight: ") +
      "see who is buying, from who is hiring";
    var report = document.querySelector('[data-report="' + key + '"]');
    if (report) loadReport(report);
    if (moveFocus) {
      var heading = document.querySelector('[data-view="' + key + '"] h1');
      heading.setAttribute("tabindex", "-1");
      heading.focus({ preventScroll: true });
      window.scrollTo(0, 0);
    }
  }

  function followViewLink(event) {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.button !== 0) return;
    event.preventDefault();
    var key = event.currentTarget.dataset.viewLink;
    if (location.pathname !== PATHS[key]) history.pushState({ view: key }, "", PATHS[key]);
    show(key, true);
  }

  links.forEach(function (link) { link.addEventListener("click", followViewLink); });

  window.addEventListener("popstate", function () {
    show(viewFromPath(location.pathname), true);
  });

  var first = viewFromPath(location.pathname);
  show(first, false);

  var firstReport = document.querySelector('[data-report="' + first + '"]');
  if (firstReport && firstReport.querySelector("iframe")) {
    firstReport.addEventListener("report-loaded", function () { preloadOthers(first); }, { once: true });
  } else {
    preloadOthers(first);
  }

  // --- Freshness: written next to the data at every deploy --------------------------------

  fetch("/data/status.json", { cache: "no-cache" })
    .then(function (response) { return response.ok ? response.json() : null; })
    .then(function (status) {
      if (!status) return;
      document.querySelectorAll("[data-freshness]").forEach(function (el) {
        el.textContent = "Data through " + status.data_through + ", updated " + status.updated;
      });
    })
    .catch(function () { /* keep "Updated daily" */ });
})();

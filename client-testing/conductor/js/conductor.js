/* Smart MSRTC conductor client.
 *
 * Talks to the real FastAPI backend through ../shared/js/api.js. Access is
 * gated on the account's actual backend role: only an account whose role is
 * "conductor" reaches the dashboard. Nothing here calls a bypass or fabricates
 * conductor-only data; where the backend has no such feature the UI says so.
 */
(function () {
  "use strict";

  var dom = window.MSRTC.dom;
  var api = window.MSRTC.api;
  var auth = window.MSRTC.auth;
  var el = dom.el;

  var state = {
    view: "dashboard",
    returnView: "routes",
    routesPage: 1,
    routesLimit: 10,
    routesLoaded: false
  };

  /* ---------------------------------------------------------------- nav --- */

  function showView(name) {
    state.view = name;
    document.querySelectorAll(".view").forEach(function (section) {
      section.classList.toggle("is-active", section.id === "view-" + name);
    });
    document.querySelectorAll(".nav__btn").forEach(function (btn) {
      btn.setAttribute("aria-current", String(btn.dataset.view === name));
    });
    window.scrollTo(0, 0);
  }

  function wireNav() {
    document.querySelectorAll(".nav__btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        showView(btn.dataset.view);
        if (btn.dataset.view === "routes" && !state.routesLoaded) {
          loadRoutes(1);
        }
      });
    });
  }

  /* ------------------------------------------------------------ helpers --- */

  function errorDetail(err) {
    if (!err) {
      return "";
    }
    if (err.kind === "network") {
      return err.message + " Start the backend and reload. If it is running, this page's origin may be blocked by CORS.";
    }
    var parts = [err.message];
    if (err.code) {
      parts.push("(" + err.code + ")");
    }
    if (err.details) {
      parts.push(JSON.stringify(err.details));
    }
    return parts.join(" ");
  }

  function badgeFor(status) {
    return dom.badge(status, dom.toneForStatus(status));
  }

  function isConductor(user) {
    return !!user && user.role === "conductor";
  }

  /* --------------------------------------------------------- role gate --- */

  function showGate(message, kind) {
    dom.byId("conductorApp").hidden = true;
    dom.byId("loginGate").hidden = false;
    dom.byId("headerLogoutBtn").hidden = true;
    var roleBadge = dom.byId("headerRole");
    roleBadge.textContent = "Not signed in";
    roleBadge.className = "badge";
    if (message) {
      dom.showMessage(dom.byId("loginMessage"), kind || "error", "Access denied", message);
    }
  }

  function enterApp(user) {
    dom.byId("loginGate").hidden = true;
    dom.byId("conductorApp").hidden = false;
    dom.byId("headerLogoutBtn").hidden = false;
    var roleBadge = dom.byId("headerRole");
    roleBadge.textContent = dom.value(user.role);
    roleBadge.className = "badge badge--ok";
    renderDashboard(user);
  }

  function wireLogin() {
    dom.byId("loginForm").addEventListener("submit", onLogin);
    dom.byId("headerLogoutBtn").addEventListener("click", onLogout);
  }

  async function onLogin(event) {
    event.preventDefault();
    var message = dom.byId("loginMessage");
    dom.clearMessage(message);
    var email = dom.byId("conEmail").value.trim();
    var password = dom.byId("conPassword").value;
    if (!email || !password) {
      dom.showMessage(message, "error", "Missing input", "Enter your email and password.");
      return;
    }
    var button = dom.byId("conLoginBtn");
    dom.setBusy(button, true, "Signing in…");
    try {
      var data = await auth.login(email, password);
      dom.byId("loginForm").reset();
      if (!isConductor(data.user)) {
        // Real role is not conductor: reject and clear the local session.
        var role = dom.value(data.user.role);
        auth.clear();
        showGate(
          "This account's backend role is \"" + role + "\", not \"conductor\". " +
          "The conductor dashboard is limited to conductor accounts; the session was cleared. " +
          "See \"How do I get a conductor test account?\" below.",
          "warn"
        );
        return;
      }
      dom.showMessage(message, "success", "Signed in",
        "Welcome, " + (data.user.full_name || data.user.email) + ".");
      enterApp(data.user);
      showView("dashboard");
    } catch (err) {
      var title = err.status === 401 ? "Sign-in failed" : "Sign-in failed";
      dom.showMessage(message, "error", title, errorDetail(err));
    } finally {
      dom.setBusy(button, false);
    }
  }

  async function onLogout() {
    try {
      await auth.logout();
    } catch (err) {
      // Local session is cleared regardless; just report the failure.
      auth.clear();
    }
    showGate("You have been signed out. Your local session was cleared.", "success");
  }

  /**
   * On load, if a session exists it must still be valid AND belong to a
   * conductor; otherwise the gate stays closed and the token is dropped.
   */
  async function verifyRoleOnLoad() {
    if (!auth.isAuthenticated()) {
      showGate();
      return;
    }
    try {
      var user = await auth.refresh();
      if (!isConductor(user)) {
        auth.clear();
        showGate(
          "A stored session exists but its backend role is \"" + dom.value(user.role) +
          "\", not \"conductor\". It was cleared; sign in with a conductor account.",
          "warn"
        );
        return;
      }
      enterApp(user);
    } catch (err) {
      auth.clear();
      showGate(
        "Your stored session is no longer valid (" + errorDetail(err) + "). Please sign in again.",
        "warn"
      );
    }
  }

  /* --------------------------------------------------------- dashboard --- */

  function renderDashboard(user) {
    dom.byId("dashRole").textContent = dom.value(user.role);

    var account = dom.byId("dashAccount");
    dom.clear(account);
    account.appendChild(dom.keyValues([
      ["User id", user.user_id],
      ["Email", user.email],
      ["Full name", user.full_name],
      ["Phone", user.phone],
      ["Role", user.role],
      ["Status", user.status],
      ["Data source", user.data_source]
    ]));

    var authInfo = dom.byId("dashAuth");
    dom.clear(authInfo);
    authInfo.appendChild(dom.keyValues([
      ["Session", auth.isAuthenticated() ? "Bearer token present" : "none"],
      ["Role check", isConductor(user) ? "passed (conductor)" : "failed"],
      ["Account status", user.status],
      ["Token lifetime", "Issued by POST /auth/login; held in sessionStorage for this tab"],
      ["Logout", "Clears this tab's local session (stateless token is not server-revoked)"]
    ]));

    loadDataCounts();
  }

  async function loadDataCounts() {
    var body = dom.byId("dashData");
    var sub = dom.byId("dashDataSub");
    dom.clear(body);
    body.appendChild(dom.loadingState("Counting available mock records…"));

    var sources = [
      ["Routes", "/routes"],
      ["Stops", "/stops"],
      ["Fares", "/fares"]
    ];
    try {
      var results = await Promise.all(sources.map(function (pair) {
        return api.get(pair[1], { query: { page: 1, limit: 1 } }).then(function (env) {
          var pagination = env.meta && env.meta.pagination;
          return { label: pair[0], total: pagination ? pagination.total : null };
        }).catch(function (err) {
          return { label: pair[0], total: null, error: errorDetail(err) };
        });
      }));

      dom.clear(body);
      body.appendChild(dom.keyValues(results.map(function (row) {
        if (row.error) {
          return [row.label, el("span", { className: "unknown", text: "unavailable — " + row.error })];
        }
        return [row.label, row.total === null ? null : String(row.total) + " record(s)"];
      })));
      sub.textContent = "counts from /routes, /stops, /fares";

      var districts = await api.get("/districts", { query: { limit: 5 } }).then(function (env) {
        var items = env.data || [];
        var pagination = env.meta && env.meta.pagination;
        return (pagination ? pagination.total : items.length) + " district(s)";
      }).catch(function () {
        return null;
      });
      if (districts) {
        body.appendChild(el("p", { className: "small muted", text: "Districts: " + districts + " (from /districts)" }));
      }
      body.appendChild(el("p", {
        className: "small muted",
        text: "Services are exposed per route (GET /routes/{id}/services); the backend has no global service-list endpoint."
      }));
    } catch (err) {
      dom.clear(body);
      dom.showMessage(body, "error", "Could not load counts", errorDetail(err));
    }
  }

  /* ------------------------------------------------------------ routes --- */

  function wireRoutes() {
    dom.byId("routesFilterForm").addEventListener("submit", function (event) {
      event.preventDefault();
      loadRoutes(1);
    });
    dom.byId("routesResetBtn").addEventListener("click", function () {
      dom.byId("routesSearch").value = "";
      dom.byId("routesDistrict").value = "";
      loadRoutes(1);
    });
  }

  async function loadRoutes(page) {
    state.routesLoaded = true;
    state.routesPage = page || 1;
    var message = dom.byId("routesMessage");
    var list = dom.byId("routesList");
    var pager = dom.byId("routesPager");
    var summary = dom.byId("routesSummary");
    var button = dom.byId("routesFilterBtn");

    dom.clearMessage(message);
    dom.clear(pager);
    dom.clear(list);
    list.appendChild(dom.loadingState("Loading routes…"));
    dom.setBusy(button, true, "Loading…");

    var query = {
      page: state.routesPage,
      limit: state.routesLimit,
      search: dom.byId("routesSearch").value.trim() || undefined,
      district: dom.byId("routesDistrict").value.trim() || undefined
    };

    try {
      var envelope = await api.get("/routes", { query: query });
      var items = envelope.data || [];
      var pagination = (envelope.meta && envelope.meta.pagination) || null;
      dom.clear(list);

      summary.textContent = pagination
        ? pagination.total + " route(s) · page " + pagination.page + " of " + pagination.total_pages
        : items.length + " route(s)";

      if (!items.length) {
        list.appendChild(dom.emptyState("No routes match these filters."));
      } else {
        items.forEach(function (route) {
          list.appendChild(renderRouteSummaryCard(route));
        });
        renderPager(pager, pagination);
      }
    } catch (err) {
      dom.clear(list);
      dom.showMessage(message, "error", "Could not load routes", errorDetail(err));
    } finally {
      dom.setBusy(button, false);
    }
  }

  function renderRouteSummaryCard(route) {
    var card = el("div", { className: "route-card" });
    var head = el("div", { className: "route-card__head" });
    head.appendChild(el("div", { className: "route-card__name", text: route.route_name || route.route_id }));
    card.appendChild(head);

    card.appendChild(el("div", {
      className: "route-card__leg",
      text: dom.value(route.origin_name) + " → " + dom.value(route.destination_name)
    }));

    var meta = el("div", { className: "route-card__meta" });
    if (route.route_type) {
      meta.appendChild(badgeFor(route.route_type));
    }
    meta.appendChild(badgeFor(route.verification_status || "unverified"));
    if (route.completeness_status) {
      meta.appendChild(badgeFor(route.completeness_status));
    }
    if (route.stop_count !== null && route.stop_count !== undefined) {
      meta.appendChild(dom.badge("stops " + route.stop_count));
    }
    if (route.route_distance_km !== null && route.route_distance_km !== undefined) {
      meta.appendChild(dom.badge(route.route_distance_km + " km"));
    }
    card.appendChild(meta);

    var actions = el("div", { className: "row", attrs: { style: "margin-top:.6rem" } });
    var open = el("button", { className: "btn btn--sm btn--primary", text: "Inspect", attrs: { type: "button" } });
    open.addEventListener("click", function () {
      openRoute(route.route_id, "routes");
    });
    actions.appendChild(open);
    card.appendChild(actions);

    return card;
  }

  function renderPager(container, pagination) {
    dom.clear(container);
    if (!pagination) {
      return;
    }
    var prev = el("button", { className: "btn btn--sm", text: "← Prev", attrs: { type: "button" } });
    prev.disabled = pagination.page <= 1;
    prev.addEventListener("click", function () {
      loadRoutes(pagination.page - 1);
    });
    var next = el("button", { className: "btn btn--sm", text: "Next →", attrs: { type: "button" } });
    next.disabled = pagination.page >= pagination.total_pages;
    next.addEventListener("click", function () {
      loadRoutes(pagination.page + 1);
    });
    container.appendChild(el("div", {
      className: "pager",
      children: [prev, el("span", { text: "Page " + pagination.page + " / " + pagination.total_pages }), next]
    }));
  }

  /* ------------------------------------------------------ route detail --- */

  function wireRouteBack() {
    dom.byId("routeBack").addEventListener("click", function () {
      showView(state.returnView);
    });
  }

  async function openRoute(routeId, fromView) {
    state.returnView = fromView || "routes";
    showView("route");
    dom.byId("routeIdLabel").textContent = routeId;
    var message = dom.byId("routeMessage");
    var panel = dom.byId("routeDetail");
    dom.clearMessage(message);
    dom.clear(panel);
    panel.appendChild(dom.loadingState("Loading route " + routeId + "…"));

    try {
      var detailEnv = await api.get("/routes/" + encodeURIComponent(routeId));
      var detail = detailEnv.data;
      var stopsEnv = await api.get("/routes/" + encodeURIComponent(routeId) + "/stops");
      var geoEnv = await api.get("/routes/" + encodeURIComponent(routeId) + "/geometry");
      var servicesEnv = await api.get("/routes/" + encodeURIComponent(routeId) + "/services", { query: { limit: 20 } });
      var faresEnv = await api.get("/fares", { query: { route_id: routeId, limit: 20 } });

      dom.clear(panel);
      panel.appendChild(renderRouteDetail(detail));
      panel.appendChild(renderStops(stopsEnv.data));
      panel.appendChild(renderGeometry(geoEnv.data));
      panel.appendChild(renderServices(servicesEnv));
      panel.appendChild(renderFares(faresEnv));
    } catch (err) {
      dom.clear(panel);
      dom.showMessage(message, "error", "Could not load route", errorDetail(err));
    }
  }

  function renderRouteDetail(route) {
    var card = el("div", { className: "card" });
    card.appendChild(el("h1", { text: route.route_name || route.route_id }));
    if (route.direction) {
      card.appendChild(el("p", { className: "route-card__leg", text: route.direction }));
    }

    var meta = el("div", { className: "route-card__meta", attrs: { style: "margin-bottom:.75rem" } });
    if (route.route_type) {
      meta.appendChild(badgeFor(route.route_type));
    }
    meta.appendChild(badgeFor(route.verification_status || "unverified"));
    if (route.completeness_status) {
      meta.appendChild(badgeFor(route.completeness_status));
    }
    card.appendChild(meta);

    card.appendChild(dom.keyValues([
      ["Route id", route.route_id],
      ["Origin", route.origin_name],
      ["Destination", route.destination_name],
      ["Operator", route.operator],
      ["Operating status", route.operating_status],
      ["Distance", route.route_distance_km !== null && route.route_distance_km !== undefined ? route.route_distance_km + " km" : null],
      ["Estimated duration", route.estimated_duration],
      ["Stop count (recorded)", route.stop_count],
      ["Crosses state boundary", route.crosses_state_boundary],
      ["Geometry status", route.geometry_status],
      ["Notes", route.notes]
    ]));
    return card;
  }

  function renderStops(stopsData) {
    var card = el("div", { className: "card" });
    var title = el("div", { className: "card__title" });
    title.appendChild(el("h2", { text: "Ordered stops" }));
    title.appendChild(el("span", { className: "card__subtitle", text: (stopsData.stop_count || 0) + " stop(s)" }));
    card.appendChild(title);

    var stops = (stopsData && stopsData.stops) || [];
    if (!stops.length) {
      card.appendChild(dom.emptyState("No ordered stops are recorded for this route."));
      return card;
    }

    var list = el("ul", { className: "stop-list" });
    stops.forEach(function (stop) {
      var li = el("li");
      li.appendChild(el("div", { className: "stop-seq", text: stop.stop_sequence }));
      var body = el("div", { style: "flex:1" });
      body.appendChild(el("div", { children: [el("strong", { text: dom.value(stop.stop_name, stop.stop_id) })] }));
      body.appendChild(el("div", {
        className: "small muted",
        text: dom.value(stop.district, "district unknown") +
          (stop.distance_from_origin_km !== null && stop.distance_from_origin_km !== undefined
            ? " · " + stop.distance_from_origin_km + " km from origin"
            : "")
      }));

      var coordLine = el("div", { className: "coord-status" });
      coordLine.appendChild(dom.badge("coordinate: " + dom.value(stop.coordinate_status), dom.toneForStatus(stop.coordinate_status)));
      if (stop.latitude !== null && stop.latitude !== undefined && stop.longitude !== null && stop.longitude !== undefined) {
        coordLine.appendChild(document.createTextNode("  " + stop.latitude + ", " + stop.longitude));
      } else {
        coordLine.appendChild(document.createTextNode("  "));
        coordLine.appendChild(dom.unknownNode("no usable coordinate"));
      }
      body.appendChild(coordLine);

      li.appendChild(body);
      list.appendChild(li);
    });
    card.appendChild(list);
    return card;
  }

  function renderGeometry(geometry) {
    var card = el("div", { className: "card" });
    card.appendChild(el("h2", { text: "Route geometry" }));

    if (!geometry || !geometry.available) {
      card.appendChild(el("div", {
        className: "alert alert--warn",
        text: "No geometry is available for this route. Nothing is drawn or fabricated."
      }));
      return card;
    }

    card.appendChild(dom.keyValues([
      ["Geometry class", geometry.geometry_class],
      ["Official MSRTC geometry", geometry.official_geometry ? "Yes" : "No"],
      ["Coordinates", (geometry.coordinates || []).length],
      ["Geolocated stops used", geometry.geolocated_stops_used !== null && geometry.geolocated_stops_used !== undefined
        ? geometry.geolocated_stops_used + " / " + dom.value(geometry.total_stops)
        : null],
      ["Source", geometry.source],
      ["Derived at", geometry.derived_at]
    ]));

    if (!geometry.official_geometry) {
      card.appendChild(el("div", {
        className: "alert alert--warn",
        children: [
          el("div", { className: "alert__title", text: "Approximate geometry" }),
          el("div", { text: geometry.note || "This geometry is derived/approximate and is not official MSRTC route geometry." })
        ]
      }));
    }
    return card;
  }

  function renderServices(servicesEnv) {
    var card = el("div", { className: "card" });
    var items = (servicesEnv && servicesEnv.data) || [];
    var title = el("div", { className: "card__title" });
    title.appendChild(el("h2", { text: "Observed services" }));
    var pagination = servicesEnv && servicesEnv.meta && servicesEnv.meta.pagination;
    title.appendChild(el("span", {
      className: "card__subtitle",
      text: pagination ? pagination.total + " observation(s)" : items.length + " observation(s)"
    }));
    card.appendChild(title);
    card.appendChild(el("p", {
      className: "small muted",
      text: "Date-specific observations, not a recurring timetable. Operating days are shown only when the backend reports them as known."
    }));

    if (!items.length) {
      card.appendChild(dom.emptyState("No services have been observed for this route."));
      return card;
    }

    var wrap = el("div", { className: "table-wrap" });
    var table = el("table", { className: "data" });
    table.appendChild(el("thead", {
      children: [el("tr", {
        children: [
          el("th", { text: "Service" }),
          el("th", { text: "Departure" }),
          el("th", { text: "Arrival" }),
          el("th", { text: "Operating days" }),
          el("th", { text: "Fare" }),
          el("th", { text: "Observed" })
        ]
      })]
    }));
    var tbody = el("tbody");
    items.forEach(function (svc) {
      var daysCell = el("td");
      if (svc.operating_days_known && svc.operating_days) {
        daysCell.appendChild(document.createTextNode(svc.operating_days));
      } else {
        daysCell.appendChild(dom.unknownNode("unknown"));
        daysCell.appendChild(document.createTextNode(" "));
        daysCell.appendChild(dom.badge("not recorded", "warn"));
      }
      var fareCell = el("td");
      if (svc.fare !== null && svc.fare !== undefined) {
        fareCell.appendChild(document.createTextNode(svc.fare + " " + dom.value(svc.currency, "")));
      } else {
        fareCell.appendChild(dom.unknownNode());
      }
      tbody.appendChild(el("tr", {
        children: [
          el("td", { children: [
            el("div", { text: dom.value(svc.service_no, svc.service_id) }),
            el("div", { className: "small muted", text: dom.value(svc.service_name, "") })
          ] }),
          el("td", { text: dom.value(svc.departure_time) }),
          el("td", { text: dom.value(svc.arrival_time) }),
          daysCell,
          fareCell,
          el("td", { text: dom.value(svc.observation_date) })
        ]
      }));
    });
    table.appendChild(tbody);
    wrap.appendChild(table);
    card.appendChild(wrap);
    return card;
  }

  function renderFares(faresEnv) {
    var card = el("div", { className: "card" });
    var items = (faresEnv && faresEnv.data) || [];
    var title = el("div", { className: "card__title" });
    title.appendChild(el("h2", { text: "Observed fares" }));
    var pagination = faresEnv && faresEnv.meta && faresEnv.meta.pagination;
    title.appendChild(el("span", {
      className: "card__subtitle",
      text: pagination ? pagination.total + " fare(s)" : items.length + " fare(s)"
    }));
    card.appendChild(title);

    if (!items.length) {
      card.appendChild(dom.emptyState("No fares have been observed for this route."));
      return card;
    }

    var wrap = el("div", { className: "table-wrap" });
    var table = el("table", { className: "data" });
    table.appendChild(el("thead", {
      children: [el("tr", {
        children: [
          el("th", { text: "From" }),
          el("th", { text: "To" }),
          el("th", { text: "Adult" }),
          el("th", { text: "Child" }),
          el("th", { text: "Currency" }),
          el("th", { text: "Observed" })
        ]
      })]
    }));
    var tbody = el("tbody");
    items.forEach(function (fare) {
      tbody.appendChild(el("tr", {
        children: [
          el("td", { text: dom.value(fare.origin_name, fare.origin_stop_id) }),
          el("td", { text: dom.value(fare.destination_name, fare.destination_stop_id) }),
          el("td", { text: dom.value(fare.adult_fare) }),
          el("td", { text: dom.value(fare.child_fare) }),
          el("td", { text: dom.value(fare.currency) }),
          el("td", { text: dom.value(fare.observation_date) })
        ]
      }));
    });
    table.appendChild(tbody);
    wrap.appendChild(table);
    card.appendChild(wrap);
    return card;
  }

  /* ------------------------------------------------------------- authz --- */

  function wireAuthz() {
    dom.byId("runProbesBtn").addEventListener("click", runProbes);
  }

  async function runProbes() {
    var out = dom.byId("authzResults");
    var message = dom.byId("authzMessage");
    var button = dom.byId("runProbesBtn");
    dom.clearMessage(message);
    dom.clear(out);
    dom.setBusy(button, true, "Running…");

    var probes = [
      {
        label: "Unauthenticated GET /auth/me",
        expect: "401",
        run: function () { return api.get("/auth/me", { auth: false }); }
      },
      {
        label: "Authenticated GET /auth/me (conductor token)",
        expect: "200",
        run: function () { return api.get("/auth/me", { auth: true }); }
      },
      {
        label: "Conductor token GET /admin/users (admin-only)",
        expect: "403 forbidden",
        run: function () { return api.get("/admin/users", { auth: true, query: { limit: 1 } }); }
      },
      {
        label: "Unauthenticated GET /routes (public data)",
        expect: "200",
        run: function () { return api.get("/routes", { auth: false, query: { limit: 1 } }); }
      },
      {
        label: "Invalid token GET /auth/me",
        expect: "401",
        run: function () { return api.get("/auth/me", { token: "not-a-real-token" }); }
      }
    ];

    var passed = 0;
    for (var i = 0; i < probes.length; i++) {
      var probe = probes[i];
      var result = { label: probe.label, expect: probe.expect };
      try {
        var env = await probe.run();
        result.ok = true;
        result.status = 200;
        result.detail = "HTTP 200 · " + JSON.stringify((env && env.data) ? (Array.isArray(env.data) ? { items: env.data.length } : env.data) : null).slice(0, 120);
      } catch (err) {
        result.ok = false;
        result.status = err.status;
        result.detail = "HTTP " + err.status + " · " + err.code + " · " + err.message;
      }
      if (matchesExpectation(result, probe.expect)) {
        passed += 1;
        result.match = true;
      } else {
        result.match = false;
      }
      out.appendChild(renderProbe(result));
    }

    dom.showMessage(
      message,
      "info",
      "Probes complete",
      passed + " of " + probes.length + " probes matched the expected authorization behaviour."
    );
    dom.setBusy(button, false);
  }

  function matchesExpectation(result, expect) {
    if (expect === "200") {
      return result.ok && result.status === 200;
    }
    if (expect === "401") {
      return !result.ok && result.status === 401;
    }
    if (expect === "403 forbidden") {
      return !result.ok && result.status === 403;
    }
    return false;
  }

  function renderProbe(result) {
    var box = el("div", { className: "probe " + (result.match ? "probe__pass" : "probe__fail") });
    var head = el("div", { className: "probe__head" });
    head.appendChild(el("span", { className: "probe__label", text: result.label }));
    head.appendChild(dom.badge("expected " + result.expect, "info"));
    head.appendChild(dom.badge(
      result.ok ? "HTTP " + result.status : "HTTP " + result.status,
      result.ok ? "ok" : "danger"
    ));
    head.appendChild(result.match
      ? dom.badge("as expected", "ok")
      : dom.badge("unexpected", "warn"));
    box.appendChild(head);
    box.appendChild(el("div", { className: "probe__detail", text: result.detail }));
    return box;
  }

  /* ---------------------------------------------------------- settings --- */

  function wireSettings() {
    var input = dom.byId("apiBaseInput");
    input.value = window.MSRTC.config.apiBase;

    dom.byId("apiBaseSave").addEventListener("click", function () {
      window.MSRTC.config.setApiBase(input.value);
      input.value = window.MSRTC.config.apiBase;
      dom.byId("healthResult").textContent = "Saved.";
    });

    dom.byId("healthCheckBtn").addEventListener("click", async function () {
      var out = dom.byId("healthResult");
      out.textContent = "Checking…";
      try {
        var envelope = await api.get("/health", { auth: false });
        var data = envelope.data || {};
        out.textContent = "OK · " + dom.value(data.status) + " · " + dom.value(data.environment);
      } catch (err) {
        out.textContent = "Failed: " + errorDetail(err);
      }
    });
  }

  /* --------------------------------------------------------------- boot --- */

  function boot() {
    wireNav();
    wireLogin();
    wireRoutes();
    wireRouteBack();
    wireAuthz();
    wireSettings();
    verifyRoleOnLoad();
  }

  document.addEventListener("DOMContentLoaded", boot);
})();

/* Smart MSRTC passenger client.
 *
 * Talks to the real FastAPI backend through ../shared/js/api.js. Every value
 * shown comes from a live response; nothing is hardcoded. Missing values from
 * the backend are rendered as "Unknown" rather than invented.
 */
(function () {
  "use strict";

  var dom = window.MSRTC.dom;
  var api = window.MSRTC.api;
  var auth = window.MSRTC.auth;
  var el = dom.el;

  var state = {
    view: "search",
    returnView: "search",
    routesPage: 1,
    routesLimit: 10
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

  /** Optional value with a fallback marker that matches the backend null. */
  function orUnknown(value) {
    return value === null || value === undefined || value === "" ? dom.unknownNode() : String(value);
  }

  /* ------------------------------------------------------------- search --- */

  function wireSearch() {
    var form = dom.byId("searchForm");
    var message = dom.byId("searchMessage");
    var resultsCard = dom.byId("searchResultsCard");
    var results = dom.byId("searchResults");
    var summary = dom.byId("searchSummary");

    dom.byId("searchReset").addEventListener("click", function () {
      form.reset();
      dom.clearMessage(message);
      resultsCard.hidden = true;
      dom.clear(results);
    });

    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      dom.clearMessage(message);

      var from = dom.byId("searchFrom").value.trim();
      var to = dom.byId("searchTo").value.trim();
      var limitRaw = dom.byId("searchLimit").value.trim();

      dom.byId("searchFrom").setAttribute("aria-invalid", String(!from));
      dom.byId("searchTo").setAttribute("aria-invalid", String(!to));
      if (!from || !to) {
        dom.showMessage(message, "error", "Missing input", "Enter both a source and a destination.");
        return;
      }
      var limit = limitRaw ? Number(limitRaw) : undefined;
      if (limit !== undefined && (!Number.isInteger(limit) || limit < 1)) {
        dom.showMessage(message, "error", "Invalid limit", "Max results must be a positive whole number.");
        return;
      }

      var button = dom.byId("searchBtn");
      dom.setBusy(button, true, "Searching…");
      resultsCard.hidden = false;
      dom.clear(results);
      results.appendChild(dom.loadingState("Searching journeys…"));

      try {
        var envelope = await api.get("/search", { query: { from: from, to: to, limit: limit } });
        var data = envelope.data || {};
        summary.textContent = data.result_count + " result(s) · limit " + data.limit;
        dom.clear(results);

        if (!data.result_count) {
          results.appendChild(dom.emptyState(
            "No route connects \"" + from + "\" to \"" + to + "\" in that direction. " +
            "Try swapping the source and destination, or check the spelling."
          ));
        } else {
          data.results.forEach(function (journey) {
            results.appendChild(renderJourneyCard(journey));
          });
        }
      } catch (err) {
        dom.clear(results);
        dom.showMessage(message, "error", "Search failed", errorDetail(err));
        results.appendChild(el("div", {
          className: "state",
          text: "The search could not be completed. See the message above."
        }));
      } finally {
        dom.setBusy(button, false);
      }
    });
  }

  function renderJourneyCard(journey) {
    var card = el("div", { className: "route-card" });
    var head = el("div", { className: "route-card__head" });
    head.appendChild(el("div", { className: "route-card__name", text: journey.route_name || journey.route_id }));

    if (journey.route_type) {
      head.appendChild(badgeFor(journey.route_type));
    }
    card.appendChild(head);

    var boardName = journey.boarding_stop ? journey.boarding_stop.stop_name : null;
    var destName = journey.destination_stop ? journey.destination_stop.stop_name : null;

    var leg = el("div", { className: "leg-line" });
    leg.appendChild(el("span", { className: "dot" }));
    leg.appendChild(el("span", { text: orUnknown(boardName) }));
    leg.appendChild(el("span", { className: "dash", text: "→" }));
    leg.appendChild(el("span", { text: orUnknown(destName) }));
    card.appendChild(leg);

    var meta = el("div", { className: "route-card__meta" });
    meta.appendChild(dom.badge("board seq " + journey.boarding_sequence));
    meta.appendChild(dom.badge("alight seq " + journey.destination_sequence));
    meta.appendChild(dom.badge("total stops " + journey.total_stops));
    meta.appendChild(dom.badge(
      "observed services " + journey.observed_service_count,
      journey.observed_service_count > 0 ? "info" : ""
    ));
    var intermediates = journey.intermediate_stops || [];
    if (intermediates.length) {
      meta.appendChild(dom.badge("via " + intermediates.length + " stop(s)"));
    }
    card.appendChild(meta);

    if (intermediates.length) {
      var via = el("div", { className: "small muted", style: "margin-top:.4rem" });
      via.textContent = "Intermediate: " + intermediates.map(function (s) {
        return dom.value(s.stop_name, s.stop_id);
      }).join(" · ");
      card.appendChild(via);
    }

    var actions = el("div", { className: "row", attrs: { style: "margin-top:.6rem" } });
    var open = el("button", { className: "btn btn--sm btn--primary", text: "View route details", attrs: { type: "button" } });
    open.addEventListener("click", function () {
      openRoute(journey.route_id, "search");
    });
    actions.appendChild(open);
    card.appendChild(actions);

    return card;
  }

  /* -------------------------------------------------------------- routes --- */

  function wireRoutes() {
    var form = dom.byId("routesFilterForm");
    form.addEventListener("submit", function (event) {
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

      if (pagination) {
        summary.textContent = pagination.total + " route(s) · page " + pagination.page + " of " + pagination.total_pages;
      } else {
        summary.textContent = items.length + " route(s)";
      }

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

    var leg = el("div", { className: "route-card__leg" });
    leg.appendChild(document.createTextNode(dom.value(route.origin_name) + " → " + dom.value(route.destination_name)));
    card.appendChild(leg);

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
    var open = el("button", { className: "btn btn--sm btn--primary", text: "View route details", attrs: { type: "button" } });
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

  /* -------------------------------------------------------- route detail --- */

  function wireRouteBack() {
    dom.byId("routeBack").addEventListener("click", function () {
      showView(state.returnView);
    });
  }

  async function openRoute(routeId, fromView) {
    state.returnView = fromView || "search";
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
      panel.appendChild(renderStops(detail, stopsEnv.data));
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
    var title = el("div", { className: "card__title" });
    title.appendChild(el("h1", { text: route.route_name || route.route_id }));
    card.appendChild(title);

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
    if (route.prototype_status) {
      meta.appendChild(badgeFor(route.prototype_status));
    }
    card.appendChild(meta);

    card.appendChild(dom.keyValues([
      ["Route id", route.route_id],
      ["Origin", route.origin_name],
      ["Origin district", route.origin_district],
      ["Destination", route.destination_name],
      ["Destination district", route.destination_district],
      ["Operator", route.operator],
      ["Operating status", route.operating_status],
      ["Distance", route.route_distance_km !== null && route.route_distance_km !== undefined ? route.route_distance_km + " km" : null],
      ["Estimated duration", route.estimated_duration],
      ["Stop count (recorded)", route.stop_count],
      ["Crosses state boundary", route.crosses_state_boundary],
      ["Districts traversed", (route.districts_traversed || []).join(", ") || null],
      ["Geometry status", route.geometry_status],
      ["Prototype group", route.prototype_group],
      ["Source ids", (route.source_ids || []).join(", ") || null],
      ["Notes", route.notes]
    ]));

    return card;
  }

  function renderStops(detail, stopsData) {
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
      var name = el("div", {});
      name.appendChild(el("strong", { text: dom.value(stop.stop_name, stop.stop_id) }));
      if (stop.stop_code) {
        name.appendChild(el("span", { className: "muted small", text: "  " + stop.stop_code }));
      }
      body.appendChild(name);

      var line = el("div", { className: "small muted" });
      line.appendChild(document.createTextNode(
        dom.value(stop.district, "district unknown") +
        (stop.distance_from_origin_km !== null && stop.distance_from_origin_km !== undefined
          ? " · " + stop.distance_from_origin_km + " km from origin"
          : "")
      ));
      body.appendChild(line);

      var coordLine = el("div", { className: "coord-status" });
      var coordTone = dom.toneForStatus(stop.coordinate_status);
      coordLine.appendChild(dom.badge("coordinate: " + dom.value(stop.coordinate_status), coordTone));
      if (stop.latitude !== null && stop.latitude !== undefined && stop.longitude !== null && stop.longitude !== undefined) {
        coordLine.appendChild(document.createTextNode("  " + stop.latitude + ", " + stop.longitude));
      } else {
        coordLine.appendChild(document.createTextNode("  "));
        coordLine.appendChild(dom.unknownNode("no usable coordinate"));
      }
      if (stop.coordinate_status === "quarantined") {
        coordLine.appendChild(document.createTextNode("  "));
        coordLine.appendChild(dom.badge("quarantined coordinate withheld", "danger"));
      }
      body.appendChild(coordLine);

      if (stop.is_origin) {
        body.appendChild(badgeForMarker("Origin", "info"));
      }
      if (stop.is_destination) {
        body.appendChild(badgeForMarker("Destination", "info"));
      }

      li.appendChild(body);
      list.appendChild(li);
    });
    card.appendChild(list);
    return card;
  }

  function badgeForMarker(text, tone) {
    var wrap = el("span", { attrs: { style: "display:inline-block;margin-top:.2rem" } });
    wrap.appendChild(dom.badge(text, tone));
    return wrap;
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
      ["Available", geometry.available ? "Yes" : "No"],
      ["Geometry class", geometry.geometry_class],
      ["Official MSRTC geometry", geometry.official_geometry ? "Yes" : "No"],
      ["Geometry type", geometry.geometry_type],
      ["Coordinates", (geometry.coordinates || []).length],
      ["Geolocated stops used", geometry.geolocated_stops_used !== null && geometry.geolocated_stops_used !== undefined
        ? geometry.geolocated_stops_used + " / " + dom.value(geometry.total_stops)
        : null],
      ["Source", geometry.source],
      ["Derived at", geometry.derived_at]
    ]));

    if (!geometry.official_geometry) {
      var note = geometry.note || "This geometry is derived/approximate and is not official MSRTC route geometry.";
      card.appendChild(el("div", {
        className: "alert alert--warn geometry-note",
        children: [
          el("div", { className: "alert__title", text: "Approximate geometry" }),
          el("div", { text: note })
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
      text: "Services are date-specific observations, not a recurring timetable. Operating days are shown only when the backend reports them as known."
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
          el("th", { text: "Duration" }),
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
      var tr = el("tr", {
        children: [
          el("td", { children: [
            el("div", { text: dom.value(svc.service_no, svc.service_id) }),
            el("div", { className: "small muted", text: dom.value(svc.service_name, "") })
          ] }),
          el("td", { text: dom.value(svc.departure_time) }),
          el("td", { text: dom.value(svc.arrival_time) }),
          el("td", { text: dom.value(svc.duration) }),
          daysCell,
          fareCell,
          el("td", { text: dom.value(svc.observation_date) })
        ]
      });
      tbody.appendChild(tr);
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
          el("th", { text: "Observed" }),
          el("th", { text: "Validity" })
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
          el("td", { text: dom.value(fare.observation_date) }),
          el("td", { text: dom.value(fare.validity_period) })
        ]
      }));
    });
    table.appendChild(tbody);
    wrap.appendChild(table);
    card.appendChild(wrap);
    card.appendChild(el("p", {
      className: "small muted",
      text: "Fares are reported exactly as observed for the single date shown; they are not estimates."
    }));
    return card;
  }

  /* ------------------------------------------------------------- account --- */

  function wireAccount() {
    dom.byId("loginForm").addEventListener("submit", onLogin);
    dom.byId("registerForm").addEventListener("submit", onRegister);
    dom.byId("updateForm").addEventListener("submit", onUpdateProfile);
    dom.byId("changePasswordForm").addEventListener("submit", onChangePassword);
    dom.byId("logoutBtn").addEventListener("click", onLogout);
  }

  async function onLogin(event) {
    event.preventDefault();
    var message = dom.byId("accountMessage");
    dom.clearMessage(message);
    var email = dom.byId("loginEmail").value.trim();
    var password = dom.byId("loginPassword").value;
    if (!email || !password) {
      dom.showMessage(message, "error", "Missing input", "Enter your email and password.");
      return;
    }
    var button = dom.byId("loginBtn");
    dom.setBusy(button, true, "Signing in…");
    try {
      var data = await auth.login(email, password);
      dom.byId("loginForm").reset();
      dom.showMessage(message, "success", "Signed in", "Welcome back, " + (data.user.full_name || data.user.email) + ".");
      renderSession();
    } catch (err) {
      dom.showMessage(message, "error", "Sign-in failed", errorDetail(err));
    } finally {
      dom.setBusy(button, false);
    }
  }

  async function onRegister(event) {
    event.preventDefault();
    var message = dom.byId("accountMessage");
    dom.clearMessage(message);
    var email = dom.byId("regEmail").value.trim();
    var password = dom.byId("regPassword").value;
    var fullName = dom.byId("regName").value.trim();
    var phone = dom.byId("regPhone").value.trim();
    if (!email || !password) {
      dom.showMessage(message, "error", "Missing input", "Email and password are required.");
      return;
    }
    var button = dom.byId("registerBtn");
    dom.setBusy(button, true, "Registering…");
    try {
      var payload = { email: email, password: password };
      if (fullName) {
        payload.full_name = fullName;
      }
      if (phone) {
        payload.phone = phone;
      }
      var envelope = await auth.register(payload);
      dom.byId("registerForm").reset();
      dom.showMessage(message, "success", "Account created",
        "Passenger account " + envelope.data.email + " created. You can now log in.");
    } catch (err) {
      var title = err.status === 409 ? "Email already registered" : "Registration failed";
      dom.showMessage(message, "error", title, errorDetail(err));
    } finally {
      dom.setBusy(button, false);
    }
  }

  async function onUpdateProfile(event) {
    event.preventDefault();
    var message = dom.byId("accountMessage");
    dom.clearMessage(message);
    var button = dom.byId("updateBtn");
    dom.setBusy(button, true, "Saving…");
    try {
      var payload = {};
      var name = dom.byId("updName").value.trim();
      var phone = dom.byId("updPhone").value.trim();
      payload.full_name = name || null;
      payload.phone = phone || null;
      var user = await auth.updateProfile(payload);
      dom.showMessage(message, "success", "Profile updated", "Saved for " + user.email + ".");
      renderSession();
    } catch (err) {
      dom.showMessage(message, "error", "Update failed", errorDetail(err));
    } finally {
      dom.setBusy(button, false);
    }
  }

  async function onChangePassword(event) {
    event.preventDefault();
    var message = dom.byId("accountMessage");
    dom.clearMessage(message);
    var currentPassword = dom.byId("curPassword").value;
    var newPassword = dom.byId("newPassword").value;
    if (!currentPassword || !newPassword) {
      dom.showMessage(message, "error", "Missing input", "Enter your current and new password.");
      return;
    }
    var button = dom.byId("changePwBtn");
    dom.setBusy(button, true, "Updating…");
    try {
      await auth.changePassword(currentPassword, newPassword);
      dom.byId("changePasswordForm").reset();
      dom.showMessage(message, "success", "Password changed", "Use your new password next time you sign in.");
    } catch (err) {
      dom.showMessage(message, "error", "Could not change password", errorDetail(err));
    } finally {
      dom.setBusy(button, false);
    }
  }

  async function onLogout() {
    var message = dom.byId("accountMessage");
    dom.clearMessage(message);
    try {
      await auth.logout();
    } catch (err) {
      /* Local session is cleared regardless; report if the call failed. */
      auth.clear();
      dom.showMessage(message, "warn", "Logged out locally", "The logout call did not succeed: " + errorDetail(err));
      renderSession();
      return;
    }
    dom.showMessage(message, "success", "Logged out", "Your local session was cleared.");
    renderSession();
  }

  /* --------------------------------------------------------- session UI --- */

  function renderSession() {
    var authenticated = auth.isAuthenticated();
    var user = auth.getUser();
    var roleBadge = dom.byId("headerRole");
    roleBadge.textContent = authenticated && user ? dom.value(user.role, "user") : "Guest";
    roleBadge.className = "badge" + (authenticated ? " badge--ok" : "");

    dom.byId("authForms").hidden = authenticated;
    dom.byId("profilePanel").hidden = !authenticated;

    if (authenticated && user) {
      dom.byId("profileRole").textContent = dom.value(user.role);
      var body = dom.byId("profileBody");
      dom.clear(body);
      body.appendChild(dom.keyValues([
        ["User id", user.user_id],
        ["Email", user.email],
        ["Full name", user.full_name],
        ["Phone", user.phone],
        ["Role", user.role],
        ["Status", user.status],
        ["Created", user.created_at],
        ["Updated", user.updated_at],
        ["Data source", user.data_source]
      ]));
      dom.byId("updName").value = user.full_name || "";
      dom.byId("updPhone").value = user.phone || "";
    }
  }

  async function verifySessionOnLoad() {
    if (!auth.isAuthenticated()) {
      renderSession();
      return;
    }
    try {
      await auth.refresh();
      renderSession();
    } catch (err) {
      // Expired / invalid token: clear it and explain.
      auth.clear();
      renderSession();
      dom.showMessage(
        dom.byId("accountMessage"),
        "warn",
        "Session expired",
        "Your stored session is no longer valid (" + errorDetail(err) + "). Please log in again."
      );
    }
  }

  /* ------------------------------------------------------------ settings --- */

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
    wireSearch();
    wireRoutes();
    wireRouteBack();
    wireAccount();
    wireSettings();
    verifySessionOnLoad();
  }

  document.addEventListener("DOMContentLoaded", boot);
})();

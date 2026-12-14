/* Smart MSRTC client-testing - small DOM / formatting helpers.
 *
 * Deliberately dependency-free. Nothing here prints passwords or tokens.
 */
(function () {
  "use strict";

  var ns = window.MSRTC || (window.MSRTC = {});

  /** Shortcut for getElementById. */
  function byId(id) {
    return document.getElementById(id);
  }

  /** Remove every child of a node. */
  function clear(node) {
    while (node && node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  /** Create an element with optional class/text/attributes. */
  function el(tag, options) {
    options = options || {};
    var node = document.createElement(tag);
    if (options.className) {
      node.className = options.className;
    }
    if (options.text !== undefined && options.text !== null) {
      node.textContent = String(options.text);
    }
    if (options.attrs) {
      Object.keys(options.attrs).forEach(function (key) {
        if (options.attrs[key] !== undefined && options.attrs[key] !== null) {
          node.setAttribute(key, String(options.attrs[key]));
        }
      });
    }
    (options.children || []).forEach(function (child) {
      if (child) {
        node.appendChild(child);
      }
    });
    return node;
  }

  /**
   * Render a value as readable text. Null / undefined / "" become an explicit
   * "Unknown" marker so the UI never invents a value the backend did not send.
   */
  function value(input, fallback) {
    if (input === null || input === undefined || input === "") {
      return fallback === undefined ? "Unknown" : fallback;
    }
    if (typeof input === "boolean") {
      return input ? "Yes" : "No";
    }
    return String(input);
  }

  /** A <span class="unknown"> marker for missing values. */
  function unknownNode(text) {
    return el("span", { className: "unknown", text: text || "Unknown" });
  }

  /** Return a value or an "Unknown" marker node. */
  function valueOrUnknown(input) {
    if (input === null || input === undefined || input === "") {
      return unknownNode();
    }
    return document.createTextNode(value(input));
  }

  /** Build a badge span from a backend status string. */
  function badge(text, tone) {
    return el("span", {
      className: "badge" + (tone ? " badge--" + tone : ""),
      text: value(text)
    });
  }

  /** Tone mapping for common backend vocabularies. */
  function toneForStatus(status) {
    var s = String(status || "").toLowerCase();
    if (["verified", "active", "official_verified", "official_observed", "ready"].indexOf(s) !== -1) {
      return "ok";
    }
    if (["provisional", "suspended", "partial", "pending"].indexOf(s) !== -1) {
      return "warn";
    }
    if (["quarantined", "disabled", "failed", "unavailable"].indexOf(s) !== -1) {
      return "danger";
    }
    return "";
  }

  /** Show a message inside a container (never window.alert). */
  function showMessage(container, kind, title, detail) {
    if (!container) {
      return;
    }
    clear(container);
    var box = el("div", { className: "alert alert--" + kind });
    if (title) {
      box.appendChild(el("div", { className: "alert__title", text: title }));
    }
    if (detail) {
      box.appendChild(el("div", { text: detail }));
    }
    container.appendChild(box);
  }

  /** Clear a message container. */
  function clearMessage(container) {
    if (container) {
      clear(container);
    }
  }

  /** Toggle a button's busy state and block duplicate submissions. */
  function setBusy(button, busy, busyLabel, idleLabel) {
    if (!button) {
      return;
    }
    if (busy) {
      if (!button.dataset.idleLabel) {
        button.dataset.idleLabel = button.textContent;
      }
      button.disabled = true;
      clear(button);
      button.appendChild(el("span", { className: "loading-inline" }));
      button.appendChild(document.createTextNode(busyLabel || "Working…"));
    } else {
      button.disabled = false;
      button.textContent = idleLabel || button.dataset.idleLabel || button.textContent;
      delete button.dataset.idleLabel;
    }
  }

  /** Render a list of {label,value} rows as a <dl class="kv">. */
  function keyValues(rows) {
    var dl = el("dl", { className: "kv" });
    rows.forEach(function (pair) {
      dl.appendChild(el("dt", { text: pair[0] }));
      var dd = el("dd");
      if (pair[1] instanceof Node) {
        dd.appendChild(pair[1]);
      } else {
        dd.appendChild(valueOrUnknown(pair[1]));
      }
      dl.appendChild(dd);
    });
    return dl;
  }

  /** "Loading…" placeholder block. */
  function loadingState(message) {
    return el("div", {
      className: "state",
      children: [
        el("div", { className: "spinner" }),
        el("div", { text: message || "Loading…" })
      ]
    });
  }

  /** Empty-result block. */
  function emptyState(message) {
    return el("div", { className: "state state--empty", text: message || "No results." });
  }

  /**
   * Render an unknown/missing value with a reminder that the backend returned
   * nothing, rather than guessing.
   */

  /** Truncate a token-like string for display; never used for actual tokens. */
  function shortId(text, max) {
    var s = String(text || "");
    max = max || 18;
    return s.length > max ? s.slice(0, max) + "…" : s;
  }

  ns.dom = {
    byId: byId,
    clear: clear,
    el: el,
    value: value,
    valueOrUnknown: valueOrUnknown,
    unknownNode: unknownNode,
    badge: badge,
    toneForStatus: toneForStatus,
    showMessage: showMessage,
    clearMessage: clearMessage,
    setBusy: setBusy,
    keyValues: keyValues,
    loadingState: loadingState,
    emptyState: emptyState,
    shortId: shortId
  };
})();

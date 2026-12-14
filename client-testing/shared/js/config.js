/* Smart MSRTC client-testing - runtime configuration.
 *
 * The backend base URL can be changed without editing any file:
 *   1) append ?api=http://host:port/api/v1 to the page URL, or
 *   2) set it from the "Backend" field in either client (stored in localStorage).
 *
 * Default is the local FastAPI server started with the documented command.
 */
(function () {
  "use strict";

  var DEFAULT_API_BASE = "http://127.0.0.1:8000/api/v1";
  var STORAGE_KEY = "msrtc.apiBase";

  var fromQuery = null;
  try {
    fromQuery = new URLSearchParams(window.location.search).get("api");
  } catch (err) {
    fromQuery = null;
  }

  var fromStorage = null;
  try {
    fromStorage = window.localStorage.getItem(STORAGE_KEY);
  } catch (err) {
    fromStorage = null;
  }

  window.MSRTC = window.MSRTC || {};
  window.MSRTC.config = {
    apiBase: fromQuery || fromStorage || DEFAULT_API_BASE,
    storageKey: STORAGE_KEY,
    /** Persist a new base URL for subsequent visits. */
    setApiBase: function (value) {
      var clean = String(value || "").trim().replace(/\/+$/, "");
      if (!clean) {
        return;
      }
      window.MSRTC.config.apiBase = clean;
      try {
        window.localStorage.setItem(STORAGE_KEY, clean);
      } catch (err) {
        /* localStorage may be unavailable; the in-memory value still applies. */
      }
    }
  };
})();

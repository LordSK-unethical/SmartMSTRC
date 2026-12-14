/* Smart MSRTC client-testing - HTTP API client.
 *
 * A thin wrapper over fetch() that:
 *   - targets the configurable backend base URL,
 *   - sends/receives JSON,
 *   - attaches a bearer token when a request needs authentication,
 *   - surfaces the backend's real response envelope on errors,
 *   - distinguishes network failures from HTTP failures from malformed JSON,
 *   - preserves pagination metadata,
 *   - never substitutes dummy data for a failed request.
 */
(function () {
  "use strict";

  var ns = window.MSRTC || (window.MSRTC = {});

  /**
   * Error raised for every failed request. `status` is 0 for network failures.
   * `code` comes from the backend envelope when available.
   */
  function ApiError(message, options) {
    options = options || {};
    this.name = "ApiError";
    this.message = message;
    this.status = options.status || 0;
    this.code = options.code || "ERROR";
    this.details = options.details === undefined ? null : options.details;
    this.envelope = options.envelope || null;
    this.kind = options.kind || "http";
  }
  ApiError.prototype = Object.create(Error.prototype);
  ApiError.prototype.constructor = ApiError;

  /** Build the full URL, appending defined query parameters. */
  function buildUrl(path, query) {
    var base = String(ns.config.apiBase || "").replace(/\/+$/, "");
    var url = base + path;
    if (query) {
      var parts = [];
      Object.keys(query).forEach(function (key) {
        var val = query[key];
        if (val !== undefined && val !== null && val !== "") {
          parts.push(encodeURIComponent(key) + "=" + encodeURIComponent(val));
        }
      });
      if (parts.length) {
        url += (url.indexOf("?") === -1 ? "?" : "&") + parts.join("&");
      }
    }
    return url;
  }

  /**
   * Perform a request.
   *
   * @param {string} method HTTP method.
   * @param {string} path   Path beginning with "/", relative to the API base.
   * @param {object} [options]
   * @param {object} [options.body]  JSON request body.
   * @param {object} [options.query] Query parameters (undefined values skipped).
   * @param {boolean} [options.auth] Send the stored bearer token.
   * @param {string} [options.token] Use an explicit token instead of the stored one.
   * @returns {Promise<object|null>} The parsed envelope, or null for an empty body.
   */
  async function request(method, path, options) {
    options = options || {};
    var headers = { Accept: "application/json" };

    if (options.body !== undefined) {
      headers["Content-Type"] = "application/json";
    }

    if (options.auth || options.token) {
      var token = options.token || (ns.auth ? ns.auth.getToken() : null);
      if (!token) {
        throw new ApiError("You are not signed in. Please log in first.", {
          status: 401,
          code: "NO_TOKEN",
          kind: "client"
        });
      }
      headers.Authorization = "Bearer " + token;
    }

    var fetchOptions = { method: method, headers: headers };
    if (options.body !== undefined) {
      fetchOptions.body = JSON.stringify(options.body);
    }

    var response;
    try {
      response = await fetch(buildUrl(path, options.query), fetchOptions);
    } catch (networkError) {
      throw new ApiError(
        "Cannot reach the backend at " + ns.config.apiBase + ".",
        { status: 0, code: "NETWORK_ERROR", kind: "network", details: String(networkError) }
      );
    }

    var text = "";
    try {
      text = await response.text();
    } catch (readError) {
      text = "";
    }

    var payload = null;
    if (text) {
      try {
        payload = JSON.parse(text);
      } catch (parseError) {
        throw new ApiError(
          "The backend returned a response that is not valid JSON (HTTP " + response.status + ").",
          { status: response.status, code: "INVALID_JSON", kind: "parse" }
        );
      }
    }

    if (!response.ok) {
      var envelope = payload && typeof payload === "object" ? payload : null;
      var message = (envelope && envelope.message) || "Request failed with HTTP " + response.status + ".";
      var code = (envelope && envelope.error && envelope.error.code) || "HTTP_" + response.status;
      var details = envelope && envelope.error ? envelope.error.details : null;
      throw new ApiError(message, {
        status: response.status,
        code: code,
        details: details,
        envelope: envelope,
        kind: "http"
      });
    }

    return payload;
  }

  ns.ApiError = ApiError;
  ns.api = {
    request: request,
    get: function (path, options) {
      return request("GET", path, options);
    },
    post: function (path, body, options) {
      return request("POST", path, Object.assign({}, options, { body: body }));
    },
    patch: function (path, body, options) {
      return request("PATCH", path, Object.assign({}, options, { body: body }));
    }
  };
})();

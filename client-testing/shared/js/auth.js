/* Smart MSRTC client-testing - authentication session helper.
 *
 * The access token and the safe user profile are kept in sessionStorage
 * (cleared when the tab closes). Passwords are NEVER stored. Nothing here
 * writes tokens or passwords to the console.
 */
(function () {
  "use strict";

  var ns = window.MSRTC || (window.MSRTC = {});

  var TOKEN_KEY = "msrtc.token";
  var USER_KEY = "msrtc.user";

  function read(key) {
    try {
      return window.sessionStorage.getItem(key);
    } catch (err) {
      return null;
    }
  }

  function write(key, value) {
    try {
      window.sessionStorage.setItem(key, value);
    } catch (err) {
      /* Private-mode storage can fail; the in-memory copy still works below. */
    }
  }

  function remove(key) {
    try {
      window.sessionStorage.removeItem(key);
    } catch (err) {
      /* ignore */
    }
  }

  var memoryToken = null;
  var memoryUser = null;

  var auth = {
    /** Persist the token + safe user profile for this tab. */
    setSession: function (token, user) {
      memoryToken = token || null;
      memoryUser = user || null;
      if (token) {
        write(TOKEN_KEY, token);
      } else {
        remove(TOKEN_KEY);
      }
      if (user) {
        write(USER_KEY, JSON.stringify(user));
      } else {
        remove(USER_KEY);
      }
    },

    /** Replace just the cached profile. */
    setUser: function (user) {
      memoryUser = user || null;
      if (user) {
        write(USER_KEY, JSON.stringify(user));
      } else {
        remove(USER_KEY);
      }
    },

    getToken: function () {
      return memoryToken || read(TOKEN_KEY);
    },

    getUser: function () {
      if (memoryUser) {
        return memoryUser;
      }
      var raw = read(USER_KEY);
      if (!raw) {
        return null;
      }
      try {
        memoryUser = JSON.parse(raw);
      } catch (err) {
        memoryUser = null;
      }
      return memoryUser;
    },

    isAuthenticated: function () {
      return !!auth.getToken();
    },

    role: function () {
      var user = auth.getUser();
      return user ? user.role : null;
    },

    /** Clear the local session (used on logout and on authorization failure). */
    clear: function () {
      memoryToken = null;
      memoryUser = null;
      remove(TOKEN_KEY);
      remove(USER_KEY);
    },

    /** Register a passenger account. Does not create a session. */
    register: async function (payload) {
      return ns.api.post("/auth/register", payload, { auth: false });
    },

    /** Log in and store the resulting session. Returns the token payload. */
    login: async function (email, password) {
      var envelope = await ns.api.post("/auth/login", { email: email, password: password }, { auth: false });
      var data = envelope && envelope.data;
      auth.setSession(data.access_token, data.user);
      return data;
    },

    /** Refresh the cached profile from the backend. */
    refresh: async function () {
      var envelope = await ns.api.get("/auth/me", { auth: true });
      auth.setUser(envelope.data);
      return envelope.data;
    },

    /**
     * Log out. The backend is honest that stateless tokens are not revoked, so
     * the client clears its local session regardless of the response.
     */
    logout: async function () {
      try {
        if (auth.getToken()) {
          await ns.api.post("/auth/logout", undefined, { auth: true });
        }
      } finally {
        auth.clear();
      }
    },

    /** Change the current user's password. */
    changePassword: async function (currentPassword, newPassword) {
      return ns.api.post(
        "/auth/change-password",
        { current_password: currentPassword, new_password: newPassword },
        { auth: true }
      );
    },

    /** Update the current user's permitted profile fields. */
    updateProfile: async function (payload) {
      var envelope = await ns.api.patch("/auth/me", payload, { auth: true });
      auth.setUser(envelope.data);
      return envelope.data;
    }
  };

  ns.auth = auth;
})();

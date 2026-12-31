(function() {
  "use strict";
  var jsxRuntime = { exports: {} };
  var reactJsxRuntime_production_min = {};
  var react = { exports: {} };
  var react_production_min = {};
  /**
   * @license React
   * react.production.min.js
   *
   * Copyright (c) Facebook, Inc. and its affiliates.
   *
   * This source code is licensed under the MIT license found in the
   * LICENSE file in the root directory of this source tree.
   */
  var hasRequiredReact_production_min;
  function requireReact_production_min() {
    if (hasRequiredReact_production_min) return react_production_min;
    hasRequiredReact_production_min = 1;
    var l = Symbol.for("react.element"), n = Symbol.for("react.portal"), p = Symbol.for("react.fragment"), q = Symbol.for("react.strict_mode"), r = Symbol.for("react.profiler"), t = Symbol.for("react.provider"), u = Symbol.for("react.context"), v = Symbol.for("react.forward_ref"), w = Symbol.for("react.suspense"), x = Symbol.for("react.memo"), y = Symbol.for("react.lazy"), z = Symbol.iterator;
    function A(a) {
      if (null === a || "object" !== typeof a) return null;
      a = z && a[z] || a["@@iterator"];
      return "function" === typeof a ? a : null;
    }
    var B = { isMounted: function() {
      return false;
    }, enqueueForceUpdate: function() {
    }, enqueueReplaceState: function() {
    }, enqueueSetState: function() {
    } }, C = Object.assign, D = {};
    function E(a, b, e) {
      this.props = a;
      this.context = b;
      this.refs = D;
      this.updater = e || B;
    }
    E.prototype.isReactComponent = {};
    E.prototype.setState = function(a, b) {
      if ("object" !== typeof a && "function" !== typeof a && null != a) throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");
      this.updater.enqueueSetState(this, a, b, "setState");
    };
    E.prototype.forceUpdate = function(a) {
      this.updater.enqueueForceUpdate(this, a, "forceUpdate");
    };
    function F() {
    }
    F.prototype = E.prototype;
    function G(a, b, e) {
      this.props = a;
      this.context = b;
      this.refs = D;
      this.updater = e || B;
    }
    var H = G.prototype = new F();
    H.constructor = G;
    C(H, E.prototype);
    H.isPureReactComponent = true;
    var I = Array.isArray, J = Object.prototype.hasOwnProperty, K = { current: null }, L = { key: true, ref: true, __self: true, __source: true };
    function M(a, b, e) {
      var d, c = {}, k = null, h = null;
      if (null != b) for (d in void 0 !== b.ref && (h = b.ref), void 0 !== b.key && (k = "" + b.key), b) J.call(b, d) && !L.hasOwnProperty(d) && (c[d] = b[d]);
      var g = arguments.length - 2;
      if (1 === g) c.children = e;
      else if (1 < g) {
        for (var f = Array(g), m = 0; m < g; m++) f[m] = arguments[m + 2];
        c.children = f;
      }
      if (a && a.defaultProps) for (d in g = a.defaultProps, g) void 0 === c[d] && (c[d] = g[d]);
      return { $$typeof: l, type: a, key: k, ref: h, props: c, _owner: K.current };
    }
    function N(a, b) {
      return { $$typeof: l, type: a.type, key: b, ref: a.ref, props: a.props, _owner: a._owner };
    }
    function O(a) {
      return "object" === typeof a && null !== a && a.$$typeof === l;
    }
    function escape(a) {
      var b = { "=": "=0", ":": "=2" };
      return "$" + a.replace(/[=:]/g, function(a2) {
        return b[a2];
      });
    }
    var P = /\/+/g;
    function Q(a, b) {
      return "object" === typeof a && null !== a && null != a.key ? escape("" + a.key) : b.toString(36);
    }
    function R(a, b, e, d, c) {
      var k = typeof a;
      if ("undefined" === k || "boolean" === k) a = null;
      var h = false;
      if (null === a) h = true;
      else switch (k) {
        case "string":
        case "number":
          h = true;
          break;
        case "object":
          switch (a.$$typeof) {
            case l:
            case n:
              h = true;
          }
      }
      if (h) return h = a, c = c(h), a = "" === d ? "." + Q(h, 0) : d, I(c) ? (e = "", null != a && (e = a.replace(P, "$&/") + "/"), R(c, b, e, "", function(a2) {
        return a2;
      })) : null != c && (O(c) && (c = N(c, e + (!c.key || h && h.key === c.key ? "" : ("" + c.key).replace(P, "$&/") + "/") + a)), b.push(c)), 1;
      h = 0;
      d = "" === d ? "." : d + ":";
      if (I(a)) for (var g = 0; g < a.length; g++) {
        k = a[g];
        var f = d + Q(k, g);
        h += R(k, b, e, f, c);
      }
      else if (f = A(a), "function" === typeof f) for (a = f.call(a), g = 0; !(k = a.next()).done; ) k = k.value, f = d + Q(k, g++), h += R(k, b, e, f, c);
      else if ("object" === k) throw b = String(a), Error("Objects are not valid as a React child (found: " + ("[object Object]" === b ? "object with keys {" + Object.keys(a).join(", ") + "}" : b) + "). If you meant to render a collection of children, use an array instead.");
      return h;
    }
    function S(a, b, e) {
      if (null == a) return a;
      var d = [], c = 0;
      R(a, d, "", "", function(a2) {
        return b.call(e, a2, c++);
      });
      return d;
    }
    function T(a) {
      if (-1 === a._status) {
        var b = a._result;
        b = b();
        b.then(function(b2) {
          if (0 === a._status || -1 === a._status) a._status = 1, a._result = b2;
        }, function(b2) {
          if (0 === a._status || -1 === a._status) a._status = 2, a._result = b2;
        });
        -1 === a._status && (a._status = 0, a._result = b);
      }
      if (1 === a._status) return a._result.default;
      throw a._result;
    }
    var U = { current: null }, V = { transition: null }, W = { ReactCurrentDispatcher: U, ReactCurrentBatchConfig: V, ReactCurrentOwner: K };
    function X() {
      throw Error("act(...) is not supported in production builds of React.");
    }
    react_production_min.Children = { map: S, forEach: function(a, b, e) {
      S(a, function() {
        b.apply(this, arguments);
      }, e);
    }, count: function(a) {
      var b = 0;
      S(a, function() {
        b++;
      });
      return b;
    }, toArray: function(a) {
      return S(a, function(a2) {
        return a2;
      }) || [];
    }, only: function(a) {
      if (!O(a)) throw Error("React.Children.only expected to receive a single React element child.");
      return a;
    } };
    react_production_min.Component = E;
    react_production_min.Fragment = p;
    react_production_min.Profiler = r;
    react_production_min.PureComponent = G;
    react_production_min.StrictMode = q;
    react_production_min.Suspense = w;
    react_production_min.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = W;
    react_production_min.act = X;
    react_production_min.cloneElement = function(a, b, e) {
      if (null === a || void 0 === a) throw Error("React.cloneElement(...): The argument must be a React element, but you passed " + a + ".");
      var d = C({}, a.props), c = a.key, k = a.ref, h = a._owner;
      if (null != b) {
        void 0 !== b.ref && (k = b.ref, h = K.current);
        void 0 !== b.key && (c = "" + b.key);
        if (a.type && a.type.defaultProps) var g = a.type.defaultProps;
        for (f in b) J.call(b, f) && !L.hasOwnProperty(f) && (d[f] = void 0 === b[f] && void 0 !== g ? g[f] : b[f]);
      }
      var f = arguments.length - 2;
      if (1 === f) d.children = e;
      else if (1 < f) {
        g = Array(f);
        for (var m = 0; m < f; m++) g[m] = arguments[m + 2];
        d.children = g;
      }
      return { $$typeof: l, type: a.type, key: c, ref: k, props: d, _owner: h };
    };
    react_production_min.createContext = function(a) {
      a = { $$typeof: u, _currentValue: a, _currentValue2: a, _threadCount: 0, Provider: null, Consumer: null, _defaultValue: null, _globalName: null };
      a.Provider = { $$typeof: t, _context: a };
      return a.Consumer = a;
    };
    react_production_min.createElement = M;
    react_production_min.createFactory = function(a) {
      var b = M.bind(null, a);
      b.type = a;
      return b;
    };
    react_production_min.createRef = function() {
      return { current: null };
    };
    react_production_min.forwardRef = function(a) {
      return { $$typeof: v, render: a };
    };
    react_production_min.isValidElement = O;
    react_production_min.lazy = function(a) {
      return { $$typeof: y, _payload: { _status: -1, _result: a }, _init: T };
    };
    react_production_min.memo = function(a, b) {
      return { $$typeof: x, type: a, compare: void 0 === b ? null : b };
    };
    react_production_min.startTransition = function(a) {
      var b = V.transition;
      V.transition = {};
      try {
        a();
      } finally {
        V.transition = b;
      }
    };
    react_production_min.unstable_act = X;
    react_production_min.useCallback = function(a, b) {
      return U.current.useCallback(a, b);
    };
    react_production_min.useContext = function(a) {
      return U.current.useContext(a);
    };
    react_production_min.useDebugValue = function() {
    };
    react_production_min.useDeferredValue = function(a) {
      return U.current.useDeferredValue(a);
    };
    react_production_min.useEffect = function(a, b) {
      return U.current.useEffect(a, b);
    };
    react_production_min.useId = function() {
      return U.current.useId();
    };
    react_production_min.useImperativeHandle = function(a, b, e) {
      return U.current.useImperativeHandle(a, b, e);
    };
    react_production_min.useInsertionEffect = function(a, b) {
      return U.current.useInsertionEffect(a, b);
    };
    react_production_min.useLayoutEffect = function(a, b) {
      return U.current.useLayoutEffect(a, b);
    };
    react_production_min.useMemo = function(a, b) {
      return U.current.useMemo(a, b);
    };
    react_production_min.useReducer = function(a, b, e) {
      return U.current.useReducer(a, b, e);
    };
    react_production_min.useRef = function(a) {
      return U.current.useRef(a);
    };
    react_production_min.useState = function(a) {
      return U.current.useState(a);
    };
    react_production_min.useSyncExternalStore = function(a, b, e) {
      return U.current.useSyncExternalStore(a, b, e);
    };
    react_production_min.useTransition = function() {
      return U.current.useTransition();
    };
    react_production_min.version = "18.3.1";
    return react_production_min;
  }
  var hasRequiredReact;
  function requireReact() {
    if (hasRequiredReact) return react.exports;
    hasRequiredReact = 1;
    {
      react.exports = requireReact_production_min();
    }
    return react.exports;
  }
  /**
   * @license React
   * react-jsx-runtime.production.min.js
   *
   * Copyright (c) Facebook, Inc. and its affiliates.
   *
   * This source code is licensed under the MIT license found in the
   * LICENSE file in the root directory of this source tree.
   */
  var hasRequiredReactJsxRuntime_production_min;
  function requireReactJsxRuntime_production_min() {
    if (hasRequiredReactJsxRuntime_production_min) return reactJsxRuntime_production_min;
    hasRequiredReactJsxRuntime_production_min = 1;
    var f = requireReact(), k = Symbol.for("react.element"), l = Symbol.for("react.fragment"), m = Object.prototype.hasOwnProperty, n = f.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.ReactCurrentOwner, p = { key: true, ref: true, __self: true, __source: true };
    function q(c, a, g) {
      var b, d = {}, e = null, h = null;
      void 0 !== g && (e = "" + g);
      void 0 !== a.key && (e = "" + a.key);
      void 0 !== a.ref && (h = a.ref);
      for (b in a) m.call(a, b) && !p.hasOwnProperty(b) && (d[b] = a[b]);
      if (c && c.defaultProps) for (b in a = c.defaultProps, a) void 0 === d[b] && (d[b] = a[b]);
      return { $$typeof: k, type: c, key: e, ref: h, props: d, _owner: n.current };
    }
    reactJsxRuntime_production_min.Fragment = l;
    reactJsxRuntime_production_min.jsx = q;
    reactJsxRuntime_production_min.jsxs = q;
    return reactJsxRuntime_production_min;
  }
  var hasRequiredJsxRuntime;
  function requireJsxRuntime() {
    if (hasRequiredJsxRuntime) return jsxRuntime.exports;
    hasRequiredJsxRuntime = 1;
    {
      jsxRuntime.exports = requireReactJsxRuntime_production_min();
    }
    return jsxRuntime.exports;
  }
  var jsxRuntimeExports = requireJsxRuntime();
  var client = {};
  var reactDom = { exports: {} };
  var reactDom_production_min = {};
  var scheduler = { exports: {} };
  var scheduler_production_min = {};
  /**
   * @license React
   * scheduler.production.min.js
   *
   * Copyright (c) Facebook, Inc. and its affiliates.
   *
   * This source code is licensed under the MIT license found in the
   * LICENSE file in the root directory of this source tree.
   */
  var hasRequiredScheduler_production_min;
  function requireScheduler_production_min() {
    if (hasRequiredScheduler_production_min) return scheduler_production_min;
    hasRequiredScheduler_production_min = 1;
    (function(exports$1) {
      function f(a, b) {
        var c = a.length;
        a.push(b);
        a: for (; 0 < c; ) {
          var d = c - 1 >>> 1, e = a[d];
          if (0 < g(e, b)) a[d] = b, a[c] = e, c = d;
          else break a;
        }
      }
      function h(a) {
        return 0 === a.length ? null : a[0];
      }
      function k(a) {
        if (0 === a.length) return null;
        var b = a[0], c = a.pop();
        if (c !== b) {
          a[0] = c;
          a: for (var d = 0, e = a.length, w = e >>> 1; d < w; ) {
            var m = 2 * (d + 1) - 1, C = a[m], n = m + 1, x = a[n];
            if (0 > g(C, c)) n < e && 0 > g(x, C) ? (a[d] = x, a[n] = c, d = n) : (a[d] = C, a[m] = c, d = m);
            else if (n < e && 0 > g(x, c)) a[d] = x, a[n] = c, d = n;
            else break a;
          }
        }
        return b;
      }
      function g(a, b) {
        var c = a.sortIndex - b.sortIndex;
        return 0 !== c ? c : a.id - b.id;
      }
      if ("object" === typeof performance && "function" === typeof performance.now) {
        var l = performance;
        exports$1.unstable_now = function() {
          return l.now();
        };
      } else {
        var p = Date, q = p.now();
        exports$1.unstable_now = function() {
          return p.now() - q;
        };
      }
      var r = [], t = [], u = 1, v = null, y = 3, z = false, A = false, B = false, D = "function" === typeof setTimeout ? setTimeout : null, E = "function" === typeof clearTimeout ? clearTimeout : null, F = "undefined" !== typeof setImmediate ? setImmediate : null;
      "undefined" !== typeof navigator && void 0 !== navigator.scheduling && void 0 !== navigator.scheduling.isInputPending && navigator.scheduling.isInputPending.bind(navigator.scheduling);
      function G(a) {
        for (var b = h(t); null !== b; ) {
          if (null === b.callback) k(t);
          else if (b.startTime <= a) k(t), b.sortIndex = b.expirationTime, f(r, b);
          else break;
          b = h(t);
        }
      }
      function H(a) {
        B = false;
        G(a);
        if (!A) if (null !== h(r)) A = true, I(J);
        else {
          var b = h(t);
          null !== b && K(H, b.startTime - a);
        }
      }
      function J(a, b) {
        A = false;
        B && (B = false, E(L), L = -1);
        z = true;
        var c = y;
        try {
          G(b);
          for (v = h(r); null !== v && (!(v.expirationTime > b) || a && !M()); ) {
            var d = v.callback;
            if ("function" === typeof d) {
              v.callback = null;
              y = v.priorityLevel;
              var e = d(v.expirationTime <= b);
              b = exports$1.unstable_now();
              "function" === typeof e ? v.callback = e : v === h(r) && k(r);
              G(b);
            } else k(r);
            v = h(r);
          }
          if (null !== v) var w = true;
          else {
            var m = h(t);
            null !== m && K(H, m.startTime - b);
            w = false;
          }
          return w;
        } finally {
          v = null, y = c, z = false;
        }
      }
      var N = false, O = null, L = -1, P = 5, Q = -1;
      function M() {
        return exports$1.unstable_now() - Q < P ? false : true;
      }
      function R() {
        if (null !== O) {
          var a = exports$1.unstable_now();
          Q = a;
          var b = true;
          try {
            b = O(true, a);
          } finally {
            b ? S() : (N = false, O = null);
          }
        } else N = false;
      }
      var S;
      if ("function" === typeof F) S = function() {
        F(R);
      };
      else if ("undefined" !== typeof MessageChannel) {
        var T = new MessageChannel(), U = T.port2;
        T.port1.onmessage = R;
        S = function() {
          U.postMessage(null);
        };
      } else S = function() {
        D(R, 0);
      };
      function I(a) {
        O = a;
        N || (N = true, S());
      }
      function K(a, b) {
        L = D(function() {
          a(exports$1.unstable_now());
        }, b);
      }
      exports$1.unstable_IdlePriority = 5;
      exports$1.unstable_ImmediatePriority = 1;
      exports$1.unstable_LowPriority = 4;
      exports$1.unstable_NormalPriority = 3;
      exports$1.unstable_Profiling = null;
      exports$1.unstable_UserBlockingPriority = 2;
      exports$1.unstable_cancelCallback = function(a) {
        a.callback = null;
      };
      exports$1.unstable_continueExecution = function() {
        A || z || (A = true, I(J));
      };
      exports$1.unstable_forceFrameRate = function(a) {
        0 > a || 125 < a ? console.error("forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported") : P = 0 < a ? Math.floor(1e3 / a) : 5;
      };
      exports$1.unstable_getCurrentPriorityLevel = function() {
        return y;
      };
      exports$1.unstable_getFirstCallbackNode = function() {
        return h(r);
      };
      exports$1.unstable_next = function(a) {
        switch (y) {
          case 1:
          case 2:
          case 3:
            var b = 3;
            break;
          default:
            b = y;
        }
        var c = y;
        y = b;
        try {
          return a();
        } finally {
          y = c;
        }
      };
      exports$1.unstable_pauseExecution = function() {
      };
      exports$1.unstable_requestPaint = function() {
      };
      exports$1.unstable_runWithPriority = function(a, b) {
        switch (a) {
          case 1:
          case 2:
          case 3:
          case 4:
          case 5:
            break;
          default:
            a = 3;
        }
        var c = y;
        y = a;
        try {
          return b();
        } finally {
          y = c;
        }
      };
      exports$1.unstable_scheduleCallback = function(a, b, c) {
        var d = exports$1.unstable_now();
        "object" === typeof c && null !== c ? (c = c.delay, c = "number" === typeof c && 0 < c ? d + c : d) : c = d;
        switch (a) {
          case 1:
            var e = -1;
            break;
          case 2:
            e = 250;
            break;
          case 5:
            e = 1073741823;
            break;
          case 4:
            e = 1e4;
            break;
          default:
            e = 5e3;
        }
        e = c + e;
        a = { id: u++, callback: b, priorityLevel: a, startTime: c, expirationTime: e, sortIndex: -1 };
        c > d ? (a.sortIndex = c, f(t, a), null === h(r) && a === h(t) && (B ? (E(L), L = -1) : B = true, K(H, c - d))) : (a.sortIndex = e, f(r, a), A || z || (A = true, I(J)));
        return a;
      };
      exports$1.unstable_shouldYield = M;
      exports$1.unstable_wrapCallback = function(a) {
        var b = y;
        return function() {
          var c = y;
          y = b;
          try {
            return a.apply(this, arguments);
          } finally {
            y = c;
          }
        };
      };
    })(scheduler_production_min);
    return scheduler_production_min;
  }
  var hasRequiredScheduler;
  function requireScheduler() {
    if (hasRequiredScheduler) return scheduler.exports;
    hasRequiredScheduler = 1;
    {
      scheduler.exports = requireScheduler_production_min();
    }
    return scheduler.exports;
  }
  /**
   * @license React
   * react-dom.production.min.js
   *
   * Copyright (c) Facebook, Inc. and its affiliates.
   *
   * This source code is licensed under the MIT license found in the
   * LICENSE file in the root directory of this source tree.
   */
  var hasRequiredReactDom_production_min;
  function requireReactDom_production_min() {
    if (hasRequiredReactDom_production_min) return reactDom_production_min;
    hasRequiredReactDom_production_min = 1;
    var aa = requireReact(), ca = requireScheduler();
    function p(a) {
      for (var b = "https://reactjs.org/docs/error-decoder.html?invariant=" + a, c = 1; c < arguments.length; c++) b += "&args[]=" + encodeURIComponent(arguments[c]);
      return "Minified React error #" + a + "; visit " + b + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
    }
    var da = /* @__PURE__ */ new Set(), ea = {};
    function fa(a, b) {
      ha(a, b);
      ha(a + "Capture", b);
    }
    function ha(a, b) {
      ea[a] = b;
      for (a = 0; a < b.length; a++) da.add(b[a]);
    }
    var ia = !("undefined" === typeof window || "undefined" === typeof window.document || "undefined" === typeof window.document.createElement), ja = Object.prototype.hasOwnProperty, ka = /^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/, la = {}, ma = {};
    function oa(a) {
      if (ja.call(ma, a)) return true;
      if (ja.call(la, a)) return false;
      if (ka.test(a)) return ma[a] = true;
      la[a] = true;
      return false;
    }
    function pa(a, b, c, d) {
      if (null !== c && 0 === c.type) return false;
      switch (typeof b) {
        case "function":
        case "symbol":
          return true;
        case "boolean":
          if (d) return false;
          if (null !== c) return !c.acceptsBooleans;
          a = a.toLowerCase().slice(0, 5);
          return "data-" !== a && "aria-" !== a;
        default:
          return false;
      }
    }
    function qa(a, b, c, d) {
      if (null === b || "undefined" === typeof b || pa(a, b, c, d)) return true;
      if (d) return false;
      if (null !== c) switch (c.type) {
        case 3:
          return !b;
        case 4:
          return false === b;
        case 5:
          return isNaN(b);
        case 6:
          return isNaN(b) || 1 > b;
      }
      return false;
    }
    function v(a, b, c, d, e, f, g) {
      this.acceptsBooleans = 2 === b || 3 === b || 4 === b;
      this.attributeName = d;
      this.attributeNamespace = e;
      this.mustUseProperty = c;
      this.propertyName = a;
      this.type = b;
      this.sanitizeURL = f;
      this.removeEmptyString = g;
    }
    var z = {};
    "children dangerouslySetInnerHTML defaultValue defaultChecked innerHTML suppressContentEditableWarning suppressHydrationWarning style".split(" ").forEach(function(a) {
      z[a] = new v(a, 0, false, a, null, false, false);
    });
    [["acceptCharset", "accept-charset"], ["className", "class"], ["htmlFor", "for"], ["httpEquiv", "http-equiv"]].forEach(function(a) {
      var b = a[0];
      z[b] = new v(b, 1, false, a[1], null, false, false);
    });
    ["contentEditable", "draggable", "spellCheck", "value"].forEach(function(a) {
      z[a] = new v(a, 2, false, a.toLowerCase(), null, false, false);
    });
    ["autoReverse", "externalResourcesRequired", "focusable", "preserveAlpha"].forEach(function(a) {
      z[a] = new v(a, 2, false, a, null, false, false);
    });
    "allowFullScreen async autoFocus autoPlay controls default defer disabled disablePictureInPicture disableRemotePlayback formNoValidate hidden loop noModule noValidate open playsInline readOnly required reversed scoped seamless itemScope".split(" ").forEach(function(a) {
      z[a] = new v(a, 3, false, a.toLowerCase(), null, false, false);
    });
    ["checked", "multiple", "muted", "selected"].forEach(function(a) {
      z[a] = new v(a, 3, true, a, null, false, false);
    });
    ["capture", "download"].forEach(function(a) {
      z[a] = new v(a, 4, false, a, null, false, false);
    });
    ["cols", "rows", "size", "span"].forEach(function(a) {
      z[a] = new v(a, 6, false, a, null, false, false);
    });
    ["rowSpan", "start"].forEach(function(a) {
      z[a] = new v(a, 5, false, a.toLowerCase(), null, false, false);
    });
    var ra = /[\-:]([a-z])/g;
    function sa(a) {
      return a[1].toUpperCase();
    }
    "accent-height alignment-baseline arabic-form baseline-shift cap-height clip-path clip-rule color-interpolation color-interpolation-filters color-profile color-rendering dominant-baseline enable-background fill-opacity fill-rule flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight glyph-name glyph-orientation-horizontal glyph-orientation-vertical horiz-adv-x horiz-origin-x image-rendering letter-spacing lighting-color marker-end marker-mid marker-start overline-position overline-thickness paint-order panose-1 pointer-events rendering-intent shape-rendering stop-color stop-opacity strikethrough-position strikethrough-thickness stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering underline-position underline-thickness unicode-bidi unicode-range units-per-em v-alphabetic v-hanging v-ideographic v-mathematical vector-effect vert-adv-y vert-origin-x vert-origin-y word-spacing writing-mode xmlns:xlink x-height".split(" ").forEach(function(a) {
      var b = a.replace(
        ra,
        sa
      );
      z[b] = new v(b, 1, false, a, null, false, false);
    });
    "xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(a) {
      var b = a.replace(ra, sa);
      z[b] = new v(b, 1, false, a, "http://www.w3.org/1999/xlink", false, false);
    });
    ["xml:base", "xml:lang", "xml:space"].forEach(function(a) {
      var b = a.replace(ra, sa);
      z[b] = new v(b, 1, false, a, "http://www.w3.org/XML/1998/namespace", false, false);
    });
    ["tabIndex", "crossOrigin"].forEach(function(a) {
      z[a] = new v(a, 1, false, a.toLowerCase(), null, false, false);
    });
    z.xlinkHref = new v("xlinkHref", 1, false, "xlink:href", "http://www.w3.org/1999/xlink", true, false);
    ["src", "href", "action", "formAction"].forEach(function(a) {
      z[a] = new v(a, 1, false, a.toLowerCase(), null, true, true);
    });
    function ta(a, b, c, d) {
      var e = z.hasOwnProperty(b) ? z[b] : null;
      if (null !== e ? 0 !== e.type : d || !(2 < b.length) || "o" !== b[0] && "O" !== b[0] || "n" !== b[1] && "N" !== b[1]) qa(b, c, e, d) && (c = null), d || null === e ? oa(b) && (null === c ? a.removeAttribute(b) : a.setAttribute(b, "" + c)) : e.mustUseProperty ? a[e.propertyName] = null === c ? 3 === e.type ? false : "" : c : (b = e.attributeName, d = e.attributeNamespace, null === c ? a.removeAttribute(b) : (e = e.type, c = 3 === e || 4 === e && true === c ? "" : "" + c, d ? a.setAttributeNS(d, b, c) : a.setAttribute(b, c)));
    }
    var ua = aa.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED, va = Symbol.for("react.element"), wa = Symbol.for("react.portal"), ya = Symbol.for("react.fragment"), za = Symbol.for("react.strict_mode"), Aa = Symbol.for("react.profiler"), Ba = Symbol.for("react.provider"), Ca = Symbol.for("react.context"), Da = Symbol.for("react.forward_ref"), Ea = Symbol.for("react.suspense"), Fa = Symbol.for("react.suspense_list"), Ga = Symbol.for("react.memo"), Ha = Symbol.for("react.lazy");
    var Ia = Symbol.for("react.offscreen");
    var Ja = Symbol.iterator;
    function Ka(a) {
      if (null === a || "object" !== typeof a) return null;
      a = Ja && a[Ja] || a["@@iterator"];
      return "function" === typeof a ? a : null;
    }
    var A = Object.assign, La;
    function Ma(a) {
      if (void 0 === La) try {
        throw Error();
      } catch (c) {
        var b = c.stack.trim().match(/\n( *(at )?)/);
        La = b && b[1] || "";
      }
      return "\n" + La + a;
    }
    var Na = false;
    function Oa(a, b) {
      if (!a || Na) return "";
      Na = true;
      var c = Error.prepareStackTrace;
      Error.prepareStackTrace = void 0;
      try {
        if (b) if (b = function() {
          throw Error();
        }, Object.defineProperty(b.prototype, "props", { set: function() {
          throw Error();
        } }), "object" === typeof Reflect && Reflect.construct) {
          try {
            Reflect.construct(b, []);
          } catch (l) {
            var d = l;
          }
          Reflect.construct(a, [], b);
        } else {
          try {
            b.call();
          } catch (l) {
            d = l;
          }
          a.call(b.prototype);
        }
        else {
          try {
            throw Error();
          } catch (l) {
            d = l;
          }
          a();
        }
      } catch (l) {
        if (l && d && "string" === typeof l.stack) {
          for (var e = l.stack.split("\n"), f = d.stack.split("\n"), g = e.length - 1, h = f.length - 1; 1 <= g && 0 <= h && e[g] !== f[h]; ) h--;
          for (; 1 <= g && 0 <= h; g--, h--) if (e[g] !== f[h]) {
            if (1 !== g || 1 !== h) {
              do
                if (g--, h--, 0 > h || e[g] !== f[h]) {
                  var k = "\n" + e[g].replace(" at new ", " at ");
                  a.displayName && k.includes("<anonymous>") && (k = k.replace("<anonymous>", a.displayName));
                  return k;
                }
              while (1 <= g && 0 <= h);
            }
            break;
          }
        }
      } finally {
        Na = false, Error.prepareStackTrace = c;
      }
      return (a = a ? a.displayName || a.name : "") ? Ma(a) : "";
    }
    function Pa(a) {
      switch (a.tag) {
        case 5:
          return Ma(a.type);
        case 16:
          return Ma("Lazy");
        case 13:
          return Ma("Suspense");
        case 19:
          return Ma("SuspenseList");
        case 0:
        case 2:
        case 15:
          return a = Oa(a.type, false), a;
        case 11:
          return a = Oa(a.type.render, false), a;
        case 1:
          return a = Oa(a.type, true), a;
        default:
          return "";
      }
    }
    function Qa(a) {
      if (null == a) return null;
      if ("function" === typeof a) return a.displayName || a.name || null;
      if ("string" === typeof a) return a;
      switch (a) {
        case ya:
          return "Fragment";
        case wa:
          return "Portal";
        case Aa:
          return "Profiler";
        case za:
          return "StrictMode";
        case Ea:
          return "Suspense";
        case Fa:
          return "SuspenseList";
      }
      if ("object" === typeof a) switch (a.$$typeof) {
        case Ca:
          return (a.displayName || "Context") + ".Consumer";
        case Ba:
          return (a._context.displayName || "Context") + ".Provider";
        case Da:
          var b = a.render;
          a = a.displayName;
          a || (a = b.displayName || b.name || "", a = "" !== a ? "ForwardRef(" + a + ")" : "ForwardRef");
          return a;
        case Ga:
          return b = a.displayName || null, null !== b ? b : Qa(a.type) || "Memo";
        case Ha:
          b = a._payload;
          a = a._init;
          try {
            return Qa(a(b));
          } catch (c) {
          }
      }
      return null;
    }
    function Ra(a) {
      var b = a.type;
      switch (a.tag) {
        case 24:
          return "Cache";
        case 9:
          return (b.displayName || "Context") + ".Consumer";
        case 10:
          return (b._context.displayName || "Context") + ".Provider";
        case 18:
          return "DehydratedFragment";
        case 11:
          return a = b.render, a = a.displayName || a.name || "", b.displayName || ("" !== a ? "ForwardRef(" + a + ")" : "ForwardRef");
        case 7:
          return "Fragment";
        case 5:
          return b;
        case 4:
          return "Portal";
        case 3:
          return "Root";
        case 6:
          return "Text";
        case 16:
          return Qa(b);
        case 8:
          return b === za ? "StrictMode" : "Mode";
        case 22:
          return "Offscreen";
        case 12:
          return "Profiler";
        case 21:
          return "Scope";
        case 13:
          return "Suspense";
        case 19:
          return "SuspenseList";
        case 25:
          return "TracingMarker";
        case 1:
        case 0:
        case 17:
        case 2:
        case 14:
        case 15:
          if ("function" === typeof b) return b.displayName || b.name || null;
          if ("string" === typeof b) return b;
      }
      return null;
    }
    function Sa(a) {
      switch (typeof a) {
        case "boolean":
        case "number":
        case "string":
        case "undefined":
          return a;
        case "object":
          return a;
        default:
          return "";
      }
    }
    function Ta(a) {
      var b = a.type;
      return (a = a.nodeName) && "input" === a.toLowerCase() && ("checkbox" === b || "radio" === b);
    }
    function Ua(a) {
      var b = Ta(a) ? "checked" : "value", c = Object.getOwnPropertyDescriptor(a.constructor.prototype, b), d = "" + a[b];
      if (!a.hasOwnProperty(b) && "undefined" !== typeof c && "function" === typeof c.get && "function" === typeof c.set) {
        var e = c.get, f = c.set;
        Object.defineProperty(a, b, { configurable: true, get: function() {
          return e.call(this);
        }, set: function(a2) {
          d = "" + a2;
          f.call(this, a2);
        } });
        Object.defineProperty(a, b, { enumerable: c.enumerable });
        return { getValue: function() {
          return d;
        }, setValue: function(a2) {
          d = "" + a2;
        }, stopTracking: function() {
          a._valueTracker = null;
          delete a[b];
        } };
      }
    }
    function Va(a) {
      a._valueTracker || (a._valueTracker = Ua(a));
    }
    function Wa(a) {
      if (!a) return false;
      var b = a._valueTracker;
      if (!b) return true;
      var c = b.getValue();
      var d = "";
      a && (d = Ta(a) ? a.checked ? "true" : "false" : a.value);
      a = d;
      return a !== c ? (b.setValue(a), true) : false;
    }
    function Xa(a) {
      a = a || ("undefined" !== typeof document ? document : void 0);
      if ("undefined" === typeof a) return null;
      try {
        return a.activeElement || a.body;
      } catch (b) {
        return a.body;
      }
    }
    function Ya(a, b) {
      var c = b.checked;
      return A({}, b, { defaultChecked: void 0, defaultValue: void 0, value: void 0, checked: null != c ? c : a._wrapperState.initialChecked });
    }
    function Za(a, b) {
      var c = null == b.defaultValue ? "" : b.defaultValue, d = null != b.checked ? b.checked : b.defaultChecked;
      c = Sa(null != b.value ? b.value : c);
      a._wrapperState = { initialChecked: d, initialValue: c, controlled: "checkbox" === b.type || "radio" === b.type ? null != b.checked : null != b.value };
    }
    function ab(a, b) {
      b = b.checked;
      null != b && ta(a, "checked", b, false);
    }
    function bb(a, b) {
      ab(a, b);
      var c = Sa(b.value), d = b.type;
      if (null != c) if ("number" === d) {
        if (0 === c && "" === a.value || a.value != c) a.value = "" + c;
      } else a.value !== "" + c && (a.value = "" + c);
      else if ("submit" === d || "reset" === d) {
        a.removeAttribute("value");
        return;
      }
      b.hasOwnProperty("value") ? cb(a, b.type, c) : b.hasOwnProperty("defaultValue") && cb(a, b.type, Sa(b.defaultValue));
      null == b.checked && null != b.defaultChecked && (a.defaultChecked = !!b.defaultChecked);
    }
    function db(a, b, c) {
      if (b.hasOwnProperty("value") || b.hasOwnProperty("defaultValue")) {
        var d = b.type;
        if (!("submit" !== d && "reset" !== d || void 0 !== b.value && null !== b.value)) return;
        b = "" + a._wrapperState.initialValue;
        c || b === a.value || (a.value = b);
        a.defaultValue = b;
      }
      c = a.name;
      "" !== c && (a.name = "");
      a.defaultChecked = !!a._wrapperState.initialChecked;
      "" !== c && (a.name = c);
    }
    function cb(a, b, c) {
      if ("number" !== b || Xa(a.ownerDocument) !== a) null == c ? a.defaultValue = "" + a._wrapperState.initialValue : a.defaultValue !== "" + c && (a.defaultValue = "" + c);
    }
    var eb = Array.isArray;
    function fb(a, b, c, d) {
      a = a.options;
      if (b) {
        b = {};
        for (var e = 0; e < c.length; e++) b["$" + c[e]] = true;
        for (c = 0; c < a.length; c++) e = b.hasOwnProperty("$" + a[c].value), a[c].selected !== e && (a[c].selected = e), e && d && (a[c].defaultSelected = true);
      } else {
        c = "" + Sa(c);
        b = null;
        for (e = 0; e < a.length; e++) {
          if (a[e].value === c) {
            a[e].selected = true;
            d && (a[e].defaultSelected = true);
            return;
          }
          null !== b || a[e].disabled || (b = a[e]);
        }
        null !== b && (b.selected = true);
      }
    }
    function gb(a, b) {
      if (null != b.dangerouslySetInnerHTML) throw Error(p(91));
      return A({}, b, { value: void 0, defaultValue: void 0, children: "" + a._wrapperState.initialValue });
    }
    function hb(a, b) {
      var c = b.value;
      if (null == c) {
        c = b.children;
        b = b.defaultValue;
        if (null != c) {
          if (null != b) throw Error(p(92));
          if (eb(c)) {
            if (1 < c.length) throw Error(p(93));
            c = c[0];
          }
          b = c;
        }
        null == b && (b = "");
        c = b;
      }
      a._wrapperState = { initialValue: Sa(c) };
    }
    function ib(a, b) {
      var c = Sa(b.value), d = Sa(b.defaultValue);
      null != c && (c = "" + c, c !== a.value && (a.value = c), null == b.defaultValue && a.defaultValue !== c && (a.defaultValue = c));
      null != d && (a.defaultValue = "" + d);
    }
    function jb(a) {
      var b = a.textContent;
      b === a._wrapperState.initialValue && "" !== b && null !== b && (a.value = b);
    }
    function kb(a) {
      switch (a) {
        case "svg":
          return "http://www.w3.org/2000/svg";
        case "math":
          return "http://www.w3.org/1998/Math/MathML";
        default:
          return "http://www.w3.org/1999/xhtml";
      }
    }
    function lb(a, b) {
      return null == a || "http://www.w3.org/1999/xhtml" === a ? kb(b) : "http://www.w3.org/2000/svg" === a && "foreignObject" === b ? "http://www.w3.org/1999/xhtml" : a;
    }
    var mb, nb = (function(a) {
      return "undefined" !== typeof MSApp && MSApp.execUnsafeLocalFunction ? function(b, c, d, e) {
        MSApp.execUnsafeLocalFunction(function() {
          return a(b, c, d, e);
        });
      } : a;
    })(function(a, b) {
      if ("http://www.w3.org/2000/svg" !== a.namespaceURI || "innerHTML" in a) a.innerHTML = b;
      else {
        mb = mb || document.createElement("div");
        mb.innerHTML = "<svg>" + b.valueOf().toString() + "</svg>";
        for (b = mb.firstChild; a.firstChild; ) a.removeChild(a.firstChild);
        for (; b.firstChild; ) a.appendChild(b.firstChild);
      }
    });
    function ob(a, b) {
      if (b) {
        var c = a.firstChild;
        if (c && c === a.lastChild && 3 === c.nodeType) {
          c.nodeValue = b;
          return;
        }
      }
      a.textContent = b;
    }
    var pb = {
      animationIterationCount: true,
      aspectRatio: true,
      borderImageOutset: true,
      borderImageSlice: true,
      borderImageWidth: true,
      boxFlex: true,
      boxFlexGroup: true,
      boxOrdinalGroup: true,
      columnCount: true,
      columns: true,
      flex: true,
      flexGrow: true,
      flexPositive: true,
      flexShrink: true,
      flexNegative: true,
      flexOrder: true,
      gridArea: true,
      gridRow: true,
      gridRowEnd: true,
      gridRowSpan: true,
      gridRowStart: true,
      gridColumn: true,
      gridColumnEnd: true,
      gridColumnSpan: true,
      gridColumnStart: true,
      fontWeight: true,
      lineClamp: true,
      lineHeight: true,
      opacity: true,
      order: true,
      orphans: true,
      tabSize: true,
      widows: true,
      zIndex: true,
      zoom: true,
      fillOpacity: true,
      floodOpacity: true,
      stopOpacity: true,
      strokeDasharray: true,
      strokeDashoffset: true,
      strokeMiterlimit: true,
      strokeOpacity: true,
      strokeWidth: true
    }, qb = ["Webkit", "ms", "Moz", "O"];
    Object.keys(pb).forEach(function(a) {
      qb.forEach(function(b) {
        b = b + a.charAt(0).toUpperCase() + a.substring(1);
        pb[b] = pb[a];
      });
    });
    function rb(a, b, c) {
      return null == b || "boolean" === typeof b || "" === b ? "" : c || "number" !== typeof b || 0 === b || pb.hasOwnProperty(a) && pb[a] ? ("" + b).trim() : b + "px";
    }
    function sb(a, b) {
      a = a.style;
      for (var c in b) if (b.hasOwnProperty(c)) {
        var d = 0 === c.indexOf("--"), e = rb(c, b[c], d);
        "float" === c && (c = "cssFloat");
        d ? a.setProperty(c, e) : a[c] = e;
      }
    }
    var tb = A({ menuitem: true }, { area: true, base: true, br: true, col: true, embed: true, hr: true, img: true, input: true, keygen: true, link: true, meta: true, param: true, source: true, track: true, wbr: true });
    function ub(a, b) {
      if (b) {
        if (tb[a] && (null != b.children || null != b.dangerouslySetInnerHTML)) throw Error(p(137, a));
        if (null != b.dangerouslySetInnerHTML) {
          if (null != b.children) throw Error(p(60));
          if ("object" !== typeof b.dangerouslySetInnerHTML || !("__html" in b.dangerouslySetInnerHTML)) throw Error(p(61));
        }
        if (null != b.style && "object" !== typeof b.style) throw Error(p(62));
      }
    }
    function vb(a, b) {
      if (-1 === a.indexOf("-")) return "string" === typeof b.is;
      switch (a) {
        case "annotation-xml":
        case "color-profile":
        case "font-face":
        case "font-face-src":
        case "font-face-uri":
        case "font-face-format":
        case "font-face-name":
        case "missing-glyph":
          return false;
        default:
          return true;
      }
    }
    var wb = null;
    function xb(a) {
      a = a.target || a.srcElement || window;
      a.correspondingUseElement && (a = a.correspondingUseElement);
      return 3 === a.nodeType ? a.parentNode : a;
    }
    var yb = null, zb = null, Ab = null;
    function Bb(a) {
      if (a = Cb(a)) {
        if ("function" !== typeof yb) throw Error(p(280));
        var b = a.stateNode;
        b && (b = Db(b), yb(a.stateNode, a.type, b));
      }
    }
    function Eb(a) {
      zb ? Ab ? Ab.push(a) : Ab = [a] : zb = a;
    }
    function Fb() {
      if (zb) {
        var a = zb, b = Ab;
        Ab = zb = null;
        Bb(a);
        if (b) for (a = 0; a < b.length; a++) Bb(b[a]);
      }
    }
    function Gb(a, b) {
      return a(b);
    }
    function Hb() {
    }
    var Ib = false;
    function Jb(a, b, c) {
      if (Ib) return a(b, c);
      Ib = true;
      try {
        return Gb(a, b, c);
      } finally {
        if (Ib = false, null !== zb || null !== Ab) Hb(), Fb();
      }
    }
    function Kb(a, b) {
      var c = a.stateNode;
      if (null === c) return null;
      var d = Db(c);
      if (null === d) return null;
      c = d[b];
      a: switch (b) {
        case "onClick":
        case "onClickCapture":
        case "onDoubleClick":
        case "onDoubleClickCapture":
        case "onMouseDown":
        case "onMouseDownCapture":
        case "onMouseMove":
        case "onMouseMoveCapture":
        case "onMouseUp":
        case "onMouseUpCapture":
        case "onMouseEnter":
          (d = !d.disabled) || (a = a.type, d = !("button" === a || "input" === a || "select" === a || "textarea" === a));
          a = !d;
          break a;
        default:
          a = false;
      }
      if (a) return null;
      if (c && "function" !== typeof c) throw Error(p(231, b, typeof c));
      return c;
    }
    var Lb = false;
    if (ia) try {
      var Mb = {};
      Object.defineProperty(Mb, "passive", { get: function() {
        Lb = true;
      } });
      window.addEventListener("test", Mb, Mb);
      window.removeEventListener("test", Mb, Mb);
    } catch (a) {
      Lb = false;
    }
    function Nb(a, b, c, d, e, f, g, h, k) {
      var l = Array.prototype.slice.call(arguments, 3);
      try {
        b.apply(c, l);
      } catch (m) {
        this.onError(m);
      }
    }
    var Ob = false, Pb = null, Qb = false, Rb = null, Sb = { onError: function(a) {
      Ob = true;
      Pb = a;
    } };
    function Tb(a, b, c, d, e, f, g, h, k) {
      Ob = false;
      Pb = null;
      Nb.apply(Sb, arguments);
    }
    function Ub(a, b, c, d, e, f, g, h, k) {
      Tb.apply(this, arguments);
      if (Ob) {
        if (Ob) {
          var l = Pb;
          Ob = false;
          Pb = null;
        } else throw Error(p(198));
        Qb || (Qb = true, Rb = l);
      }
    }
    function Vb(a) {
      var b = a, c = a;
      if (a.alternate) for (; b.return; ) b = b.return;
      else {
        a = b;
        do
          b = a, 0 !== (b.flags & 4098) && (c = b.return), a = b.return;
        while (a);
      }
      return 3 === b.tag ? c : null;
    }
    function Wb(a) {
      if (13 === a.tag) {
        var b = a.memoizedState;
        null === b && (a = a.alternate, null !== a && (b = a.memoizedState));
        if (null !== b) return b.dehydrated;
      }
      return null;
    }
    function Xb(a) {
      if (Vb(a) !== a) throw Error(p(188));
    }
    function Yb(a) {
      var b = a.alternate;
      if (!b) {
        b = Vb(a);
        if (null === b) throw Error(p(188));
        return b !== a ? null : a;
      }
      for (var c = a, d = b; ; ) {
        var e = c.return;
        if (null === e) break;
        var f = e.alternate;
        if (null === f) {
          d = e.return;
          if (null !== d) {
            c = d;
            continue;
          }
          break;
        }
        if (e.child === f.child) {
          for (f = e.child; f; ) {
            if (f === c) return Xb(e), a;
            if (f === d) return Xb(e), b;
            f = f.sibling;
          }
          throw Error(p(188));
        }
        if (c.return !== d.return) c = e, d = f;
        else {
          for (var g = false, h = e.child; h; ) {
            if (h === c) {
              g = true;
              c = e;
              d = f;
              break;
            }
            if (h === d) {
              g = true;
              d = e;
              c = f;
              break;
            }
            h = h.sibling;
          }
          if (!g) {
            for (h = f.child; h; ) {
              if (h === c) {
                g = true;
                c = f;
                d = e;
                break;
              }
              if (h === d) {
                g = true;
                d = f;
                c = e;
                break;
              }
              h = h.sibling;
            }
            if (!g) throw Error(p(189));
          }
        }
        if (c.alternate !== d) throw Error(p(190));
      }
      if (3 !== c.tag) throw Error(p(188));
      return c.stateNode.current === c ? a : b;
    }
    function Zb(a) {
      a = Yb(a);
      return null !== a ? $b(a) : null;
    }
    function $b(a) {
      if (5 === a.tag || 6 === a.tag) return a;
      for (a = a.child; null !== a; ) {
        var b = $b(a);
        if (null !== b) return b;
        a = a.sibling;
      }
      return null;
    }
    var ac = ca.unstable_scheduleCallback, bc = ca.unstable_cancelCallback, cc = ca.unstable_shouldYield, dc = ca.unstable_requestPaint, B = ca.unstable_now, ec = ca.unstable_getCurrentPriorityLevel, fc = ca.unstable_ImmediatePriority, gc = ca.unstable_UserBlockingPriority, hc = ca.unstable_NormalPriority, ic = ca.unstable_LowPriority, jc = ca.unstable_IdlePriority, kc = null, lc = null;
    function mc(a) {
      if (lc && "function" === typeof lc.onCommitFiberRoot) try {
        lc.onCommitFiberRoot(kc, a, void 0, 128 === (a.current.flags & 128));
      } catch (b) {
      }
    }
    var oc = Math.clz32 ? Math.clz32 : nc, pc = Math.log, qc = Math.LN2;
    function nc(a) {
      a >>>= 0;
      return 0 === a ? 32 : 31 - (pc(a) / qc | 0) | 0;
    }
    var rc = 64, sc = 4194304;
    function tc(a) {
      switch (a & -a) {
        case 1:
          return 1;
        case 2:
          return 2;
        case 4:
          return 4;
        case 8:
          return 8;
        case 16:
          return 16;
        case 32:
          return 32;
        case 64:
        case 128:
        case 256:
        case 512:
        case 1024:
        case 2048:
        case 4096:
        case 8192:
        case 16384:
        case 32768:
        case 65536:
        case 131072:
        case 262144:
        case 524288:
        case 1048576:
        case 2097152:
          return a & 4194240;
        case 4194304:
        case 8388608:
        case 16777216:
        case 33554432:
        case 67108864:
          return a & 130023424;
        case 134217728:
          return 134217728;
        case 268435456:
          return 268435456;
        case 536870912:
          return 536870912;
        case 1073741824:
          return 1073741824;
        default:
          return a;
      }
    }
    function uc(a, b) {
      var c = a.pendingLanes;
      if (0 === c) return 0;
      var d = 0, e = a.suspendedLanes, f = a.pingedLanes, g = c & 268435455;
      if (0 !== g) {
        var h = g & ~e;
        0 !== h ? d = tc(h) : (f &= g, 0 !== f && (d = tc(f)));
      } else g = c & ~e, 0 !== g ? d = tc(g) : 0 !== f && (d = tc(f));
      if (0 === d) return 0;
      if (0 !== b && b !== d && 0 === (b & e) && (e = d & -d, f = b & -b, e >= f || 16 === e && 0 !== (f & 4194240))) return b;
      0 !== (d & 4) && (d |= c & 16);
      b = a.entangledLanes;
      if (0 !== b) for (a = a.entanglements, b &= d; 0 < b; ) c = 31 - oc(b), e = 1 << c, d |= a[c], b &= ~e;
      return d;
    }
    function vc(a, b) {
      switch (a) {
        case 1:
        case 2:
        case 4:
          return b + 250;
        case 8:
        case 16:
        case 32:
        case 64:
        case 128:
        case 256:
        case 512:
        case 1024:
        case 2048:
        case 4096:
        case 8192:
        case 16384:
        case 32768:
        case 65536:
        case 131072:
        case 262144:
        case 524288:
        case 1048576:
        case 2097152:
          return b + 5e3;
        case 4194304:
        case 8388608:
        case 16777216:
        case 33554432:
        case 67108864:
          return -1;
        case 134217728:
        case 268435456:
        case 536870912:
        case 1073741824:
          return -1;
        default:
          return -1;
      }
    }
    function wc(a, b) {
      for (var c = a.suspendedLanes, d = a.pingedLanes, e = a.expirationTimes, f = a.pendingLanes; 0 < f; ) {
        var g = 31 - oc(f), h = 1 << g, k = e[g];
        if (-1 === k) {
          if (0 === (h & c) || 0 !== (h & d)) e[g] = vc(h, b);
        } else k <= b && (a.expiredLanes |= h);
        f &= ~h;
      }
    }
    function xc(a) {
      a = a.pendingLanes & -1073741825;
      return 0 !== a ? a : a & 1073741824 ? 1073741824 : 0;
    }
    function yc() {
      var a = rc;
      rc <<= 1;
      0 === (rc & 4194240) && (rc = 64);
      return a;
    }
    function zc(a) {
      for (var b = [], c = 0; 31 > c; c++) b.push(a);
      return b;
    }
    function Ac(a, b, c) {
      a.pendingLanes |= b;
      536870912 !== b && (a.suspendedLanes = 0, a.pingedLanes = 0);
      a = a.eventTimes;
      b = 31 - oc(b);
      a[b] = c;
    }
    function Bc(a, b) {
      var c = a.pendingLanes & ~b;
      a.pendingLanes = b;
      a.suspendedLanes = 0;
      a.pingedLanes = 0;
      a.expiredLanes &= b;
      a.mutableReadLanes &= b;
      a.entangledLanes &= b;
      b = a.entanglements;
      var d = a.eventTimes;
      for (a = a.expirationTimes; 0 < c; ) {
        var e = 31 - oc(c), f = 1 << e;
        b[e] = 0;
        d[e] = -1;
        a[e] = -1;
        c &= ~f;
      }
    }
    function Cc(a, b) {
      var c = a.entangledLanes |= b;
      for (a = a.entanglements; c; ) {
        var d = 31 - oc(c), e = 1 << d;
        e & b | a[d] & b && (a[d] |= b);
        c &= ~e;
      }
    }
    var C = 0;
    function Dc(a) {
      a &= -a;
      return 1 < a ? 4 < a ? 0 !== (a & 268435455) ? 16 : 536870912 : 4 : 1;
    }
    var Ec, Fc, Gc, Hc, Ic, Jc = false, Kc = [], Lc = null, Mc = null, Nc = null, Oc = /* @__PURE__ */ new Map(), Pc = /* @__PURE__ */ new Map(), Qc = [], Rc = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" ");
    function Sc(a, b) {
      switch (a) {
        case "focusin":
        case "focusout":
          Lc = null;
          break;
        case "dragenter":
        case "dragleave":
          Mc = null;
          break;
        case "mouseover":
        case "mouseout":
          Nc = null;
          break;
        case "pointerover":
        case "pointerout":
          Oc.delete(b.pointerId);
          break;
        case "gotpointercapture":
        case "lostpointercapture":
          Pc.delete(b.pointerId);
      }
    }
    function Tc(a, b, c, d, e, f) {
      if (null === a || a.nativeEvent !== f) return a = { blockedOn: b, domEventName: c, eventSystemFlags: d, nativeEvent: f, targetContainers: [e] }, null !== b && (b = Cb(b), null !== b && Fc(b)), a;
      a.eventSystemFlags |= d;
      b = a.targetContainers;
      null !== e && -1 === b.indexOf(e) && b.push(e);
      return a;
    }
    function Uc(a, b, c, d, e) {
      switch (b) {
        case "focusin":
          return Lc = Tc(Lc, a, b, c, d, e), true;
        case "dragenter":
          return Mc = Tc(Mc, a, b, c, d, e), true;
        case "mouseover":
          return Nc = Tc(Nc, a, b, c, d, e), true;
        case "pointerover":
          var f = e.pointerId;
          Oc.set(f, Tc(Oc.get(f) || null, a, b, c, d, e));
          return true;
        case "gotpointercapture":
          return f = e.pointerId, Pc.set(f, Tc(Pc.get(f) || null, a, b, c, d, e)), true;
      }
      return false;
    }
    function Vc(a) {
      var b = Wc(a.target);
      if (null !== b) {
        var c = Vb(b);
        if (null !== c) {
          if (b = c.tag, 13 === b) {
            if (b = Wb(c), null !== b) {
              a.blockedOn = b;
              Ic(a.priority, function() {
                Gc(c);
              });
              return;
            }
          } else if (3 === b && c.stateNode.current.memoizedState.isDehydrated) {
            a.blockedOn = 3 === c.tag ? c.stateNode.containerInfo : null;
            return;
          }
        }
      }
      a.blockedOn = null;
    }
    function Xc(a) {
      if (null !== a.blockedOn) return false;
      for (var b = a.targetContainers; 0 < b.length; ) {
        var c = Yc(a.domEventName, a.eventSystemFlags, b[0], a.nativeEvent);
        if (null === c) {
          c = a.nativeEvent;
          var d = new c.constructor(c.type, c);
          wb = d;
          c.target.dispatchEvent(d);
          wb = null;
        } else return b = Cb(c), null !== b && Fc(b), a.blockedOn = c, false;
        b.shift();
      }
      return true;
    }
    function Zc(a, b, c) {
      Xc(a) && c.delete(b);
    }
    function $c() {
      Jc = false;
      null !== Lc && Xc(Lc) && (Lc = null);
      null !== Mc && Xc(Mc) && (Mc = null);
      null !== Nc && Xc(Nc) && (Nc = null);
      Oc.forEach(Zc);
      Pc.forEach(Zc);
    }
    function ad(a, b) {
      a.blockedOn === b && (a.blockedOn = null, Jc || (Jc = true, ca.unstable_scheduleCallback(ca.unstable_NormalPriority, $c)));
    }
    function bd(a) {
      function b(b2) {
        return ad(b2, a);
      }
      if (0 < Kc.length) {
        ad(Kc[0], a);
        for (var c = 1; c < Kc.length; c++) {
          var d = Kc[c];
          d.blockedOn === a && (d.blockedOn = null);
        }
      }
      null !== Lc && ad(Lc, a);
      null !== Mc && ad(Mc, a);
      null !== Nc && ad(Nc, a);
      Oc.forEach(b);
      Pc.forEach(b);
      for (c = 0; c < Qc.length; c++) d = Qc[c], d.blockedOn === a && (d.blockedOn = null);
      for (; 0 < Qc.length && (c = Qc[0], null === c.blockedOn); ) Vc(c), null === c.blockedOn && Qc.shift();
    }
    var cd = ua.ReactCurrentBatchConfig, dd = true;
    function ed(a, b, c, d) {
      var e = C, f = cd.transition;
      cd.transition = null;
      try {
        C = 1, fd(a, b, c, d);
      } finally {
        C = e, cd.transition = f;
      }
    }
    function gd(a, b, c, d) {
      var e = C, f = cd.transition;
      cd.transition = null;
      try {
        C = 4, fd(a, b, c, d);
      } finally {
        C = e, cd.transition = f;
      }
    }
    function fd(a, b, c, d) {
      if (dd) {
        var e = Yc(a, b, c, d);
        if (null === e) hd(a, b, d, id, c), Sc(a, d);
        else if (Uc(e, a, b, c, d)) d.stopPropagation();
        else if (Sc(a, d), b & 4 && -1 < Rc.indexOf(a)) {
          for (; null !== e; ) {
            var f = Cb(e);
            null !== f && Ec(f);
            f = Yc(a, b, c, d);
            null === f && hd(a, b, d, id, c);
            if (f === e) break;
            e = f;
          }
          null !== e && d.stopPropagation();
        } else hd(a, b, d, null, c);
      }
    }
    var id = null;
    function Yc(a, b, c, d) {
      id = null;
      a = xb(d);
      a = Wc(a);
      if (null !== a) if (b = Vb(a), null === b) a = null;
      else if (c = b.tag, 13 === c) {
        a = Wb(b);
        if (null !== a) return a;
        a = null;
      } else if (3 === c) {
        if (b.stateNode.current.memoizedState.isDehydrated) return 3 === b.tag ? b.stateNode.containerInfo : null;
        a = null;
      } else b !== a && (a = null);
      id = a;
      return null;
    }
    function jd(a) {
      switch (a) {
        case "cancel":
        case "click":
        case "close":
        case "contextmenu":
        case "copy":
        case "cut":
        case "auxclick":
        case "dblclick":
        case "dragend":
        case "dragstart":
        case "drop":
        case "focusin":
        case "focusout":
        case "input":
        case "invalid":
        case "keydown":
        case "keypress":
        case "keyup":
        case "mousedown":
        case "mouseup":
        case "paste":
        case "pause":
        case "play":
        case "pointercancel":
        case "pointerdown":
        case "pointerup":
        case "ratechange":
        case "reset":
        case "resize":
        case "seeked":
        case "submit":
        case "touchcancel":
        case "touchend":
        case "touchstart":
        case "volumechange":
        case "change":
        case "selectionchange":
        case "textInput":
        case "compositionstart":
        case "compositionend":
        case "compositionupdate":
        case "beforeblur":
        case "afterblur":
        case "beforeinput":
        case "blur":
        case "fullscreenchange":
        case "focus":
        case "hashchange":
        case "popstate":
        case "select":
        case "selectstart":
          return 1;
        case "drag":
        case "dragenter":
        case "dragexit":
        case "dragleave":
        case "dragover":
        case "mousemove":
        case "mouseout":
        case "mouseover":
        case "pointermove":
        case "pointerout":
        case "pointerover":
        case "scroll":
        case "toggle":
        case "touchmove":
        case "wheel":
        case "mouseenter":
        case "mouseleave":
        case "pointerenter":
        case "pointerleave":
          return 4;
        case "message":
          switch (ec()) {
            case fc:
              return 1;
            case gc:
              return 4;
            case hc:
            case ic:
              return 16;
            case jc:
              return 536870912;
            default:
              return 16;
          }
        default:
          return 16;
      }
    }
    var kd = null, ld = null, md = null;
    function nd() {
      if (md) return md;
      var a, b = ld, c = b.length, d, e = "value" in kd ? kd.value : kd.textContent, f = e.length;
      for (a = 0; a < c && b[a] === e[a]; a++) ;
      var g = c - a;
      for (d = 1; d <= g && b[c - d] === e[f - d]; d++) ;
      return md = e.slice(a, 1 < d ? 1 - d : void 0);
    }
    function od(a) {
      var b = a.keyCode;
      "charCode" in a ? (a = a.charCode, 0 === a && 13 === b && (a = 13)) : a = b;
      10 === a && (a = 13);
      return 32 <= a || 13 === a ? a : 0;
    }
    function pd() {
      return true;
    }
    function qd() {
      return false;
    }
    function rd(a) {
      function b(b2, d, e, f, g) {
        this._reactName = b2;
        this._targetInst = e;
        this.type = d;
        this.nativeEvent = f;
        this.target = g;
        this.currentTarget = null;
        for (var c in a) a.hasOwnProperty(c) && (b2 = a[c], this[c] = b2 ? b2(f) : f[c]);
        this.isDefaultPrevented = (null != f.defaultPrevented ? f.defaultPrevented : false === f.returnValue) ? pd : qd;
        this.isPropagationStopped = qd;
        return this;
      }
      A(b.prototype, { preventDefault: function() {
        this.defaultPrevented = true;
        var a2 = this.nativeEvent;
        a2 && (a2.preventDefault ? a2.preventDefault() : "unknown" !== typeof a2.returnValue && (a2.returnValue = false), this.isDefaultPrevented = pd);
      }, stopPropagation: function() {
        var a2 = this.nativeEvent;
        a2 && (a2.stopPropagation ? a2.stopPropagation() : "unknown" !== typeof a2.cancelBubble && (a2.cancelBubble = true), this.isPropagationStopped = pd);
      }, persist: function() {
      }, isPersistent: pd });
      return b;
    }
    var sd = { eventPhase: 0, bubbles: 0, cancelable: 0, timeStamp: function(a) {
      return a.timeStamp || Date.now();
    }, defaultPrevented: 0, isTrusted: 0 }, td = rd(sd), ud = A({}, sd, { view: 0, detail: 0 }), vd = rd(ud), wd, xd, yd, Ad = A({}, ud, { screenX: 0, screenY: 0, clientX: 0, clientY: 0, pageX: 0, pageY: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, getModifierState: zd, button: 0, buttons: 0, relatedTarget: function(a) {
      return void 0 === a.relatedTarget ? a.fromElement === a.srcElement ? a.toElement : a.fromElement : a.relatedTarget;
    }, movementX: function(a) {
      if ("movementX" in a) return a.movementX;
      a !== yd && (yd && "mousemove" === a.type ? (wd = a.screenX - yd.screenX, xd = a.screenY - yd.screenY) : xd = wd = 0, yd = a);
      return wd;
    }, movementY: function(a) {
      return "movementY" in a ? a.movementY : xd;
    } }), Bd = rd(Ad), Cd = A({}, Ad, { dataTransfer: 0 }), Dd = rd(Cd), Ed = A({}, ud, { relatedTarget: 0 }), Fd = rd(Ed), Gd = A({}, sd, { animationName: 0, elapsedTime: 0, pseudoElement: 0 }), Hd = rd(Gd), Id = A({}, sd, { clipboardData: function(a) {
      return "clipboardData" in a ? a.clipboardData : window.clipboardData;
    } }), Jd = rd(Id), Kd = A({}, sd, { data: 0 }), Ld = rd(Kd), Md = {
      Esc: "Escape",
      Spacebar: " ",
      Left: "ArrowLeft",
      Up: "ArrowUp",
      Right: "ArrowRight",
      Down: "ArrowDown",
      Del: "Delete",
      Win: "OS",
      Menu: "ContextMenu",
      Apps: "ContextMenu",
      Scroll: "ScrollLock",
      MozPrintableKey: "Unidentified"
    }, Nd = {
      8: "Backspace",
      9: "Tab",
      12: "Clear",
      13: "Enter",
      16: "Shift",
      17: "Control",
      18: "Alt",
      19: "Pause",
      20: "CapsLock",
      27: "Escape",
      32: " ",
      33: "PageUp",
      34: "PageDown",
      35: "End",
      36: "Home",
      37: "ArrowLeft",
      38: "ArrowUp",
      39: "ArrowRight",
      40: "ArrowDown",
      45: "Insert",
      46: "Delete",
      112: "F1",
      113: "F2",
      114: "F3",
      115: "F4",
      116: "F5",
      117: "F6",
      118: "F7",
      119: "F8",
      120: "F9",
      121: "F10",
      122: "F11",
      123: "F12",
      144: "NumLock",
      145: "ScrollLock",
      224: "Meta"
    }, Od = { Alt: "altKey", Control: "ctrlKey", Meta: "metaKey", Shift: "shiftKey" };
    function Pd(a) {
      var b = this.nativeEvent;
      return b.getModifierState ? b.getModifierState(a) : (a = Od[a]) ? !!b[a] : false;
    }
    function zd() {
      return Pd;
    }
    var Qd = A({}, ud, { key: function(a) {
      if (a.key) {
        var b = Md[a.key] || a.key;
        if ("Unidentified" !== b) return b;
      }
      return "keypress" === a.type ? (a = od(a), 13 === a ? "Enter" : String.fromCharCode(a)) : "keydown" === a.type || "keyup" === a.type ? Nd[a.keyCode] || "Unidentified" : "";
    }, code: 0, location: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, repeat: 0, locale: 0, getModifierState: zd, charCode: function(a) {
      return "keypress" === a.type ? od(a) : 0;
    }, keyCode: function(a) {
      return "keydown" === a.type || "keyup" === a.type ? a.keyCode : 0;
    }, which: function(a) {
      return "keypress" === a.type ? od(a) : "keydown" === a.type || "keyup" === a.type ? a.keyCode : 0;
    } }), Rd = rd(Qd), Sd = A({}, Ad, { pointerId: 0, width: 0, height: 0, pressure: 0, tangentialPressure: 0, tiltX: 0, tiltY: 0, twist: 0, pointerType: 0, isPrimary: 0 }), Td = rd(Sd), Ud = A({}, ud, { touches: 0, targetTouches: 0, changedTouches: 0, altKey: 0, metaKey: 0, ctrlKey: 0, shiftKey: 0, getModifierState: zd }), Vd = rd(Ud), Wd = A({}, sd, { propertyName: 0, elapsedTime: 0, pseudoElement: 0 }), Xd = rd(Wd), Yd = A({}, Ad, {
      deltaX: function(a) {
        return "deltaX" in a ? a.deltaX : "wheelDeltaX" in a ? -a.wheelDeltaX : 0;
      },
      deltaY: function(a) {
        return "deltaY" in a ? a.deltaY : "wheelDeltaY" in a ? -a.wheelDeltaY : "wheelDelta" in a ? -a.wheelDelta : 0;
      },
      deltaZ: 0,
      deltaMode: 0
    }), Zd = rd(Yd), $d = [9, 13, 27, 32], ae = ia && "CompositionEvent" in window, be = null;
    ia && "documentMode" in document && (be = document.documentMode);
    var ce = ia && "TextEvent" in window && !be, de = ia && (!ae || be && 8 < be && 11 >= be), ee = String.fromCharCode(32), fe = false;
    function ge(a, b) {
      switch (a) {
        case "keyup":
          return -1 !== $d.indexOf(b.keyCode);
        case "keydown":
          return 229 !== b.keyCode;
        case "keypress":
        case "mousedown":
        case "focusout":
          return true;
        default:
          return false;
      }
    }
    function he(a) {
      a = a.detail;
      return "object" === typeof a && "data" in a ? a.data : null;
    }
    var ie = false;
    function je(a, b) {
      switch (a) {
        case "compositionend":
          return he(b);
        case "keypress":
          if (32 !== b.which) return null;
          fe = true;
          return ee;
        case "textInput":
          return a = b.data, a === ee && fe ? null : a;
        default:
          return null;
      }
    }
    function ke(a, b) {
      if (ie) return "compositionend" === a || !ae && ge(a, b) ? (a = nd(), md = ld = kd = null, ie = false, a) : null;
      switch (a) {
        case "paste":
          return null;
        case "keypress":
          if (!(b.ctrlKey || b.altKey || b.metaKey) || b.ctrlKey && b.altKey) {
            if (b.char && 1 < b.char.length) return b.char;
            if (b.which) return String.fromCharCode(b.which);
          }
          return null;
        case "compositionend":
          return de && "ko" !== b.locale ? null : b.data;
        default:
          return null;
      }
    }
    var le = { color: true, date: true, datetime: true, "datetime-local": true, email: true, month: true, number: true, password: true, range: true, search: true, tel: true, text: true, time: true, url: true, week: true };
    function me(a) {
      var b = a && a.nodeName && a.nodeName.toLowerCase();
      return "input" === b ? !!le[a.type] : "textarea" === b ? true : false;
    }
    function ne(a, b, c, d) {
      Eb(d);
      b = oe(b, "onChange");
      0 < b.length && (c = new td("onChange", "change", null, c, d), a.push({ event: c, listeners: b }));
    }
    var pe = null, qe = null;
    function re(a) {
      se(a, 0);
    }
    function te(a) {
      var b = ue(a);
      if (Wa(b)) return a;
    }
    function ve(a, b) {
      if ("change" === a) return b;
    }
    var we = false;
    if (ia) {
      var xe;
      if (ia) {
        var ye = "oninput" in document;
        if (!ye) {
          var ze = document.createElement("div");
          ze.setAttribute("oninput", "return;");
          ye = "function" === typeof ze.oninput;
        }
        xe = ye;
      } else xe = false;
      we = xe && (!document.documentMode || 9 < document.documentMode);
    }
    function Ae() {
      pe && (pe.detachEvent("onpropertychange", Be), qe = pe = null);
    }
    function Be(a) {
      if ("value" === a.propertyName && te(qe)) {
        var b = [];
        ne(b, qe, a, xb(a));
        Jb(re, b);
      }
    }
    function Ce(a, b, c) {
      "focusin" === a ? (Ae(), pe = b, qe = c, pe.attachEvent("onpropertychange", Be)) : "focusout" === a && Ae();
    }
    function De(a) {
      if ("selectionchange" === a || "keyup" === a || "keydown" === a) return te(qe);
    }
    function Ee(a, b) {
      if ("click" === a) return te(b);
    }
    function Fe(a, b) {
      if ("input" === a || "change" === a) return te(b);
    }
    function Ge(a, b) {
      return a === b && (0 !== a || 1 / a === 1 / b) || a !== a && b !== b;
    }
    var He = "function" === typeof Object.is ? Object.is : Ge;
    function Ie(a, b) {
      if (He(a, b)) return true;
      if ("object" !== typeof a || null === a || "object" !== typeof b || null === b) return false;
      var c = Object.keys(a), d = Object.keys(b);
      if (c.length !== d.length) return false;
      for (d = 0; d < c.length; d++) {
        var e = c[d];
        if (!ja.call(b, e) || !He(a[e], b[e])) return false;
      }
      return true;
    }
    function Je(a) {
      for (; a && a.firstChild; ) a = a.firstChild;
      return a;
    }
    function Ke(a, b) {
      var c = Je(a);
      a = 0;
      for (var d; c; ) {
        if (3 === c.nodeType) {
          d = a + c.textContent.length;
          if (a <= b && d >= b) return { node: c, offset: b - a };
          a = d;
        }
        a: {
          for (; c; ) {
            if (c.nextSibling) {
              c = c.nextSibling;
              break a;
            }
            c = c.parentNode;
          }
          c = void 0;
        }
        c = Je(c);
      }
    }
    function Le(a, b) {
      return a && b ? a === b ? true : a && 3 === a.nodeType ? false : b && 3 === b.nodeType ? Le(a, b.parentNode) : "contains" in a ? a.contains(b) : a.compareDocumentPosition ? !!(a.compareDocumentPosition(b) & 16) : false : false;
    }
    function Me() {
      for (var a = window, b = Xa(); b instanceof a.HTMLIFrameElement; ) {
        try {
          var c = "string" === typeof b.contentWindow.location.href;
        } catch (d) {
          c = false;
        }
        if (c) a = b.contentWindow;
        else break;
        b = Xa(a.document);
      }
      return b;
    }
    function Ne(a) {
      var b = a && a.nodeName && a.nodeName.toLowerCase();
      return b && ("input" === b && ("text" === a.type || "search" === a.type || "tel" === a.type || "url" === a.type || "password" === a.type) || "textarea" === b || "true" === a.contentEditable);
    }
    function Oe(a) {
      var b = Me(), c = a.focusedElem, d = a.selectionRange;
      if (b !== c && c && c.ownerDocument && Le(c.ownerDocument.documentElement, c)) {
        if (null !== d && Ne(c)) {
          if (b = d.start, a = d.end, void 0 === a && (a = b), "selectionStart" in c) c.selectionStart = b, c.selectionEnd = Math.min(a, c.value.length);
          else if (a = (b = c.ownerDocument || document) && b.defaultView || window, a.getSelection) {
            a = a.getSelection();
            var e = c.textContent.length, f = Math.min(d.start, e);
            d = void 0 === d.end ? f : Math.min(d.end, e);
            !a.extend && f > d && (e = d, d = f, f = e);
            e = Ke(c, f);
            var g = Ke(
              c,
              d
            );
            e && g && (1 !== a.rangeCount || a.anchorNode !== e.node || a.anchorOffset !== e.offset || a.focusNode !== g.node || a.focusOffset !== g.offset) && (b = b.createRange(), b.setStart(e.node, e.offset), a.removeAllRanges(), f > d ? (a.addRange(b), a.extend(g.node, g.offset)) : (b.setEnd(g.node, g.offset), a.addRange(b)));
          }
        }
        b = [];
        for (a = c; a = a.parentNode; ) 1 === a.nodeType && b.push({ element: a, left: a.scrollLeft, top: a.scrollTop });
        "function" === typeof c.focus && c.focus();
        for (c = 0; c < b.length; c++) a = b[c], a.element.scrollLeft = a.left, a.element.scrollTop = a.top;
      }
    }
    var Pe = ia && "documentMode" in document && 11 >= document.documentMode, Qe = null, Re = null, Se = null, Te = false;
    function Ue(a, b, c) {
      var d = c.window === c ? c.document : 9 === c.nodeType ? c : c.ownerDocument;
      Te || null == Qe || Qe !== Xa(d) || (d = Qe, "selectionStart" in d && Ne(d) ? d = { start: d.selectionStart, end: d.selectionEnd } : (d = (d.ownerDocument && d.ownerDocument.defaultView || window).getSelection(), d = { anchorNode: d.anchorNode, anchorOffset: d.anchorOffset, focusNode: d.focusNode, focusOffset: d.focusOffset }), Se && Ie(Se, d) || (Se = d, d = oe(Re, "onSelect"), 0 < d.length && (b = new td("onSelect", "select", null, b, c), a.push({ event: b, listeners: d }), b.target = Qe)));
    }
    function Ve(a, b) {
      var c = {};
      c[a.toLowerCase()] = b.toLowerCase();
      c["Webkit" + a] = "webkit" + b;
      c["Moz" + a] = "moz" + b;
      return c;
    }
    var We = { animationend: Ve("Animation", "AnimationEnd"), animationiteration: Ve("Animation", "AnimationIteration"), animationstart: Ve("Animation", "AnimationStart"), transitionend: Ve("Transition", "TransitionEnd") }, Xe = {}, Ye = {};
    ia && (Ye = document.createElement("div").style, "AnimationEvent" in window || (delete We.animationend.animation, delete We.animationiteration.animation, delete We.animationstart.animation), "TransitionEvent" in window || delete We.transitionend.transition);
    function Ze(a) {
      if (Xe[a]) return Xe[a];
      if (!We[a]) return a;
      var b = We[a], c;
      for (c in b) if (b.hasOwnProperty(c) && c in Ye) return Xe[a] = b[c];
      return a;
    }
    var $e = Ze("animationend"), af = Ze("animationiteration"), bf = Ze("animationstart"), cf = Ze("transitionend"), df = /* @__PURE__ */ new Map(), ef = "abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");
    function ff(a, b) {
      df.set(a, b);
      fa(b, [a]);
    }
    for (var gf = 0; gf < ef.length; gf++) {
      var hf = ef[gf], jf = hf.toLowerCase(), kf = hf[0].toUpperCase() + hf.slice(1);
      ff(jf, "on" + kf);
    }
    ff($e, "onAnimationEnd");
    ff(af, "onAnimationIteration");
    ff(bf, "onAnimationStart");
    ff("dblclick", "onDoubleClick");
    ff("focusin", "onFocus");
    ff("focusout", "onBlur");
    ff(cf, "onTransitionEnd");
    ha("onMouseEnter", ["mouseout", "mouseover"]);
    ha("onMouseLeave", ["mouseout", "mouseover"]);
    ha("onPointerEnter", ["pointerout", "pointerover"]);
    ha("onPointerLeave", ["pointerout", "pointerover"]);
    fa("onChange", "change click focusin focusout input keydown keyup selectionchange".split(" "));
    fa("onSelect", "focusout contextmenu dragend focusin keydown keyup mousedown mouseup selectionchange".split(" "));
    fa("onBeforeInput", ["compositionend", "keypress", "textInput", "paste"]);
    fa("onCompositionEnd", "compositionend focusout keydown keypress keyup mousedown".split(" "));
    fa("onCompositionStart", "compositionstart focusout keydown keypress keyup mousedown".split(" "));
    fa("onCompositionUpdate", "compositionupdate focusout keydown keypress keyup mousedown".split(" "));
    var lf = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "), mf = new Set("cancel close invalid load scroll toggle".split(" ").concat(lf));
    function nf(a, b, c) {
      var d = a.type || "unknown-event";
      a.currentTarget = c;
      Ub(d, b, void 0, a);
      a.currentTarget = null;
    }
    function se(a, b) {
      b = 0 !== (b & 4);
      for (var c = 0; c < a.length; c++) {
        var d = a[c], e = d.event;
        d = d.listeners;
        a: {
          var f = void 0;
          if (b) for (var g = d.length - 1; 0 <= g; g--) {
            var h = d[g], k = h.instance, l = h.currentTarget;
            h = h.listener;
            if (k !== f && e.isPropagationStopped()) break a;
            nf(e, h, l);
            f = k;
          }
          else for (g = 0; g < d.length; g++) {
            h = d[g];
            k = h.instance;
            l = h.currentTarget;
            h = h.listener;
            if (k !== f && e.isPropagationStopped()) break a;
            nf(e, h, l);
            f = k;
          }
        }
      }
      if (Qb) throw a = Rb, Qb = false, Rb = null, a;
    }
    function D(a, b) {
      var c = b[of];
      void 0 === c && (c = b[of] = /* @__PURE__ */ new Set());
      var d = a + "__bubble";
      c.has(d) || (pf(b, a, 2, false), c.add(d));
    }
    function qf(a, b, c) {
      var d = 0;
      b && (d |= 4);
      pf(c, a, d, b);
    }
    var rf = "_reactListening" + Math.random().toString(36).slice(2);
    function sf(a) {
      if (!a[rf]) {
        a[rf] = true;
        da.forEach(function(b2) {
          "selectionchange" !== b2 && (mf.has(b2) || qf(b2, false, a), qf(b2, true, a));
        });
        var b = 9 === a.nodeType ? a : a.ownerDocument;
        null === b || b[rf] || (b[rf] = true, qf("selectionchange", false, b));
      }
    }
    function pf(a, b, c, d) {
      switch (jd(b)) {
        case 1:
          var e = ed;
          break;
        case 4:
          e = gd;
          break;
        default:
          e = fd;
      }
      c = e.bind(null, b, c, a);
      e = void 0;
      !Lb || "touchstart" !== b && "touchmove" !== b && "wheel" !== b || (e = true);
      d ? void 0 !== e ? a.addEventListener(b, c, { capture: true, passive: e }) : a.addEventListener(b, c, true) : void 0 !== e ? a.addEventListener(b, c, { passive: e }) : a.addEventListener(b, c, false);
    }
    function hd(a, b, c, d, e) {
      var f = d;
      if (0 === (b & 1) && 0 === (b & 2) && null !== d) a: for (; ; ) {
        if (null === d) return;
        var g = d.tag;
        if (3 === g || 4 === g) {
          var h = d.stateNode.containerInfo;
          if (h === e || 8 === h.nodeType && h.parentNode === e) break;
          if (4 === g) for (g = d.return; null !== g; ) {
            var k = g.tag;
            if (3 === k || 4 === k) {
              if (k = g.stateNode.containerInfo, k === e || 8 === k.nodeType && k.parentNode === e) return;
            }
            g = g.return;
          }
          for (; null !== h; ) {
            g = Wc(h);
            if (null === g) return;
            k = g.tag;
            if (5 === k || 6 === k) {
              d = f = g;
              continue a;
            }
            h = h.parentNode;
          }
        }
        d = d.return;
      }
      Jb(function() {
        var d2 = f, e2 = xb(c), g2 = [];
        a: {
          var h2 = df.get(a);
          if (void 0 !== h2) {
            var k2 = td, n = a;
            switch (a) {
              case "keypress":
                if (0 === od(c)) break a;
              case "keydown":
              case "keyup":
                k2 = Rd;
                break;
              case "focusin":
                n = "focus";
                k2 = Fd;
                break;
              case "focusout":
                n = "blur";
                k2 = Fd;
                break;
              case "beforeblur":
              case "afterblur":
                k2 = Fd;
                break;
              case "click":
                if (2 === c.button) break a;
              case "auxclick":
              case "dblclick":
              case "mousedown":
              case "mousemove":
              case "mouseup":
              case "mouseout":
              case "mouseover":
              case "contextmenu":
                k2 = Bd;
                break;
              case "drag":
              case "dragend":
              case "dragenter":
              case "dragexit":
              case "dragleave":
              case "dragover":
              case "dragstart":
              case "drop":
                k2 = Dd;
                break;
              case "touchcancel":
              case "touchend":
              case "touchmove":
              case "touchstart":
                k2 = Vd;
                break;
              case $e:
              case af:
              case bf:
                k2 = Hd;
                break;
              case cf:
                k2 = Xd;
                break;
              case "scroll":
                k2 = vd;
                break;
              case "wheel":
                k2 = Zd;
                break;
              case "copy":
              case "cut":
              case "paste":
                k2 = Jd;
                break;
              case "gotpointercapture":
              case "lostpointercapture":
              case "pointercancel":
              case "pointerdown":
              case "pointermove":
              case "pointerout":
              case "pointerover":
              case "pointerup":
                k2 = Td;
            }
            var t = 0 !== (b & 4), J = !t && "scroll" === a, x = t ? null !== h2 ? h2 + "Capture" : null : h2;
            t = [];
            for (var w = d2, u; null !== w; ) {
              u = w;
              var F = u.stateNode;
              5 === u.tag && null !== F && (u = F, null !== x && (F = Kb(w, x), null != F && t.push(tf(w, F, u))));
              if (J) break;
              w = w.return;
            }
            0 < t.length && (h2 = new k2(h2, n, null, c, e2), g2.push({ event: h2, listeners: t }));
          }
        }
        if (0 === (b & 7)) {
          a: {
            h2 = "mouseover" === a || "pointerover" === a;
            k2 = "mouseout" === a || "pointerout" === a;
            if (h2 && c !== wb && (n = c.relatedTarget || c.fromElement) && (Wc(n) || n[uf])) break a;
            if (k2 || h2) {
              h2 = e2.window === e2 ? e2 : (h2 = e2.ownerDocument) ? h2.defaultView || h2.parentWindow : window;
              if (k2) {
                if (n = c.relatedTarget || c.toElement, k2 = d2, n = n ? Wc(n) : null, null !== n && (J = Vb(n), n !== J || 5 !== n.tag && 6 !== n.tag)) n = null;
              } else k2 = null, n = d2;
              if (k2 !== n) {
                t = Bd;
                F = "onMouseLeave";
                x = "onMouseEnter";
                w = "mouse";
                if ("pointerout" === a || "pointerover" === a) t = Td, F = "onPointerLeave", x = "onPointerEnter", w = "pointer";
                J = null == k2 ? h2 : ue(k2);
                u = null == n ? h2 : ue(n);
                h2 = new t(F, w + "leave", k2, c, e2);
                h2.target = J;
                h2.relatedTarget = u;
                F = null;
                Wc(e2) === d2 && (t = new t(x, w + "enter", n, c, e2), t.target = u, t.relatedTarget = J, F = t);
                J = F;
                if (k2 && n) b: {
                  t = k2;
                  x = n;
                  w = 0;
                  for (u = t; u; u = vf(u)) w++;
                  u = 0;
                  for (F = x; F; F = vf(F)) u++;
                  for (; 0 < w - u; ) t = vf(t), w--;
                  for (; 0 < u - w; ) x = vf(x), u--;
                  for (; w--; ) {
                    if (t === x || null !== x && t === x.alternate) break b;
                    t = vf(t);
                    x = vf(x);
                  }
                  t = null;
                }
                else t = null;
                null !== k2 && wf(g2, h2, k2, t, false);
                null !== n && null !== J && wf(g2, J, n, t, true);
              }
            }
          }
          a: {
            h2 = d2 ? ue(d2) : window;
            k2 = h2.nodeName && h2.nodeName.toLowerCase();
            if ("select" === k2 || "input" === k2 && "file" === h2.type) var na = ve;
            else if (me(h2)) if (we) na = Fe;
            else {
              na = De;
              var xa = Ce;
            }
            else (k2 = h2.nodeName) && "input" === k2.toLowerCase() && ("checkbox" === h2.type || "radio" === h2.type) && (na = Ee);
            if (na && (na = na(a, d2))) {
              ne(g2, na, c, e2);
              break a;
            }
            xa && xa(a, h2, d2);
            "focusout" === a && (xa = h2._wrapperState) && xa.controlled && "number" === h2.type && cb(h2, "number", h2.value);
          }
          xa = d2 ? ue(d2) : window;
          switch (a) {
            case "focusin":
              if (me(xa) || "true" === xa.contentEditable) Qe = xa, Re = d2, Se = null;
              break;
            case "focusout":
              Se = Re = Qe = null;
              break;
            case "mousedown":
              Te = true;
              break;
            case "contextmenu":
            case "mouseup":
            case "dragend":
              Te = false;
              Ue(g2, c, e2);
              break;
            case "selectionchange":
              if (Pe) break;
            case "keydown":
            case "keyup":
              Ue(g2, c, e2);
          }
          var $a;
          if (ae) b: {
            switch (a) {
              case "compositionstart":
                var ba = "onCompositionStart";
                break b;
              case "compositionend":
                ba = "onCompositionEnd";
                break b;
              case "compositionupdate":
                ba = "onCompositionUpdate";
                break b;
            }
            ba = void 0;
          }
          else ie ? ge(a, c) && (ba = "onCompositionEnd") : "keydown" === a && 229 === c.keyCode && (ba = "onCompositionStart");
          ba && (de && "ko" !== c.locale && (ie || "onCompositionStart" !== ba ? "onCompositionEnd" === ba && ie && ($a = nd()) : (kd = e2, ld = "value" in kd ? kd.value : kd.textContent, ie = true)), xa = oe(d2, ba), 0 < xa.length && (ba = new Ld(ba, a, null, c, e2), g2.push({ event: ba, listeners: xa }), $a ? ba.data = $a : ($a = he(c), null !== $a && (ba.data = $a))));
          if ($a = ce ? je(a, c) : ke(a, c)) d2 = oe(d2, "onBeforeInput"), 0 < d2.length && (e2 = new Ld("onBeforeInput", "beforeinput", null, c, e2), g2.push({ event: e2, listeners: d2 }), e2.data = $a);
        }
        se(g2, b);
      });
    }
    function tf(a, b, c) {
      return { instance: a, listener: b, currentTarget: c };
    }
    function oe(a, b) {
      for (var c = b + "Capture", d = []; null !== a; ) {
        var e = a, f = e.stateNode;
        5 === e.tag && null !== f && (e = f, f = Kb(a, c), null != f && d.unshift(tf(a, f, e)), f = Kb(a, b), null != f && d.push(tf(a, f, e)));
        a = a.return;
      }
      return d;
    }
    function vf(a) {
      if (null === a) return null;
      do
        a = a.return;
      while (a && 5 !== a.tag);
      return a ? a : null;
    }
    function wf(a, b, c, d, e) {
      for (var f = b._reactName, g = []; null !== c && c !== d; ) {
        var h = c, k = h.alternate, l = h.stateNode;
        if (null !== k && k === d) break;
        5 === h.tag && null !== l && (h = l, e ? (k = Kb(c, f), null != k && g.unshift(tf(c, k, h))) : e || (k = Kb(c, f), null != k && g.push(tf(c, k, h))));
        c = c.return;
      }
      0 !== g.length && a.push({ event: b, listeners: g });
    }
    var xf = /\r\n?/g, yf = /\u0000|\uFFFD/g;
    function zf(a) {
      return ("string" === typeof a ? a : "" + a).replace(xf, "\n").replace(yf, "");
    }
    function Af(a, b, c) {
      b = zf(b);
      if (zf(a) !== b && c) throw Error(p(425));
    }
    function Bf() {
    }
    var Cf = null, Df = null;
    function Ef(a, b) {
      return "textarea" === a || "noscript" === a || "string" === typeof b.children || "number" === typeof b.children || "object" === typeof b.dangerouslySetInnerHTML && null !== b.dangerouslySetInnerHTML && null != b.dangerouslySetInnerHTML.__html;
    }
    var Ff = "function" === typeof setTimeout ? setTimeout : void 0, Gf = "function" === typeof clearTimeout ? clearTimeout : void 0, Hf = "function" === typeof Promise ? Promise : void 0, Jf = "function" === typeof queueMicrotask ? queueMicrotask : "undefined" !== typeof Hf ? function(a) {
      return Hf.resolve(null).then(a).catch(If);
    } : Ff;
    function If(a) {
      setTimeout(function() {
        throw a;
      });
    }
    function Kf(a, b) {
      var c = b, d = 0;
      do {
        var e = c.nextSibling;
        a.removeChild(c);
        if (e && 8 === e.nodeType) if (c = e.data, "/$" === c) {
          if (0 === d) {
            a.removeChild(e);
            bd(b);
            return;
          }
          d--;
        } else "$" !== c && "$?" !== c && "$!" !== c || d++;
        c = e;
      } while (c);
      bd(b);
    }
    function Lf(a) {
      for (; null != a; a = a.nextSibling) {
        var b = a.nodeType;
        if (1 === b || 3 === b) break;
        if (8 === b) {
          b = a.data;
          if ("$" === b || "$!" === b || "$?" === b) break;
          if ("/$" === b) return null;
        }
      }
      return a;
    }
    function Mf(a) {
      a = a.previousSibling;
      for (var b = 0; a; ) {
        if (8 === a.nodeType) {
          var c = a.data;
          if ("$" === c || "$!" === c || "$?" === c) {
            if (0 === b) return a;
            b--;
          } else "/$" === c && b++;
        }
        a = a.previousSibling;
      }
      return null;
    }
    var Nf = Math.random().toString(36).slice(2), Of = "__reactFiber$" + Nf, Pf = "__reactProps$" + Nf, uf = "__reactContainer$" + Nf, of = "__reactEvents$" + Nf, Qf = "__reactListeners$" + Nf, Rf = "__reactHandles$" + Nf;
    function Wc(a) {
      var b = a[Of];
      if (b) return b;
      for (var c = a.parentNode; c; ) {
        if (b = c[uf] || c[Of]) {
          c = b.alternate;
          if (null !== b.child || null !== c && null !== c.child) for (a = Mf(a); null !== a; ) {
            if (c = a[Of]) return c;
            a = Mf(a);
          }
          return b;
        }
        a = c;
        c = a.parentNode;
      }
      return null;
    }
    function Cb(a) {
      a = a[Of] || a[uf];
      return !a || 5 !== a.tag && 6 !== a.tag && 13 !== a.tag && 3 !== a.tag ? null : a;
    }
    function ue(a) {
      if (5 === a.tag || 6 === a.tag) return a.stateNode;
      throw Error(p(33));
    }
    function Db(a) {
      return a[Pf] || null;
    }
    var Sf = [], Tf = -1;
    function Uf(a) {
      return { current: a };
    }
    function E(a) {
      0 > Tf || (a.current = Sf[Tf], Sf[Tf] = null, Tf--);
    }
    function G(a, b) {
      Tf++;
      Sf[Tf] = a.current;
      a.current = b;
    }
    var Vf = {}, H = Uf(Vf), Wf = Uf(false), Xf = Vf;
    function Yf(a, b) {
      var c = a.type.contextTypes;
      if (!c) return Vf;
      var d = a.stateNode;
      if (d && d.__reactInternalMemoizedUnmaskedChildContext === b) return d.__reactInternalMemoizedMaskedChildContext;
      var e = {}, f;
      for (f in c) e[f] = b[f];
      d && (a = a.stateNode, a.__reactInternalMemoizedUnmaskedChildContext = b, a.__reactInternalMemoizedMaskedChildContext = e);
      return e;
    }
    function Zf(a) {
      a = a.childContextTypes;
      return null !== a && void 0 !== a;
    }
    function $f() {
      E(Wf);
      E(H);
    }
    function ag(a, b, c) {
      if (H.current !== Vf) throw Error(p(168));
      G(H, b);
      G(Wf, c);
    }
    function bg(a, b, c) {
      var d = a.stateNode;
      b = b.childContextTypes;
      if ("function" !== typeof d.getChildContext) return c;
      d = d.getChildContext();
      for (var e in d) if (!(e in b)) throw Error(p(108, Ra(a) || "Unknown", e));
      return A({}, c, d);
    }
    function cg(a) {
      a = (a = a.stateNode) && a.__reactInternalMemoizedMergedChildContext || Vf;
      Xf = H.current;
      G(H, a);
      G(Wf, Wf.current);
      return true;
    }
    function dg(a, b, c) {
      var d = a.stateNode;
      if (!d) throw Error(p(169));
      c ? (a = bg(a, b, Xf), d.__reactInternalMemoizedMergedChildContext = a, E(Wf), E(H), G(H, a)) : E(Wf);
      G(Wf, c);
    }
    var eg = null, fg = false, gg = false;
    function hg(a) {
      null === eg ? eg = [a] : eg.push(a);
    }
    function ig(a) {
      fg = true;
      hg(a);
    }
    function jg() {
      if (!gg && null !== eg) {
        gg = true;
        var a = 0, b = C;
        try {
          var c = eg;
          for (C = 1; a < c.length; a++) {
            var d = c[a];
            do
              d = d(true);
            while (null !== d);
          }
          eg = null;
          fg = false;
        } catch (e) {
          throw null !== eg && (eg = eg.slice(a + 1)), ac(fc, jg), e;
        } finally {
          C = b, gg = false;
        }
      }
      return null;
    }
    var kg = [], lg = 0, mg = null, ng = 0, og = [], pg = 0, qg = null, rg = 1, sg = "";
    function tg(a, b) {
      kg[lg++] = ng;
      kg[lg++] = mg;
      mg = a;
      ng = b;
    }
    function ug(a, b, c) {
      og[pg++] = rg;
      og[pg++] = sg;
      og[pg++] = qg;
      qg = a;
      var d = rg;
      a = sg;
      var e = 32 - oc(d) - 1;
      d &= ~(1 << e);
      c += 1;
      var f = 32 - oc(b) + e;
      if (30 < f) {
        var g = e - e % 5;
        f = (d & (1 << g) - 1).toString(32);
        d >>= g;
        e -= g;
        rg = 1 << 32 - oc(b) + e | c << e | d;
        sg = f + a;
      } else rg = 1 << f | c << e | d, sg = a;
    }
    function vg(a) {
      null !== a.return && (tg(a, 1), ug(a, 1, 0));
    }
    function wg(a) {
      for (; a === mg; ) mg = kg[--lg], kg[lg] = null, ng = kg[--lg], kg[lg] = null;
      for (; a === qg; ) qg = og[--pg], og[pg] = null, sg = og[--pg], og[pg] = null, rg = og[--pg], og[pg] = null;
    }
    var xg = null, yg = null, I = false, zg = null;
    function Ag(a, b) {
      var c = Bg(5, null, null, 0);
      c.elementType = "DELETED";
      c.stateNode = b;
      c.return = a;
      b = a.deletions;
      null === b ? (a.deletions = [c], a.flags |= 16) : b.push(c);
    }
    function Cg(a, b) {
      switch (a.tag) {
        case 5:
          var c = a.type;
          b = 1 !== b.nodeType || c.toLowerCase() !== b.nodeName.toLowerCase() ? null : b;
          return null !== b ? (a.stateNode = b, xg = a, yg = Lf(b.firstChild), true) : false;
        case 6:
          return b = "" === a.pendingProps || 3 !== b.nodeType ? null : b, null !== b ? (a.stateNode = b, xg = a, yg = null, true) : false;
        case 13:
          return b = 8 !== b.nodeType ? null : b, null !== b ? (c = null !== qg ? { id: rg, overflow: sg } : null, a.memoizedState = { dehydrated: b, treeContext: c, retryLane: 1073741824 }, c = Bg(18, null, null, 0), c.stateNode = b, c.return = a, a.child = c, xg = a, yg = null, true) : false;
        default:
          return false;
      }
    }
    function Dg(a) {
      return 0 !== (a.mode & 1) && 0 === (a.flags & 128);
    }
    function Eg(a) {
      if (I) {
        var b = yg;
        if (b) {
          var c = b;
          if (!Cg(a, b)) {
            if (Dg(a)) throw Error(p(418));
            b = Lf(c.nextSibling);
            var d = xg;
            b && Cg(a, b) ? Ag(d, c) : (a.flags = a.flags & -4097 | 2, I = false, xg = a);
          }
        } else {
          if (Dg(a)) throw Error(p(418));
          a.flags = a.flags & -4097 | 2;
          I = false;
          xg = a;
        }
      }
    }
    function Fg(a) {
      for (a = a.return; null !== a && 5 !== a.tag && 3 !== a.tag && 13 !== a.tag; ) a = a.return;
      xg = a;
    }
    function Gg(a) {
      if (a !== xg) return false;
      if (!I) return Fg(a), I = true, false;
      var b;
      (b = 3 !== a.tag) && !(b = 5 !== a.tag) && (b = a.type, b = "head" !== b && "body" !== b && !Ef(a.type, a.memoizedProps));
      if (b && (b = yg)) {
        if (Dg(a)) throw Hg(), Error(p(418));
        for (; b; ) Ag(a, b), b = Lf(b.nextSibling);
      }
      Fg(a);
      if (13 === a.tag) {
        a = a.memoizedState;
        a = null !== a ? a.dehydrated : null;
        if (!a) throw Error(p(317));
        a: {
          a = a.nextSibling;
          for (b = 0; a; ) {
            if (8 === a.nodeType) {
              var c = a.data;
              if ("/$" === c) {
                if (0 === b) {
                  yg = Lf(a.nextSibling);
                  break a;
                }
                b--;
              } else "$" !== c && "$!" !== c && "$?" !== c || b++;
            }
            a = a.nextSibling;
          }
          yg = null;
        }
      } else yg = xg ? Lf(a.stateNode.nextSibling) : null;
      return true;
    }
    function Hg() {
      for (var a = yg; a; ) a = Lf(a.nextSibling);
    }
    function Ig() {
      yg = xg = null;
      I = false;
    }
    function Jg(a) {
      null === zg ? zg = [a] : zg.push(a);
    }
    var Kg = ua.ReactCurrentBatchConfig;
    function Lg(a, b, c) {
      a = c.ref;
      if (null !== a && "function" !== typeof a && "object" !== typeof a) {
        if (c._owner) {
          c = c._owner;
          if (c) {
            if (1 !== c.tag) throw Error(p(309));
            var d = c.stateNode;
          }
          if (!d) throw Error(p(147, a));
          var e = d, f = "" + a;
          if (null !== b && null !== b.ref && "function" === typeof b.ref && b.ref._stringRef === f) return b.ref;
          b = function(a2) {
            var b2 = e.refs;
            null === a2 ? delete b2[f] : b2[f] = a2;
          };
          b._stringRef = f;
          return b;
        }
        if ("string" !== typeof a) throw Error(p(284));
        if (!c._owner) throw Error(p(290, a));
      }
      return a;
    }
    function Mg(a, b) {
      a = Object.prototype.toString.call(b);
      throw Error(p(31, "[object Object]" === a ? "object with keys {" + Object.keys(b).join(", ") + "}" : a));
    }
    function Ng(a) {
      var b = a._init;
      return b(a._payload);
    }
    function Og(a) {
      function b(b2, c2) {
        if (a) {
          var d2 = b2.deletions;
          null === d2 ? (b2.deletions = [c2], b2.flags |= 16) : d2.push(c2);
        }
      }
      function c(c2, d2) {
        if (!a) return null;
        for (; null !== d2; ) b(c2, d2), d2 = d2.sibling;
        return null;
      }
      function d(a2, b2) {
        for (a2 = /* @__PURE__ */ new Map(); null !== b2; ) null !== b2.key ? a2.set(b2.key, b2) : a2.set(b2.index, b2), b2 = b2.sibling;
        return a2;
      }
      function e(a2, b2) {
        a2 = Pg(a2, b2);
        a2.index = 0;
        a2.sibling = null;
        return a2;
      }
      function f(b2, c2, d2) {
        b2.index = d2;
        if (!a) return b2.flags |= 1048576, c2;
        d2 = b2.alternate;
        if (null !== d2) return d2 = d2.index, d2 < c2 ? (b2.flags |= 2, c2) : d2;
        b2.flags |= 2;
        return c2;
      }
      function g(b2) {
        a && null === b2.alternate && (b2.flags |= 2);
        return b2;
      }
      function h(a2, b2, c2, d2) {
        if (null === b2 || 6 !== b2.tag) return b2 = Qg(c2, a2.mode, d2), b2.return = a2, b2;
        b2 = e(b2, c2);
        b2.return = a2;
        return b2;
      }
      function k(a2, b2, c2, d2) {
        var f2 = c2.type;
        if (f2 === ya) return m(a2, b2, c2.props.children, d2, c2.key);
        if (null !== b2 && (b2.elementType === f2 || "object" === typeof f2 && null !== f2 && f2.$$typeof === Ha && Ng(f2) === b2.type)) return d2 = e(b2, c2.props), d2.ref = Lg(a2, b2, c2), d2.return = a2, d2;
        d2 = Rg(c2.type, c2.key, c2.props, null, a2.mode, d2);
        d2.ref = Lg(a2, b2, c2);
        d2.return = a2;
        return d2;
      }
      function l(a2, b2, c2, d2) {
        if (null === b2 || 4 !== b2.tag || b2.stateNode.containerInfo !== c2.containerInfo || b2.stateNode.implementation !== c2.implementation) return b2 = Sg(c2, a2.mode, d2), b2.return = a2, b2;
        b2 = e(b2, c2.children || []);
        b2.return = a2;
        return b2;
      }
      function m(a2, b2, c2, d2, f2) {
        if (null === b2 || 7 !== b2.tag) return b2 = Tg(c2, a2.mode, d2, f2), b2.return = a2, b2;
        b2 = e(b2, c2);
        b2.return = a2;
        return b2;
      }
      function q(a2, b2, c2) {
        if ("string" === typeof b2 && "" !== b2 || "number" === typeof b2) return b2 = Qg("" + b2, a2.mode, c2), b2.return = a2, b2;
        if ("object" === typeof b2 && null !== b2) {
          switch (b2.$$typeof) {
            case va:
              return c2 = Rg(b2.type, b2.key, b2.props, null, a2.mode, c2), c2.ref = Lg(a2, null, b2), c2.return = a2, c2;
            case wa:
              return b2 = Sg(b2, a2.mode, c2), b2.return = a2, b2;
            case Ha:
              var d2 = b2._init;
              return q(a2, d2(b2._payload), c2);
          }
          if (eb(b2) || Ka(b2)) return b2 = Tg(b2, a2.mode, c2, null), b2.return = a2, b2;
          Mg(a2, b2);
        }
        return null;
      }
      function r(a2, b2, c2, d2) {
        var e2 = null !== b2 ? b2.key : null;
        if ("string" === typeof c2 && "" !== c2 || "number" === typeof c2) return null !== e2 ? null : h(a2, b2, "" + c2, d2);
        if ("object" === typeof c2 && null !== c2) {
          switch (c2.$$typeof) {
            case va:
              return c2.key === e2 ? k(a2, b2, c2, d2) : null;
            case wa:
              return c2.key === e2 ? l(a2, b2, c2, d2) : null;
            case Ha:
              return e2 = c2._init, r(
                a2,
                b2,
                e2(c2._payload),
                d2
              );
          }
          if (eb(c2) || Ka(c2)) return null !== e2 ? null : m(a2, b2, c2, d2, null);
          Mg(a2, c2);
        }
        return null;
      }
      function y(a2, b2, c2, d2, e2) {
        if ("string" === typeof d2 && "" !== d2 || "number" === typeof d2) return a2 = a2.get(c2) || null, h(b2, a2, "" + d2, e2);
        if ("object" === typeof d2 && null !== d2) {
          switch (d2.$$typeof) {
            case va:
              return a2 = a2.get(null === d2.key ? c2 : d2.key) || null, k(b2, a2, d2, e2);
            case wa:
              return a2 = a2.get(null === d2.key ? c2 : d2.key) || null, l(b2, a2, d2, e2);
            case Ha:
              var f2 = d2._init;
              return y(a2, b2, c2, f2(d2._payload), e2);
          }
          if (eb(d2) || Ka(d2)) return a2 = a2.get(c2) || null, m(b2, a2, d2, e2, null);
          Mg(b2, d2);
        }
        return null;
      }
      function n(e2, g2, h2, k2) {
        for (var l2 = null, m2 = null, u = g2, w = g2 = 0, x = null; null !== u && w < h2.length; w++) {
          u.index > w ? (x = u, u = null) : x = u.sibling;
          var n2 = r(e2, u, h2[w], k2);
          if (null === n2) {
            null === u && (u = x);
            break;
          }
          a && u && null === n2.alternate && b(e2, u);
          g2 = f(n2, g2, w);
          null === m2 ? l2 = n2 : m2.sibling = n2;
          m2 = n2;
          u = x;
        }
        if (w === h2.length) return c(e2, u), I && tg(e2, w), l2;
        if (null === u) {
          for (; w < h2.length; w++) u = q(e2, h2[w], k2), null !== u && (g2 = f(u, g2, w), null === m2 ? l2 = u : m2.sibling = u, m2 = u);
          I && tg(e2, w);
          return l2;
        }
        for (u = d(e2, u); w < h2.length; w++) x = y(u, e2, w, h2[w], k2), null !== x && (a && null !== x.alternate && u.delete(null === x.key ? w : x.key), g2 = f(x, g2, w), null === m2 ? l2 = x : m2.sibling = x, m2 = x);
        a && u.forEach(function(a2) {
          return b(e2, a2);
        });
        I && tg(e2, w);
        return l2;
      }
      function t(e2, g2, h2, k2) {
        var l2 = Ka(h2);
        if ("function" !== typeof l2) throw Error(p(150));
        h2 = l2.call(h2);
        if (null == h2) throw Error(p(151));
        for (var u = l2 = null, m2 = g2, w = g2 = 0, x = null, n2 = h2.next(); null !== m2 && !n2.done; w++, n2 = h2.next()) {
          m2.index > w ? (x = m2, m2 = null) : x = m2.sibling;
          var t2 = r(e2, m2, n2.value, k2);
          if (null === t2) {
            null === m2 && (m2 = x);
            break;
          }
          a && m2 && null === t2.alternate && b(e2, m2);
          g2 = f(t2, g2, w);
          null === u ? l2 = t2 : u.sibling = t2;
          u = t2;
          m2 = x;
        }
        if (n2.done) return c(
          e2,
          m2
        ), I && tg(e2, w), l2;
        if (null === m2) {
          for (; !n2.done; w++, n2 = h2.next()) n2 = q(e2, n2.value, k2), null !== n2 && (g2 = f(n2, g2, w), null === u ? l2 = n2 : u.sibling = n2, u = n2);
          I && tg(e2, w);
          return l2;
        }
        for (m2 = d(e2, m2); !n2.done; w++, n2 = h2.next()) n2 = y(m2, e2, w, n2.value, k2), null !== n2 && (a && null !== n2.alternate && m2.delete(null === n2.key ? w : n2.key), g2 = f(n2, g2, w), null === u ? l2 = n2 : u.sibling = n2, u = n2);
        a && m2.forEach(function(a2) {
          return b(e2, a2);
        });
        I && tg(e2, w);
        return l2;
      }
      function J(a2, d2, f2, h2) {
        "object" === typeof f2 && null !== f2 && f2.type === ya && null === f2.key && (f2 = f2.props.children);
        if ("object" === typeof f2 && null !== f2) {
          switch (f2.$$typeof) {
            case va:
              a: {
                for (var k2 = f2.key, l2 = d2; null !== l2; ) {
                  if (l2.key === k2) {
                    k2 = f2.type;
                    if (k2 === ya) {
                      if (7 === l2.tag) {
                        c(a2, l2.sibling);
                        d2 = e(l2, f2.props.children);
                        d2.return = a2;
                        a2 = d2;
                        break a;
                      }
                    } else if (l2.elementType === k2 || "object" === typeof k2 && null !== k2 && k2.$$typeof === Ha && Ng(k2) === l2.type) {
                      c(a2, l2.sibling);
                      d2 = e(l2, f2.props);
                      d2.ref = Lg(a2, l2, f2);
                      d2.return = a2;
                      a2 = d2;
                      break a;
                    }
                    c(a2, l2);
                    break;
                  } else b(a2, l2);
                  l2 = l2.sibling;
                }
                f2.type === ya ? (d2 = Tg(f2.props.children, a2.mode, h2, f2.key), d2.return = a2, a2 = d2) : (h2 = Rg(f2.type, f2.key, f2.props, null, a2.mode, h2), h2.ref = Lg(a2, d2, f2), h2.return = a2, a2 = h2);
              }
              return g(a2);
            case wa:
              a: {
                for (l2 = f2.key; null !== d2; ) {
                  if (d2.key === l2) if (4 === d2.tag && d2.stateNode.containerInfo === f2.containerInfo && d2.stateNode.implementation === f2.implementation) {
                    c(a2, d2.sibling);
                    d2 = e(d2, f2.children || []);
                    d2.return = a2;
                    a2 = d2;
                    break a;
                  } else {
                    c(a2, d2);
                    break;
                  }
                  else b(a2, d2);
                  d2 = d2.sibling;
                }
                d2 = Sg(f2, a2.mode, h2);
                d2.return = a2;
                a2 = d2;
              }
              return g(a2);
            case Ha:
              return l2 = f2._init, J(a2, d2, l2(f2._payload), h2);
          }
          if (eb(f2)) return n(a2, d2, f2, h2);
          if (Ka(f2)) return t(a2, d2, f2, h2);
          Mg(a2, f2);
        }
        return "string" === typeof f2 && "" !== f2 || "number" === typeof f2 ? (f2 = "" + f2, null !== d2 && 6 === d2.tag ? (c(a2, d2.sibling), d2 = e(d2, f2), d2.return = a2, a2 = d2) : (c(a2, d2), d2 = Qg(f2, a2.mode, h2), d2.return = a2, a2 = d2), g(a2)) : c(a2, d2);
      }
      return J;
    }
    var Ug = Og(true), Vg = Og(false), Wg = Uf(null), Xg = null, Yg = null, Zg = null;
    function $g() {
      Zg = Yg = Xg = null;
    }
    function ah(a) {
      var b = Wg.current;
      E(Wg);
      a._currentValue = b;
    }
    function bh(a, b, c) {
      for (; null !== a; ) {
        var d = a.alternate;
        (a.childLanes & b) !== b ? (a.childLanes |= b, null !== d && (d.childLanes |= b)) : null !== d && (d.childLanes & b) !== b && (d.childLanes |= b);
        if (a === c) break;
        a = a.return;
      }
    }
    function ch(a, b) {
      Xg = a;
      Zg = Yg = null;
      a = a.dependencies;
      null !== a && null !== a.firstContext && (0 !== (a.lanes & b) && (dh = true), a.firstContext = null);
    }
    function eh(a) {
      var b = a._currentValue;
      if (Zg !== a) if (a = { context: a, memoizedValue: b, next: null }, null === Yg) {
        if (null === Xg) throw Error(p(308));
        Yg = a;
        Xg.dependencies = { lanes: 0, firstContext: a };
      } else Yg = Yg.next = a;
      return b;
    }
    var fh = null;
    function gh(a) {
      null === fh ? fh = [a] : fh.push(a);
    }
    function hh(a, b, c, d) {
      var e = b.interleaved;
      null === e ? (c.next = c, gh(b)) : (c.next = e.next, e.next = c);
      b.interleaved = c;
      return ih(a, d);
    }
    function ih(a, b) {
      a.lanes |= b;
      var c = a.alternate;
      null !== c && (c.lanes |= b);
      c = a;
      for (a = a.return; null !== a; ) a.childLanes |= b, c = a.alternate, null !== c && (c.childLanes |= b), c = a, a = a.return;
      return 3 === c.tag ? c.stateNode : null;
    }
    var jh = false;
    function kh(a) {
      a.updateQueue = { baseState: a.memoizedState, firstBaseUpdate: null, lastBaseUpdate: null, shared: { pending: null, interleaved: null, lanes: 0 }, effects: null };
    }
    function lh(a, b) {
      a = a.updateQueue;
      b.updateQueue === a && (b.updateQueue = { baseState: a.baseState, firstBaseUpdate: a.firstBaseUpdate, lastBaseUpdate: a.lastBaseUpdate, shared: a.shared, effects: a.effects });
    }
    function mh(a, b) {
      return { eventTime: a, lane: b, tag: 0, payload: null, callback: null, next: null };
    }
    function nh(a, b, c) {
      var d = a.updateQueue;
      if (null === d) return null;
      d = d.shared;
      if (0 !== (K & 2)) {
        var e = d.pending;
        null === e ? b.next = b : (b.next = e.next, e.next = b);
        d.pending = b;
        return ih(a, c);
      }
      e = d.interleaved;
      null === e ? (b.next = b, gh(d)) : (b.next = e.next, e.next = b);
      d.interleaved = b;
      return ih(a, c);
    }
    function oh(a, b, c) {
      b = b.updateQueue;
      if (null !== b && (b = b.shared, 0 !== (c & 4194240))) {
        var d = b.lanes;
        d &= a.pendingLanes;
        c |= d;
        b.lanes = c;
        Cc(a, c);
      }
    }
    function ph(a, b) {
      var c = a.updateQueue, d = a.alternate;
      if (null !== d && (d = d.updateQueue, c === d)) {
        var e = null, f = null;
        c = c.firstBaseUpdate;
        if (null !== c) {
          do {
            var g = { eventTime: c.eventTime, lane: c.lane, tag: c.tag, payload: c.payload, callback: c.callback, next: null };
            null === f ? e = f = g : f = f.next = g;
            c = c.next;
          } while (null !== c);
          null === f ? e = f = b : f = f.next = b;
        } else e = f = b;
        c = { baseState: d.baseState, firstBaseUpdate: e, lastBaseUpdate: f, shared: d.shared, effects: d.effects };
        a.updateQueue = c;
        return;
      }
      a = c.lastBaseUpdate;
      null === a ? c.firstBaseUpdate = b : a.next = b;
      c.lastBaseUpdate = b;
    }
    function qh(a, b, c, d) {
      var e = a.updateQueue;
      jh = false;
      var f = e.firstBaseUpdate, g = e.lastBaseUpdate, h = e.shared.pending;
      if (null !== h) {
        e.shared.pending = null;
        var k = h, l = k.next;
        k.next = null;
        null === g ? f = l : g.next = l;
        g = k;
        var m = a.alternate;
        null !== m && (m = m.updateQueue, h = m.lastBaseUpdate, h !== g && (null === h ? m.firstBaseUpdate = l : h.next = l, m.lastBaseUpdate = k));
      }
      if (null !== f) {
        var q = e.baseState;
        g = 0;
        m = l = k = null;
        h = f;
        do {
          var r = h.lane, y = h.eventTime;
          if ((d & r) === r) {
            null !== m && (m = m.next = {
              eventTime: y,
              lane: 0,
              tag: h.tag,
              payload: h.payload,
              callback: h.callback,
              next: null
            });
            a: {
              var n = a, t = h;
              r = b;
              y = c;
              switch (t.tag) {
                case 1:
                  n = t.payload;
                  if ("function" === typeof n) {
                    q = n.call(y, q, r);
                    break a;
                  }
                  q = n;
                  break a;
                case 3:
                  n.flags = n.flags & -65537 | 128;
                case 0:
                  n = t.payload;
                  r = "function" === typeof n ? n.call(y, q, r) : n;
                  if (null === r || void 0 === r) break a;
                  q = A({}, q, r);
                  break a;
                case 2:
                  jh = true;
              }
            }
            null !== h.callback && 0 !== h.lane && (a.flags |= 64, r = e.effects, null === r ? e.effects = [h] : r.push(h));
          } else y = { eventTime: y, lane: r, tag: h.tag, payload: h.payload, callback: h.callback, next: null }, null === m ? (l = m = y, k = q) : m = m.next = y, g |= r;
          h = h.next;
          if (null === h) if (h = e.shared.pending, null === h) break;
          else r = h, h = r.next, r.next = null, e.lastBaseUpdate = r, e.shared.pending = null;
        } while (1);
        null === m && (k = q);
        e.baseState = k;
        e.firstBaseUpdate = l;
        e.lastBaseUpdate = m;
        b = e.shared.interleaved;
        if (null !== b) {
          e = b;
          do
            g |= e.lane, e = e.next;
          while (e !== b);
        } else null === f && (e.shared.lanes = 0);
        rh |= g;
        a.lanes = g;
        a.memoizedState = q;
      }
    }
    function sh(a, b, c) {
      a = b.effects;
      b.effects = null;
      if (null !== a) for (b = 0; b < a.length; b++) {
        var d = a[b], e = d.callback;
        if (null !== e) {
          d.callback = null;
          d = c;
          if ("function" !== typeof e) throw Error(p(191, e));
          e.call(d);
        }
      }
    }
    var th = {}, uh = Uf(th), vh = Uf(th), wh = Uf(th);
    function xh(a) {
      if (a === th) throw Error(p(174));
      return a;
    }
    function yh(a, b) {
      G(wh, b);
      G(vh, a);
      G(uh, th);
      a = b.nodeType;
      switch (a) {
        case 9:
        case 11:
          b = (b = b.documentElement) ? b.namespaceURI : lb(null, "");
          break;
        default:
          a = 8 === a ? b.parentNode : b, b = a.namespaceURI || null, a = a.tagName, b = lb(b, a);
      }
      E(uh);
      G(uh, b);
    }
    function zh() {
      E(uh);
      E(vh);
      E(wh);
    }
    function Ah(a) {
      xh(wh.current);
      var b = xh(uh.current);
      var c = lb(b, a.type);
      b !== c && (G(vh, a), G(uh, c));
    }
    function Bh(a) {
      vh.current === a && (E(uh), E(vh));
    }
    var L = Uf(0);
    function Ch(a) {
      for (var b = a; null !== b; ) {
        if (13 === b.tag) {
          var c = b.memoizedState;
          if (null !== c && (c = c.dehydrated, null === c || "$?" === c.data || "$!" === c.data)) return b;
        } else if (19 === b.tag && void 0 !== b.memoizedProps.revealOrder) {
          if (0 !== (b.flags & 128)) return b;
        } else if (null !== b.child) {
          b.child.return = b;
          b = b.child;
          continue;
        }
        if (b === a) break;
        for (; null === b.sibling; ) {
          if (null === b.return || b.return === a) return null;
          b = b.return;
        }
        b.sibling.return = b.return;
        b = b.sibling;
      }
      return null;
    }
    var Dh = [];
    function Eh() {
      for (var a = 0; a < Dh.length; a++) Dh[a]._workInProgressVersionPrimary = null;
      Dh.length = 0;
    }
    var Fh = ua.ReactCurrentDispatcher, Gh = ua.ReactCurrentBatchConfig, Hh = 0, M = null, N = null, O = null, Ih = false, Jh = false, Kh = 0, Lh = 0;
    function P() {
      throw Error(p(321));
    }
    function Mh(a, b) {
      if (null === b) return false;
      for (var c = 0; c < b.length && c < a.length; c++) if (!He(a[c], b[c])) return false;
      return true;
    }
    function Nh(a, b, c, d, e, f) {
      Hh = f;
      M = b;
      b.memoizedState = null;
      b.updateQueue = null;
      b.lanes = 0;
      Fh.current = null === a || null === a.memoizedState ? Oh : Ph;
      a = c(d, e);
      if (Jh) {
        f = 0;
        do {
          Jh = false;
          Kh = 0;
          if (25 <= f) throw Error(p(301));
          f += 1;
          O = N = null;
          b.updateQueue = null;
          Fh.current = Qh;
          a = c(d, e);
        } while (Jh);
      }
      Fh.current = Rh;
      b = null !== N && null !== N.next;
      Hh = 0;
      O = N = M = null;
      Ih = false;
      if (b) throw Error(p(300));
      return a;
    }
    function Sh() {
      var a = 0 !== Kh;
      Kh = 0;
      return a;
    }
    function Th() {
      var a = { memoizedState: null, baseState: null, baseQueue: null, queue: null, next: null };
      null === O ? M.memoizedState = O = a : O = O.next = a;
      return O;
    }
    function Uh() {
      if (null === N) {
        var a = M.alternate;
        a = null !== a ? a.memoizedState : null;
      } else a = N.next;
      var b = null === O ? M.memoizedState : O.next;
      if (null !== b) O = b, N = a;
      else {
        if (null === a) throw Error(p(310));
        N = a;
        a = { memoizedState: N.memoizedState, baseState: N.baseState, baseQueue: N.baseQueue, queue: N.queue, next: null };
        null === O ? M.memoizedState = O = a : O = O.next = a;
      }
      return O;
    }
    function Vh(a, b) {
      return "function" === typeof b ? b(a) : b;
    }
    function Wh(a) {
      var b = Uh(), c = b.queue;
      if (null === c) throw Error(p(311));
      c.lastRenderedReducer = a;
      var d = N, e = d.baseQueue, f = c.pending;
      if (null !== f) {
        if (null !== e) {
          var g = e.next;
          e.next = f.next;
          f.next = g;
        }
        d.baseQueue = e = f;
        c.pending = null;
      }
      if (null !== e) {
        f = e.next;
        d = d.baseState;
        var h = g = null, k = null, l = f;
        do {
          var m = l.lane;
          if ((Hh & m) === m) null !== k && (k = k.next = { lane: 0, action: l.action, hasEagerState: l.hasEagerState, eagerState: l.eagerState, next: null }), d = l.hasEagerState ? l.eagerState : a(d, l.action);
          else {
            var q = {
              lane: m,
              action: l.action,
              hasEagerState: l.hasEagerState,
              eagerState: l.eagerState,
              next: null
            };
            null === k ? (h = k = q, g = d) : k = k.next = q;
            M.lanes |= m;
            rh |= m;
          }
          l = l.next;
        } while (null !== l && l !== f);
        null === k ? g = d : k.next = h;
        He(d, b.memoizedState) || (dh = true);
        b.memoizedState = d;
        b.baseState = g;
        b.baseQueue = k;
        c.lastRenderedState = d;
      }
      a = c.interleaved;
      if (null !== a) {
        e = a;
        do
          f = e.lane, M.lanes |= f, rh |= f, e = e.next;
        while (e !== a);
      } else null === e && (c.lanes = 0);
      return [b.memoizedState, c.dispatch];
    }
    function Xh(a) {
      var b = Uh(), c = b.queue;
      if (null === c) throw Error(p(311));
      c.lastRenderedReducer = a;
      var d = c.dispatch, e = c.pending, f = b.memoizedState;
      if (null !== e) {
        c.pending = null;
        var g = e = e.next;
        do
          f = a(f, g.action), g = g.next;
        while (g !== e);
        He(f, b.memoizedState) || (dh = true);
        b.memoizedState = f;
        null === b.baseQueue && (b.baseState = f);
        c.lastRenderedState = f;
      }
      return [f, d];
    }
    function Yh() {
    }
    function Zh(a, b) {
      var c = M, d = Uh(), e = b(), f = !He(d.memoizedState, e);
      f && (d.memoizedState = e, dh = true);
      d = d.queue;
      $h(ai.bind(null, c, d, a), [a]);
      if (d.getSnapshot !== b || f || null !== O && O.memoizedState.tag & 1) {
        c.flags |= 2048;
        bi(9, ci.bind(null, c, d, e, b), void 0, null);
        if (null === Q) throw Error(p(349));
        0 !== (Hh & 30) || di(c, b, e);
      }
      return e;
    }
    function di(a, b, c) {
      a.flags |= 16384;
      a = { getSnapshot: b, value: c };
      b = M.updateQueue;
      null === b ? (b = { lastEffect: null, stores: null }, M.updateQueue = b, b.stores = [a]) : (c = b.stores, null === c ? b.stores = [a] : c.push(a));
    }
    function ci(a, b, c, d) {
      b.value = c;
      b.getSnapshot = d;
      ei(b) && fi(a);
    }
    function ai(a, b, c) {
      return c(function() {
        ei(b) && fi(a);
      });
    }
    function ei(a) {
      var b = a.getSnapshot;
      a = a.value;
      try {
        var c = b();
        return !He(a, c);
      } catch (d) {
        return true;
      }
    }
    function fi(a) {
      var b = ih(a, 1);
      null !== b && gi(b, a, 1, -1);
    }
    function hi(a) {
      var b = Th();
      "function" === typeof a && (a = a());
      b.memoizedState = b.baseState = a;
      a = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: Vh, lastRenderedState: a };
      b.queue = a;
      a = a.dispatch = ii.bind(null, M, a);
      return [b.memoizedState, a];
    }
    function bi(a, b, c, d) {
      a = { tag: a, create: b, destroy: c, deps: d, next: null };
      b = M.updateQueue;
      null === b ? (b = { lastEffect: null, stores: null }, M.updateQueue = b, b.lastEffect = a.next = a) : (c = b.lastEffect, null === c ? b.lastEffect = a.next = a : (d = c.next, c.next = a, a.next = d, b.lastEffect = a));
      return a;
    }
    function ji() {
      return Uh().memoizedState;
    }
    function ki(a, b, c, d) {
      var e = Th();
      M.flags |= a;
      e.memoizedState = bi(1 | b, c, void 0, void 0 === d ? null : d);
    }
    function li(a, b, c, d) {
      var e = Uh();
      d = void 0 === d ? null : d;
      var f = void 0;
      if (null !== N) {
        var g = N.memoizedState;
        f = g.destroy;
        if (null !== d && Mh(d, g.deps)) {
          e.memoizedState = bi(b, c, f, d);
          return;
        }
      }
      M.flags |= a;
      e.memoizedState = bi(1 | b, c, f, d);
    }
    function mi(a, b) {
      return ki(8390656, 8, a, b);
    }
    function $h(a, b) {
      return li(2048, 8, a, b);
    }
    function ni(a, b) {
      return li(4, 2, a, b);
    }
    function oi(a, b) {
      return li(4, 4, a, b);
    }
    function pi(a, b) {
      if ("function" === typeof b) return a = a(), b(a), function() {
        b(null);
      };
      if (null !== b && void 0 !== b) return a = a(), b.current = a, function() {
        b.current = null;
      };
    }
    function qi(a, b, c) {
      c = null !== c && void 0 !== c ? c.concat([a]) : null;
      return li(4, 4, pi.bind(null, b, a), c);
    }
    function ri() {
    }
    function si(a, b) {
      var c = Uh();
      b = void 0 === b ? null : b;
      var d = c.memoizedState;
      if (null !== d && null !== b && Mh(b, d[1])) return d[0];
      c.memoizedState = [a, b];
      return a;
    }
    function ti(a, b) {
      var c = Uh();
      b = void 0 === b ? null : b;
      var d = c.memoizedState;
      if (null !== d && null !== b && Mh(b, d[1])) return d[0];
      a = a();
      c.memoizedState = [a, b];
      return a;
    }
    function ui(a, b, c) {
      if (0 === (Hh & 21)) return a.baseState && (a.baseState = false, dh = true), a.memoizedState = c;
      He(c, b) || (c = yc(), M.lanes |= c, rh |= c, a.baseState = true);
      return b;
    }
    function vi(a, b) {
      var c = C;
      C = 0 !== c && 4 > c ? c : 4;
      a(true);
      var d = Gh.transition;
      Gh.transition = {};
      try {
        a(false), b();
      } finally {
        C = c, Gh.transition = d;
      }
    }
    function wi() {
      return Uh().memoizedState;
    }
    function xi(a, b, c) {
      var d = yi(a);
      c = { lane: d, action: c, hasEagerState: false, eagerState: null, next: null };
      if (zi(a)) Ai(b, c);
      else if (c = hh(a, b, c, d), null !== c) {
        var e = R();
        gi(c, a, d, e);
        Bi(c, b, d);
      }
    }
    function ii(a, b, c) {
      var d = yi(a), e = { lane: d, action: c, hasEagerState: false, eagerState: null, next: null };
      if (zi(a)) Ai(b, e);
      else {
        var f = a.alternate;
        if (0 === a.lanes && (null === f || 0 === f.lanes) && (f = b.lastRenderedReducer, null !== f)) try {
          var g = b.lastRenderedState, h = f(g, c);
          e.hasEagerState = true;
          e.eagerState = h;
          if (He(h, g)) {
            var k = b.interleaved;
            null === k ? (e.next = e, gh(b)) : (e.next = k.next, k.next = e);
            b.interleaved = e;
            return;
          }
        } catch (l) {
        } finally {
        }
        c = hh(a, b, e, d);
        null !== c && (e = R(), gi(c, a, d, e), Bi(c, b, d));
      }
    }
    function zi(a) {
      var b = a.alternate;
      return a === M || null !== b && b === M;
    }
    function Ai(a, b) {
      Jh = Ih = true;
      var c = a.pending;
      null === c ? b.next = b : (b.next = c.next, c.next = b);
      a.pending = b;
    }
    function Bi(a, b, c) {
      if (0 !== (c & 4194240)) {
        var d = b.lanes;
        d &= a.pendingLanes;
        c |= d;
        b.lanes = c;
        Cc(a, c);
      }
    }
    var Rh = { readContext: eh, useCallback: P, useContext: P, useEffect: P, useImperativeHandle: P, useInsertionEffect: P, useLayoutEffect: P, useMemo: P, useReducer: P, useRef: P, useState: P, useDebugValue: P, useDeferredValue: P, useTransition: P, useMutableSource: P, useSyncExternalStore: P, useId: P, unstable_isNewReconciler: false }, Oh = { readContext: eh, useCallback: function(a, b) {
      Th().memoizedState = [a, void 0 === b ? null : b];
      return a;
    }, useContext: eh, useEffect: mi, useImperativeHandle: function(a, b, c) {
      c = null !== c && void 0 !== c ? c.concat([a]) : null;
      return ki(
        4194308,
        4,
        pi.bind(null, b, a),
        c
      );
    }, useLayoutEffect: function(a, b) {
      return ki(4194308, 4, a, b);
    }, useInsertionEffect: function(a, b) {
      return ki(4, 2, a, b);
    }, useMemo: function(a, b) {
      var c = Th();
      b = void 0 === b ? null : b;
      a = a();
      c.memoizedState = [a, b];
      return a;
    }, useReducer: function(a, b, c) {
      var d = Th();
      b = void 0 !== c ? c(b) : b;
      d.memoizedState = d.baseState = b;
      a = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: a, lastRenderedState: b };
      d.queue = a;
      a = a.dispatch = xi.bind(null, M, a);
      return [d.memoizedState, a];
    }, useRef: function(a) {
      var b = Th();
      a = { current: a };
      return b.memoizedState = a;
    }, useState: hi, useDebugValue: ri, useDeferredValue: function(a) {
      return Th().memoizedState = a;
    }, useTransition: function() {
      var a = hi(false), b = a[0];
      a = vi.bind(null, a[1]);
      Th().memoizedState = a;
      return [b, a];
    }, useMutableSource: function() {
    }, useSyncExternalStore: function(a, b, c) {
      var d = M, e = Th();
      if (I) {
        if (void 0 === c) throw Error(p(407));
        c = c();
      } else {
        c = b();
        if (null === Q) throw Error(p(349));
        0 !== (Hh & 30) || di(d, b, c);
      }
      e.memoizedState = c;
      var f = { value: c, getSnapshot: b };
      e.queue = f;
      mi(ai.bind(
        null,
        d,
        f,
        a
      ), [a]);
      d.flags |= 2048;
      bi(9, ci.bind(null, d, f, c, b), void 0, null);
      return c;
    }, useId: function() {
      var a = Th(), b = Q.identifierPrefix;
      if (I) {
        var c = sg;
        var d = rg;
        c = (d & ~(1 << 32 - oc(d) - 1)).toString(32) + c;
        b = ":" + b + "R" + c;
        c = Kh++;
        0 < c && (b += "H" + c.toString(32));
        b += ":";
      } else c = Lh++, b = ":" + b + "r" + c.toString(32) + ":";
      return a.memoizedState = b;
    }, unstable_isNewReconciler: false }, Ph = {
      readContext: eh,
      useCallback: si,
      useContext: eh,
      useEffect: $h,
      useImperativeHandle: qi,
      useInsertionEffect: ni,
      useLayoutEffect: oi,
      useMemo: ti,
      useReducer: Wh,
      useRef: ji,
      useState: function() {
        return Wh(Vh);
      },
      useDebugValue: ri,
      useDeferredValue: function(a) {
        var b = Uh();
        return ui(b, N.memoizedState, a);
      },
      useTransition: function() {
        var a = Wh(Vh)[0], b = Uh().memoizedState;
        return [a, b];
      },
      useMutableSource: Yh,
      useSyncExternalStore: Zh,
      useId: wi,
      unstable_isNewReconciler: false
    }, Qh = { readContext: eh, useCallback: si, useContext: eh, useEffect: $h, useImperativeHandle: qi, useInsertionEffect: ni, useLayoutEffect: oi, useMemo: ti, useReducer: Xh, useRef: ji, useState: function() {
      return Xh(Vh);
    }, useDebugValue: ri, useDeferredValue: function(a) {
      var b = Uh();
      return null === N ? b.memoizedState = a : ui(b, N.memoizedState, a);
    }, useTransition: function() {
      var a = Xh(Vh)[0], b = Uh().memoizedState;
      return [a, b];
    }, useMutableSource: Yh, useSyncExternalStore: Zh, useId: wi, unstable_isNewReconciler: false };
    function Ci(a, b) {
      if (a && a.defaultProps) {
        b = A({}, b);
        a = a.defaultProps;
        for (var c in a) void 0 === b[c] && (b[c] = a[c]);
        return b;
      }
      return b;
    }
    function Di(a, b, c, d) {
      b = a.memoizedState;
      c = c(d, b);
      c = null === c || void 0 === c ? b : A({}, b, c);
      a.memoizedState = c;
      0 === a.lanes && (a.updateQueue.baseState = c);
    }
    var Ei = { isMounted: function(a) {
      return (a = a._reactInternals) ? Vb(a) === a : false;
    }, enqueueSetState: function(a, b, c) {
      a = a._reactInternals;
      var d = R(), e = yi(a), f = mh(d, e);
      f.payload = b;
      void 0 !== c && null !== c && (f.callback = c);
      b = nh(a, f, e);
      null !== b && (gi(b, a, e, d), oh(b, a, e));
    }, enqueueReplaceState: function(a, b, c) {
      a = a._reactInternals;
      var d = R(), e = yi(a), f = mh(d, e);
      f.tag = 1;
      f.payload = b;
      void 0 !== c && null !== c && (f.callback = c);
      b = nh(a, f, e);
      null !== b && (gi(b, a, e, d), oh(b, a, e));
    }, enqueueForceUpdate: function(a, b) {
      a = a._reactInternals;
      var c = R(), d = yi(a), e = mh(c, d);
      e.tag = 2;
      void 0 !== b && null !== b && (e.callback = b);
      b = nh(a, e, d);
      null !== b && (gi(b, a, d, c), oh(b, a, d));
    } };
    function Fi(a, b, c, d, e, f, g) {
      a = a.stateNode;
      return "function" === typeof a.shouldComponentUpdate ? a.shouldComponentUpdate(d, f, g) : b.prototype && b.prototype.isPureReactComponent ? !Ie(c, d) || !Ie(e, f) : true;
    }
    function Gi(a, b, c) {
      var d = false, e = Vf;
      var f = b.contextType;
      "object" === typeof f && null !== f ? f = eh(f) : (e = Zf(b) ? Xf : H.current, d = b.contextTypes, f = (d = null !== d && void 0 !== d) ? Yf(a, e) : Vf);
      b = new b(c, f);
      a.memoizedState = null !== b.state && void 0 !== b.state ? b.state : null;
      b.updater = Ei;
      a.stateNode = b;
      b._reactInternals = a;
      d && (a = a.stateNode, a.__reactInternalMemoizedUnmaskedChildContext = e, a.__reactInternalMemoizedMaskedChildContext = f);
      return b;
    }
    function Hi(a, b, c, d) {
      a = b.state;
      "function" === typeof b.componentWillReceiveProps && b.componentWillReceiveProps(c, d);
      "function" === typeof b.UNSAFE_componentWillReceiveProps && b.UNSAFE_componentWillReceiveProps(c, d);
      b.state !== a && Ei.enqueueReplaceState(b, b.state, null);
    }
    function Ii(a, b, c, d) {
      var e = a.stateNode;
      e.props = c;
      e.state = a.memoizedState;
      e.refs = {};
      kh(a);
      var f = b.contextType;
      "object" === typeof f && null !== f ? e.context = eh(f) : (f = Zf(b) ? Xf : H.current, e.context = Yf(a, f));
      e.state = a.memoizedState;
      f = b.getDerivedStateFromProps;
      "function" === typeof f && (Di(a, b, f, c), e.state = a.memoizedState);
      "function" === typeof b.getDerivedStateFromProps || "function" === typeof e.getSnapshotBeforeUpdate || "function" !== typeof e.UNSAFE_componentWillMount && "function" !== typeof e.componentWillMount || (b = e.state, "function" === typeof e.componentWillMount && e.componentWillMount(), "function" === typeof e.UNSAFE_componentWillMount && e.UNSAFE_componentWillMount(), b !== e.state && Ei.enqueueReplaceState(e, e.state, null), qh(a, c, e, d), e.state = a.memoizedState);
      "function" === typeof e.componentDidMount && (a.flags |= 4194308);
    }
    function Ji(a, b) {
      try {
        var c = "", d = b;
        do
          c += Pa(d), d = d.return;
        while (d);
        var e = c;
      } catch (f) {
        e = "\nError generating stack: " + f.message + "\n" + f.stack;
      }
      return { value: a, source: b, stack: e, digest: null };
    }
    function Ki(a, b, c) {
      return { value: a, source: null, stack: null != c ? c : null, digest: null != b ? b : null };
    }
    function Li(a, b) {
      try {
        console.error(b.value);
      } catch (c) {
        setTimeout(function() {
          throw c;
        });
      }
    }
    var Mi = "function" === typeof WeakMap ? WeakMap : Map;
    function Ni(a, b, c) {
      c = mh(-1, c);
      c.tag = 3;
      c.payload = { element: null };
      var d = b.value;
      c.callback = function() {
        Oi || (Oi = true, Pi = d);
        Li(a, b);
      };
      return c;
    }
    function Qi(a, b, c) {
      c = mh(-1, c);
      c.tag = 3;
      var d = a.type.getDerivedStateFromError;
      if ("function" === typeof d) {
        var e = b.value;
        c.payload = function() {
          return d(e);
        };
        c.callback = function() {
          Li(a, b);
        };
      }
      var f = a.stateNode;
      null !== f && "function" === typeof f.componentDidCatch && (c.callback = function() {
        Li(a, b);
        "function" !== typeof d && (null === Ri ? Ri = /* @__PURE__ */ new Set([this]) : Ri.add(this));
        var c2 = b.stack;
        this.componentDidCatch(b.value, { componentStack: null !== c2 ? c2 : "" });
      });
      return c;
    }
    function Si(a, b, c) {
      var d = a.pingCache;
      if (null === d) {
        d = a.pingCache = new Mi();
        var e = /* @__PURE__ */ new Set();
        d.set(b, e);
      } else e = d.get(b), void 0 === e && (e = /* @__PURE__ */ new Set(), d.set(b, e));
      e.has(c) || (e.add(c), a = Ti.bind(null, a, b, c), b.then(a, a));
    }
    function Ui(a) {
      do {
        var b;
        if (b = 13 === a.tag) b = a.memoizedState, b = null !== b ? null !== b.dehydrated ? true : false : true;
        if (b) return a;
        a = a.return;
      } while (null !== a);
      return null;
    }
    function Vi(a, b, c, d, e) {
      if (0 === (a.mode & 1)) return a === b ? a.flags |= 65536 : (a.flags |= 128, c.flags |= 131072, c.flags &= -52805, 1 === c.tag && (null === c.alternate ? c.tag = 17 : (b = mh(-1, 1), b.tag = 2, nh(c, b, 1))), c.lanes |= 1), a;
      a.flags |= 65536;
      a.lanes = e;
      return a;
    }
    var Wi = ua.ReactCurrentOwner, dh = false;
    function Xi(a, b, c, d) {
      b.child = null === a ? Vg(b, null, c, d) : Ug(b, a.child, c, d);
    }
    function Yi(a, b, c, d, e) {
      c = c.render;
      var f = b.ref;
      ch(b, e);
      d = Nh(a, b, c, d, f, e);
      c = Sh();
      if (null !== a && !dh) return b.updateQueue = a.updateQueue, b.flags &= -2053, a.lanes &= ~e, Zi(a, b, e);
      I && c && vg(b);
      b.flags |= 1;
      Xi(a, b, d, e);
      return b.child;
    }
    function $i(a, b, c, d, e) {
      if (null === a) {
        var f = c.type;
        if ("function" === typeof f && !aj(f) && void 0 === f.defaultProps && null === c.compare && void 0 === c.defaultProps) return b.tag = 15, b.type = f, bj(a, b, f, d, e);
        a = Rg(c.type, null, d, b, b.mode, e);
        a.ref = b.ref;
        a.return = b;
        return b.child = a;
      }
      f = a.child;
      if (0 === (a.lanes & e)) {
        var g = f.memoizedProps;
        c = c.compare;
        c = null !== c ? c : Ie;
        if (c(g, d) && a.ref === b.ref) return Zi(a, b, e);
      }
      b.flags |= 1;
      a = Pg(f, d);
      a.ref = b.ref;
      a.return = b;
      return b.child = a;
    }
    function bj(a, b, c, d, e) {
      if (null !== a) {
        var f = a.memoizedProps;
        if (Ie(f, d) && a.ref === b.ref) if (dh = false, b.pendingProps = d = f, 0 !== (a.lanes & e)) 0 !== (a.flags & 131072) && (dh = true);
        else return b.lanes = a.lanes, Zi(a, b, e);
      }
      return cj(a, b, c, d, e);
    }
    function dj(a, b, c) {
      var d = b.pendingProps, e = d.children, f = null !== a ? a.memoizedState : null;
      if ("hidden" === d.mode) if (0 === (b.mode & 1)) b.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, G(ej, fj), fj |= c;
      else {
        if (0 === (c & 1073741824)) return a = null !== f ? f.baseLanes | c : c, b.lanes = b.childLanes = 1073741824, b.memoizedState = { baseLanes: a, cachePool: null, transitions: null }, b.updateQueue = null, G(ej, fj), fj |= a, null;
        b.memoizedState = { baseLanes: 0, cachePool: null, transitions: null };
        d = null !== f ? f.baseLanes : c;
        G(ej, fj);
        fj |= d;
      }
      else null !== f ? (d = f.baseLanes | c, b.memoizedState = null) : d = c, G(ej, fj), fj |= d;
      Xi(a, b, e, c);
      return b.child;
    }
    function gj(a, b) {
      var c = b.ref;
      if (null === a && null !== c || null !== a && a.ref !== c) b.flags |= 512, b.flags |= 2097152;
    }
    function cj(a, b, c, d, e) {
      var f = Zf(c) ? Xf : H.current;
      f = Yf(b, f);
      ch(b, e);
      c = Nh(a, b, c, d, f, e);
      d = Sh();
      if (null !== a && !dh) return b.updateQueue = a.updateQueue, b.flags &= -2053, a.lanes &= ~e, Zi(a, b, e);
      I && d && vg(b);
      b.flags |= 1;
      Xi(a, b, c, e);
      return b.child;
    }
    function hj(a, b, c, d, e) {
      if (Zf(c)) {
        var f = true;
        cg(b);
      } else f = false;
      ch(b, e);
      if (null === b.stateNode) ij(a, b), Gi(b, c, d), Ii(b, c, d, e), d = true;
      else if (null === a) {
        var g = b.stateNode, h = b.memoizedProps;
        g.props = h;
        var k = g.context, l = c.contextType;
        "object" === typeof l && null !== l ? l = eh(l) : (l = Zf(c) ? Xf : H.current, l = Yf(b, l));
        var m = c.getDerivedStateFromProps, q = "function" === typeof m || "function" === typeof g.getSnapshotBeforeUpdate;
        q || "function" !== typeof g.UNSAFE_componentWillReceiveProps && "function" !== typeof g.componentWillReceiveProps || (h !== d || k !== l) && Hi(b, g, d, l);
        jh = false;
        var r = b.memoizedState;
        g.state = r;
        qh(b, d, g, e);
        k = b.memoizedState;
        h !== d || r !== k || Wf.current || jh ? ("function" === typeof m && (Di(b, c, m, d), k = b.memoizedState), (h = jh || Fi(b, c, h, d, r, k, l)) ? (q || "function" !== typeof g.UNSAFE_componentWillMount && "function" !== typeof g.componentWillMount || ("function" === typeof g.componentWillMount && g.componentWillMount(), "function" === typeof g.UNSAFE_componentWillMount && g.UNSAFE_componentWillMount()), "function" === typeof g.componentDidMount && (b.flags |= 4194308)) : ("function" === typeof g.componentDidMount && (b.flags |= 4194308), b.memoizedProps = d, b.memoizedState = k), g.props = d, g.state = k, g.context = l, d = h) : ("function" === typeof g.componentDidMount && (b.flags |= 4194308), d = false);
      } else {
        g = b.stateNode;
        lh(a, b);
        h = b.memoizedProps;
        l = b.type === b.elementType ? h : Ci(b.type, h);
        g.props = l;
        q = b.pendingProps;
        r = g.context;
        k = c.contextType;
        "object" === typeof k && null !== k ? k = eh(k) : (k = Zf(c) ? Xf : H.current, k = Yf(b, k));
        var y = c.getDerivedStateFromProps;
        (m = "function" === typeof y || "function" === typeof g.getSnapshotBeforeUpdate) || "function" !== typeof g.UNSAFE_componentWillReceiveProps && "function" !== typeof g.componentWillReceiveProps || (h !== q || r !== k) && Hi(b, g, d, k);
        jh = false;
        r = b.memoizedState;
        g.state = r;
        qh(b, d, g, e);
        var n = b.memoizedState;
        h !== q || r !== n || Wf.current || jh ? ("function" === typeof y && (Di(b, c, y, d), n = b.memoizedState), (l = jh || Fi(b, c, l, d, r, n, k) || false) ? (m || "function" !== typeof g.UNSAFE_componentWillUpdate && "function" !== typeof g.componentWillUpdate || ("function" === typeof g.componentWillUpdate && g.componentWillUpdate(d, n, k), "function" === typeof g.UNSAFE_componentWillUpdate && g.UNSAFE_componentWillUpdate(d, n, k)), "function" === typeof g.componentDidUpdate && (b.flags |= 4), "function" === typeof g.getSnapshotBeforeUpdate && (b.flags |= 1024)) : ("function" !== typeof g.componentDidUpdate || h === a.memoizedProps && r === a.memoizedState || (b.flags |= 4), "function" !== typeof g.getSnapshotBeforeUpdate || h === a.memoizedProps && r === a.memoizedState || (b.flags |= 1024), b.memoizedProps = d, b.memoizedState = n), g.props = d, g.state = n, g.context = k, d = l) : ("function" !== typeof g.componentDidUpdate || h === a.memoizedProps && r === a.memoizedState || (b.flags |= 4), "function" !== typeof g.getSnapshotBeforeUpdate || h === a.memoizedProps && r === a.memoizedState || (b.flags |= 1024), d = false);
      }
      return jj(a, b, c, d, f, e);
    }
    function jj(a, b, c, d, e, f) {
      gj(a, b);
      var g = 0 !== (b.flags & 128);
      if (!d && !g) return e && dg(b, c, false), Zi(a, b, f);
      d = b.stateNode;
      Wi.current = b;
      var h = g && "function" !== typeof c.getDerivedStateFromError ? null : d.render();
      b.flags |= 1;
      null !== a && g ? (b.child = Ug(b, a.child, null, f), b.child = Ug(b, null, h, f)) : Xi(a, b, h, f);
      b.memoizedState = d.state;
      e && dg(b, c, true);
      return b.child;
    }
    function kj(a) {
      var b = a.stateNode;
      b.pendingContext ? ag(a, b.pendingContext, b.pendingContext !== b.context) : b.context && ag(a, b.context, false);
      yh(a, b.containerInfo);
    }
    function lj(a, b, c, d, e) {
      Ig();
      Jg(e);
      b.flags |= 256;
      Xi(a, b, c, d);
      return b.child;
    }
    var mj = { dehydrated: null, treeContext: null, retryLane: 0 };
    function nj(a) {
      return { baseLanes: a, cachePool: null, transitions: null };
    }
    function oj(a, b, c) {
      var d = b.pendingProps, e = L.current, f = false, g = 0 !== (b.flags & 128), h;
      (h = g) || (h = null !== a && null === a.memoizedState ? false : 0 !== (e & 2));
      if (h) f = true, b.flags &= -129;
      else if (null === a || null !== a.memoizedState) e |= 1;
      G(L, e & 1);
      if (null === a) {
        Eg(b);
        a = b.memoizedState;
        if (null !== a && (a = a.dehydrated, null !== a)) return 0 === (b.mode & 1) ? b.lanes = 1 : "$!" === a.data ? b.lanes = 8 : b.lanes = 1073741824, null;
        g = d.children;
        a = d.fallback;
        return f ? (d = b.mode, f = b.child, g = { mode: "hidden", children: g }, 0 === (d & 1) && null !== f ? (f.childLanes = 0, f.pendingProps = g) : f = pj(g, d, 0, null), a = Tg(a, d, c, null), f.return = b, a.return = b, f.sibling = a, b.child = f, b.child.memoizedState = nj(c), b.memoizedState = mj, a) : qj(b, g);
      }
      e = a.memoizedState;
      if (null !== e && (h = e.dehydrated, null !== h)) return rj(a, b, g, d, h, e, c);
      if (f) {
        f = d.fallback;
        g = b.mode;
        e = a.child;
        h = e.sibling;
        var k = { mode: "hidden", children: d.children };
        0 === (g & 1) && b.child !== e ? (d = b.child, d.childLanes = 0, d.pendingProps = k, b.deletions = null) : (d = Pg(e, k), d.subtreeFlags = e.subtreeFlags & 14680064);
        null !== h ? f = Pg(h, f) : (f = Tg(f, g, c, null), f.flags |= 2);
        f.return = b;
        d.return = b;
        d.sibling = f;
        b.child = d;
        d = f;
        f = b.child;
        g = a.child.memoizedState;
        g = null === g ? nj(c) : { baseLanes: g.baseLanes | c, cachePool: null, transitions: g.transitions };
        f.memoizedState = g;
        f.childLanes = a.childLanes & ~c;
        b.memoizedState = mj;
        return d;
      }
      f = a.child;
      a = f.sibling;
      d = Pg(f, { mode: "visible", children: d.children });
      0 === (b.mode & 1) && (d.lanes = c);
      d.return = b;
      d.sibling = null;
      null !== a && (c = b.deletions, null === c ? (b.deletions = [a], b.flags |= 16) : c.push(a));
      b.child = d;
      b.memoizedState = null;
      return d;
    }
    function qj(a, b) {
      b = pj({ mode: "visible", children: b }, a.mode, 0, null);
      b.return = a;
      return a.child = b;
    }
    function sj(a, b, c, d) {
      null !== d && Jg(d);
      Ug(b, a.child, null, c);
      a = qj(b, b.pendingProps.children);
      a.flags |= 2;
      b.memoizedState = null;
      return a;
    }
    function rj(a, b, c, d, e, f, g) {
      if (c) {
        if (b.flags & 256) return b.flags &= -257, d = Ki(Error(p(422))), sj(a, b, g, d);
        if (null !== b.memoizedState) return b.child = a.child, b.flags |= 128, null;
        f = d.fallback;
        e = b.mode;
        d = pj({ mode: "visible", children: d.children }, e, 0, null);
        f = Tg(f, e, g, null);
        f.flags |= 2;
        d.return = b;
        f.return = b;
        d.sibling = f;
        b.child = d;
        0 !== (b.mode & 1) && Ug(b, a.child, null, g);
        b.child.memoizedState = nj(g);
        b.memoizedState = mj;
        return f;
      }
      if (0 === (b.mode & 1)) return sj(a, b, g, null);
      if ("$!" === e.data) {
        d = e.nextSibling && e.nextSibling.dataset;
        if (d) var h = d.dgst;
        d = h;
        f = Error(p(419));
        d = Ki(f, d, void 0);
        return sj(a, b, g, d);
      }
      h = 0 !== (g & a.childLanes);
      if (dh || h) {
        d = Q;
        if (null !== d) {
          switch (g & -g) {
            case 4:
              e = 2;
              break;
            case 16:
              e = 8;
              break;
            case 64:
            case 128:
            case 256:
            case 512:
            case 1024:
            case 2048:
            case 4096:
            case 8192:
            case 16384:
            case 32768:
            case 65536:
            case 131072:
            case 262144:
            case 524288:
            case 1048576:
            case 2097152:
            case 4194304:
            case 8388608:
            case 16777216:
            case 33554432:
            case 67108864:
              e = 32;
              break;
            case 536870912:
              e = 268435456;
              break;
            default:
              e = 0;
          }
          e = 0 !== (e & (d.suspendedLanes | g)) ? 0 : e;
          0 !== e && e !== f.retryLane && (f.retryLane = e, ih(a, e), gi(d, a, e, -1));
        }
        tj();
        d = Ki(Error(p(421)));
        return sj(a, b, g, d);
      }
      if ("$?" === e.data) return b.flags |= 128, b.child = a.child, b = uj.bind(null, a), e._reactRetry = b, null;
      a = f.treeContext;
      yg = Lf(e.nextSibling);
      xg = b;
      I = true;
      zg = null;
      null !== a && (og[pg++] = rg, og[pg++] = sg, og[pg++] = qg, rg = a.id, sg = a.overflow, qg = b);
      b = qj(b, d.children);
      b.flags |= 4096;
      return b;
    }
    function vj(a, b, c) {
      a.lanes |= b;
      var d = a.alternate;
      null !== d && (d.lanes |= b);
      bh(a.return, b, c);
    }
    function wj(a, b, c, d, e) {
      var f = a.memoizedState;
      null === f ? a.memoizedState = { isBackwards: b, rendering: null, renderingStartTime: 0, last: d, tail: c, tailMode: e } : (f.isBackwards = b, f.rendering = null, f.renderingStartTime = 0, f.last = d, f.tail = c, f.tailMode = e);
    }
    function xj(a, b, c) {
      var d = b.pendingProps, e = d.revealOrder, f = d.tail;
      Xi(a, b, d.children, c);
      d = L.current;
      if (0 !== (d & 2)) d = d & 1 | 2, b.flags |= 128;
      else {
        if (null !== a && 0 !== (a.flags & 128)) a: for (a = b.child; null !== a; ) {
          if (13 === a.tag) null !== a.memoizedState && vj(a, c, b);
          else if (19 === a.tag) vj(a, c, b);
          else if (null !== a.child) {
            a.child.return = a;
            a = a.child;
            continue;
          }
          if (a === b) break a;
          for (; null === a.sibling; ) {
            if (null === a.return || a.return === b) break a;
            a = a.return;
          }
          a.sibling.return = a.return;
          a = a.sibling;
        }
        d &= 1;
      }
      G(L, d);
      if (0 === (b.mode & 1)) b.memoizedState = null;
      else switch (e) {
        case "forwards":
          c = b.child;
          for (e = null; null !== c; ) a = c.alternate, null !== a && null === Ch(a) && (e = c), c = c.sibling;
          c = e;
          null === c ? (e = b.child, b.child = null) : (e = c.sibling, c.sibling = null);
          wj(b, false, e, c, f);
          break;
        case "backwards":
          c = null;
          e = b.child;
          for (b.child = null; null !== e; ) {
            a = e.alternate;
            if (null !== a && null === Ch(a)) {
              b.child = e;
              break;
            }
            a = e.sibling;
            e.sibling = c;
            c = e;
            e = a;
          }
          wj(b, true, c, null, f);
          break;
        case "together":
          wj(b, false, null, null, void 0);
          break;
        default:
          b.memoizedState = null;
      }
      return b.child;
    }
    function ij(a, b) {
      0 === (b.mode & 1) && null !== a && (a.alternate = null, b.alternate = null, b.flags |= 2);
    }
    function Zi(a, b, c) {
      null !== a && (b.dependencies = a.dependencies);
      rh |= b.lanes;
      if (0 === (c & b.childLanes)) return null;
      if (null !== a && b.child !== a.child) throw Error(p(153));
      if (null !== b.child) {
        a = b.child;
        c = Pg(a, a.pendingProps);
        b.child = c;
        for (c.return = b; null !== a.sibling; ) a = a.sibling, c = c.sibling = Pg(a, a.pendingProps), c.return = b;
        c.sibling = null;
      }
      return b.child;
    }
    function yj(a, b, c) {
      switch (b.tag) {
        case 3:
          kj(b);
          Ig();
          break;
        case 5:
          Ah(b);
          break;
        case 1:
          Zf(b.type) && cg(b);
          break;
        case 4:
          yh(b, b.stateNode.containerInfo);
          break;
        case 10:
          var d = b.type._context, e = b.memoizedProps.value;
          G(Wg, d._currentValue);
          d._currentValue = e;
          break;
        case 13:
          d = b.memoizedState;
          if (null !== d) {
            if (null !== d.dehydrated) return G(L, L.current & 1), b.flags |= 128, null;
            if (0 !== (c & b.child.childLanes)) return oj(a, b, c);
            G(L, L.current & 1);
            a = Zi(a, b, c);
            return null !== a ? a.sibling : null;
          }
          G(L, L.current & 1);
          break;
        case 19:
          d = 0 !== (c & b.childLanes);
          if (0 !== (a.flags & 128)) {
            if (d) return xj(a, b, c);
            b.flags |= 128;
          }
          e = b.memoizedState;
          null !== e && (e.rendering = null, e.tail = null, e.lastEffect = null);
          G(L, L.current);
          if (d) break;
          else return null;
        case 22:
        case 23:
          return b.lanes = 0, dj(a, b, c);
      }
      return Zi(a, b, c);
    }
    var zj, Aj, Bj, Cj;
    zj = function(a, b) {
      for (var c = b.child; null !== c; ) {
        if (5 === c.tag || 6 === c.tag) a.appendChild(c.stateNode);
        else if (4 !== c.tag && null !== c.child) {
          c.child.return = c;
          c = c.child;
          continue;
        }
        if (c === b) break;
        for (; null === c.sibling; ) {
          if (null === c.return || c.return === b) return;
          c = c.return;
        }
        c.sibling.return = c.return;
        c = c.sibling;
      }
    };
    Aj = function() {
    };
    Bj = function(a, b, c, d) {
      var e = a.memoizedProps;
      if (e !== d) {
        a = b.stateNode;
        xh(uh.current);
        var f = null;
        switch (c) {
          case "input":
            e = Ya(a, e);
            d = Ya(a, d);
            f = [];
            break;
          case "select":
            e = A({}, e, { value: void 0 });
            d = A({}, d, { value: void 0 });
            f = [];
            break;
          case "textarea":
            e = gb(a, e);
            d = gb(a, d);
            f = [];
            break;
          default:
            "function" !== typeof e.onClick && "function" === typeof d.onClick && (a.onclick = Bf);
        }
        ub(c, d);
        var g;
        c = null;
        for (l in e) if (!d.hasOwnProperty(l) && e.hasOwnProperty(l) && null != e[l]) if ("style" === l) {
          var h = e[l];
          for (g in h) h.hasOwnProperty(g) && (c || (c = {}), c[g] = "");
        } else "dangerouslySetInnerHTML" !== l && "children" !== l && "suppressContentEditableWarning" !== l && "suppressHydrationWarning" !== l && "autoFocus" !== l && (ea.hasOwnProperty(l) ? f || (f = []) : (f = f || []).push(l, null));
        for (l in d) {
          var k = d[l];
          h = null != e ? e[l] : void 0;
          if (d.hasOwnProperty(l) && k !== h && (null != k || null != h)) if ("style" === l) if (h) {
            for (g in h) !h.hasOwnProperty(g) || k && k.hasOwnProperty(g) || (c || (c = {}), c[g] = "");
            for (g in k) k.hasOwnProperty(g) && h[g] !== k[g] && (c || (c = {}), c[g] = k[g]);
          } else c || (f || (f = []), f.push(
            l,
            c
          )), c = k;
          else "dangerouslySetInnerHTML" === l ? (k = k ? k.__html : void 0, h = h ? h.__html : void 0, null != k && h !== k && (f = f || []).push(l, k)) : "children" === l ? "string" !== typeof k && "number" !== typeof k || (f = f || []).push(l, "" + k) : "suppressContentEditableWarning" !== l && "suppressHydrationWarning" !== l && (ea.hasOwnProperty(l) ? (null != k && "onScroll" === l && D("scroll", a), f || h === k || (f = [])) : (f = f || []).push(l, k));
        }
        c && (f = f || []).push("style", c);
        var l = f;
        if (b.updateQueue = l) b.flags |= 4;
      }
    };
    Cj = function(a, b, c, d) {
      c !== d && (b.flags |= 4);
    };
    function Dj(a, b) {
      if (!I) switch (a.tailMode) {
        case "hidden":
          b = a.tail;
          for (var c = null; null !== b; ) null !== b.alternate && (c = b), b = b.sibling;
          null === c ? a.tail = null : c.sibling = null;
          break;
        case "collapsed":
          c = a.tail;
          for (var d = null; null !== c; ) null !== c.alternate && (d = c), c = c.sibling;
          null === d ? b || null === a.tail ? a.tail = null : a.tail.sibling = null : d.sibling = null;
      }
    }
    function S(a) {
      var b = null !== a.alternate && a.alternate.child === a.child, c = 0, d = 0;
      if (b) for (var e = a.child; null !== e; ) c |= e.lanes | e.childLanes, d |= e.subtreeFlags & 14680064, d |= e.flags & 14680064, e.return = a, e = e.sibling;
      else for (e = a.child; null !== e; ) c |= e.lanes | e.childLanes, d |= e.subtreeFlags, d |= e.flags, e.return = a, e = e.sibling;
      a.subtreeFlags |= d;
      a.childLanes = c;
      return b;
    }
    function Ej(a, b, c) {
      var d = b.pendingProps;
      wg(b);
      switch (b.tag) {
        case 2:
        case 16:
        case 15:
        case 0:
        case 11:
        case 7:
        case 8:
        case 12:
        case 9:
        case 14:
          return S(b), null;
        case 1:
          return Zf(b.type) && $f(), S(b), null;
        case 3:
          d = b.stateNode;
          zh();
          E(Wf);
          E(H);
          Eh();
          d.pendingContext && (d.context = d.pendingContext, d.pendingContext = null);
          if (null === a || null === a.child) Gg(b) ? b.flags |= 4 : null === a || a.memoizedState.isDehydrated && 0 === (b.flags & 256) || (b.flags |= 1024, null !== zg && (Fj(zg), zg = null));
          Aj(a, b);
          S(b);
          return null;
        case 5:
          Bh(b);
          var e = xh(wh.current);
          c = b.type;
          if (null !== a && null != b.stateNode) Bj(a, b, c, d, e), a.ref !== b.ref && (b.flags |= 512, b.flags |= 2097152);
          else {
            if (!d) {
              if (null === b.stateNode) throw Error(p(166));
              S(b);
              return null;
            }
            a = xh(uh.current);
            if (Gg(b)) {
              d = b.stateNode;
              c = b.type;
              var f = b.memoizedProps;
              d[Of] = b;
              d[Pf] = f;
              a = 0 !== (b.mode & 1);
              switch (c) {
                case "dialog":
                  D("cancel", d);
                  D("close", d);
                  break;
                case "iframe":
                case "object":
                case "embed":
                  D("load", d);
                  break;
                case "video":
                case "audio":
                  for (e = 0; e < lf.length; e++) D(lf[e], d);
                  break;
                case "source":
                  D("error", d);
                  break;
                case "img":
                case "image":
                case "link":
                  D(
                    "error",
                    d
                  );
                  D("load", d);
                  break;
                case "details":
                  D("toggle", d);
                  break;
                case "input":
                  Za(d, f);
                  D("invalid", d);
                  break;
                case "select":
                  d._wrapperState = { wasMultiple: !!f.multiple };
                  D("invalid", d);
                  break;
                case "textarea":
                  hb(d, f), D("invalid", d);
              }
              ub(c, f);
              e = null;
              for (var g in f) if (f.hasOwnProperty(g)) {
                var h = f[g];
                "children" === g ? "string" === typeof h ? d.textContent !== h && (true !== f.suppressHydrationWarning && Af(d.textContent, h, a), e = ["children", h]) : "number" === typeof h && d.textContent !== "" + h && (true !== f.suppressHydrationWarning && Af(
                  d.textContent,
                  h,
                  a
                ), e = ["children", "" + h]) : ea.hasOwnProperty(g) && null != h && "onScroll" === g && D("scroll", d);
              }
              switch (c) {
                case "input":
                  Va(d);
                  db(d, f, true);
                  break;
                case "textarea":
                  Va(d);
                  jb(d);
                  break;
                case "select":
                case "option":
                  break;
                default:
                  "function" === typeof f.onClick && (d.onclick = Bf);
              }
              d = e;
              b.updateQueue = d;
              null !== d && (b.flags |= 4);
            } else {
              g = 9 === e.nodeType ? e : e.ownerDocument;
              "http://www.w3.org/1999/xhtml" === a && (a = kb(c));
              "http://www.w3.org/1999/xhtml" === a ? "script" === c ? (a = g.createElement("div"), a.innerHTML = "<script><\/script>", a = a.removeChild(a.firstChild)) : "string" === typeof d.is ? a = g.createElement(c, { is: d.is }) : (a = g.createElement(c), "select" === c && (g = a, d.multiple ? g.multiple = true : d.size && (g.size = d.size))) : a = g.createElementNS(a, c);
              a[Of] = b;
              a[Pf] = d;
              zj(a, b, false, false);
              b.stateNode = a;
              a: {
                g = vb(c, d);
                switch (c) {
                  case "dialog":
                    D("cancel", a);
                    D("close", a);
                    e = d;
                    break;
                  case "iframe":
                  case "object":
                  case "embed":
                    D("load", a);
                    e = d;
                    break;
                  case "video":
                  case "audio":
                    for (e = 0; e < lf.length; e++) D(lf[e], a);
                    e = d;
                    break;
                  case "source":
                    D("error", a);
                    e = d;
                    break;
                  case "img":
                  case "image":
                  case "link":
                    D(
                      "error",
                      a
                    );
                    D("load", a);
                    e = d;
                    break;
                  case "details":
                    D("toggle", a);
                    e = d;
                    break;
                  case "input":
                    Za(a, d);
                    e = Ya(a, d);
                    D("invalid", a);
                    break;
                  case "option":
                    e = d;
                    break;
                  case "select":
                    a._wrapperState = { wasMultiple: !!d.multiple };
                    e = A({}, d, { value: void 0 });
                    D("invalid", a);
                    break;
                  case "textarea":
                    hb(a, d);
                    e = gb(a, d);
                    D("invalid", a);
                    break;
                  default:
                    e = d;
                }
                ub(c, e);
                h = e;
                for (f in h) if (h.hasOwnProperty(f)) {
                  var k = h[f];
                  "style" === f ? sb(a, k) : "dangerouslySetInnerHTML" === f ? (k = k ? k.__html : void 0, null != k && nb(a, k)) : "children" === f ? "string" === typeof k ? ("textarea" !== c || "" !== k) && ob(a, k) : "number" === typeof k && ob(a, "" + k) : "suppressContentEditableWarning" !== f && "suppressHydrationWarning" !== f && "autoFocus" !== f && (ea.hasOwnProperty(f) ? null != k && "onScroll" === f && D("scroll", a) : null != k && ta(a, f, k, g));
                }
                switch (c) {
                  case "input":
                    Va(a);
                    db(a, d, false);
                    break;
                  case "textarea":
                    Va(a);
                    jb(a);
                    break;
                  case "option":
                    null != d.value && a.setAttribute("value", "" + Sa(d.value));
                    break;
                  case "select":
                    a.multiple = !!d.multiple;
                    f = d.value;
                    null != f ? fb(a, !!d.multiple, f, false) : null != d.defaultValue && fb(
                      a,
                      !!d.multiple,
                      d.defaultValue,
                      true
                    );
                    break;
                  default:
                    "function" === typeof e.onClick && (a.onclick = Bf);
                }
                switch (c) {
                  case "button":
                  case "input":
                  case "select":
                  case "textarea":
                    d = !!d.autoFocus;
                    break a;
                  case "img":
                    d = true;
                    break a;
                  default:
                    d = false;
                }
              }
              d && (b.flags |= 4);
            }
            null !== b.ref && (b.flags |= 512, b.flags |= 2097152);
          }
          S(b);
          return null;
        case 6:
          if (a && null != b.stateNode) Cj(a, b, a.memoizedProps, d);
          else {
            if ("string" !== typeof d && null === b.stateNode) throw Error(p(166));
            c = xh(wh.current);
            xh(uh.current);
            if (Gg(b)) {
              d = b.stateNode;
              c = b.memoizedProps;
              d[Of] = b;
              if (f = d.nodeValue !== c) {
                if (a = xg, null !== a) switch (a.tag) {
                  case 3:
                    Af(d.nodeValue, c, 0 !== (a.mode & 1));
                    break;
                  case 5:
                    true !== a.memoizedProps.suppressHydrationWarning && Af(d.nodeValue, c, 0 !== (a.mode & 1));
                }
              }
              f && (b.flags |= 4);
            } else d = (9 === c.nodeType ? c : c.ownerDocument).createTextNode(d), d[Of] = b, b.stateNode = d;
          }
          S(b);
          return null;
        case 13:
          E(L);
          d = b.memoizedState;
          if (null === a || null !== a.memoizedState && null !== a.memoizedState.dehydrated) {
            if (I && null !== yg && 0 !== (b.mode & 1) && 0 === (b.flags & 128)) Hg(), Ig(), b.flags |= 98560, f = false;
            else if (f = Gg(b), null !== d && null !== d.dehydrated) {
              if (null === a) {
                if (!f) throw Error(p(318));
                f = b.memoizedState;
                f = null !== f ? f.dehydrated : null;
                if (!f) throw Error(p(317));
                f[Of] = b;
              } else Ig(), 0 === (b.flags & 128) && (b.memoizedState = null), b.flags |= 4;
              S(b);
              f = false;
            } else null !== zg && (Fj(zg), zg = null), f = true;
            if (!f) return b.flags & 65536 ? b : null;
          }
          if (0 !== (b.flags & 128)) return b.lanes = c, b;
          d = null !== d;
          d !== (null !== a && null !== a.memoizedState) && d && (b.child.flags |= 8192, 0 !== (b.mode & 1) && (null === a || 0 !== (L.current & 1) ? 0 === T && (T = 3) : tj()));
          null !== b.updateQueue && (b.flags |= 4);
          S(b);
          return null;
        case 4:
          return zh(), Aj(a, b), null === a && sf(b.stateNode.containerInfo), S(b), null;
        case 10:
          return ah(b.type._context), S(b), null;
        case 17:
          return Zf(b.type) && $f(), S(b), null;
        case 19:
          E(L);
          f = b.memoizedState;
          if (null === f) return S(b), null;
          d = 0 !== (b.flags & 128);
          g = f.rendering;
          if (null === g) if (d) Dj(f, false);
          else {
            if (0 !== T || null !== a && 0 !== (a.flags & 128)) for (a = b.child; null !== a; ) {
              g = Ch(a);
              if (null !== g) {
                b.flags |= 128;
                Dj(f, false);
                d = g.updateQueue;
                null !== d && (b.updateQueue = d, b.flags |= 4);
                b.subtreeFlags = 0;
                d = c;
                for (c = b.child; null !== c; ) f = c, a = d, f.flags &= 14680066, g = f.alternate, null === g ? (f.childLanes = 0, f.lanes = a, f.child = null, f.subtreeFlags = 0, f.memoizedProps = null, f.memoizedState = null, f.updateQueue = null, f.dependencies = null, f.stateNode = null) : (f.childLanes = g.childLanes, f.lanes = g.lanes, f.child = g.child, f.subtreeFlags = 0, f.deletions = null, f.memoizedProps = g.memoizedProps, f.memoizedState = g.memoizedState, f.updateQueue = g.updateQueue, f.type = g.type, a = g.dependencies, f.dependencies = null === a ? null : { lanes: a.lanes, firstContext: a.firstContext }), c = c.sibling;
                G(L, L.current & 1 | 2);
                return b.child;
              }
              a = a.sibling;
            }
            null !== f.tail && B() > Gj && (b.flags |= 128, d = true, Dj(f, false), b.lanes = 4194304);
          }
          else {
            if (!d) if (a = Ch(g), null !== a) {
              if (b.flags |= 128, d = true, c = a.updateQueue, null !== c && (b.updateQueue = c, b.flags |= 4), Dj(f, true), null === f.tail && "hidden" === f.tailMode && !g.alternate && !I) return S(b), null;
            } else 2 * B() - f.renderingStartTime > Gj && 1073741824 !== c && (b.flags |= 128, d = true, Dj(f, false), b.lanes = 4194304);
            f.isBackwards ? (g.sibling = b.child, b.child = g) : (c = f.last, null !== c ? c.sibling = g : b.child = g, f.last = g);
          }
          if (null !== f.tail) return b = f.tail, f.rendering = b, f.tail = b.sibling, f.renderingStartTime = B(), b.sibling = null, c = L.current, G(L, d ? c & 1 | 2 : c & 1), b;
          S(b);
          return null;
        case 22:
        case 23:
          return Hj(), d = null !== b.memoizedState, null !== a && null !== a.memoizedState !== d && (b.flags |= 8192), d && 0 !== (b.mode & 1) ? 0 !== (fj & 1073741824) && (S(b), b.subtreeFlags & 6 && (b.flags |= 8192)) : S(b), null;
        case 24:
          return null;
        case 25:
          return null;
      }
      throw Error(p(156, b.tag));
    }
    function Ij(a, b) {
      wg(b);
      switch (b.tag) {
        case 1:
          return Zf(b.type) && $f(), a = b.flags, a & 65536 ? (b.flags = a & -65537 | 128, b) : null;
        case 3:
          return zh(), E(Wf), E(H), Eh(), a = b.flags, 0 !== (a & 65536) && 0 === (a & 128) ? (b.flags = a & -65537 | 128, b) : null;
        case 5:
          return Bh(b), null;
        case 13:
          E(L);
          a = b.memoizedState;
          if (null !== a && null !== a.dehydrated) {
            if (null === b.alternate) throw Error(p(340));
            Ig();
          }
          a = b.flags;
          return a & 65536 ? (b.flags = a & -65537 | 128, b) : null;
        case 19:
          return E(L), null;
        case 4:
          return zh(), null;
        case 10:
          return ah(b.type._context), null;
        case 22:
        case 23:
          return Hj(), null;
        case 24:
          return null;
        default:
          return null;
      }
    }
    var Jj = false, U = false, Kj = "function" === typeof WeakSet ? WeakSet : Set, V = null;
    function Lj(a, b) {
      var c = a.ref;
      if (null !== c) if ("function" === typeof c) try {
        c(null);
      } catch (d) {
        W(a, b, d);
      }
      else c.current = null;
    }
    function Mj(a, b, c) {
      try {
        c();
      } catch (d) {
        W(a, b, d);
      }
    }
    var Nj = false;
    function Oj(a, b) {
      Cf = dd;
      a = Me();
      if (Ne(a)) {
        if ("selectionStart" in a) var c = { start: a.selectionStart, end: a.selectionEnd };
        else a: {
          c = (c = a.ownerDocument) && c.defaultView || window;
          var d = c.getSelection && c.getSelection();
          if (d && 0 !== d.rangeCount) {
            c = d.anchorNode;
            var e = d.anchorOffset, f = d.focusNode;
            d = d.focusOffset;
            try {
              c.nodeType, f.nodeType;
            } catch (F) {
              c = null;
              break a;
            }
            var g = 0, h = -1, k = -1, l = 0, m = 0, q = a, r = null;
            b: for (; ; ) {
              for (var y; ; ) {
                q !== c || 0 !== e && 3 !== q.nodeType || (h = g + e);
                q !== f || 0 !== d && 3 !== q.nodeType || (k = g + d);
                3 === q.nodeType && (g += q.nodeValue.length);
                if (null === (y = q.firstChild)) break;
                r = q;
                q = y;
              }
              for (; ; ) {
                if (q === a) break b;
                r === c && ++l === e && (h = g);
                r === f && ++m === d && (k = g);
                if (null !== (y = q.nextSibling)) break;
                q = r;
                r = q.parentNode;
              }
              q = y;
            }
            c = -1 === h || -1 === k ? null : { start: h, end: k };
          } else c = null;
        }
        c = c || { start: 0, end: 0 };
      } else c = null;
      Df = { focusedElem: a, selectionRange: c };
      dd = false;
      for (V = b; null !== V; ) if (b = V, a = b.child, 0 !== (b.subtreeFlags & 1028) && null !== a) a.return = b, V = a;
      else for (; null !== V; ) {
        b = V;
        try {
          var n = b.alternate;
          if (0 !== (b.flags & 1024)) switch (b.tag) {
            case 0:
            case 11:
            case 15:
              break;
            case 1:
              if (null !== n) {
                var t = n.memoizedProps, J = n.memoizedState, x = b.stateNode, w = x.getSnapshotBeforeUpdate(b.elementType === b.type ? t : Ci(b.type, t), J);
                x.__reactInternalSnapshotBeforeUpdate = w;
              }
              break;
            case 3:
              var u = b.stateNode.containerInfo;
              1 === u.nodeType ? u.textContent = "" : 9 === u.nodeType && u.documentElement && u.removeChild(u.documentElement);
              break;
            case 5:
            case 6:
            case 4:
            case 17:
              break;
            default:
              throw Error(p(163));
          }
        } catch (F) {
          W(b, b.return, F);
        }
        a = b.sibling;
        if (null !== a) {
          a.return = b.return;
          V = a;
          break;
        }
        V = b.return;
      }
      n = Nj;
      Nj = false;
      return n;
    }
    function Pj(a, b, c) {
      var d = b.updateQueue;
      d = null !== d ? d.lastEffect : null;
      if (null !== d) {
        var e = d = d.next;
        do {
          if ((e.tag & a) === a) {
            var f = e.destroy;
            e.destroy = void 0;
            void 0 !== f && Mj(b, c, f);
          }
          e = e.next;
        } while (e !== d);
      }
    }
    function Qj(a, b) {
      b = b.updateQueue;
      b = null !== b ? b.lastEffect : null;
      if (null !== b) {
        var c = b = b.next;
        do {
          if ((c.tag & a) === a) {
            var d = c.create;
            c.destroy = d();
          }
          c = c.next;
        } while (c !== b);
      }
    }
    function Rj(a) {
      var b = a.ref;
      if (null !== b) {
        var c = a.stateNode;
        switch (a.tag) {
          case 5:
            a = c;
            break;
          default:
            a = c;
        }
        "function" === typeof b ? b(a) : b.current = a;
      }
    }
    function Sj(a) {
      var b = a.alternate;
      null !== b && (a.alternate = null, Sj(b));
      a.child = null;
      a.deletions = null;
      a.sibling = null;
      5 === a.tag && (b = a.stateNode, null !== b && (delete b[Of], delete b[Pf], delete b[of], delete b[Qf], delete b[Rf]));
      a.stateNode = null;
      a.return = null;
      a.dependencies = null;
      a.memoizedProps = null;
      a.memoizedState = null;
      a.pendingProps = null;
      a.stateNode = null;
      a.updateQueue = null;
    }
    function Tj(a) {
      return 5 === a.tag || 3 === a.tag || 4 === a.tag;
    }
    function Uj(a) {
      a: for (; ; ) {
        for (; null === a.sibling; ) {
          if (null === a.return || Tj(a.return)) return null;
          a = a.return;
        }
        a.sibling.return = a.return;
        for (a = a.sibling; 5 !== a.tag && 6 !== a.tag && 18 !== a.tag; ) {
          if (a.flags & 2) continue a;
          if (null === a.child || 4 === a.tag) continue a;
          else a.child.return = a, a = a.child;
        }
        if (!(a.flags & 2)) return a.stateNode;
      }
    }
    function Vj(a, b, c) {
      var d = a.tag;
      if (5 === d || 6 === d) a = a.stateNode, b ? 8 === c.nodeType ? c.parentNode.insertBefore(a, b) : c.insertBefore(a, b) : (8 === c.nodeType ? (b = c.parentNode, b.insertBefore(a, c)) : (b = c, b.appendChild(a)), c = c._reactRootContainer, null !== c && void 0 !== c || null !== b.onclick || (b.onclick = Bf));
      else if (4 !== d && (a = a.child, null !== a)) for (Vj(a, b, c), a = a.sibling; null !== a; ) Vj(a, b, c), a = a.sibling;
    }
    function Wj(a, b, c) {
      var d = a.tag;
      if (5 === d || 6 === d) a = a.stateNode, b ? c.insertBefore(a, b) : c.appendChild(a);
      else if (4 !== d && (a = a.child, null !== a)) for (Wj(a, b, c), a = a.sibling; null !== a; ) Wj(a, b, c), a = a.sibling;
    }
    var X = null, Xj = false;
    function Yj(a, b, c) {
      for (c = c.child; null !== c; ) Zj(a, b, c), c = c.sibling;
    }
    function Zj(a, b, c) {
      if (lc && "function" === typeof lc.onCommitFiberUnmount) try {
        lc.onCommitFiberUnmount(kc, c);
      } catch (h) {
      }
      switch (c.tag) {
        case 5:
          U || Lj(c, b);
        case 6:
          var d = X, e = Xj;
          X = null;
          Yj(a, b, c);
          X = d;
          Xj = e;
          null !== X && (Xj ? (a = X, c = c.stateNode, 8 === a.nodeType ? a.parentNode.removeChild(c) : a.removeChild(c)) : X.removeChild(c.stateNode));
          break;
        case 18:
          null !== X && (Xj ? (a = X, c = c.stateNode, 8 === a.nodeType ? Kf(a.parentNode, c) : 1 === a.nodeType && Kf(a, c), bd(a)) : Kf(X, c.stateNode));
          break;
        case 4:
          d = X;
          e = Xj;
          X = c.stateNode.containerInfo;
          Xj = true;
          Yj(a, b, c);
          X = d;
          Xj = e;
          break;
        case 0:
        case 11:
        case 14:
        case 15:
          if (!U && (d = c.updateQueue, null !== d && (d = d.lastEffect, null !== d))) {
            e = d = d.next;
            do {
              var f = e, g = f.destroy;
              f = f.tag;
              void 0 !== g && (0 !== (f & 2) ? Mj(c, b, g) : 0 !== (f & 4) && Mj(c, b, g));
              e = e.next;
            } while (e !== d);
          }
          Yj(a, b, c);
          break;
        case 1:
          if (!U && (Lj(c, b), d = c.stateNode, "function" === typeof d.componentWillUnmount)) try {
            d.props = c.memoizedProps, d.state = c.memoizedState, d.componentWillUnmount();
          } catch (h) {
            W(c, b, h);
          }
          Yj(a, b, c);
          break;
        case 21:
          Yj(a, b, c);
          break;
        case 22:
          c.mode & 1 ? (U = (d = U) || null !== c.memoizedState, Yj(a, b, c), U = d) : Yj(a, b, c);
          break;
        default:
          Yj(a, b, c);
      }
    }
    function ak(a) {
      var b = a.updateQueue;
      if (null !== b) {
        a.updateQueue = null;
        var c = a.stateNode;
        null === c && (c = a.stateNode = new Kj());
        b.forEach(function(b2) {
          var d = bk.bind(null, a, b2);
          c.has(b2) || (c.add(b2), b2.then(d, d));
        });
      }
    }
    function ck(a, b) {
      var c = b.deletions;
      if (null !== c) for (var d = 0; d < c.length; d++) {
        var e = c[d];
        try {
          var f = a, g = b, h = g;
          a: for (; null !== h; ) {
            switch (h.tag) {
              case 5:
                X = h.stateNode;
                Xj = false;
                break a;
              case 3:
                X = h.stateNode.containerInfo;
                Xj = true;
                break a;
              case 4:
                X = h.stateNode.containerInfo;
                Xj = true;
                break a;
            }
            h = h.return;
          }
          if (null === X) throw Error(p(160));
          Zj(f, g, e);
          X = null;
          Xj = false;
          var k = e.alternate;
          null !== k && (k.return = null);
          e.return = null;
        } catch (l) {
          W(e, b, l);
        }
      }
      if (b.subtreeFlags & 12854) for (b = b.child; null !== b; ) dk(b, a), b = b.sibling;
    }
    function dk(a, b) {
      var c = a.alternate, d = a.flags;
      switch (a.tag) {
        case 0:
        case 11:
        case 14:
        case 15:
          ck(b, a);
          ek(a);
          if (d & 4) {
            try {
              Pj(3, a, a.return), Qj(3, a);
            } catch (t) {
              W(a, a.return, t);
            }
            try {
              Pj(5, a, a.return);
            } catch (t) {
              W(a, a.return, t);
            }
          }
          break;
        case 1:
          ck(b, a);
          ek(a);
          d & 512 && null !== c && Lj(c, c.return);
          break;
        case 5:
          ck(b, a);
          ek(a);
          d & 512 && null !== c && Lj(c, c.return);
          if (a.flags & 32) {
            var e = a.stateNode;
            try {
              ob(e, "");
            } catch (t) {
              W(a, a.return, t);
            }
          }
          if (d & 4 && (e = a.stateNode, null != e)) {
            var f = a.memoizedProps, g = null !== c ? c.memoizedProps : f, h = a.type, k = a.updateQueue;
            a.updateQueue = null;
            if (null !== k) try {
              "input" === h && "radio" === f.type && null != f.name && ab(e, f);
              vb(h, g);
              var l = vb(h, f);
              for (g = 0; g < k.length; g += 2) {
                var m = k[g], q = k[g + 1];
                "style" === m ? sb(e, q) : "dangerouslySetInnerHTML" === m ? nb(e, q) : "children" === m ? ob(e, q) : ta(e, m, q, l);
              }
              switch (h) {
                case "input":
                  bb(e, f);
                  break;
                case "textarea":
                  ib(e, f);
                  break;
                case "select":
                  var r = e._wrapperState.wasMultiple;
                  e._wrapperState.wasMultiple = !!f.multiple;
                  var y = f.value;
                  null != y ? fb(e, !!f.multiple, y, false) : r !== !!f.multiple && (null != f.defaultValue ? fb(
                    e,
                    !!f.multiple,
                    f.defaultValue,
                    true
                  ) : fb(e, !!f.multiple, f.multiple ? [] : "", false));
              }
              e[Pf] = f;
            } catch (t) {
              W(a, a.return, t);
            }
          }
          break;
        case 6:
          ck(b, a);
          ek(a);
          if (d & 4) {
            if (null === a.stateNode) throw Error(p(162));
            e = a.stateNode;
            f = a.memoizedProps;
            try {
              e.nodeValue = f;
            } catch (t) {
              W(a, a.return, t);
            }
          }
          break;
        case 3:
          ck(b, a);
          ek(a);
          if (d & 4 && null !== c && c.memoizedState.isDehydrated) try {
            bd(b.containerInfo);
          } catch (t) {
            W(a, a.return, t);
          }
          break;
        case 4:
          ck(b, a);
          ek(a);
          break;
        case 13:
          ck(b, a);
          ek(a);
          e = a.child;
          e.flags & 8192 && (f = null !== e.memoizedState, e.stateNode.isHidden = f, !f || null !== e.alternate && null !== e.alternate.memoizedState || (fk = B()));
          d & 4 && ak(a);
          break;
        case 22:
          m = null !== c && null !== c.memoizedState;
          a.mode & 1 ? (U = (l = U) || m, ck(b, a), U = l) : ck(b, a);
          ek(a);
          if (d & 8192) {
            l = null !== a.memoizedState;
            if ((a.stateNode.isHidden = l) && !m && 0 !== (a.mode & 1)) for (V = a, m = a.child; null !== m; ) {
              for (q = V = m; null !== V; ) {
                r = V;
                y = r.child;
                switch (r.tag) {
                  case 0:
                  case 11:
                  case 14:
                  case 15:
                    Pj(4, r, r.return);
                    break;
                  case 1:
                    Lj(r, r.return);
                    var n = r.stateNode;
                    if ("function" === typeof n.componentWillUnmount) {
                      d = r;
                      c = r.return;
                      try {
                        b = d, n.props = b.memoizedProps, n.state = b.memoizedState, n.componentWillUnmount();
                      } catch (t) {
                        W(d, c, t);
                      }
                    }
                    break;
                  case 5:
                    Lj(r, r.return);
                    break;
                  case 22:
                    if (null !== r.memoizedState) {
                      gk(q);
                      continue;
                    }
                }
                null !== y ? (y.return = r, V = y) : gk(q);
              }
              m = m.sibling;
            }
            a: for (m = null, q = a; ; ) {
              if (5 === q.tag) {
                if (null === m) {
                  m = q;
                  try {
                    e = q.stateNode, l ? (f = e.style, "function" === typeof f.setProperty ? f.setProperty("display", "none", "important") : f.display = "none") : (h = q.stateNode, k = q.memoizedProps.style, g = void 0 !== k && null !== k && k.hasOwnProperty("display") ? k.display : null, h.style.display = rb("display", g));
                  } catch (t) {
                    W(a, a.return, t);
                  }
                }
              } else if (6 === q.tag) {
                if (null === m) try {
                  q.stateNode.nodeValue = l ? "" : q.memoizedProps;
                } catch (t) {
                  W(a, a.return, t);
                }
              } else if ((22 !== q.tag && 23 !== q.tag || null === q.memoizedState || q === a) && null !== q.child) {
                q.child.return = q;
                q = q.child;
                continue;
              }
              if (q === a) break a;
              for (; null === q.sibling; ) {
                if (null === q.return || q.return === a) break a;
                m === q && (m = null);
                q = q.return;
              }
              m === q && (m = null);
              q.sibling.return = q.return;
              q = q.sibling;
            }
          }
          break;
        case 19:
          ck(b, a);
          ek(a);
          d & 4 && ak(a);
          break;
        case 21:
          break;
        default:
          ck(
            b,
            a
          ), ek(a);
      }
    }
    function ek(a) {
      var b = a.flags;
      if (b & 2) {
        try {
          a: {
            for (var c = a.return; null !== c; ) {
              if (Tj(c)) {
                var d = c;
                break a;
              }
              c = c.return;
            }
            throw Error(p(160));
          }
          switch (d.tag) {
            case 5:
              var e = d.stateNode;
              d.flags & 32 && (ob(e, ""), d.flags &= -33);
              var f = Uj(a);
              Wj(a, f, e);
              break;
            case 3:
            case 4:
              var g = d.stateNode.containerInfo, h = Uj(a);
              Vj(a, h, g);
              break;
            default:
              throw Error(p(161));
          }
        } catch (k) {
          W(a, a.return, k);
        }
        a.flags &= -3;
      }
      b & 4096 && (a.flags &= -4097);
    }
    function hk(a, b, c) {
      V = a;
      ik(a);
    }
    function ik(a, b, c) {
      for (var d = 0 !== (a.mode & 1); null !== V; ) {
        var e = V, f = e.child;
        if (22 === e.tag && d) {
          var g = null !== e.memoizedState || Jj;
          if (!g) {
            var h = e.alternate, k = null !== h && null !== h.memoizedState || U;
            h = Jj;
            var l = U;
            Jj = g;
            if ((U = k) && !l) for (V = e; null !== V; ) g = V, k = g.child, 22 === g.tag && null !== g.memoizedState ? jk(e) : null !== k ? (k.return = g, V = k) : jk(e);
            for (; null !== f; ) V = f, ik(f), f = f.sibling;
            V = e;
            Jj = h;
            U = l;
          }
          kk(a);
        } else 0 !== (e.subtreeFlags & 8772) && null !== f ? (f.return = e, V = f) : kk(a);
      }
    }
    function kk(a) {
      for (; null !== V; ) {
        var b = V;
        if (0 !== (b.flags & 8772)) {
          var c = b.alternate;
          try {
            if (0 !== (b.flags & 8772)) switch (b.tag) {
              case 0:
              case 11:
              case 15:
                U || Qj(5, b);
                break;
              case 1:
                var d = b.stateNode;
                if (b.flags & 4 && !U) if (null === c) d.componentDidMount();
                else {
                  var e = b.elementType === b.type ? c.memoizedProps : Ci(b.type, c.memoizedProps);
                  d.componentDidUpdate(e, c.memoizedState, d.__reactInternalSnapshotBeforeUpdate);
                }
                var f = b.updateQueue;
                null !== f && sh(b, f, d);
                break;
              case 3:
                var g = b.updateQueue;
                if (null !== g) {
                  c = null;
                  if (null !== b.child) switch (b.child.tag) {
                    case 5:
                      c = b.child.stateNode;
                      break;
                    case 1:
                      c = b.child.stateNode;
                  }
                  sh(b, g, c);
                }
                break;
              case 5:
                var h = b.stateNode;
                if (null === c && b.flags & 4) {
                  c = h;
                  var k = b.memoizedProps;
                  switch (b.type) {
                    case "button":
                    case "input":
                    case "select":
                    case "textarea":
                      k.autoFocus && c.focus();
                      break;
                    case "img":
                      k.src && (c.src = k.src);
                  }
                }
                break;
              case 6:
                break;
              case 4:
                break;
              case 12:
                break;
              case 13:
                if (null === b.memoizedState) {
                  var l = b.alternate;
                  if (null !== l) {
                    var m = l.memoizedState;
                    if (null !== m) {
                      var q = m.dehydrated;
                      null !== q && bd(q);
                    }
                  }
                }
                break;
              case 19:
              case 17:
              case 21:
              case 22:
              case 23:
              case 25:
                break;
              default:
                throw Error(p(163));
            }
            U || b.flags & 512 && Rj(b);
          } catch (r) {
            W(b, b.return, r);
          }
        }
        if (b === a) {
          V = null;
          break;
        }
        c = b.sibling;
        if (null !== c) {
          c.return = b.return;
          V = c;
          break;
        }
        V = b.return;
      }
    }
    function gk(a) {
      for (; null !== V; ) {
        var b = V;
        if (b === a) {
          V = null;
          break;
        }
        var c = b.sibling;
        if (null !== c) {
          c.return = b.return;
          V = c;
          break;
        }
        V = b.return;
      }
    }
    function jk(a) {
      for (; null !== V; ) {
        var b = V;
        try {
          switch (b.tag) {
            case 0:
            case 11:
            case 15:
              var c = b.return;
              try {
                Qj(4, b);
              } catch (k) {
                W(b, c, k);
              }
              break;
            case 1:
              var d = b.stateNode;
              if ("function" === typeof d.componentDidMount) {
                var e = b.return;
                try {
                  d.componentDidMount();
                } catch (k) {
                  W(b, e, k);
                }
              }
              var f = b.return;
              try {
                Rj(b);
              } catch (k) {
                W(b, f, k);
              }
              break;
            case 5:
              var g = b.return;
              try {
                Rj(b);
              } catch (k) {
                W(b, g, k);
              }
          }
        } catch (k) {
          W(b, b.return, k);
        }
        if (b === a) {
          V = null;
          break;
        }
        var h = b.sibling;
        if (null !== h) {
          h.return = b.return;
          V = h;
          break;
        }
        V = b.return;
      }
    }
    var lk = Math.ceil, mk = ua.ReactCurrentDispatcher, nk = ua.ReactCurrentOwner, ok = ua.ReactCurrentBatchConfig, K = 0, Q = null, Y = null, Z = 0, fj = 0, ej = Uf(0), T = 0, pk = null, rh = 0, qk = 0, rk = 0, sk = null, tk = null, fk = 0, Gj = Infinity, uk = null, Oi = false, Pi = null, Ri = null, vk = false, wk = null, xk = 0, yk = 0, zk = null, Ak = -1, Bk = 0;
    function R() {
      return 0 !== (K & 6) ? B() : -1 !== Ak ? Ak : Ak = B();
    }
    function yi(a) {
      if (0 === (a.mode & 1)) return 1;
      if (0 !== (K & 2) && 0 !== Z) return Z & -Z;
      if (null !== Kg.transition) return 0 === Bk && (Bk = yc()), Bk;
      a = C;
      if (0 !== a) return a;
      a = window.event;
      a = void 0 === a ? 16 : jd(a.type);
      return a;
    }
    function gi(a, b, c, d) {
      if (50 < yk) throw yk = 0, zk = null, Error(p(185));
      Ac(a, c, d);
      if (0 === (K & 2) || a !== Q) a === Q && (0 === (K & 2) && (qk |= c), 4 === T && Ck(a, Z)), Dk(a, d), 1 === c && 0 === K && 0 === (b.mode & 1) && (Gj = B() + 500, fg && jg());
    }
    function Dk(a, b) {
      var c = a.callbackNode;
      wc(a, b);
      var d = uc(a, a === Q ? Z : 0);
      if (0 === d) null !== c && bc(c), a.callbackNode = null, a.callbackPriority = 0;
      else if (b = d & -d, a.callbackPriority !== b) {
        null != c && bc(c);
        if (1 === b) 0 === a.tag ? ig(Ek.bind(null, a)) : hg(Ek.bind(null, a)), Jf(function() {
          0 === (K & 6) && jg();
        }), c = null;
        else {
          switch (Dc(d)) {
            case 1:
              c = fc;
              break;
            case 4:
              c = gc;
              break;
            case 16:
              c = hc;
              break;
            case 536870912:
              c = jc;
              break;
            default:
              c = hc;
          }
          c = Fk(c, Gk.bind(null, a));
        }
        a.callbackPriority = b;
        a.callbackNode = c;
      }
    }
    function Gk(a, b) {
      Ak = -1;
      Bk = 0;
      if (0 !== (K & 6)) throw Error(p(327));
      var c = a.callbackNode;
      if (Hk() && a.callbackNode !== c) return null;
      var d = uc(a, a === Q ? Z : 0);
      if (0 === d) return null;
      if (0 !== (d & 30) || 0 !== (d & a.expiredLanes) || b) b = Ik(a, d);
      else {
        b = d;
        var e = K;
        K |= 2;
        var f = Jk();
        if (Q !== a || Z !== b) uk = null, Gj = B() + 500, Kk(a, b);
        do
          try {
            Lk();
            break;
          } catch (h) {
            Mk(a, h);
          }
        while (1);
        $g();
        mk.current = f;
        K = e;
        null !== Y ? b = 0 : (Q = null, Z = 0, b = T);
      }
      if (0 !== b) {
        2 === b && (e = xc(a), 0 !== e && (d = e, b = Nk(a, e)));
        if (1 === b) throw c = pk, Kk(a, 0), Ck(a, d), Dk(a, B()), c;
        if (6 === b) Ck(a, d);
        else {
          e = a.current.alternate;
          if (0 === (d & 30) && !Ok(e) && (b = Ik(a, d), 2 === b && (f = xc(a), 0 !== f && (d = f, b = Nk(a, f))), 1 === b)) throw c = pk, Kk(a, 0), Ck(a, d), Dk(a, B()), c;
          a.finishedWork = e;
          a.finishedLanes = d;
          switch (b) {
            case 0:
            case 1:
              throw Error(p(345));
            case 2:
              Pk(a, tk, uk);
              break;
            case 3:
              Ck(a, d);
              if ((d & 130023424) === d && (b = fk + 500 - B(), 10 < b)) {
                if (0 !== uc(a, 0)) break;
                e = a.suspendedLanes;
                if ((e & d) !== d) {
                  R();
                  a.pingedLanes |= a.suspendedLanes & e;
                  break;
                }
                a.timeoutHandle = Ff(Pk.bind(null, a, tk, uk), b);
                break;
              }
              Pk(a, tk, uk);
              break;
            case 4:
              Ck(a, d);
              if ((d & 4194240) === d) break;
              b = a.eventTimes;
              for (e = -1; 0 < d; ) {
                var g = 31 - oc(d);
                f = 1 << g;
                g = b[g];
                g > e && (e = g);
                d &= ~f;
              }
              d = e;
              d = B() - d;
              d = (120 > d ? 120 : 480 > d ? 480 : 1080 > d ? 1080 : 1920 > d ? 1920 : 3e3 > d ? 3e3 : 4320 > d ? 4320 : 1960 * lk(d / 1960)) - d;
              if (10 < d) {
                a.timeoutHandle = Ff(Pk.bind(null, a, tk, uk), d);
                break;
              }
              Pk(a, tk, uk);
              break;
            case 5:
              Pk(a, tk, uk);
              break;
            default:
              throw Error(p(329));
          }
        }
      }
      Dk(a, B());
      return a.callbackNode === c ? Gk.bind(null, a) : null;
    }
    function Nk(a, b) {
      var c = sk;
      a.current.memoizedState.isDehydrated && (Kk(a, b).flags |= 256);
      a = Ik(a, b);
      2 !== a && (b = tk, tk = c, null !== b && Fj(b));
      return a;
    }
    function Fj(a) {
      null === tk ? tk = a : tk.push.apply(tk, a);
    }
    function Ok(a) {
      for (var b = a; ; ) {
        if (b.flags & 16384) {
          var c = b.updateQueue;
          if (null !== c && (c = c.stores, null !== c)) for (var d = 0; d < c.length; d++) {
            var e = c[d], f = e.getSnapshot;
            e = e.value;
            try {
              if (!He(f(), e)) return false;
            } catch (g) {
              return false;
            }
          }
        }
        c = b.child;
        if (b.subtreeFlags & 16384 && null !== c) c.return = b, b = c;
        else {
          if (b === a) break;
          for (; null === b.sibling; ) {
            if (null === b.return || b.return === a) return true;
            b = b.return;
          }
          b.sibling.return = b.return;
          b = b.sibling;
        }
      }
      return true;
    }
    function Ck(a, b) {
      b &= ~rk;
      b &= ~qk;
      a.suspendedLanes |= b;
      a.pingedLanes &= ~b;
      for (a = a.expirationTimes; 0 < b; ) {
        var c = 31 - oc(b), d = 1 << c;
        a[c] = -1;
        b &= ~d;
      }
    }
    function Ek(a) {
      if (0 !== (K & 6)) throw Error(p(327));
      Hk();
      var b = uc(a, 0);
      if (0 === (b & 1)) return Dk(a, B()), null;
      var c = Ik(a, b);
      if (0 !== a.tag && 2 === c) {
        var d = xc(a);
        0 !== d && (b = d, c = Nk(a, d));
      }
      if (1 === c) throw c = pk, Kk(a, 0), Ck(a, b), Dk(a, B()), c;
      if (6 === c) throw Error(p(345));
      a.finishedWork = a.current.alternate;
      a.finishedLanes = b;
      Pk(a, tk, uk);
      Dk(a, B());
      return null;
    }
    function Qk(a, b) {
      var c = K;
      K |= 1;
      try {
        return a(b);
      } finally {
        K = c, 0 === K && (Gj = B() + 500, fg && jg());
      }
    }
    function Rk(a) {
      null !== wk && 0 === wk.tag && 0 === (K & 6) && Hk();
      var b = K;
      K |= 1;
      var c = ok.transition, d = C;
      try {
        if (ok.transition = null, C = 1, a) return a();
      } finally {
        C = d, ok.transition = c, K = b, 0 === (K & 6) && jg();
      }
    }
    function Hj() {
      fj = ej.current;
      E(ej);
    }
    function Kk(a, b) {
      a.finishedWork = null;
      a.finishedLanes = 0;
      var c = a.timeoutHandle;
      -1 !== c && (a.timeoutHandle = -1, Gf(c));
      if (null !== Y) for (c = Y.return; null !== c; ) {
        var d = c;
        wg(d);
        switch (d.tag) {
          case 1:
            d = d.type.childContextTypes;
            null !== d && void 0 !== d && $f();
            break;
          case 3:
            zh();
            E(Wf);
            E(H);
            Eh();
            break;
          case 5:
            Bh(d);
            break;
          case 4:
            zh();
            break;
          case 13:
            E(L);
            break;
          case 19:
            E(L);
            break;
          case 10:
            ah(d.type._context);
            break;
          case 22:
          case 23:
            Hj();
        }
        c = c.return;
      }
      Q = a;
      Y = a = Pg(a.current, null);
      Z = fj = b;
      T = 0;
      pk = null;
      rk = qk = rh = 0;
      tk = sk = null;
      if (null !== fh) {
        for (b = 0; b < fh.length; b++) if (c = fh[b], d = c.interleaved, null !== d) {
          c.interleaved = null;
          var e = d.next, f = c.pending;
          if (null !== f) {
            var g = f.next;
            f.next = e;
            d.next = g;
          }
          c.pending = d;
        }
        fh = null;
      }
      return a;
    }
    function Mk(a, b) {
      do {
        var c = Y;
        try {
          $g();
          Fh.current = Rh;
          if (Ih) {
            for (var d = M.memoizedState; null !== d; ) {
              var e = d.queue;
              null !== e && (e.pending = null);
              d = d.next;
            }
            Ih = false;
          }
          Hh = 0;
          O = N = M = null;
          Jh = false;
          Kh = 0;
          nk.current = null;
          if (null === c || null === c.return) {
            T = 1;
            pk = b;
            Y = null;
            break;
          }
          a: {
            var f = a, g = c.return, h = c, k = b;
            b = Z;
            h.flags |= 32768;
            if (null !== k && "object" === typeof k && "function" === typeof k.then) {
              var l = k, m = h, q = m.tag;
              if (0 === (m.mode & 1) && (0 === q || 11 === q || 15 === q)) {
                var r = m.alternate;
                r ? (m.updateQueue = r.updateQueue, m.memoizedState = r.memoizedState, m.lanes = r.lanes) : (m.updateQueue = null, m.memoizedState = null);
              }
              var y = Ui(g);
              if (null !== y) {
                y.flags &= -257;
                Vi(y, g, h, f, b);
                y.mode & 1 && Si(f, l, b);
                b = y;
                k = l;
                var n = b.updateQueue;
                if (null === n) {
                  var t = /* @__PURE__ */ new Set();
                  t.add(k);
                  b.updateQueue = t;
                } else n.add(k);
                break a;
              } else {
                if (0 === (b & 1)) {
                  Si(f, l, b);
                  tj();
                  break a;
                }
                k = Error(p(426));
              }
            } else if (I && h.mode & 1) {
              var J = Ui(g);
              if (null !== J) {
                0 === (J.flags & 65536) && (J.flags |= 256);
                Vi(J, g, h, f, b);
                Jg(Ji(k, h));
                break a;
              }
            }
            f = k = Ji(k, h);
            4 !== T && (T = 2);
            null === sk ? sk = [f] : sk.push(f);
            f = g;
            do {
              switch (f.tag) {
                case 3:
                  f.flags |= 65536;
                  b &= -b;
                  f.lanes |= b;
                  var x = Ni(f, k, b);
                  ph(f, x);
                  break a;
                case 1:
                  h = k;
                  var w = f.type, u = f.stateNode;
                  if (0 === (f.flags & 128) && ("function" === typeof w.getDerivedStateFromError || null !== u && "function" === typeof u.componentDidCatch && (null === Ri || !Ri.has(u)))) {
                    f.flags |= 65536;
                    b &= -b;
                    f.lanes |= b;
                    var F = Qi(f, h, b);
                    ph(f, F);
                    break a;
                  }
              }
              f = f.return;
            } while (null !== f);
          }
          Sk(c);
        } catch (na) {
          b = na;
          Y === c && null !== c && (Y = c = c.return);
          continue;
        }
        break;
      } while (1);
    }
    function Jk() {
      var a = mk.current;
      mk.current = Rh;
      return null === a ? Rh : a;
    }
    function tj() {
      if (0 === T || 3 === T || 2 === T) T = 4;
      null === Q || 0 === (rh & 268435455) && 0 === (qk & 268435455) || Ck(Q, Z);
    }
    function Ik(a, b) {
      var c = K;
      K |= 2;
      var d = Jk();
      if (Q !== a || Z !== b) uk = null, Kk(a, b);
      do
        try {
          Tk();
          break;
        } catch (e) {
          Mk(a, e);
        }
      while (1);
      $g();
      K = c;
      mk.current = d;
      if (null !== Y) throw Error(p(261));
      Q = null;
      Z = 0;
      return T;
    }
    function Tk() {
      for (; null !== Y; ) Uk(Y);
    }
    function Lk() {
      for (; null !== Y && !cc(); ) Uk(Y);
    }
    function Uk(a) {
      var b = Vk(a.alternate, a, fj);
      a.memoizedProps = a.pendingProps;
      null === b ? Sk(a) : Y = b;
      nk.current = null;
    }
    function Sk(a) {
      var b = a;
      do {
        var c = b.alternate;
        a = b.return;
        if (0 === (b.flags & 32768)) {
          if (c = Ej(c, b, fj), null !== c) {
            Y = c;
            return;
          }
        } else {
          c = Ij(c, b);
          if (null !== c) {
            c.flags &= 32767;
            Y = c;
            return;
          }
          if (null !== a) a.flags |= 32768, a.subtreeFlags = 0, a.deletions = null;
          else {
            T = 6;
            Y = null;
            return;
          }
        }
        b = b.sibling;
        if (null !== b) {
          Y = b;
          return;
        }
        Y = b = a;
      } while (null !== b);
      0 === T && (T = 5);
    }
    function Pk(a, b, c) {
      var d = C, e = ok.transition;
      try {
        ok.transition = null, C = 1, Wk(a, b, c, d);
      } finally {
        ok.transition = e, C = d;
      }
      return null;
    }
    function Wk(a, b, c, d) {
      do
        Hk();
      while (null !== wk);
      if (0 !== (K & 6)) throw Error(p(327));
      c = a.finishedWork;
      var e = a.finishedLanes;
      if (null === c) return null;
      a.finishedWork = null;
      a.finishedLanes = 0;
      if (c === a.current) throw Error(p(177));
      a.callbackNode = null;
      a.callbackPriority = 0;
      var f = c.lanes | c.childLanes;
      Bc(a, f);
      a === Q && (Y = Q = null, Z = 0);
      0 === (c.subtreeFlags & 2064) && 0 === (c.flags & 2064) || vk || (vk = true, Fk(hc, function() {
        Hk();
        return null;
      }));
      f = 0 !== (c.flags & 15990);
      if (0 !== (c.subtreeFlags & 15990) || f) {
        f = ok.transition;
        ok.transition = null;
        var g = C;
        C = 1;
        var h = K;
        K |= 4;
        nk.current = null;
        Oj(a, c);
        dk(c, a);
        Oe(Df);
        dd = !!Cf;
        Df = Cf = null;
        a.current = c;
        hk(c);
        dc();
        K = h;
        C = g;
        ok.transition = f;
      } else a.current = c;
      vk && (vk = false, wk = a, xk = e);
      f = a.pendingLanes;
      0 === f && (Ri = null);
      mc(c.stateNode);
      Dk(a, B());
      if (null !== b) for (d = a.onRecoverableError, c = 0; c < b.length; c++) e = b[c], d(e.value, { componentStack: e.stack, digest: e.digest });
      if (Oi) throw Oi = false, a = Pi, Pi = null, a;
      0 !== (xk & 1) && 0 !== a.tag && Hk();
      f = a.pendingLanes;
      0 !== (f & 1) ? a === zk ? yk++ : (yk = 0, zk = a) : yk = 0;
      jg();
      return null;
    }
    function Hk() {
      if (null !== wk) {
        var a = Dc(xk), b = ok.transition, c = C;
        try {
          ok.transition = null;
          C = 16 > a ? 16 : a;
          if (null === wk) var d = false;
          else {
            a = wk;
            wk = null;
            xk = 0;
            if (0 !== (K & 6)) throw Error(p(331));
            var e = K;
            K |= 4;
            for (V = a.current; null !== V; ) {
              var f = V, g = f.child;
              if (0 !== (V.flags & 16)) {
                var h = f.deletions;
                if (null !== h) {
                  for (var k = 0; k < h.length; k++) {
                    var l = h[k];
                    for (V = l; null !== V; ) {
                      var m = V;
                      switch (m.tag) {
                        case 0:
                        case 11:
                        case 15:
                          Pj(8, m, f);
                      }
                      var q = m.child;
                      if (null !== q) q.return = m, V = q;
                      else for (; null !== V; ) {
                        m = V;
                        var r = m.sibling, y = m.return;
                        Sj(m);
                        if (m === l) {
                          V = null;
                          break;
                        }
                        if (null !== r) {
                          r.return = y;
                          V = r;
                          break;
                        }
                        V = y;
                      }
                    }
                  }
                  var n = f.alternate;
                  if (null !== n) {
                    var t = n.child;
                    if (null !== t) {
                      n.child = null;
                      do {
                        var J = t.sibling;
                        t.sibling = null;
                        t = J;
                      } while (null !== t);
                    }
                  }
                  V = f;
                }
              }
              if (0 !== (f.subtreeFlags & 2064) && null !== g) g.return = f, V = g;
              else b: for (; null !== V; ) {
                f = V;
                if (0 !== (f.flags & 2048)) switch (f.tag) {
                  case 0:
                  case 11:
                  case 15:
                    Pj(9, f, f.return);
                }
                var x = f.sibling;
                if (null !== x) {
                  x.return = f.return;
                  V = x;
                  break b;
                }
                V = f.return;
              }
            }
            var w = a.current;
            for (V = w; null !== V; ) {
              g = V;
              var u = g.child;
              if (0 !== (g.subtreeFlags & 2064) && null !== u) u.return = g, V = u;
              else b: for (g = w; null !== V; ) {
                h = V;
                if (0 !== (h.flags & 2048)) try {
                  switch (h.tag) {
                    case 0:
                    case 11:
                    case 15:
                      Qj(9, h);
                  }
                } catch (na) {
                  W(h, h.return, na);
                }
                if (h === g) {
                  V = null;
                  break b;
                }
                var F = h.sibling;
                if (null !== F) {
                  F.return = h.return;
                  V = F;
                  break b;
                }
                V = h.return;
              }
            }
            K = e;
            jg();
            if (lc && "function" === typeof lc.onPostCommitFiberRoot) try {
              lc.onPostCommitFiberRoot(kc, a);
            } catch (na) {
            }
            d = true;
          }
          return d;
        } finally {
          C = c, ok.transition = b;
        }
      }
      return false;
    }
    function Xk(a, b, c) {
      b = Ji(c, b);
      b = Ni(a, b, 1);
      a = nh(a, b, 1);
      b = R();
      null !== a && (Ac(a, 1, b), Dk(a, b));
    }
    function W(a, b, c) {
      if (3 === a.tag) Xk(a, a, c);
      else for (; null !== b; ) {
        if (3 === b.tag) {
          Xk(b, a, c);
          break;
        } else if (1 === b.tag) {
          var d = b.stateNode;
          if ("function" === typeof b.type.getDerivedStateFromError || "function" === typeof d.componentDidCatch && (null === Ri || !Ri.has(d))) {
            a = Ji(c, a);
            a = Qi(b, a, 1);
            b = nh(b, a, 1);
            a = R();
            null !== b && (Ac(b, 1, a), Dk(b, a));
            break;
          }
        }
        b = b.return;
      }
    }
    function Ti(a, b, c) {
      var d = a.pingCache;
      null !== d && d.delete(b);
      b = R();
      a.pingedLanes |= a.suspendedLanes & c;
      Q === a && (Z & c) === c && (4 === T || 3 === T && (Z & 130023424) === Z && 500 > B() - fk ? Kk(a, 0) : rk |= c);
      Dk(a, b);
    }
    function Yk(a, b) {
      0 === b && (0 === (a.mode & 1) ? b = 1 : (b = sc, sc <<= 1, 0 === (sc & 130023424) && (sc = 4194304)));
      var c = R();
      a = ih(a, b);
      null !== a && (Ac(a, b, c), Dk(a, c));
    }
    function uj(a) {
      var b = a.memoizedState, c = 0;
      null !== b && (c = b.retryLane);
      Yk(a, c);
    }
    function bk(a, b) {
      var c = 0;
      switch (a.tag) {
        case 13:
          var d = a.stateNode;
          var e = a.memoizedState;
          null !== e && (c = e.retryLane);
          break;
        case 19:
          d = a.stateNode;
          break;
        default:
          throw Error(p(314));
      }
      null !== d && d.delete(b);
      Yk(a, c);
    }
    var Vk;
    Vk = function(a, b, c) {
      if (null !== a) if (a.memoizedProps !== b.pendingProps || Wf.current) dh = true;
      else {
        if (0 === (a.lanes & c) && 0 === (b.flags & 128)) return dh = false, yj(a, b, c);
        dh = 0 !== (a.flags & 131072) ? true : false;
      }
      else dh = false, I && 0 !== (b.flags & 1048576) && ug(b, ng, b.index);
      b.lanes = 0;
      switch (b.tag) {
        case 2:
          var d = b.type;
          ij(a, b);
          a = b.pendingProps;
          var e = Yf(b, H.current);
          ch(b, c);
          e = Nh(null, b, d, a, e, c);
          var f = Sh();
          b.flags |= 1;
          "object" === typeof e && null !== e && "function" === typeof e.render && void 0 === e.$$typeof ? (b.tag = 1, b.memoizedState = null, b.updateQueue = null, Zf(d) ? (f = true, cg(b)) : f = false, b.memoizedState = null !== e.state && void 0 !== e.state ? e.state : null, kh(b), e.updater = Ei, b.stateNode = e, e._reactInternals = b, Ii(b, d, a, c), b = jj(null, b, d, true, f, c)) : (b.tag = 0, I && f && vg(b), Xi(null, b, e, c), b = b.child);
          return b;
        case 16:
          d = b.elementType;
          a: {
            ij(a, b);
            a = b.pendingProps;
            e = d._init;
            d = e(d._payload);
            b.type = d;
            e = b.tag = Zk(d);
            a = Ci(d, a);
            switch (e) {
              case 0:
                b = cj(null, b, d, a, c);
                break a;
              case 1:
                b = hj(null, b, d, a, c);
                break a;
              case 11:
                b = Yi(null, b, d, a, c);
                break a;
              case 14:
                b = $i(null, b, d, Ci(d.type, a), c);
                break a;
            }
            throw Error(p(
              306,
              d,
              ""
            ));
          }
          return b;
        case 0:
          return d = b.type, e = b.pendingProps, e = b.elementType === d ? e : Ci(d, e), cj(a, b, d, e, c);
        case 1:
          return d = b.type, e = b.pendingProps, e = b.elementType === d ? e : Ci(d, e), hj(a, b, d, e, c);
        case 3:
          a: {
            kj(b);
            if (null === a) throw Error(p(387));
            d = b.pendingProps;
            f = b.memoizedState;
            e = f.element;
            lh(a, b);
            qh(b, d, null, c);
            var g = b.memoizedState;
            d = g.element;
            if (f.isDehydrated) if (f = { element: d, isDehydrated: false, cache: g.cache, pendingSuspenseBoundaries: g.pendingSuspenseBoundaries, transitions: g.transitions }, b.updateQueue.baseState = f, b.memoizedState = f, b.flags & 256) {
              e = Ji(Error(p(423)), b);
              b = lj(a, b, d, c, e);
              break a;
            } else if (d !== e) {
              e = Ji(Error(p(424)), b);
              b = lj(a, b, d, c, e);
              break a;
            } else for (yg = Lf(b.stateNode.containerInfo.firstChild), xg = b, I = true, zg = null, c = Vg(b, null, d, c), b.child = c; c; ) c.flags = c.flags & -3 | 4096, c = c.sibling;
            else {
              Ig();
              if (d === e) {
                b = Zi(a, b, c);
                break a;
              }
              Xi(a, b, d, c);
            }
            b = b.child;
          }
          return b;
        case 5:
          return Ah(b), null === a && Eg(b), d = b.type, e = b.pendingProps, f = null !== a ? a.memoizedProps : null, g = e.children, Ef(d, e) ? g = null : null !== f && Ef(d, f) && (b.flags |= 32), gj(a, b), Xi(a, b, g, c), b.child;
        case 6:
          return null === a && Eg(b), null;
        case 13:
          return oj(a, b, c);
        case 4:
          return yh(b, b.stateNode.containerInfo), d = b.pendingProps, null === a ? b.child = Ug(b, null, d, c) : Xi(a, b, d, c), b.child;
        case 11:
          return d = b.type, e = b.pendingProps, e = b.elementType === d ? e : Ci(d, e), Yi(a, b, d, e, c);
        case 7:
          return Xi(a, b, b.pendingProps, c), b.child;
        case 8:
          return Xi(a, b, b.pendingProps.children, c), b.child;
        case 12:
          return Xi(a, b, b.pendingProps.children, c), b.child;
        case 10:
          a: {
            d = b.type._context;
            e = b.pendingProps;
            f = b.memoizedProps;
            g = e.value;
            G(Wg, d._currentValue);
            d._currentValue = g;
            if (null !== f) if (He(f.value, g)) {
              if (f.children === e.children && !Wf.current) {
                b = Zi(a, b, c);
                break a;
              }
            } else for (f = b.child, null !== f && (f.return = b); null !== f; ) {
              var h = f.dependencies;
              if (null !== h) {
                g = f.child;
                for (var k = h.firstContext; null !== k; ) {
                  if (k.context === d) {
                    if (1 === f.tag) {
                      k = mh(-1, c & -c);
                      k.tag = 2;
                      var l = f.updateQueue;
                      if (null !== l) {
                        l = l.shared;
                        var m = l.pending;
                        null === m ? k.next = k : (k.next = m.next, m.next = k);
                        l.pending = k;
                      }
                    }
                    f.lanes |= c;
                    k = f.alternate;
                    null !== k && (k.lanes |= c);
                    bh(
                      f.return,
                      c,
                      b
                    );
                    h.lanes |= c;
                    break;
                  }
                  k = k.next;
                }
              } else if (10 === f.tag) g = f.type === b.type ? null : f.child;
              else if (18 === f.tag) {
                g = f.return;
                if (null === g) throw Error(p(341));
                g.lanes |= c;
                h = g.alternate;
                null !== h && (h.lanes |= c);
                bh(g, c, b);
                g = f.sibling;
              } else g = f.child;
              if (null !== g) g.return = f;
              else for (g = f; null !== g; ) {
                if (g === b) {
                  g = null;
                  break;
                }
                f = g.sibling;
                if (null !== f) {
                  f.return = g.return;
                  g = f;
                  break;
                }
                g = g.return;
              }
              f = g;
            }
            Xi(a, b, e.children, c);
            b = b.child;
          }
          return b;
        case 9:
          return e = b.type, d = b.pendingProps.children, ch(b, c), e = eh(e), d = d(e), b.flags |= 1, Xi(a, b, d, c), b.child;
        case 14:
          return d = b.type, e = Ci(d, b.pendingProps), e = Ci(d.type, e), $i(a, b, d, e, c);
        case 15:
          return bj(a, b, b.type, b.pendingProps, c);
        case 17:
          return d = b.type, e = b.pendingProps, e = b.elementType === d ? e : Ci(d, e), ij(a, b), b.tag = 1, Zf(d) ? (a = true, cg(b)) : a = false, ch(b, c), Gi(b, d, e), Ii(b, d, e, c), jj(null, b, d, true, a, c);
        case 19:
          return xj(a, b, c);
        case 22:
          return dj(a, b, c);
      }
      throw Error(p(156, b.tag));
    };
    function Fk(a, b) {
      return ac(a, b);
    }
    function $k(a, b, c, d) {
      this.tag = a;
      this.key = c;
      this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null;
      this.index = 0;
      this.ref = null;
      this.pendingProps = b;
      this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null;
      this.mode = d;
      this.subtreeFlags = this.flags = 0;
      this.deletions = null;
      this.childLanes = this.lanes = 0;
      this.alternate = null;
    }
    function Bg(a, b, c, d) {
      return new $k(a, b, c, d);
    }
    function aj(a) {
      a = a.prototype;
      return !(!a || !a.isReactComponent);
    }
    function Zk(a) {
      if ("function" === typeof a) return aj(a) ? 1 : 0;
      if (void 0 !== a && null !== a) {
        a = a.$$typeof;
        if (a === Da) return 11;
        if (a === Ga) return 14;
      }
      return 2;
    }
    function Pg(a, b) {
      var c = a.alternate;
      null === c ? (c = Bg(a.tag, b, a.key, a.mode), c.elementType = a.elementType, c.type = a.type, c.stateNode = a.stateNode, c.alternate = a, a.alternate = c) : (c.pendingProps = b, c.type = a.type, c.flags = 0, c.subtreeFlags = 0, c.deletions = null);
      c.flags = a.flags & 14680064;
      c.childLanes = a.childLanes;
      c.lanes = a.lanes;
      c.child = a.child;
      c.memoizedProps = a.memoizedProps;
      c.memoizedState = a.memoizedState;
      c.updateQueue = a.updateQueue;
      b = a.dependencies;
      c.dependencies = null === b ? null : { lanes: b.lanes, firstContext: b.firstContext };
      c.sibling = a.sibling;
      c.index = a.index;
      c.ref = a.ref;
      return c;
    }
    function Rg(a, b, c, d, e, f) {
      var g = 2;
      d = a;
      if ("function" === typeof a) aj(a) && (g = 1);
      else if ("string" === typeof a) g = 5;
      else a: switch (a) {
        case ya:
          return Tg(c.children, e, f, b);
        case za:
          g = 8;
          e |= 8;
          break;
        case Aa:
          return a = Bg(12, c, b, e | 2), a.elementType = Aa, a.lanes = f, a;
        case Ea:
          return a = Bg(13, c, b, e), a.elementType = Ea, a.lanes = f, a;
        case Fa:
          return a = Bg(19, c, b, e), a.elementType = Fa, a.lanes = f, a;
        case Ia:
          return pj(c, e, f, b);
        default:
          if ("object" === typeof a && null !== a) switch (a.$$typeof) {
            case Ba:
              g = 10;
              break a;
            case Ca:
              g = 9;
              break a;
            case Da:
              g = 11;
              break a;
            case Ga:
              g = 14;
              break a;
            case Ha:
              g = 16;
              d = null;
              break a;
          }
          throw Error(p(130, null == a ? a : typeof a, ""));
      }
      b = Bg(g, c, b, e);
      b.elementType = a;
      b.type = d;
      b.lanes = f;
      return b;
    }
    function Tg(a, b, c, d) {
      a = Bg(7, a, d, b);
      a.lanes = c;
      return a;
    }
    function pj(a, b, c, d) {
      a = Bg(22, a, d, b);
      a.elementType = Ia;
      a.lanes = c;
      a.stateNode = { isHidden: false };
      return a;
    }
    function Qg(a, b, c) {
      a = Bg(6, a, null, b);
      a.lanes = c;
      return a;
    }
    function Sg(a, b, c) {
      b = Bg(4, null !== a.children ? a.children : [], a.key, b);
      b.lanes = c;
      b.stateNode = { containerInfo: a.containerInfo, pendingChildren: null, implementation: a.implementation };
      return b;
    }
    function al(a, b, c, d, e) {
      this.tag = b;
      this.containerInfo = a;
      this.finishedWork = this.pingCache = this.current = this.pendingChildren = null;
      this.timeoutHandle = -1;
      this.callbackNode = this.pendingContext = this.context = null;
      this.callbackPriority = 0;
      this.eventTimes = zc(0);
      this.expirationTimes = zc(-1);
      this.entangledLanes = this.finishedLanes = this.mutableReadLanes = this.expiredLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0;
      this.entanglements = zc(0);
      this.identifierPrefix = d;
      this.onRecoverableError = e;
      this.mutableSourceEagerHydrationData = null;
    }
    function bl(a, b, c, d, e, f, g, h, k) {
      a = new al(a, b, c, h, k);
      1 === b ? (b = 1, true === f && (b |= 8)) : b = 0;
      f = Bg(3, null, null, b);
      a.current = f;
      f.stateNode = a;
      f.memoizedState = { element: d, isDehydrated: c, cache: null, transitions: null, pendingSuspenseBoundaries: null };
      kh(f);
      return a;
    }
    function cl(a, b, c) {
      var d = 3 < arguments.length && void 0 !== arguments[3] ? arguments[3] : null;
      return { $$typeof: wa, key: null == d ? null : "" + d, children: a, containerInfo: b, implementation: c };
    }
    function dl(a) {
      if (!a) return Vf;
      a = a._reactInternals;
      a: {
        if (Vb(a) !== a || 1 !== a.tag) throw Error(p(170));
        var b = a;
        do {
          switch (b.tag) {
            case 3:
              b = b.stateNode.context;
              break a;
            case 1:
              if (Zf(b.type)) {
                b = b.stateNode.__reactInternalMemoizedMergedChildContext;
                break a;
              }
          }
          b = b.return;
        } while (null !== b);
        throw Error(p(171));
      }
      if (1 === a.tag) {
        var c = a.type;
        if (Zf(c)) return bg(a, c, b);
      }
      return b;
    }
    function el(a, b, c, d, e, f, g, h, k) {
      a = bl(c, d, true, a, e, f, g, h, k);
      a.context = dl(null);
      c = a.current;
      d = R();
      e = yi(c);
      f = mh(d, e);
      f.callback = void 0 !== b && null !== b ? b : null;
      nh(c, f, e);
      a.current.lanes = e;
      Ac(a, e, d);
      Dk(a, d);
      return a;
    }
    function fl(a, b, c, d) {
      var e = b.current, f = R(), g = yi(e);
      c = dl(c);
      null === b.context ? b.context = c : b.pendingContext = c;
      b = mh(f, g);
      b.payload = { element: a };
      d = void 0 === d ? null : d;
      null !== d && (b.callback = d);
      a = nh(e, b, g);
      null !== a && (gi(a, e, g, f), oh(a, e, g));
      return g;
    }
    function gl(a) {
      a = a.current;
      if (!a.child) return null;
      switch (a.child.tag) {
        case 5:
          return a.child.stateNode;
        default:
          return a.child.stateNode;
      }
    }
    function hl(a, b) {
      a = a.memoizedState;
      if (null !== a && null !== a.dehydrated) {
        var c = a.retryLane;
        a.retryLane = 0 !== c && c < b ? c : b;
      }
    }
    function il(a, b) {
      hl(a, b);
      (a = a.alternate) && hl(a, b);
    }
    function jl() {
      return null;
    }
    var kl = "function" === typeof reportError ? reportError : function(a) {
      console.error(a);
    };
    function ll(a) {
      this._internalRoot = a;
    }
    ml.prototype.render = ll.prototype.render = function(a) {
      var b = this._internalRoot;
      if (null === b) throw Error(p(409));
      fl(a, b, null, null);
    };
    ml.prototype.unmount = ll.prototype.unmount = function() {
      var a = this._internalRoot;
      if (null !== a) {
        this._internalRoot = null;
        var b = a.containerInfo;
        Rk(function() {
          fl(null, a, null, null);
        });
        b[uf] = null;
      }
    };
    function ml(a) {
      this._internalRoot = a;
    }
    ml.prototype.unstable_scheduleHydration = function(a) {
      if (a) {
        var b = Hc();
        a = { blockedOn: null, target: a, priority: b };
        for (var c = 0; c < Qc.length && 0 !== b && b < Qc[c].priority; c++) ;
        Qc.splice(c, 0, a);
        0 === c && Vc(a);
      }
    };
    function nl(a) {
      return !(!a || 1 !== a.nodeType && 9 !== a.nodeType && 11 !== a.nodeType);
    }
    function ol(a) {
      return !(!a || 1 !== a.nodeType && 9 !== a.nodeType && 11 !== a.nodeType && (8 !== a.nodeType || " react-mount-point-unstable " !== a.nodeValue));
    }
    function pl() {
    }
    function ql(a, b, c, d, e) {
      if (e) {
        if ("function" === typeof d) {
          var f = d;
          d = function() {
            var a2 = gl(g);
            f.call(a2);
          };
        }
        var g = el(b, d, a, 0, null, false, false, "", pl);
        a._reactRootContainer = g;
        a[uf] = g.current;
        sf(8 === a.nodeType ? a.parentNode : a);
        Rk();
        return g;
      }
      for (; e = a.lastChild; ) a.removeChild(e);
      if ("function" === typeof d) {
        var h = d;
        d = function() {
          var a2 = gl(k);
          h.call(a2);
        };
      }
      var k = bl(a, 0, false, null, null, false, false, "", pl);
      a._reactRootContainer = k;
      a[uf] = k.current;
      sf(8 === a.nodeType ? a.parentNode : a);
      Rk(function() {
        fl(b, k, c, d);
      });
      return k;
    }
    function rl(a, b, c, d, e) {
      var f = c._reactRootContainer;
      if (f) {
        var g = f;
        if ("function" === typeof e) {
          var h = e;
          e = function() {
            var a2 = gl(g);
            h.call(a2);
          };
        }
        fl(b, g, a, e);
      } else g = ql(c, b, a, e, d);
      return gl(g);
    }
    Ec = function(a) {
      switch (a.tag) {
        case 3:
          var b = a.stateNode;
          if (b.current.memoizedState.isDehydrated) {
            var c = tc(b.pendingLanes);
            0 !== c && (Cc(b, c | 1), Dk(b, B()), 0 === (K & 6) && (Gj = B() + 500, jg()));
          }
          break;
        case 13:
          Rk(function() {
            var b2 = ih(a, 1);
            if (null !== b2) {
              var c2 = R();
              gi(b2, a, 1, c2);
            }
          }), il(a, 1);
      }
    };
    Fc = function(a) {
      if (13 === a.tag) {
        var b = ih(a, 134217728);
        if (null !== b) {
          var c = R();
          gi(b, a, 134217728, c);
        }
        il(a, 134217728);
      }
    };
    Gc = function(a) {
      if (13 === a.tag) {
        var b = yi(a), c = ih(a, b);
        if (null !== c) {
          var d = R();
          gi(c, a, b, d);
        }
        il(a, b);
      }
    };
    Hc = function() {
      return C;
    };
    Ic = function(a, b) {
      var c = C;
      try {
        return C = a, b();
      } finally {
        C = c;
      }
    };
    yb = function(a, b, c) {
      switch (b) {
        case "input":
          bb(a, c);
          b = c.name;
          if ("radio" === c.type && null != b) {
            for (c = a; c.parentNode; ) c = c.parentNode;
            c = c.querySelectorAll("input[name=" + JSON.stringify("" + b) + '][type="radio"]');
            for (b = 0; b < c.length; b++) {
              var d = c[b];
              if (d !== a && d.form === a.form) {
                var e = Db(d);
                if (!e) throw Error(p(90));
                Wa(d);
                bb(d, e);
              }
            }
          }
          break;
        case "textarea":
          ib(a, c);
          break;
        case "select":
          b = c.value, null != b && fb(a, !!c.multiple, b, false);
      }
    };
    Gb = Qk;
    Hb = Rk;
    var sl = { usingClientEntryPoint: false, Events: [Cb, ue, Db, Eb, Fb, Qk] }, tl = { findFiberByHostInstance: Wc, bundleType: 0, version: "18.3.1", rendererPackageName: "react-dom" };
    var ul = { bundleType: tl.bundleType, version: tl.version, rendererPackageName: tl.rendererPackageName, rendererConfig: tl.rendererConfig, overrideHookState: null, overrideHookStateDeletePath: null, overrideHookStateRenamePath: null, overrideProps: null, overridePropsDeletePath: null, overridePropsRenamePath: null, setErrorHandler: null, setSuspenseHandler: null, scheduleUpdate: null, currentDispatcherRef: ua.ReactCurrentDispatcher, findHostInstanceByFiber: function(a) {
      a = Zb(a);
      return null === a ? null : a.stateNode;
    }, findFiberByHostInstance: tl.findFiberByHostInstance || jl, findHostInstancesForRefresh: null, scheduleRefresh: null, scheduleRoot: null, setRefreshHandler: null, getCurrentFiber: null, reconcilerVersion: "18.3.1-next-f1338f8080-20240426" };
    if ("undefined" !== typeof __REACT_DEVTOOLS_GLOBAL_HOOK__) {
      var vl = __REACT_DEVTOOLS_GLOBAL_HOOK__;
      if (!vl.isDisabled && vl.supportsFiber) try {
        kc = vl.inject(ul), lc = vl;
      } catch (a) {
      }
    }
    reactDom_production_min.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = sl;
    reactDom_production_min.createPortal = function(a, b) {
      var c = 2 < arguments.length && void 0 !== arguments[2] ? arguments[2] : null;
      if (!nl(b)) throw Error(p(200));
      return cl(a, b, null, c);
    };
    reactDom_production_min.createRoot = function(a, b) {
      if (!nl(a)) throw Error(p(299));
      var c = false, d = "", e = kl;
      null !== b && void 0 !== b && (true === b.unstable_strictMode && (c = true), void 0 !== b.identifierPrefix && (d = b.identifierPrefix), void 0 !== b.onRecoverableError && (e = b.onRecoverableError));
      b = bl(a, 1, false, null, null, c, false, d, e);
      a[uf] = b.current;
      sf(8 === a.nodeType ? a.parentNode : a);
      return new ll(b);
    };
    reactDom_production_min.findDOMNode = function(a) {
      if (null == a) return null;
      if (1 === a.nodeType) return a;
      var b = a._reactInternals;
      if (void 0 === b) {
        if ("function" === typeof a.render) throw Error(p(188));
        a = Object.keys(a).join(",");
        throw Error(p(268, a));
      }
      a = Zb(b);
      a = null === a ? null : a.stateNode;
      return a;
    };
    reactDom_production_min.flushSync = function(a) {
      return Rk(a);
    };
    reactDom_production_min.hydrate = function(a, b, c) {
      if (!ol(b)) throw Error(p(200));
      return rl(null, a, b, true, c);
    };
    reactDom_production_min.hydrateRoot = function(a, b, c) {
      if (!nl(a)) throw Error(p(405));
      var d = null != c && c.hydratedSources || null, e = false, f = "", g = kl;
      null !== c && void 0 !== c && (true === c.unstable_strictMode && (e = true), void 0 !== c.identifierPrefix && (f = c.identifierPrefix), void 0 !== c.onRecoverableError && (g = c.onRecoverableError));
      b = el(b, null, a, 1, null != c ? c : null, e, false, f, g);
      a[uf] = b.current;
      sf(a);
      if (d) for (a = 0; a < d.length; a++) c = d[a], e = c._getVersion, e = e(c._source), null == b.mutableSourceEagerHydrationData ? b.mutableSourceEagerHydrationData = [c, e] : b.mutableSourceEagerHydrationData.push(
        c,
        e
      );
      return new ml(b);
    };
    reactDom_production_min.render = function(a, b, c) {
      if (!ol(b)) throw Error(p(200));
      return rl(null, a, b, false, c);
    };
    reactDom_production_min.unmountComponentAtNode = function(a) {
      if (!ol(a)) throw Error(p(40));
      return a._reactRootContainer ? (Rk(function() {
        rl(null, null, a, false, function() {
          a._reactRootContainer = null;
          a[uf] = null;
        });
      }), true) : false;
    };
    reactDom_production_min.unstable_batchedUpdates = Qk;
    reactDom_production_min.unstable_renderSubtreeIntoContainer = function(a, b, c, d) {
      if (!ol(c)) throw Error(p(200));
      if (null == a || void 0 === a._reactInternals) throw Error(p(38));
      return rl(a, b, c, false, d);
    };
    reactDom_production_min.version = "18.3.1-next-f1338f8080-20240426";
    return reactDom_production_min;
  }
  var hasRequiredReactDom;
  function requireReactDom() {
    if (hasRequiredReactDom) return reactDom.exports;
    hasRequiredReactDom = 1;
    function checkDCE() {
      if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ === "undefined" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE !== "function") {
        return;
      }
      try {
        __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(checkDCE);
      } catch (err) {
        console.error(err);
      }
    }
    {
      checkDCE();
      reactDom.exports = requireReactDom_production_min();
    }
    return reactDom.exports;
  }
  var hasRequiredClient;
  function requireClient() {
    if (hasRequiredClient) return client;
    hasRequiredClient = 1;
    var m = requireReactDom();
    {
      client.createRoot = m.createRoot;
      client.hydrateRoot = m.hydrateRoot;
    }
    return client;
  }
  var clientExports = requireClient();
  var reactExports = requireReact();
  function rowsOf({ items, breaks = [] }) {
    const rows = [];
    for (const key of items) {
      if (!rows.length || breaks.includes(key)) rows.push([]);
      rows.at(-1).push(key);
    }
    return rows;
  }
  function moveSection(layout, key, destination) {
    const rows = rowsOf(layout);
    const from = rows.findIndex((row) => row[0] === key);
    if (from < 0 || from === destination || destination < 0 || destination >= rows.length) return layout;
    const [section] = rows.splice(from, 1);
    rows.splice(destination, 0, section);
    return { ...layout, items: rows.flat(), breaks: rows.slice(1).map((row) => row[0]) };
  }
  function arrange(layout, key, target, after = false) {
    if (key === target) return layout;
    const rows = rowsOf(layout).map((row) => row.filter((id) => id !== key)).filter((row) => row.length);
    if (target === "new") rows.push([key]);
    else if (target !== "remove") {
      const row = rows.find((group) => group.includes(target));
      if (!row) return layout;
      row.splice(row.indexOf(target) + Number(after), 0, key);
    }
    const sizes = { ...layout.sizes };
    if (target === "remove") delete sizes[key];
    return { ...layout, items: rows.flat(), breaks: rows.slice(1).map((row) => row[0]), sizes };
  }
  function resized(layout, key, percent) {
    const size = Math.min(150, Math.max(80, Math.round(percent)));
    return { ...layout, sizes: { ...layout.sizes, [key]: size } };
  }
  function PdfToolbarEditor({ tr, tools, layout, edit, setEdit, groups, allowCustom, onSave }) {
    const drag = reactExports.useRef(null);
    const [moving, setMoving] = reactExports.useState(null);
    const rows = rowsOf(layout);
    const header = reactExports.useRef(null);
    const ghost = reactExports.useRef(null);
    const { items, breaks = [], sizes = {} } = layout;
    const selected = edit == null ? void 0 : edit.selected;
    const index = items.indexOf(selected);
    const size = sizes[selected] ?? 100;
    const editing = !!edit;
    const available = Object.keys(tools).filter((key) => !items.includes(key));
    reactExports.useEffect(() => {
      var _a;
      if (!editing) {
        setMoving(null);
        return;
      }
      (_a = header.current) == null ? void 0 : _a.focus({ preventScroll: true });
      function escape(event) {
        if (event.key !== "Escape") return;
        event.preventDefault();
        event.stopPropagation();
        drag.current = null;
        setEdit(null);
      }
      window.addEventListener("keydown", escape, true);
      return () => {
        drag.current = null;
        window.removeEventListener("keydown", escape, true);
      };
    }, [editing, setEdit]);
    function update(next, key = selected) {
      setEdit({ ...edit, layout: next, selected: key });
    }
    function start(event, key, kind = "tool") {
      if (event.button !== 0 || drag.current) return;
      event.preventDefault();
      event.currentTarget.closest("[data-toolbar-surface]").setPointerCapture(event.pointerId);
      drag.current = { id: event.pointerId, key, kind, start: layout, x: event.clientX, y: event.clientY };
      update(layout, key);
    }
    function move(event) {
      var _a, _b;
      const d = drag.current;
      if (!d || d.id !== event.pointerId) return;
      const dx = event.clientX - d.x;
      if (d.kind === "resize") {
        update(resized(d.start, d.key, (((_a = d.start.sizes) == null ? void 0 : _a[d.key]) ?? 100) + dx), d.key);
        return;
      }
      if (!d.moving && Math.hypot(dx, event.clientY - d.y) < 4) return;
      if (!d.moving) {
        d.moving = true;
        setMoving({ key: d.key, kind: d.kind });
      }
      const pane = (_b = event.currentTarget) == null ? void 0 : _b.closest("#pdf-controls");
      if (pane) {
        const bounds = pane.getBoundingClientRect();
        if (event.clientY < bounds.top + header.current.offsetHeight + 20) pane.scrollTop -= 14;
        if (event.clientY > bounds.bottom - 24) pane.scrollTop += 14;
      }
      if (ghost.current) {
        const area = event.currentTarget.getBoundingClientRect();
        const label = ghost.current;
        label.hidden = false;
        label.style.left = Math.max(0, Math.min(event.clientX - area.left + 12, area.width - label.offsetWidth)) + "px";
        label.style.top = event.clientY - area.top - label.offsetHeight - 8 + "px";
      }
      const underPointer = document.elementFromPoint(event.clientX, event.clientY);
      if (d.kind === "section") {
        const section = underPointer == null ? void 0 : underPointer.closest("[data-section]");
        if (!section || event.currentTarget && !event.currentTarget.contains(section)) return;
        const from = rows.findIndex((row) => row[0] === d.key);
        const to = rows.findIndex((row) => row[0] === section.dataset.section);
        if (to < 0 || to === from) return;
        const rect2 = section.getBoundingClientRect();
        const midpoint = rect2.top + rect2.height / 2;
        if (to < from ? event.clientY <= midpoint : event.clientY >= midpoint) {
          update(moveSection(layout, d.key, to), d.key);
        }
        return;
      }
      const hit = underPointer == null ? void 0 : underPointer.closest("[data-toolbar-item], [data-new-row], [data-row-end]");
      if (!hit || event.currentTarget && !event.currentTarget.contains(hit)) return;
      const target = hit.dataset.toolbarItem ?? hit.dataset.rowEnd ?? "new";
      if (target === d.key) return;
      const rect = hit.getBoundingClientRect();
      const after = !!hit.dataset.rowEnd || event.clientX > rect.left + rect.width / 2;
      const next = arrange(layout, d.key, target, after);
      if (next.items.join() !== items.join() || next.breaks.join() !== breaks.join()) update(next, d.key);
    }
    function finish(event, cancel = false) {
      const d = drag.current;
      if (!d || d.id !== event.pointerId) return;
      drag.current = null;
      setMoving(null);
      if (ghost.current) ghost.current.hidden = true;
      if (cancel) update(d.start, d.key);
    }
    function split() {
      update({ ...layout, breaks: breaks.includes(selected) ? breaks.filter((key) => key !== selected) : [...breaks, selected] });
    }
    function add(key) {
      const next = arrange(layout, key, selected, true);
      update(next, key);
    }
    return /* @__PURE__ */ jsxRuntimeExports.jsxs(
      "div",
      {
        "data-toolbar-surface": "true",
        style: { position: "relative" },
        role: "group",
        "aria-label": edit ? tr("reader_customize_pdf_controls") : tr("reader_pdf_tools"),
        onPointerMove: move,
        onPointerUp: finish,
        onPointerCancel: (event) => finish(event, true),
        onLostPointerCapture: (event) => finish(event, true),
        children: [
          /* @__PURE__ */ jsxRuntimeExports.jsx("style", { children: `
      #pdf-controls .drag-label { position:absolute; z-index:6; pointer-events:none; padding:5px 9px;
        color:white; background:#235785; border:1px solid #8cc9ff; border-radius:6px; font-size:12px;
        max-width:80%; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; box-shadow:0 3px 8px #0007; }
      #pdf-controls .edit-header { position:sticky; top:-6px; background:#242428; z-index:4;
        border-bottom:1px solid #52525a; padding:5px 0; display:flex; align-items:center; gap:5px; }
      #pdf-controls .edit-header button { padding:3px 8px; font-size:12px; }
      #pdf-controls .edit-header button[aria-pressed=true], #pdf-controls .edit-header .save {
        background:#214a6e; border-color:#64aff2; color:#def1ff; }
      #pdf-controls .edit-header button:disabled { cursor:default; }
      #pdf-controls .tool-row { display:flex; align-items:center; gap:8px; padding:5px 2px; }
      #pdf-controls .tool-section { display:grid; grid-template-columns:24px minmax(0,1fr);
        align-items:stretch; gap:7px; padding:4px; border-radius:6px; }
      #pdf-controls .tool-section + .tool-section { margin-top:4px; }
      #pdf-controls .tool-section .section-grip { padding:0; cursor:grab; touch-action:none;
        color:#bcd8f4; font-size:17px; background:#303941; border:1px solid #536373; border-radius:5px; }
      #pdf-controls .tool-section .section-grip:hover { background:#385471; border-color:#83bdff; }
      #pdf-controls [data-moving] { outline:2px solid #83caff; outline-offset:0;
        background:rgba(60,153,242,.14); box-shadow:inset 0 0 0 1px #152c40; }
      #pdf-controls [data-moving=section] .section-grip { cursor:grabbing; }
      #pdf-controls .saved-section + .saved-section { border-top:1px solid #47474f; }
      #pdf-controls .tool-slot { position:relative; max-width:100%; border-radius:6px; }
      #pdf-controls .tool-slot.selected { outline:2px solid #74bbff; outline-offset:1px; }
      #pdf-controls .tool-slot .grip, #pdf-controls .tool-slot .resize {
        position:absolute; inset:0; width:100%; height:100%; min-height:0; padding:0;
        border:0; border-radius:6px; background:transparent; cursor:grab; touch-action:none; }
      #pdf-controls .tool-slot .grip:hover { background:#7abaff21; outline:1px solid #74bbff; }
      #pdf-controls .tool-slot .resize { left:auto; right:-3px; width:9px; cursor:ew-resize; }
      #pdf-controls .resize::after { content:''; position:absolute; right:2px; top:22%; bottom:22%;
        width:3px; background:#80c6ff; border-radius:3px; }
      #pdf-controls .tool-drop { border:1px dashed #737987; padding:6px; color:#bbdafa;
        border-radius:6px; text-align:center; font-size:12px; }
      #pdf-controls .tool-help { color:#c6c7d0; font-size:12px; padding:6px 0; }
      #pdf-controls .tool-options { display:flex; align-items:center; gap:6px; padding:5px 0; }
    ` }),
          edit && /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
            /* @__PURE__ */ jsxRuntimeExports.jsx("span", { className: "drag-label", hidden: true, "aria-hidden": "true", ref: ghost, children: (moving == null ? void 0 : moving.kind) === "section" ? tr("reader_move_section", { number: rows.findIndex((row) => row[0] === moving.key) + 1 }) : tr(`reader_${selected}`) }),
            /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "edit-header", ref: header, tabIndex: -1, children: [
              allowCustom && /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
                /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-pressed": !layout.active, onClick: () => update({ ...layout, active: false }), children: tr("reader_default_toolbar") }),
                /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-pressed": layout.active, onClick: () => update({ ...layout, active: true }), children: tr("reader_my_toolbar") })
              ] }),
              /* @__PURE__ */ jsxRuntimeExports.jsx("button", { style: { marginLeft: "auto" }, onClick: () => setEdit(null), children: tr("reader_cancel") }),
              /* @__PURE__ */ jsxRuntimeExports.jsx("button", { className: "save", onClick: onSave, children: tr("reader_done") }),
              layout.active && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-control-cluster", children: [
                /* @__PURE__ */ jsxRuntimeExports.jsx(
                  "button",
                  {
                    title: tr("reader_earlier"),
                    "aria-label": tr("reader_earlier"),
                    disabled: index <= 0,
                    onClick: () => update(arrange(layout, selected, items[index - 1])),
                    children: "←"
                  }
                ),
                /* @__PURE__ */ jsxRuntimeExports.jsx(
                  "button",
                  {
                    title: tr("reader_later"),
                    "aria-label": tr("reader_later"),
                    disabled: index >= items.length - 1,
                    onClick: () => update(arrange(layout, selected, items[index + 1], true)),
                    children: "→"
                  }
                ),
                /* @__PURE__ */ jsxRuntimeExports.jsx("button", { disabled: index <= 0, onClick: split, children: tr(breaks.includes(selected) ? "reader_join_row" : "reader_split_row") }),
                /* @__PURE__ */ jsxRuntimeExports.jsx(
                  "button",
                  {
                    title: tr("reader_smaller"),
                    "aria-label": tr("reader_smaller"),
                    disabled: size <= 80,
                    onClick: () => update(resized(layout, selected, size - 10)),
                    children: "−"
                  }
                ),
                /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { style: { fontSize: 12 }, children: [
                  size,
                  "%"
                ] }),
                /* @__PURE__ */ jsxRuntimeExports.jsx(
                  "button",
                  {
                    title: tr("reader_larger"),
                    "aria-label": tr("reader_larger"),
                    disabled: size >= 150,
                    onClick: () => update(resized(layout, selected, size + 10)),
                    children: "+"
                  }
                ),
                /* @__PURE__ */ jsxRuntimeExports.jsx("button", { disabled: items.length === 1, onClick: () => update(arrange(layout, selected, "remove"), items[index + 1] ?? items[index - 1]), children: tr("reader_remove_tool") })
              ] })
            ] }),
            layout.active ? /* @__PURE__ */ jsxRuntimeExports.jsx("div", { className: "tool-help", children: tr("reader_toolbar_help") }) : /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "tool-options", children: [
              groups.map(([key, label]) => /* @__PURE__ */ jsxRuntimeExports.jsxs("label", { children: [
                /* @__PURE__ */ jsxRuntimeExports.jsx("input", { type: "checkbox", checked: edit.visible[key], onChange: (event) => setEdit({ ...edit, visible: { ...edit.visible, [key]: event.target.checked } }) }),
                " ",
                /* @__PURE__ */ jsxRuntimeExports.jsx("span", { children: tr(label) })
              ] }, key)),
              /* @__PURE__ */ jsxRuntimeExports.jsx("button", { onClick: () => setEdit({ ...edit, visible: Object.fromEntries(groups.map(([key]) => [key, true])) }), children: tr("reader_show_all") })
            ] })
          ] }),
          layout.active && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-personal", role: "group", "aria-label": tr("reader_my_toolbar"), children: [
            rows.map((row, i) => /* @__PURE__ */ jsxRuntimeExports.jsxs(
              "div",
              {
                "data-section": row[0],
                className: edit ? "tool-section" : "saved-section",
                "data-moving": edit && (moving == null ? void 0 : moving.kind) === "section" && moving.key === row[0] ? "section" : void 0,
                children: [
                  edit && /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "button",
                    {
                      className: "section-grip",
                      "data-section-grip": row[0],
                      "aria-label": tr("reader_move_section", { number: i + 1 }),
                      title: tr("reader_move_section", { number: i + 1 }),
                      "aria-keyshortcuts": "ArrowUp ArrowDown",
                      disabled: rows.length === 1,
                      onPointerDown: (event) => start(event, row[0], "section"),
                      onKeyDown: (event) => {
                        if (event.key !== "ArrowUp" && event.key !== "ArrowDown") return;
                        event.preventDefault();
                        update(moveSection(layout, row[0], i + (event.key === "ArrowUp" ? -1 : 1)), row[0]);
                      },
                      children: "⠿"
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "tool-row", children: [
                    row.map((key) => /* @__PURE__ */ jsxRuntimeExports.jsxs(
                      "span",
                      {
                        "data-toolbar-item": key,
                        "data-moving": edit && (moving == null ? void 0 : moving.kind) === "tool" && moving.key === key ? "tool" : void 0,
                        className: "tool-slot reader-control-cluster" + (key === selected && !moving ? " selected" : ""),
                        style: { zoom: (sizes[key] ?? 100) / 100 },
                        children: [
                          /* @__PURE__ */ jsxRuntimeExports.jsx("span", { className: "reader-control-cluster", inert: edit ? "" : void 0, children: tools[key] }),
                          edit && /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
                            /* @__PURE__ */ jsxRuntimeExports.jsx(
                              "button",
                              {
                                "data-grip": key,
                                className: "grip",
                                "aria-pressed": key === selected,
                                "aria-label": tr(`reader_${key}`),
                                title: tr(`reader_${key}`),
                                onPointerDown: (event) => start(event, key),
                                onClick: (event) => {
                                  if (!event.detail) update(layout, key);
                                }
                              }
                            ),
                            selected === key && /* @__PURE__ */ jsxRuntimeExports.jsx(
                              "button",
                              {
                                className: "resize",
                                "aria-pressed": "false",
                                title: tr("reader_resize_tool"),
                                "aria-label": tr("reader_resize_tool"),
                                tabIndex: -1,
                                onPointerDown: (event) => start(event, key, "resize")
                              }
                            )
                          ] })
                        ]
                      },
                      key
                    )),
                    edit && /* @__PURE__ */ jsxRuntimeExports.jsx("span", { "data-row-end": row.at(-1), style: { alignSelf: "stretch", flexGrow: 1 } })
                  ] })
                ]
              },
              row[0]
            )),
            edit && /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
              /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "tool-drop", "data-new-row": "true", children: [
                "＋ ",
                tr("reader_new_row")
              ] }),
              !!available.length && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "tool-options", children: [
                /* @__PURE__ */ jsxRuntimeExports.jsx("strong", { children: tr("reader_available_tools") }),
                available.map((key) => /* @__PURE__ */ jsxRuntimeExports.jsxs("button", { onClick: () => add(key), children: [
                  "＋ ",
                  tr(`reader_${key}`)
                ] }, key))
              ] })
            ] })
          ] })
        ]
      }
    );
  }
  function pdfReaderGroups(readingOnly = false) {
    return readingOnly ? ["navigation", "reading", "annotation"] : ["navigation", "reading", "annotation", "review"];
  }
  function sharedPdfReaderStartup(config) {
    const limitStatus = config.limit_status || (config.max_page < 1e6 ? { enabled: true, enforcement_mode: "hard_stop", allowed_max_page: config.max_page } : { enabled: false });
    return {
      highlights: config.highlights || [],
      pending: {
        cardId: config.card_id,
        filename: config.filename,
        page: config.page,
        zoom: config.zoom || 1,
        scrollRatio: config.scroll_ratio || 0,
        pageY: config.page_y,
        readPage: config.read_page || 0,
        readAnchor: config.read_anchor,
        jumpExcerpt: config.excerpt || "",
        jumpPassage: config.passage || null,
        bookmarks: config.bookmarks || [],
        locale: config.locale,
        customLanguage: config.custom_language,
        appearanceMode: config.appearance || "original",
        limitStatus,
        autoHighlightOnExtract: config.auto_highlight !== false,
        scrollToTopOnPageChange: config.scroll_to_top !== false,
        showHighlightDeleteButtons: config.show_delete !== false,
        linkPreviewZoom: config.link_preview_zoom,
        linkPreviewSize: config.link_preview_size,
        controlsCollapsed: config.controls_collapsed,
        defaultHighlightColor: config.default_highlight_color
      }
    };
  }
  const CJK = /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]/u;
  function joinPdfTextParts(left, right) {
    const previous = String(left || "");
    const next = String(right || "");
    if (!previous) return next;
    if (!next) return previous;
    const last = Array.from(previous).at(-1);
    const first = Array.from(next)[0];
    return `${previous}${CJK.test(last) && CJK.test(first) ? "" : " "}${next}`;
  }
  function truncatePdfText(value, length) {
    return Array.from(String(value || "")).slice(0, Math.max(0, length)).join("");
  }
  const normalize = (text) => String(text || "").normalize("NFKC").toLowerCase().replace(/\s+/g, " ").trim();
  function matchExcerpt(parts, quote, occurrence = 0) {
    const anchor = typeof quote === "object" && quote ? quote : { quote };
    const target = normalize(anchor.quote);
    if (!target || target.length > 2e3) return null;
    let text = "";
    const points = [];
    for (let part = 0; part < parts.length; part += 1) {
      const value = String(parts[part]);
      if (text.length + value.length > 1e6) return null;
      const last = text.slice(-2), first = value.slice(0, 2);
      if (text && joinPdfTextParts(last, first).length > last.length + first.length) {
        if (!text.endsWith(" ")) {
          text += " ";
          points.push(null);
        }
      }
      for (let offset = 0; offset < value.length; ) {
        const char = String.fromCodePoint(value.codePointAt(offset));
        const folded = char.normalize("NFKC").toLowerCase().replace(/\s/g, " ");
        for (const letter of folded) {
          if (letter === " " && (!text || text.endsWith(" "))) continue;
          text += letter;
          for (let unit = 0; unit < letter.length; unit += 1) points.push({ part, offset, end: offset + char.length });
        }
        offset += char.length;
      }
    }
    let index = text.indexOf(target);
    const prefix = normalize(anchor.prefix), suffix = normalize(anchor.suffix);
    while (index >= 0) {
      const matches = (!prefix || text.slice(0, index).trimEnd().endsWith(prefix)) && (!suffix || text.slice(index + target.length).trimStart().startsWith(suffix));
      if (matches && occurrence-- <= 0) break;
      index = text.indexOf(target, index + (matches ? target.length : 1));
    }
    if (index < 0) return null;
    const start = points[index], end = points[index + target.length - 1];
    return start && end ? { start: { part: start.part, offset: start.offset }, end: { part: end.part, offset: end.end } } : null;
  }
  function capturePdfPassage(page, textLayer, selection = window.getSelection()) {
    if (!page || !textLayer || !(selection == null ? void 0 : selection.rangeCount) || selection.isCollapsed) return {};
    const range = selection.getRangeAt(0);
    if (!textLayer.contains(range.commonAncestorContainer)) return {};
    const joined = (source, tail = false) => {
      const fragment = source.cloneContents(), walker = document.createTreeWalker(fragment, 4);
      let result = "";
      while (walker.nextNode()) {
        result = joinPdfTextParts(result, walker.currentNode.textContent);
        if (tail) result = result.slice(-160);
        else if (result.length >= 2e3) break;
      }
      return result;
    };
    const quote = joined(range).slice(0, 2e3);
    if (!quote.trim()) return {};
    const before = document.createRange(), after = document.createRange();
    before.selectNodeContents(textLayer);
    before.setEnd(range.startContainer, range.startOffset);
    after.selectNodeContents(textLayer);
    after.setStart(range.endContainer, range.endOffset);
    const bounds = page.getBoundingClientRect();
    const rects = bounds.width > 0 && bounds.height > 0 ? Array.from(range.getClientRects()).filter((rect) => rect.width > 0 && rect.height > 0).slice(0, 64).map((rect) => {
      const x = Math.max(0, Math.min(1, (rect.left - bounds.left) / bounds.width));
      const y = Math.max(0, Math.min(1, (rect.top - bounds.top) / bounds.height));
      return [x, y, Math.min(1 - x, rect.width / bounds.width), Math.min(1 - y, rect.height / bounds.height)];
    }).filter((rect) => rect[2] > 0 && rect[3] > 0) : [];
    return { quote, prefix: joined(before, true), suffix: joined(after).slice(0, 160), rects };
  }
  function pdfExcerptRange(textLayer, quote, searchOccurrence) {
    var _a, _b, _c;
    if (!textLayer) return null;
    const nodes = [];
    const walker = document.createTreeWalker(
      textLayer,
      4
      /* SHOW_TEXT */
    );
    while (walker.nextNode()) nodes.push(walker.currentNode);
    const parts = nodes.map((node) => node.textContent);
    const page = (_a = textLayer.parentElement) == null ? void 0 : _a.getBoundingClientRect();
    const expected = typeof quote === "object" ? (_c = (_b = quote == null ? void 0 : quote.rects) == null ? void 0 : _b[0]) == null ? void 0 : _c[1] : null;
    let nearest = null, distance = Infinity;
    const first = searchOccurrence ?? 0;
    const end = searchOccurrence == null ? 64 : first + 1;
    for (let occurrence = first; occurrence < end; occurrence += 1) {
      const match = matchExcerpt(parts, quote, occurrence);
      if (!match) break;
      const range = document.createRange();
      range.setStart(nodes[match.start.part], match.start.offset);
      range.setEnd(nodes[match.end.part], match.end.offset);
      if (!Number.isFinite(expected) || !(page == null ? void 0 : page.height)) return range;
      const rect = range.getBoundingClientRect();
      const delta = Math.abs((rect.top - page.top) / page.height - expected);
      if (delta < distance) {
        nearest = range;
        distance = delta;
      }
    }
    return nearest;
  }
  function revealPdfExcerpt(textLayer, wrapper, quote, options) {
    const range = pdfExcerptRange(textLayer, quote, options == null ? void 0 : options.searchOccurrence);
    const bounds = wrapper.getBoundingClientRect();
    const fallback = !(quote == null ? void 0 : quote.quote) && Array.isArray(quote == null ? void 0 : quote.rects) ? quote.rects.map(([x, y, w, h]) => ({
      left: bounds.left + x * bounds.width,
      top: bounds.top + y * bounds.height,
      width: w * bounds.width,
      height: h * bounds.height
    })) : [];
    const overlays = Array.from((range == null ? void 0 : range.getClientRects()) || fallback).filter((rect) => rect.width && rect.height).map((rect) => {
      const overlay = document.createElement("div");
      overlay.dataset.incExcerptReveal = "1";
      Object.assign(overlay.style, {
        position: "absolute",
        pointerEvents: "none",
        zIndex: 9,
        left: `${rect.left - bounds.left}px`,
        top: `${rect.top - bounds.top}px`,
        width: `${rect.width}px`,
        height: `${rect.height}px`,
        borderRadius: "2px",
        background: "rgba(59,130,246,.28)",
        outline: "1px solid rgba(59,130,246,.8)"
      });
      wrapper.append(overlay);
      return overlay;
    });
    if (!overlays.length) return null;
    if ((options == null ? void 0 : options.scroll) !== false) {
      overlays[0].scrollIntoView({ block: "center", inline: "nearest", behavior: (options == null ? void 0 : options.scrollBehavior) || "smooth" });
    }
    if ((options == null ? void 0 : options.duration) === null) return () => overlays.forEach((overlay) => overlay.remove());
    return dismissibleReveal(() => overlays.forEach((overlay) => overlay.remove()), options);
  }
  function dismissibleReveal(remove, { duration = 4e3, onDismiss = () => {
  } } = {}) {
    let timer;
    const clear = (notify = true) => {
      clearTimeout(timer);
      remove();
      document.removeEventListener("pointerdown", onPointer, true);
      document.removeEventListener("keydown", onKey, true);
      if (notify === true) onDismiss();
    };
    const onPointer = () => clear();
    const onKey = (event) => {
      if (event.key === "Escape") clear();
    };
    document.addEventListener("pointerdown", onPointer, true);
    document.addEventListener("keydown", onKey, true);
    timer = setTimeout(clear, duration);
    return clear;
  }
  function observeSearchText(target, {
    render,
    clear,
    createObserver = (callback) => new MutationObserver(callback),
    requestFrame = (callback) => window.requestAnimationFrame(callback),
    cancelFrame = (id) => window.cancelAnimationFrame(id)
  }) {
    let frame = 0;
    let closed = false;
    const refresh = () => {
      frame = 0;
      if (closed) return;
      observer.disconnect();
      try {
        render();
      } finally {
        if (!closed) observer.observe(target, { childList: true, subtree: true, characterData: true });
      }
    };
    const observer = createObserver(() => {
      if (!closed && !frame) frame = requestFrame(refresh);
    });
    refresh();
    return () => {
      closed = true;
      if (frame) cancelFrame(frame);
      observer.disconnect();
      clear();
    };
  }
  function pageWindow(length, offset = 0, size = 50) {
    const pageSize = Math.max(1, Math.floor(size));
    const count = Math.max(0, Math.floor(length));
    const last = Math.max(0, Math.floor((count - 1) / pageSize) * pageSize);
    const start = Math.min(last, Math.max(0, Math.floor(offset / pageSize) * pageSize));
    return {
      start,
      end: Math.min(count, start + pageSize),
      previous: Math.max(0, start - pageSize),
      next: Math.min(last, start + pageSize),
      count
    };
  }
  const cache = /* @__PURE__ */ new WeakMap();
  function save(page, entry, content) {
    var _a;
    if (cache.get(page) === entry) {
      if ((((_a = content == null ? void 0 : content.items) == null ? void 0 : _a.length) || 0) <= 2e4) entry.value = content;
      else cache.delete(page);
    }
    return content;
  }
  async function collect(reader) {
    const content = { items: [], styles: {}, lang: null };
    while (true) {
      const { value, done } = await reader.read();
      if (done) return content;
      content.items.push(...value.items || []);
      Object.assign(content.styles, value.styles);
      content.lang ?? (content.lang = value.lang);
    }
  }
  function pdfPageTextContent(page) {
    let entry = cache.get(page);
    if (entry) return entry.promise;
    entry = {};
    cache.set(page, entry);
    entry.promise = Promise.resolve().then(() => {
      var _a;
      if (typeof page.getTextContent === "function") return page.getTextContent();
      const stream = (_a = page.streamTextContent) == null ? void 0 : _a.call(page);
      if (!(stream == null ? void 0 : stream.getReader)) return { items: [], styles: {} };
      entry.reader = stream.getReader();
      return collect(entry.reader);
    }).then((content) => save(page, entry, content), (error) => {
      if (cache.get(page) === entry) cache.delete(page);
      throw error;
    });
    return entry.promise;
  }
  function pdfPageTextSource(page) {
    var _a;
    const previous = cache.get(page);
    if (previous) return { source: previous.value || previous.promise, content: previous.promise };
    const stream = (_a = page.streamTextContent) == null ? void 0 : _a.call(page);
    if (!(stream == null ? void 0 : stream.tee)) {
      const content = pdfPageTextContent(page);
      return { source: content, content };
    }
    const [source, metadata] = stream.tee();
    const entry = { reader: metadata.getReader(), source };
    cache.set(page, entry);
    entry.promise = collect(entry.reader).then((content) => save(page, entry, content), (error) => {
      if (cache.get(page) === entry) cache.delete(page);
      throw error;
    });
    return { source, content: entry.promise };
  }
  function forgetPdfPageText(page) {
    var _a, _b, _c, _d;
    const entry = cache.get(page);
    cache.delete(page);
    try {
      (_b = (_a = entry == null ? void 0 : entry.reader) == null ? void 0 : _a.cancel()) == null ? void 0 : _b.catch(() => {
      });
    } catch (_) {
    }
    try {
      (_d = (_c = entry == null ? void 0 : entry.source) == null ? void 0 : _c.cancel()) == null ? void 0 : _d.catch(() => {
      });
    } catch (_) {
    }
  }
  const owners = /* @__PURE__ */ new WeakMap();
  function retainPdfPage(page, owner) {
    if (!owners.has(page)) owners.set(page, /* @__PURE__ */ new Set());
    owners.get(page).add(owner);
  }
  function cleanupUnusedPdfPage(page) {
    var _a;
    if ((_a = owners.get(page)) == null ? void 0 : _a.size) return;
    owners.delete(page);
    forgetPdfPageText(page);
    try {
      page.cleanup();
    } catch (_) {
    }
  }
  function releasePdfPage(page, owner) {
    var _a;
    (_a = owners.get(page)) == null ? void 0 : _a.delete(owner);
    cleanupUnusedPdfPage(page);
  }
  function estimatePdfPageBytes(page) {
    var _a, _b, _c, _d, _e, _f;
    if (!((_a = page._intentStates) == null ? void 0 : _a.values)) return 16 * 1024 * 1024;
    let bytes = 65536;
    const seen = /* @__PURE__ */ new Set();
    for (const state of page._intentStates.values()) {
      const list = state.operatorList;
      bytes += (((_b = list == null ? void 0 : list.fnArray) == null ? void 0 : _b.length) || 0) * 32;
      for (const args of (list == null ? void 0 : list.argsArray) || []) {
        let image = args == null ? void 0 : args[0];
        if (typeof image === "string") {
          if (seen.has(image)) continue;
          seen.add(image);
          try {
            image = ((_c = page.objs) == null ? void 0 : _c.has(image)) ? page.objs.get(image) : ((_d = page.commonObjs) == null ? void 0 : _d.has(image)) ? page.commonObjs.get(image) : null;
          } catch (_) {
            image = null;
          }
        } else if (image && typeof image === "object") {
          if (seen.has(image)) continue;
          seen.add(image);
        }
        const width = (image == null ? void 0 : image.width) || ((_e = image == null ? void 0 : image.bitmap) == null ? void 0 : _e.width);
        const height = (image == null ? void 0 : image.height) || ((_f = image == null ? void 0 : image.bitmap) == null ? void 0 : _f.height);
        if (Number.isFinite(width) && Number.isFinite(height) && width > 0 && height > 0) {
          bytes += Math.min(512 * 1024 * 1024, Math.max(width * height * 4, image.dataLen || 0));
        }
      }
    }
    return bytes;
  }
  const PDF_IMAGE_CANVAS_BYTES = 64 * 1024 * 1024;
  const PDF_SNAPSHOT_MAX_PIXELS = 2e6;
  function pdfCanvasPlan(viewport, pixelRatio, maxPixels = 8e6) {
    const { width, height } = viewport;
    if (![width, height].every((value) => Number.isFinite(value) && value > 0)) {
      throw new RangeError("Invalid PDF page geometry");
    }
    const density = Number.isFinite(pixelRatio) && pixelRatio > 0 ? pixelRatio : 1;
    const pixels = Math.min(
      density,
      8192 / width,
      8192 / height,
      Math.sqrt((maxPixels - 32768) / (width * height))
    );
    return {
      pixels,
      canvasWidth: Math.max(1, Math.ceil(width * pixels)),
      canvasHeight: Math.max(1, Math.ceil(height * pixels))
    };
  }
  function cropPdfSnapshot(canvas, rect, createCanvas) {
    const size = canvas.getBoundingClientRect();
    if (![canvas.width, canvas.height, size.width, size.height, rect.w, rect.h].every((value) => Number.isFinite(value) && value > 0) || ![rect.x, rect.y].every(Number.isFinite)) return null;
    const scaleX = canvas.width / size.width, scaleY = canvas.height / size.height;
    const left = Math.max(0, Math.min(canvas.width, Math.round(rect.x * scaleX)));
    const top = Math.max(0, Math.min(canvas.height, Math.round(rect.y * scaleY)));
    const right = Math.max(left, Math.min(canvas.width, Math.round((rect.x + rect.w) * scaleX)));
    const bottom = Math.max(top, Math.min(canvas.height, Math.round((rect.y + rect.h) * scaleY)));
    if (right === left || bottom === top) return null;
    const output = createCanvas();
    output.width = right - left;
    output.height = bottom - top;
    output.getContext("2d").drawImage(
      canvas,
      left,
      top,
      output.width,
      output.height,
      0,
      0,
      output.width,
      output.height
    );
    return output;
  }
  function encodePdfSnapshot(canvas, isCurrent, Reader = globalThis.FileReader) {
    return new Promise((resolve, reject) => {
      canvas.toBlob((blob) => {
        if (!blob || !isCurrent()) {
          resolve(null);
          return;
        }
        const reader = new Reader();
        reader.onerror = () => reject(new Error("PDF snapshot encoding failed"));
        reader.onload = () => resolve(isCurrent() ? reader.result : null);
        reader.readAsDataURL(blob);
      }, "image/png");
    });
  }
  function paintPdfSnapshotPreview(element, rect) {
    if (!element) return;
    if (!rect || rect.w <= 2 || rect.h <= 2) {
      element.style.display = "none";
      return;
    }
    Object.assign(element.style, {
      display: "block",
      left: `${rect.x}px`,
      top: `${rect.y}px`,
      width: `${rect.w}px`,
      height: `${rect.h}px`
    });
  }
  function createPdfSnapshotMode() {
    let active = false;
    const listeners = /* @__PURE__ */ new Set();
    return {
      getSnapshot: () => active,
      subscribe(listener) {
        listeners.add(listener);
        return () => listeners.delete(listener);
      },
      setActive(value) {
        const next = value === true;
        if (next === active) return;
        active = next;
        for (const listener of listeners) listener();
      }
    };
  }
  const INACTIVE_PDF_SNAPSHOT_MODE = {
    getSnapshot: () => false,
    subscribe: () => () => {
    }
  };
  async function renderSavedSnapshot(doc, number, rect, canvas, longestSide, signal) {
    if (!Number.isInteger(number) || number < 1 || number > doc.numPages || !rect || ![rect.x, rect.y, rect.w, rect.h].every(Number.isFinite) || rect.w <= 0 || rect.h <= 0) throw new RangeError("Invalid snapshot");
    const page = await doc.getPage(number);
    retainPdfPage(page, canvas);
    let task;
    const cancel = () => task == null ? void 0 : task.cancel();
    try {
      if (signal.aborted) return;
      const viewport = page.getViewport({ scale: 1 });
      const x = Math.max(0, rect.x), y = Math.max(0, rect.y);
      const width = Math.min(viewport.width, rect.x + rect.w) - x;
      const height = Math.min(viewport.height, rect.y + rect.h) - y;
      const plan = pdfCanvasPlan(
        { width, height },
        longestSide / Math.max(width, height),
        Math.min(longestSide ** 2, PDF_SNAPSHOT_MAX_PIXELS)
      );
      canvas.width = plan.canvasWidth;
      canvas.height = plan.canvasHeight;
      const s = plan.pixels;
      task = page.render({
        canvasContext: canvas.getContext("2d"),
        viewport,
        transform: [s, 0, 0, s, -x * s, -y * s],
        annotationMode: 0
      });
      signal.addEventListener("abort", cancel);
      await task.promise;
    } finally {
      signal.removeEventListener("abort", cancel);
      releasePdfPage(page, canvas);
    }
  }
  function pdfRectsShareLine(a, b) {
    const overlap = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
    const centerDistance = Math.abs(a.y + a.h / 2 - (b.y + b.h / 2));
    return overlap >= Math.min(a.h, b.h) * 0.35 && centerDistance <= Math.max(a.h, b.h) * 0.6;
  }
  function normalizePdfHighlightRects(rects) {
    const valid = (Array.isArray(rects) ? rects : []).filter((r) => r && [r.x, r.y, r.w, r.h].every(Number.isFinite) && r.w > 0 && r.h > 0).map((r) => ({ x: r.x, y: r.y, w: r.w, h: r.h })).sort((a, b) => b.h - a.h || a.y - b.y || a.x - b.x);
    const lines = [];
    for (const rect of valid) {
      let nearest = null;
      let distance = Infinity;
      for (const line of lines) {
        const reference = line[0];
        const candidate = Math.abs(reference.y + reference.h / 2 - rect.y - rect.h / 2);
        if (candidate < distance && pdfRectsShareLine(reference, rect)) {
          nearest = line;
          distance = candidate;
        }
      }
      if (nearest) nearest.push(rect);
      else lines.push([rect]);
    }
    return lines.flatMap((line) => {
      const merged = [];
      for (const rect of line.sort((a, b) => a.x - b.x)) {
        const previous = merged.at(-1);
        const maxGap = previous ? Math.min(previous.h, rect.h) : 0;
        if (previous && rect.x - (previous.x + previous.w) <= maxGap) {
          const right = Math.max(previous.x + previous.w, rect.x + rect.w);
          const bottom = Math.max(previous.y + previous.h, rect.y + rect.h);
          previous.y = Math.min(previous.y, rect.y);
          previous.w = right - previous.x;
          previous.h = bottom - previous.y;
        } else {
          merged.push({ ...rect });
        }
      }
      return merged;
    }).sort((a, b) => a.y - b.y || a.x - b.x);
  }
  function pdfHighlightAtClientPoint(highlights, renderInfo, wrapperRect, clientX, clientY, { normalizedRects = false } = {}) {
    const scale = Number(renderInfo == null ? void 0 : renderInfo.scale);
    const left = Number(renderInfo == null ? void 0 : renderInfo.tlLeft);
    const wrapperLeft = Number(wrapperRect == null ? void 0 : wrapperRect.left);
    const wrapperTop = Number(wrapperRect == null ? void 0 : wrapperRect.top);
    const x = Number(clientX);
    const y = Number(clientY);
    if (![scale, left, wrapperLeft, wrapperTop, x, y].every(Number.isFinite) || scale <= 0) return null;
    const pdfX = (x - wrapperLeft - left) / scale;
    const pdfY = (y - wrapperTop) / scale;
    const candidates = Array.isArray(highlights) ? highlights : [];
    for (let index = candidates.length - 1; index >= 0; index -= 1) {
      const highlight = candidates[index];
      const rects = normalizedRects ? (highlight == null ? void 0 : highlight.rects) || [] : normalizePdfHighlightRects(highlight == null ? void 0 : highlight.rects);
      const hit = rects.some((rect) => pdfX >= rect.x && pdfX <= rect.x + rect.w && pdfY >= rect.y && pdfY <= rect.y + rect.h);
      if (hit) return highlight;
    }
    return null;
  }
  function buildPdfHighlightIndex(highlights, compare) {
    const sorted = [...highlights].sort(compare), byPage = /* @__PURE__ */ new Map(), sortedByPage = /* @__PURE__ */ new Map(), byId = /* @__PURE__ */ new Map();
    let missingCards = 0;
    const add = (map, highlight) => {
      if (!map.has(highlight.page)) map.set(highlight.page, []);
      map.get(highlight.page).push(highlight);
    };
    for (const highlight of highlights) add(byPage, highlight);
    sorted.forEach((highlight, index) => {
      add(sortedByPage, highlight);
      const id = String(highlight.id || "");
      if (!byId.has(id)) byId.set(id, index);
      const linked = Number(highlight.linked_note_id || 0);
      if (!(Number.isInteger(linked) && linked > 0) && String(highlight.text || "").trim()) missingCards++;
    });
    return { sorted, byPage, sortedByPage, byId, missingCards };
  }
  const display = /* @__PURE__ */ new WeakMap();
  function pdfDisplayHighlights(highlights) {
    if (!display.has(highlights)) display.set(highlights, highlights.map((highlight) => ({
      ...highlight,
      rects: highlight.color === "snapshot" ? highlight.rects : normalizePdfHighlightRects(highlight.rects)
    })));
    return display.get(highlights);
  }
  const MAX_EXTERNAL_URL_CHARS = 4096;
  const PDFJS_LINK_ANNOTATION_TYPE = 2;
  function normalizeExternalHttpUrl(rawUrl) {
    const candidate = String(rawUrl || "").trim();
    if (!candidate || candidate.length > MAX_EXTERNAL_URL_CHARS) return null;
    if (/\s/.test(candidate) || candidate.includes("\\")) return null;
    try {
      const parsed = new URL(candidate);
      if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return null;
      if (!parsed.hostname || parsed.username || parsed.password) return null;
    } catch (_err) {
      return null;
    }
    return candidate;
  }
  function viewportRect(annotation, viewport) {
    if (!Array.isArray(annotation == null ? void 0 : annotation.rect) || annotation.rect.length < 4) return null;
    if (!viewport || typeof viewport.convertToViewportRectangle !== "function") return null;
    let converted;
    try {
      converted = viewport.convertToViewportRectangle(annotation.rect);
    } catch (_err) {
      return null;
    }
    if (!Array.isArray(converted) || converted.length < 4) return null;
    const numbers = converted.slice(0, 4).map(Number);
    if (!numbers.every(Number.isFinite)) return null;
    const [x1, y1, x2, y2] = numbers;
    const left = Math.min(x1, x2);
    const top = Math.min(y1, y2);
    const width = Math.abs(x2 - x1);
    const height = Math.abs(y2 - y1);
    if (width <= 0 || height <= 0) return null;
    return { left, top, width, height };
  }
  async function resolveDestination(pdfDocument, rawDestination) {
    if (!pdfDocument || rawDestination == null) return null;
    try {
      const destination = typeof rawDestination === "string" ? await pdfDocument.getDestination(rawDestination) : rawDestination;
      if (!Array.isArray(destination) || destination.length === 0) return null;
      const pageReference = destination[0];
      const pageIndex = Number.isInteger(pageReference) ? pageReference : await pdfDocument.getPageIndex(pageReference);
      const targetPage = Number(pageIndex) + 1;
      const totalPages = Number(pdfDocument.numPages || 0);
      if (!Number.isInteger(targetPage) || targetPage < 1) return null;
      if (totalPages > 0 && targetPage > totalPages) return null;
      return { targetPage, destination };
    } catch (_err) {
      return null;
    }
  }
  async function resolvePdfAnnotationLink(annotation, pdfDocument, viewport) {
    const subtype = String((annotation == null ? void 0 : annotation.subtype) || "");
    const isLinkAnnotation = subtype ? subtype.toLowerCase() === "link" : Number(annotation == null ? void 0 : annotation.annotationType) === PDFJS_LINK_ANNOTATION_TYPE;
    if (!isLinkAnnotation) return null;
    const rect = viewportRect(annotation, viewport);
    if (!rect) return null;
    const externalUrl = normalizeExternalHttpUrl(annotation == null ? void 0 : annotation.url);
    if (externalUrl) {
      return {
        kind: "external",
        url: externalUrl,
        label: String((annotation == null ? void 0 : annotation.title) || (annotation == null ? void 0 : annotation.contents) || externalUrl).slice(0, 240),
        ...rect
      };
    }
    const target = await resolveDestination(pdfDocument, annotation == null ? void 0 : annotation.dest);
    if (!target) return null;
    return {
      kind: "internal",
      ...target,
      label: String((annotation == null ? void 0 : annotation.title) || (annotation == null ? void 0 : annotation.contents) || "").slice(0, 240),
      ...rect
    };
  }
  const tags = /* @__PURE__ */ new Set(["p", "br", "b", "i", "u", "s", "ul", "ol", "li", "a"]);
  const entities = { "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&#x27;": "'" };
  const decode = (text) => text.replace(/&(?:amp|lt|gt|quot|#x27);/g, (value) => entities[value]);
  const hasAnnotationNote = (highlight) => Boolean(String((highlight == null ? void 0 : highlight.note) || "").trim() || String((highlight == null ? void 0 : highlight.note_html) || "").includes("<img "));
  function imageNode(token) {
    const match = /^<img src="(data:image\/(png|jpeg);base64,([A-Za-z0-9+/]+={0,2}))" width="([1-9]\d{0,2})" height="([1-9]\d{0,2})" alt=""(?: style="float:(left|right)")?>$/.exec(token);
    if (!match || match[3].length > 109228) return null;
    let data;
    try {
      data = atob(match[3]);
    } catch {
      return null;
    }
    if (data.length > 81920) return null;
    const byte = (index) => data.charCodeAt(index);
    const short = (index) => byte(index) * 256 + byte(index + 1);
    const long = (index) => short(index) * 65536 + short(index + 2);
    let width = 0, height = 0;
    if (match[2] === "png" && data.startsWith("PNG\r\n\n\0\0\0\rIHDR") && data.length >= 45 && data.endsWith("\0\0\0\0IEND®B`")) {
      width = long(16);
      height = long(20);
    } else if (match[2] === "jpeg" && data.startsWith("ÿØ") && data.endsWith("ÿÙ")) {
      for (let offset = 2; offset + 4 <= data.length; ) {
        const size = short(offset + 2), marker = byte(offset + 1);
        if (byte(offset) !== 255 || size < 2 || offset + 2 + size > data.length) break;
        if ((marker === 192 || marker === 194) && size >= 8) {
          height = short(offset + 5);
          width = short(offset + 7);
          break;
        }
        offset += size + 2;
      }
    }
    const displayWidth = Number(match[4]), displayHeight = Number(match[5]);
    if (Math.min(width, height) < 1 || Math.max(width, height) > 960 || displayWidth > 640 || displayHeight > 960) return null;
    return {
      tag: "img",
      src: match[1],
      width: displayWidth,
      height: displayHeight,
      ...match[6] ? { float: match[6] } : {},
      children: []
    };
  }
  function annotationNoteTree(note, html) {
    const markup = String(html || "");
    if (!markup || markup.length > 262144) return null;
    const root = { children: [] }, stack = [root];
    let plain = "", images = 0;
    for (const token of markup.match(/<[^>]*>|[^<]+|</g) || []) {
      if (!token.startsWith("<")) {
        const text = decode(token);
        stack.at(-1).children.push(text);
        plain += text;
        continue;
      }
      if (token.startsWith("<img ")) {
        const node2 = imageNode(token);
        if (!node2 || ++images > 4) return null;
        stack.at(-1).children.push(node2);
        continue;
      }
      const closing = /^<\/(\w+)>$/.exec(token);
      if (closing) {
        if (stack.length === 1 || stack.at(-1).tag !== closing[1]) return null;
        if (closing[1] === "p" || closing[1] === "li") plain += "\n";
        stack.pop();
        continue;
      }
      const color = /^<span style="color:(#[0-9a-f]{6})">$/.exec(token);
      if (color) {
        if (stack.length > 64) return null;
        const node2 = { tag: "span", color: color[1], children: [] };
        stack.at(-1).children.push(node2);
        stack.push(node2);
        continue;
      }
      const opening = /^<(\w+)(?: href="([^"]*)")?(?: align="(left|center|right)")?>$/.exec(token);
      if (!opening || !tags.has(opening[1]) || stack.length > 64) return null;
      const tag = opening[1], node = { tag, children: [] };
      if (opening[3]) {
        if (tag !== "p") return null;
        node.align = opening[3];
      }
      if (tag === "a") {
        node.href = normalizeExternalHttpUrl(decode(opening[2] || ""));
        if (!node.href) return null;
      } else if (opening[2] !== void 0) return null;
      stack.at(-1).children.push(node);
      if (tag === "br") plain += "\n";
      else stack.push(node);
    }
    if (stack.length !== 1 || plain.replace(/\u00a0/g, " ").trim() !== String(note || "").trim()) return null;
    return root.children;
  }
  const TOOLTIP_MARGIN = 12;
  const TOOLTIP_GAP = 16;
  const TOOLTIP_WIDTH = 440;
  const TOOLTIP_MAX_HEIGHT = 520;
  const TOOLTIP_CLOSE_DELAY = 180;
  function pdfHighlightTooltipLayout(anchor, viewportWidth, viewportHeight) {
    const viewWidth = Math.max(1, Number(viewportWidth) || 1);
    const viewHeight = Math.max(1, Number(viewportHeight) || 1);
    const x = Number.isFinite(Number(anchor == null ? void 0 : anchor.x)) ? Number(anchor.x) : 0;
    const y = Number.isFinite(Number(anchor == null ? void 0 : anchor.y)) ? Number(anchor.y) : 0;
    const width = Math.max(1, Math.min(TOOLTIP_WIDTH, viewWidth - TOOLTIP_MARGIN * 2));
    const left = Math.max(
      TOOLTIP_MARGIN,
      Math.min(x + 14, viewWidth - width - TOOLTIP_MARGIN)
    );
    if (y <= viewHeight / 2) {
      const top = Math.max(TOOLTIP_MARGIN, Math.min(y + TOOLTIP_GAP, viewHeight - TOOLTIP_MARGIN));
      return {
        left,
        top,
        width,
        maxHeight: Math.max(1, Math.min(TOOLTIP_MAX_HEIGHT, viewHeight - top - TOOLTIP_MARGIN))
      };
    }
    const bottom = Math.max(
      TOOLTIP_MARGIN,
      Math.min(viewHeight - y + TOOLTIP_GAP, viewHeight - TOOLTIP_MARGIN)
    );
    return {
      left,
      bottom,
      width,
      maxHeight: Math.max(1, Math.min(TOOLTIP_MAX_HEIGHT, viewHeight - bottom - TOOLTIP_MARGIN))
    };
  }
  function pdfHighlightTooltipSurfaceStyle(anchor, viewportWidth, viewportHeight) {
    return {
      ...pdfHighlightTooltipLayout(anchor, viewportWidth, viewportHeight),
      overflowY: "auto",
      overflowX: "hidden",
      overscrollBehavior: "contain",
      pointerEvents: "auto"
    };
  }
  function createPdfHighlightTooltip({
    schedule = (run) => window.requestAnimationFrame(run),
    cancel = (id) => window.cancelAnimationFrame(id),
    delay = (run, ms) => globalThis.setTimeout(run, ms),
    cancelDelay = (id) => globalThis.clearTimeout(id)
  } = {}) {
    const listeners = /* @__PURE__ */ new Set();
    let value = null, position = null, frame = null, closeTimer = null;
    const publish = (next) => {
      value = next;
      for (const listener of listeners) listener();
    };
    const stopMove = () => {
      if (frame !== null) cancel(frame);
      frame = null;
      position = null;
    };
    const cancelHide = () => {
      if (closeTimer !== null) cancelDelay(closeTimer);
      closeTimer = null;
    };
    const hide = () => {
      cancelHide();
      stopMove();
      if (value) publish(null);
    };
    const scheduleHide = () => {
      cancelHide();
      closeTimer = delay(() => {
        closeTimer = null;
        hide();
      }, TOOLTIP_CLOSE_DELAY);
    };
    return {
      subscribe(listener) {
        listeners.add(listener);
        return () => listeners.delete(listener);
      },
      getSnapshot: () => value,
      show(highlight, event) {
        const note = String((highlight == null ? void 0 : highlight.note) || "").trim();
        if (!hasAnnotationNote(highlight)) return;
        cancelHide();
        stopMove();
        publish({
          id: String(highlight.id || ""),
          note,
          ...highlight.note_html ? { html: String(highlight.note_html) } : {},
          x: Number((event == null ? void 0 : event.clientX) || 0),
          y: Number((event == null ? void 0 : event.clientY) || 0)
        });
      },
      move(event) {
        if (!value) return;
        position = { x: Number((event == null ? void 0 : event.clientX) ?? value.x), y: Number((event == null ? void 0 : event.clientY) ?? value.y) };
        if (frame === null) frame = schedule(() => {
          frame = null;
          if (value && position) publish({ ...value, ...position });
          position = null;
        });
      },
      cancelHide,
      scheduleHide,
      hide
    };
  }
  function mathElement(node, key) {
    if (typeof node === "string") return node;
    return reactExports.createElement(node.tag, { ...node.props, key }, node.children.map(mathElement));
  }
  function renderText(text, budget) {
    if (!window.incrementoAnnotationMath || !budget.left) return text;
    const parts = [];
    let start = 0;
    for (const match of text.matchAll(/\\\(([^\n]{1,4096}?)\\\)|\\\[([^\n]{1,4096}?)\\\]/g)) {
      if (!budget.left) break;
      budget.left--;
      try {
        const math = window.incrementoAnnotationMath((match[1] ?? match[2]).trim(), match[2] !== void 0);
        if (!math) continue;
        parts.push(text.slice(start, match.index), mathElement(math, match.index));
        start = match.index + match[0].length;
      } catch {
      }
    }
    return start ? [...parts, text.slice(start)] : text;
  }
  function AnnotationNote({ note, html, onOpenLink }) {
    const { tree, plain } = reactExports.useMemo(() => {
      const budget = { left: 64 };
      const prepare = (node) => typeof node === "string" ? { text: renderText(node, budget) } : { ...node, children: node.children.map(prepare) };
      const nodes = annotationNoteTree(note, html);
      return nodes ? { tree: nodes.map(prepare) } : { plain: renderText(String(note || ""), budget) };
    }, [note, html]);
    const root = reactExports.useRef(null);
    const [compact, setCompact] = reactExports.useState(false);
    const hasFloat = Boolean(tree && String(html || "").includes(' style="float:'));
    reactExports.useLayoutEffect(() => {
      if (!hasFloat || !root.current) return;
      const measure = () => {
        if (root.current) setCompact(root.current.getBoundingClientRect().width < 360);
      };
      measure();
      const observer = new ResizeObserver(measure);
      observer.observe(root.current);
      return () => observer.disconnect();
    }, [hasFloat]);
    if (!tree) {
      return /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: { whiteSpace: "pre-wrap" }, children: plain });
    }
    const render = (node, key) => {
      if ("text" in node) return node.text;
      const props = { key };
      let tag = node.tag;
      if (tag === "span") props.style = { color: node.color };
      if (tag === "p") props.style = {
        margin: "0 0 4px",
        whiteSpace: "pre-wrap",
        ...node.align ? { textAlign: node.align, clear: "both" } : {}
      };
      if (tag === "ul" || tag === "ol") props.style = { margin: "4px 0", paddingLeft: 22 };
      if (tag === "img") {
        Object.assign(props, {
          src: node.src,
          width: node.width,
          height: node.height,
          alt: "",
          style: { maxWidth: "100%", height: "auto", aspectRatio: `${node.width} / ${node.height}`, verticalAlign: "middle" }
        });
        if (node.float) Object.assign(props.style, compact ? { display: "block", float: "none", margin: "0 auto 8px" } : { float: node.float, margin: node.float === "left" ? "0 10px 6px 0" : "0 0 6px 10px" });
      }
      if (tag === "a") {
        props.style = { color: "inherit", textDecoration: "underline" };
        props.title = node.href;
        if (onOpenLink) {
          props.href = node.href;
          props.onClick = (event) => {
            event.preventDefault();
            event.stopPropagation();
            if (event.nativeEvent.isTrusted) onOpenLink(node.href);
          };
        } else tag = "span";
      }
      return reactExports.createElement(tag, props, tag === "br" || tag === "img" ? void 0 : node.children.map(render));
    };
    return /* @__PURE__ */ jsxRuntimeExports.jsx("div", { ref: root, style: { display: "flow-root", overflowWrap: "anywhere" }, children: tree.map(render) });
  }
  function PdfHighlightTooltip({ tooltip }) {
    const note = reactExports.useSyncExternalStore(tooltip.subscribe, tooltip.getSnapshot);
    if (!note) return null;
    const surface = pdfHighlightTooltipSurfaceStyle(note, window.innerWidth, window.innerHeight);
    return /* @__PURE__ */ jsxRuntimeExports.jsx(
      "div",
      {
        role: "tooltip",
        onPointerEnter: tooltip.cancelHide,
        onPointerLeave: tooltip.scheduleHide,
        onWheel: (event) => event.stopPropagation(),
        onPointerDown: (event) => event.stopPropagation(),
        style: {
          position: "fixed",
          ...surface,
          boxSizing: "border-box",
          scrollbarGutter: "stable",
          padding: "10px 12px",
          background: "rgba(20,20,20,0.96)",
          border: "1px solid rgba(147,197,253,0.45)",
          borderRadius: 6,
          color: "rgb(219,234,254)",
          fontSize: 12,
          lineHeight: 1.4,
          boxShadow: "0 8px 18px rgba(0,0,0,0.35)",
          textAlign: "left",
          cursor: "default",
          zIndex: 120
        },
        children: /* @__PURE__ */ jsxRuntimeExports.jsx(AnnotationNote, { note: note.note, html: note.html })
      }
    );
  }
  var reactDomExports = requireReactDom();
  function normalizePdfPageLabels(labels, totalPages) {
    if (!Array.isArray(labels) || labels.length !== totalPages || totalPages < 1) return null;
    if (labels.some((label) => typeof label !== "string" || label.length > 128 || /[\u0000-\u001f\u007f]/u.test(label))) return null;
    return labels.map((label) => label.trim());
  }
  function pdfPageLabelsMessage(cardId, filename, labels) {
    if (!Number.isInteger(cardId) || cardId <= 0 || typeof filename !== "string" || !filename || filename.length > 4096) return "";
    if (labels !== null && (!Array.isArray(labels) || labels.length > 2e4 || !normalizePdfPageLabels(labels, labels.length))) return "";
    const message = "incremento_pdf_page_labels:" + JSON.stringify({ cardId, filename, labels });
    return message.length <= 1e6 ? message : "";
  }
  function pdfPageLocation(page, totalPages, labels, tr) {
    if (!totalPages) return tr("reader_pdf_loading");
    const label = labels == null ? void 0 : labels[page - 1];
    return label ? tr("reader_page_location_labeled", { label, current: page, total: totalPages }) : tr("reader_page_location", { current: page, total: totalPages });
  }
  function annotatePdfTextStyles(textDivs, textContent, commonObjs) {
    var _a, _b, _c, _d;
    const items = (_a = textContent == null ? void 0 : textContent.items) == null ? void 0 : _a.filter((item) => typeof (item == null ? void 0 : item.str) === "string");
    if (!Array.isArray(textDivs) || !items || textDivs.length !== items.length || textDivs.some((div, index) => div.textContent !== items[index].str)) return false;
    for (let index = 0; index < items.length; index += 1) {
      let font;
      try {
        font = (_b = commonObjs == null ? void 0 : commonObjs.get) == null ? void 0 : _b.call(commonObjs, items[index].fontName);
      } catch {
        font = null;
      }
      const name = String((font == null ? void 0 : font.name) || (font == null ? void 0 : font.fallbackName) || "");
      const weight = Number((_c = font == null ? void 0 : font.cssFontInfo) == null ? void 0 : _c.fontWeight);
      const bold = !!((font == null ? void 0 : font.bold) || (font == null ? void 0 : font.black) || weight >= 600 || /(?:bold|black|heavy|semibold)/i.test(name));
      const italic = !!((font == null ? void 0 : font.italic) || ((_d = font == null ? void 0 : font.cssFontInfo) == null ? void 0 : _d.italicAngle) || /(?:italic|oblique)/i.test(name));
      if (bold) textDivs[index].dataset.incBold = "1";
      if (italic) textDivs[index].dataset.incItalic = "1";
    }
    return true;
  }
  function normalizedRuns(rawRuns) {
    const runs = [];
    const append = (character, bold, italic) => {
      const last = runs.at(-1);
      if (last && last.bold === bold && last.italic === italic) last.text += character;
      else runs.push({ text: character, bold, italic });
    };
    let horizontalSpace = false;
    for (const run of rawRuns) {
      for (const char of run.text) {
        if (/[ \t\u00a0]/.test(char)) {
          if (!horizontalSpace) append(" ", run.bold, run.italic);
          horizontalSpace = true;
        } else {
          append(char, run.bold, run.italic);
          horizontalSpace = false;
        }
      }
    }
    while (runs.length && /^\s/.test(runs[0].text)) {
      runs[0].text = runs[0].text.slice(1);
      if (!runs[0].text) runs.shift();
    }
    while (runs.length && /\s$/.test(runs.at(-1).text)) {
      runs.at(-1).text = runs.at(-1).text.slice(0, -1);
      if (!runs.at(-1).text) runs.pop();
    }
    return runs;
  }
  function selectionFormatted(selection, textLayer) {
    var _a, _b;
    if (!(selection == null ? void 0 : selection.rangeCount) || !textLayer) return { text: "", runs: [] };
    try {
      const range = selection.getRangeAt(0);
      if (!textLayer.contains(range.commonAncestorContainer)) return { text: "", runs: [] };
      const doc = textLayer.ownerDocument;
      const walker = doc.createTreeWalker(textLayer, 4);
      let node;
      const rawRuns = [];
      let text = "";
      const append = (piece, bold = false, italic = false) => {
        if (!piece) return;
        const last = rawRuns.at(-1);
        if (last && last.bold === bold && last.italic === italic) last.text += piece;
        else rawRuns.push({ text: piece, bold, italic });
        text += piece;
      };
      let previous = null;
      let line = null;
      while (node = walker.nextNode()) {
        if (!range.intersectsNode(node)) continue;
        const start = node === range.startContainer ? range.startOffset : 0;
        const end = node === range.endContainer ? range.endOffset : node.textContent.length;
        const piece = node.textContent.slice(start, end);
        if (!piece) continue;
        const part = doc.createRange();
        part.setStart(node, start);
        part.setEnd(node, end);
        const bounds = part.getBoundingClientRect();
        const rect = { x: bounds.left, y: bounds.top, w: bounds.width, h: bounds.height };
        const sameLine = line && pdfRectsShareLine(line.reference, rect);
        if (previous && /\S/.test(piece) && !/\s$/.test(text) && !/^\s/.test(piece)) {
          const gap = rect.x - (previous.x + previous.w);
          if (!sameLine && (/^[»›•▪◦]/u.test(piece) || rect.y - line.bottom > Math.max(line.bottom - line.top, rect.h) * 0.85)) {
            append("\n\n");
          } else if (!sameLine && new RegExp("\\p{L}-$", "u").test(text) && new RegExp("^\\p{Ll}", "u").test(piece)) {
            const last = rawRuns.at(-1);
            last.text = last.text.slice(0, -1);
            if (!last.text) rawRuns.pop();
            text = text.slice(0, -1);
          } else if (!sameLine || gap > Math.min(previous.h, rect.h) * 0.1) {
            const joinedText = joinPdfTextParts(text, piece);
            if (joinedText !== text + piece) append(" ");
          }
        }
        let element = node.parentNode;
        let bold = false;
        let italic = false;
        while (element && element !== textLayer) {
          bold || (bold = ((_a = element.dataset) == null ? void 0 : _a.incBold) === "1");
          italic || (italic = ((_b = element.dataset) == null ? void 0 : _b.incItalic) === "1");
          element = element.parentNode;
        }
        append(piece, bold, italic);
        if (/\S/.test(piece) && rect.w > 0 && rect.h > 0) {
          previous = rect;
          line = sameLine ? {
            reference: rect.h > line.reference.h ? rect : line.reference,
            top: Math.min(line.top, rect.y),
            bottom: Math.max(line.bottom, rect.y + rect.h)
          } : { reference: rect, top: rect.y, bottom: rect.y + rect.h };
        }
      }
      const runs = normalizedRuns(rawRuns);
      return { text: runs.map((run) => run.text).join(""), runs };
    } catch {
      const text = (selection.toString() || "").trim();
      return { text, runs: text ? [{ text, bold: false, italic: false }] : [] };
    }
  }
  function selectionCleaned(selection, textLayer) {
    return selectionFormatted(selection, textLayer).text;
  }
  const MAX_ENTRIES = 2e3;
  const MAX_DEPTH = 12;
  async function loadPdfContents(doc, isCurrent = () => true) {
    const result = [];
    const seen = /* @__PURE__ */ new Set();
    const destinations = /* @__PURE__ */ new Map();
    try {
      const outline = await doc.getOutline();
      const pending = (Array.isArray(outline) ? outline : []).slice(0, MAX_ENTRIES).reverse().map((node) => ({ node, depth: 0 }));
      let visited = 0;
      while (pending.length && visited++ < MAX_ENTRIES && isCurrent()) {
        const { node, depth } = pending.pop();
        if (!node || seen.has(node)) continue;
        seen.add(node);
        try {
          let dest = node.dest;
          if (typeof dest === "string") {
            if (!destinations.has(dest)) destinations.set(dest, await doc.getDestination(dest));
            dest = destinations.get(dest);
          }
          if (Array.isArray(dest) && dest.length) {
            const index = Number.isInteger(dest[0]) ? dest[0] : await doc.getPageIndex(dest[0]);
            if (Number.isInteger(index) && index >= 0 && index < doc.numPages) {
              const title = String(node.title || "").trim().slice(0, 240);
              if (title) result.push({ id: result.length, title, depth, page: index + 1, destination: dest });
            }
          }
        } catch (_) {
        }
        if (depth < MAX_DEPTH && Array.isArray(node.items)) {
          for (let i = Math.min(node.items.length, MAX_ENTRIES - visited - pending.length) - 1; i >= 0; --i) {
            pending.push({ node: node.items[i], depth: depth + 1 });
          }
        }
      }
    } catch (_) {
    }
    return isCurrent() ? result : [];
  }
  async function resolvePdfContentsLocation(doc, entry) {
    var _a;
    if (!entry || !Number.isInteger(entry.page) || entry.page < 1 || entry.page > doc.numPages) return null;
    let pageFraction = 0;
    const dest = entry.destination;
    const type = (_a = dest == null ? void 0 : dest[1]) == null ? void 0 : _a.name;
    const top = type === "XYZ" ? dest[3] : type === "FitH" || type === "FitBH" ? dest[2] : type === "FitR" ? dest[5] : null;
    if (Number.isFinite(top)) {
      try {
        const pg = await doc.getPage(entry.page);
        const viewport = pg.getViewport({ scale: 1 });
        const [, y] = viewport.convertToViewportPoint(0, top);
        pageFraction = Math.max(0, Math.min(y / viewport.height, 1));
      } catch (_) {
      }
    }
    return { page: entry.page, pageFraction };
  }
  function decodePdfByteRange(encoded, target, decode2 = atob) {
    if (typeof target.setFromBase64 === "function") {
      const result = target.setFromBase64(encoded, { lastChunkHandling: "strict" });
      if (result.read !== encoded.length || result.written !== target.length) throw new Error("Invalid PDF byte count");
      return;
    }
    const text = decode2(encoded);
    if (text.length !== target.length) throw new Error("Invalid PDF byte count");
    for (let index = 0; index < text.length; index++) target[index] = text.charCodeAt(index);
  }
  function createPdfByteRangeTransport(lib, metadata, send, onError, host = window) {
    const { token, cardId, length, chunkSize } = metadata;
    if (typeof token !== "string" || !Number.isSafeInteger(length) || length <= 0 || chunkSize !== 262144 || !Number.isSafeInteger(cardId) || cardId <= 0) {
      throw new Error("Invalid PDF byte source");
    }
    const range = new lib.PDFDataRangeTransport(length, new Uint8Array(0), true);
    const queued = [], pending = /* @__PURE__ */ new Map();
    let retired = false, nextId = 0;
    const previous = host.incrementoReceivePdfRange;
    const abort = () => {
      retired = true;
      queued.length = 0;
      pending.clear();
      if (host.incrementoReceivePdfRange === receive) {
        if (previous) host.incrementoReceivePdfRange = previous;
        else delete host.incrementoReceivePdfRange;
      }
    };
    const fail = () => {
      if (!retired) {
        abort();
        onError(new Error("PDF range unavailable"));
      }
    };
    const drain = () => {
      while (!retired && queued.length && pending.size < 2) {
        const request = { ...queued.shift(), requestId: ++nextId, cardId, token };
        pending.set(request.requestId, request);
        const { begin, end, requestId } = request;
        try {
          send("incremento_pdf_range:" + JSON.stringify({ begin, end, requestId, cardId, token }));
        } catch (_) {
          fail();
        }
      }
    };
    const receive = (payload) => {
      if (retired || (payload == null ? void 0 : payload.token) !== token) return;
      const request = pending.get(payload.requestId);
      if (!request) return;
      if (payload.error || payload.begin !== request.begin || typeof payload.data !== "string" || payload.data.length > Math.ceil(chunkSize / 3) * 4) {
        fail();
        return;
      }
      try {
        const group = request.group;
        const offset = request.begin - group.begin;
        decodePdfByteRange(payload.data, group.bytes.subarray(offset, offset + request.end - request.begin), host.atob);
        pending.delete(payload.requestId);
        group.received += request.end - request.begin;
        if (group.received === group.bytes.length) range.onDataRange(group.begin, group.bytes);
        drain();
      } catch (_) {
        fail();
      }
    };
    host.incrementoReceivePdfRange = receive;
    range.abort = abort;
    range.requestDataRange = (begin, end) => {
      if (retired) return;
      if (!Number.isSafeInteger(begin) || !Number.isSafeInteger(end) || begin < 0 || end > length || begin >= end) {
        fail();
        return;
      }
      const group = { begin, bytes: new Uint8Array(end - begin), received: 0 };
      for (let offset = begin + Math.floor((end - begin - 1) / chunkSize) * chunkSize; offset >= begin; offset -= chunkSize) {
        queued.unshift({ begin: offset, end: Math.min(end, offset + chunkSize), group });
      }
      drain();
    };
    return range;
  }
  function createPdfPageWindow(doc, {
    schedule,
    cancel,
    createCanvas = () => document.createElement("canvas"),
    maxBytes = 64 * 1024 * 1024,
    estimateBytes = estimatePdfPageBytes
  }) {
    const held = /* @__PURE__ */ new Map();
    const owner = {};
    let generation = 0, timer = null, busy = false, active = false, closed = false, center = 1;
    let visible = true;
    let pending = [];
    let warming = null;
    const remove = (number, page) => {
      held.delete(number);
      releasePdfPage(page, owner);
    };
    const bytes = () => [...held.values()].reduce((total, page) => total + estimateBytes(page), 0);
    const trim = () => {
      let memoryPressure = false;
      for (const [number, page] of [...held].sort(([a], [b]) => Math.abs(b - center) - Math.abs(a - center))) {
        if (number === center) continue;
        const overBudget = bytes() > maxBytes;
        if (!visible || Math.abs(number - center) > 5 || overBudget) {
          memoryPressure || (memoryPressure = overBudget);
          remove(number, page);
        }
      }
      return memoryPressure;
    };
    const pause = (requestedPage = null) => {
      var _a;
      ++generation;
      active = false;
      if (timer !== null) cancel(timer);
      timer = null;
      pending = [];
      if (warming) {
        warming.requested = warming.number === requestedPage;
        if (!warming.requested) {
          try {
            (_a = warming.task) == null ? void 0 : _a.cancel();
          } catch (_) {
          }
        }
      }
    };
    const enqueue = () => {
      if (closed || !visible || !active || busy || timer !== null || !pending.length) return;
      if (bytes() + 8 * 1024 * 1024 > maxBytes) {
        pending = [];
        return;
      }
      timer = schedule(async () => {
        var _a;
        timer = null;
        if (!active || closed) return;
        const token = generation, number = pending.shift();
        busy = true;
        let page, canvas;
        const preparation = {};
        const job = { number, task: null, requested: false };
        warming = job;
        const stillUseful = () => !closed && (job.requested || token === generation && active);
        try {
          page = await doc.getPage(number);
          if (!stillUseful()) return;
          retainPdfPage(page, preparation);
          if (typeof page.render === "function") {
            const base = page.getViewport({ scale: 1 });
            const viewport = page.getViewport({ scale: Math.min(32 / base.width, 32 / base.height) });
            canvas = createCanvas();
            canvas.width = Math.max(1, Math.ceil(viewport.width));
            canvas.height = Math.max(1, Math.ceil(viewport.height));
            job.task = page.render({ canvasContext: canvas.getContext("2d"), viewport });
            await job.task.promise;
          } else await ((_a = page.getOperatorList) == null ? void 0 : _a.call(page));
          if (stillUseful()) {
            retainPdfPage(page, owner);
            held.set(number, page);
            if (trim()) pending = [];
          }
        } catch (_) {
        } finally {
          warming = null;
          if (canvas) canvas.width = canvas.height = 0;
          if (page) releasePdfPage(page, preparation);
          busy = false;
          enqueue();
        }
      });
    };
    return {
      pause,
      has: (page) => held.get(page.pageNumber) === page,
      display(page) {
        if (closed) return;
        pause();
        active = true;
        center = page.pageNumber;
        retainPdfPage(page, owner);
        held.set(center, page);
        trim();
        for (let distance = 1; distance <= 5; distance++) {
          for (const number of [center + distance, center - distance]) {
            if (number >= 1 && number <= doc.numPages && !held.has(number)) pending.push(number);
          }
        }
        enqueue();
      },
      setVisible(value) {
        visible = Boolean(value);
        if (!visible) {
          pause();
          trim();
        } else if (held.has(center)) this.display(held.get(center));
      },
      dispose() {
        pause();
        closed = true;
        for (const page of held.values()) releasePdfPage(page, owner);
        held.clear();
      }
    };
  }
  const DEFAULT_WORKER_SRC = "/_addons/incremento/web/pdfjs/pdf.worker.min.js";
  const ZOOM_STEP = 0.1;
  const ZOOM_MIN = 0.25;
  const ZOOM_MAX = 4;
  const POLL_MS = 100;
  const POLL_MAX = 20;
  function resolveWorkerSrc(rawWorkerSrc) {
    const fallback = DEFAULT_WORKER_SRC;
    const candidate = String(rawWorkerSrc || fallback).trim();
    if (!candidate) {
      return fallback;
    }
    try {
      return new URL(candidate, window.location.href).toString();
    } catch (_err) {
      return fallback;
    }
  }
  function usePdfRender() {
    const [page, setPage] = reactExports.useState(1);
    const [totalPages, setTotalPages] = reactExports.useState(0);
    const [pageLabels, setPageLabels] = reactExports.useState(null);
    const [zoom, setZoom] = reactExports.useState(1);
    const [error, setError] = reactExports.useState("");
    const [renderInfo, setRenderInfo] = reactExports.useState({ scale: 1, tlLeft: 0 });
    const [readPage, setReadPage] = reactExports.useState(0);
    const [linkAnnotations, setLinkAnnotations] = reactExports.useState([]);
    const [contents, setContents] = reactExports.useState([]);
    const [contentsReady, setContentsReady] = reactExports.useState(false);
    const pdfDocRef = reactExports.useRef(null);
    const busyRef = reactExports.useRef(false);
    const activeCvsRef = reactExports.useRef("a");
    const cardIdRef = reactExports.useRef(null);
    const filenameRef = reactExports.useRef(null);
    const pageRef = reactExports.useRef(1);
    const zoomRef = reactExports.useRef(1);
    const lastScaleRef = reactExports.useRef(1);
    const readPageRef = reactExports.useRef(0);
    const canvasARef = reactExports.useRef(null);
    const canvasBRef = reactExports.useRef(null);
    const containerRef = reactExports.useRef(null);
    const textLayerRef = reactExports.useRef(null);
    const renderSequenceRef = reactExports.useRef(0);
    const loadSequenceRef = reactExports.useRef(0);
    const loadingTaskRef = reactExports.useRef(null);
    const loadMetadataRef = reactExports.useRef(null);
    const documentDisplayRef = reactExports.useRef(null);
    const pageWindowRef = reactExports.useRef(null);
    const pendingRenderRef = reactExports.useRef(null);
    const renderTaskRef = reactExports.useRef(null);
    const snapshotTaskRef = reactExports.useRef(null);
    const workerPollRef = reactExports.useRef(null);
    const retireRender = reactExports.useCallback(() => {
      var _a, _b, _c, _d;
      ++renderSequenceRef.current;
      pendingRenderRef.current = null;
      (_a = pageWindowRef.current) == null ? void 0 : _a.pause();
      try {
        (_b = renderTaskRef.current) == null ? void 0 : _b.cancel();
      } catch (_) {
      }
      (_c = snapshotTaskRef.current) == null ? void 0 : _c.cancel();
      if ((_d = textLayerRef.current) == null ? void 0 : _d._cancelTextLayer) {
        textLayerRef.current._cancelTextLayer();
        textLayerRef.current._cancelTextLayer = null;
      }
    }, []);
    reactExports.useEffect(() => () => {
      var _a, _b, _c;
      ++loadSequenceRef.current;
      retireRender();
      clearInterval(workerPollRef.current);
      (_a = pageWindowRef.current) == null ? void 0 : _a.dispose();
      pdfDocRef.current = null;
      try {
        (_c = (_b = loadingTaskRef.current) == null ? void 0 : _b.destroy()) == null ? void 0 : _c.catch(() => {
        });
      } catch (_) {
      }
    }, [retireRender]);
    reactExports.useEffect(() => {
      const document2 = window.document;
      if (!(document2 == null ? void 0 : document2.addEventListener)) return;
      const changed = () => {
        var _a;
        return (_a = pageWindowRef.current) == null ? void 0 : _a.setVisible(!document2.hidden);
      };
      document2.addEventListener("visibilitychange", changed);
      return () => document2.removeEventListener("visibilitychange", changed);
    }, []);
    const readerWidth = reactExports.useCallback(() => {
      var _a, _b, _c, _d, _e, _f;
      const viewport = ((_b = (_a = window.document) == null ? void 0 : _a.documentElement) == null ? void 0 : _b.clientWidth) || window.innerWidth || ((_c = containerRef.current) == null ? void 0 : _c.offsetWidth) || 800;
      const margin = ((_f = (_e = (_d = window.document) == null ? void 0 : _d.getElementById) == null ? void 0 : _e.call(_d, "pdf-writing-margin")) == null ? void 0 : _f.offsetWidth) || 0;
      return Math.max(100, viewport - margin);
    }, []);
    const centerTextLayer = reactExports.useCallback((width) => {
      const left = Math.max(0, Math.round((readerWidth() - width) / 2));
      textLayerRef.current.style.left = left + "px";
      return left;
    }, [readerWidth]);
    const renderTextLayer = reactExports.useCallback((pg, viewport, preserveViewport = false) => {
      var _a;
      const tl = textLayerRef.current;
      const lib = window.pdfjsLib;
      if (!tl || !lib) return;
      tl.innerHTML = "";
      tl.style.setProperty("--scale-factor", viewport.scale);
      tl.style.width = viewport.width + "px";
      tl.style.height = viewport.height + "px";
      tl.style.clipPath = "inset(0)";
      const tlLeft = centerTextLayer(viewport.width);
      tl.style.top = "0px";
      tl.style.transform = "none";
      lastScaleRef.current = viewport.scale;
      setRenderInfo({
        scale: viewport.scale,
        tlLeft,
        pageWidth: viewport.width,
        cardId: cardIdRef.current,
        page: pg.pageNumber,
        textReady: false,
        preserveViewport
      });
      try {
        const text = pdfPageTextSource(pg);
        let task = null, cancelled = false;
        const cancelTextLayer = () => {
          cancelled = true;
          try {
            task == null ? void 0 : task.cancel();
          } catch (_) {
          }
        };
        tl._cancelTextLayer = cancelTextLayer;
        const show = (source) => {
          if (cancelled || tl._cancelTextLayer !== cancelTextLayer) return;
          task = new lib.TextLayer({ textContentSource: source, container: tl, viewport });
          Promise.all([task.render(), text.content]).then(([, content]) => {
            if (!cancelled && tl._cancelTextLayer === cancelTextLayer) {
              annotatePdfTextStyles(task.textDivs, content, pg.commonObjs);
              setRenderInfo((current) => ({ ...current, textReady: true }));
            }
          }).catch(() => {
          });
        };
        if (typeof ((_a = text.source) == null ? void 0 : _a.then) === "function") text.source.then(show).catch(() => {
        });
        else show(text.source);
      } catch (_) {
      }
    }, [centerTextLayer]);
    const renderLinkAnnotations = reactExports.useCallback(async (pg, viewport, sequence, pageNumber) => {
      try {
        const annotations = await pg.getAnnotations({ intent: "display" });
        const resolved = await Promise.all(
          (Array.isArray(annotations) ? annotations : []).map(
            (annotation) => resolvePdfAnnotationLink(annotation, pdfDocRef.current, viewport)
          )
        );
        if (sequence === renderSequenceRef.current && Number(pageRef.current) === Number(pageNumber)) {
          setLinkAnnotations(resolved.filter(Boolean));
        }
      } catch (_err) {
        if (sequence === renderSequenceRef.current) setLinkAnnotations([]);
      }
    }, []);
    const renderPage = reactExports.useCallback((num, { fit = false, preserveLinks = false } = {}) => {
      var _a, _b, _c, _d;
      const doc = pdfDocRef.current;
      if (!doc) return;
      (_a = pageWindowRef.current) == null ? void 0 : _a.pause(num);
      const sequence = ++renderSequenceRef.current;
      (_b = snapshotTaskRef.current) == null ? void 0 : _b.cancel();
      pendingRenderRef.current = {
        doc,
        num,
        zoom: zoomRef.current,
        sequence,
        fit,
        cardId: cardIdRef.current
      };
      if (!preserveLinks) setLinkAnnotations([]);
      if ((_c = textLayerRef.current) == null ? void 0 : _c._cancelTextLayer) {
        textLayerRef.current._cancelTextLayer();
        textLayerRef.current._cancelTextLayer = null;
      }
      if (busyRef.current) {
        try {
          (_d = renderTaskRef.current) == null ? void 0 : _d.cancel();
        } catch (_) {
        }
        return;
      }
      busyRef.current = true;
      const drain = async () => {
        var _a2;
        try {
          while (pendingRenderRef.current) {
            const request = pendingRenderRef.current;
            pendingRenderRef.current = null;
            const current = () => request.sequence === renderSequenceRef.current && request.doc === pdfDocRef.current;
            let failure = "reader_page_error";
            let pg, backCvs, displayed = false;
            const renderOwner = {};
            try {
              pg = await request.doc.getPage(request.num);
              retainPdfPage(pg, renderOwner);
              if (!current()) continue;
              const backId = activeCvsRef.current === "a" ? "b" : "a";
              backCvs = backId === "a" ? canvasARef.current : canvasBRef.current;
              const frontCvs = backId === "a" ? canvasBRef.current : canvasARef.current;
              if (!backCvs) continue;
              const scale = request.fit ? Math.max(ZOOM_MIN, Math.min(readerWidth() / pg.getViewport({ scale: 1 }).width, ZOOM_MAX)) : request.zoom;
              const viewport = pg.getViewport({ scale });
              const dpr = window.devicePixelRatio || 1;
              const { pixels, canvasWidth, canvasHeight } = pdfCanvasPlan(viewport, dpr);
              backCvs.width = canvasWidth;
              backCvs.height = canvasHeight;
              backCvs.style.width = viewport.width + "px";
              backCvs.style.height = viewport.height + "px";
              failure = "reader_render_error";
              renderTaskRef.current = pg.render({
                canvasContext: backCvs.getContext("2d"),
                viewport,
                transform: [pixels, 0, 0, pixels, 0, 0]
              });
              await renderTaskRef.current.promise;
              if (!current()) continue;
              const documentDisplay = documentDisplayRef.current;
              documentDisplayRef.current = null;
              reactDomExports.flushSync(() => {
                var _a3;
                backCvs.dataset.pdfCard = String(request.cardId);
                backCvs.dataset.pdfPage = String(request.num);
                backCvs.style.display = "block";
                if (frontCvs) {
                  frontCvs.style.display = "none";
                  frontCvs.width = frontCvs.height = 0;
                }
                activeCvsRef.current = backId;
                displayed = true;
                setError("");
                setPage(request.num);
                setTotalPages(request.doc.numPages);
                if (containerRef.current) containerRef.current.style.height = viewport.height + "px";
                renderTextLayer(pg, viewport, documentDisplay == null ? void 0 : documentDisplay.preserveView);
                if (request.fit) {
                  zoomRef.current = scale;
                  setZoom(scale);
                  window.scrollTo({ top: 0, left: 0, behavior: "instant" });
                }
                (_a3 = documentDisplay == null ? void 0 : documentDisplay.onDisplay) == null ? void 0 : _a3.call(documentDisplay);
              });
              (_a2 = pageWindowRef.current) == null ? void 0 : _a2.display(pg);
              renderLinkAnnotations(pg, viewport, request.sequence, request.num);
              if (request.fit) {
                window.pycmd("incremento_pdf_zoom:" + request.cardId + ":" + scale);
              }
              const loadMetadata = loadMetadataRef.current;
              loadMetadataRef.current = null;
              loadMetadata == null ? void 0 : loadMetadata();
            } catch (_error) {
              if (current()) setError(failure);
            } finally {
              renderTaskRef.current = null;
              if (pg) releasePdfPage(pg, renderOwner);
              if (backCvs && !displayed) backCvs.width = backCvs.height = 0;
            }
          }
        } finally {
          busyRef.current = false;
        }
      };
      void drain();
    }, [readerWidth, renderLinkAnnotations, renderTextLayer]);
    const renderSnapshot = reactExports.useCallback(async (rect, createCanvas) => {
      const doc = pdfDocRef.current;
      const pageNumber = pageRef.current;
      const shown = (activeCvsRef.current === "a" ? canvasARef : canvasBRef).current;
      if (!doc || busyRef.current || snapshotTaskRef.current || Number(shown == null ? void 0 : shown.dataset.pdfCard) !== cardIdRef.current || Number(shown == null ? void 0 : shown.dataset.pdfPage) !== pageNumber) return null;
      const density = Math.max(2, window.devicePixelRatio || 1);
      const plan = pdfCanvasPlan({ width: rect.w, height: rect.h }, density, PDF_SNAPSHOT_MAX_PIXELS);
      const scale = lastScaleRef.current;
      const sequence = renderSequenceRef.current;
      const current = () => sequence === renderSequenceRef.current && doc === pdfDocRef.current;
      if (plan.pixels <= shown.width / shown.getBoundingClientRect().width) {
        return cropPdfSnapshot(shown, rect, createCanvas);
      }
      const owner = {};
      let page2, task, cancelled = false;
      snapshotTaskRef.current = { cancel() {
        cancelled = true;
        task == null ? void 0 : task.cancel();
      } };
      try {
        page2 = await doc.getPage(pageNumber);
        retainPdfPage(page2, owner);
        if (cancelled || !current()) return null;
        const output = createCanvas();
        output.width = plan.canvasWidth;
        output.height = plan.canvasHeight;
        const { pixels } = plan;
        task = page2.render({
          canvasContext: output.getContext("2d"),
          viewport: page2.getViewport({ scale }),
          transform: [pixels, 0, 0, pixels, -rect.x * pixels, -rect.y * pixels]
        });
        await task.promise;
        return !cancelled && current() ? output : null;
      } catch (error2) {
        if (cancelled || !current()) return null;
        throw error2;
      } finally {
        if (page2) releasePdfPage(page2, owner);
        snapshotTaskRef.current = null;
      }
    }, []);
    const doStart = reactExports.useCallback(({ onDisplay = null, preserveView = false } = {}) => {
      var _a, _b, _c;
      const sequence = ++loadSequenceRef.current;
      const cardId = Number(cardIdRef.current);
      const filename = filenameRef.current;
      if (!preserveView) {
        setPageLabels(null);
        setContents([]);
        setContentsReady(false);
        setTotalPages(0);
        setRenderInfo(({ scale, tlLeft, pageWidth }) => ({ scale, tlLeft, pageWidth }));
      }
      documentDisplayRef.current = { onDisplay, preserveView };
      loadMetadataRef.current = null;
      retireRender();
      setError("");
      pdfDocRef.current = null;
      try {
        (_b = (_a = loadingTaskRef.current) == null ? void 0 : _a.destroy()) == null ? void 0 : _b.catch(() => {
        });
      } catch (_) {
      }
      (_c = pageWindowRef.current) == null ? void 0 : _c.dispose();
      pageWindowRef.current = null;
      const lib = window.pdfjsLib;
      lib.GlobalWorkerOptions.workerSrc = resolveWorkerSrc(window._pdfWorkerSrc);
      window._pdfWorkerSrc = null;
      const pdfUrl = window._pdfFileUrl || "/" + encodeURIComponent(filenameRef.current);
      window._pdfFileUrl = null;
      const byteSource = window._incPdfByteRange;
      window._incPdfByteRange = null;
      let task;
      const range = byteSource ? createPdfByteRangeTransport(lib, byteSource, window.pycmd, () => {
        var _a2;
        if (sequence === loadSequenceRef.current) setError("reader_load_error");
        try {
          (_a2 = task == null ? void 0 : task.destroy()) == null ? void 0 : _a2.catch(() => {
          });
        } catch (_) {
        }
      }, window) : null;
      task = lib.getDocument({
        ...range ? { range, rangeChunkSize: byteSource.chunkSize, disableAutoFetch: true, disableStream: true } : { url: pdfUrl },
        // Imported PDFs are untrusted input. Incremento does not need the PDF.js
        // dynamic-code path, so keep it disabled even if a document requests it.
        isEvalSupported: false,
        canvasMaxAreaInBytes: PDF_IMAGE_CANVAS_BYTES
      });
      loadingTaskRef.current = task;
      task.promise.then((doc) => {
        var _a2, _b2, _c2;
        if (sequence !== loadSequenceRef.current) {
          (_a2 = doc.destroy()) == null ? void 0 : _a2.catch(() => {
          });
          return;
        }
        pdfDocRef.current = doc;
        pageWindowRef.current = createPdfPageWindow(doc, {
          schedule: (callback) => setTimeout(callback, 45),
          cancel: clearTimeout
        });
        pageWindowRef.current.setVisible(!((_b2 = window.document) == null ? void 0 : _b2.hidden));
        const total = doc.numPages;
        const startPage = Math.min(Math.max(pageRef.current, 1), total);
        pageRef.current = startPage;
        const current = () => sequence === loadSequenceRef.current;
        loadMetadataRef.current = () => {
          loadPdfContents(doc, current).then((entries) => {
            if (current()) {
              setContents(entries);
              setContentsReady(true);
            }
          });
          Promise.resolve().then(() => doc.getPageLabels()).then((labels) => {
            if (current()) {
              const normalized = normalizePdfPageLabels(labels, total);
              setPageLabels(normalized);
              const message = pdfPageLabelsMessage(cardId, filename, normalized);
              if (message && typeof window.pycmd === "function") window.pycmd(message);
            }
          }).catch(() => {
          });
        };
        const visible = (_c2 = activeCvsRef.current === "a" ? canvasARef.current : canvasBRef.current) == null ? void 0 : _c2.dataset;
        renderPage(startPage, { preserveLinks: preserveView && Number(visible == null ? void 0 : visible.pdfCard) === cardId && Number(visible == null ? void 0 : visible.pdfPage) === startPage });
      }).catch(() => {
        if (sequence === loadSequenceRef.current) setError("reader_load_error");
      });
    }, [renderPage, retireRender]);
    const startViewer = reactExports.useCallback((cardId, filename, startPage, startZoom, startReadPage = 0, onDisplay = null) => {
      retireRender();
      ++loadSequenceRef.current;
      pdfDocRef.current = null;
      clearInterval(workerPollRef.current);
      const normalizedCardId = Number(cardId);
      cardIdRef.current = Number.isFinite(normalizedCardId) && normalizedCardId > 0 ? normalizedCardId : 0;
      filenameRef.current = filename;
      pageRef.current = startPage || 1;
      const savedZoom = parseFloat(startZoom);
      const z = Number.isFinite(savedZoom) && savedZoom > 0 ? savedZoom : 1;
      zoomRef.current = z;
      setZoom(z);
      const rp = parseInt(startReadPage) || 0;
      readPageRef.current = rp;
      setReadPage(rp);
      window._incPdfPending = null;
      if (typeof window.pdfjsLib === "undefined") {
        let attempts = 0;
        const poll = setInterval(() => {
          if (typeof window.pdfjsLib !== "undefined") {
            clearInterval(poll);
            doStart({ onDisplay });
          } else if (++attempts > POLL_MAX) {
            clearInterval(poll);
            setError("PDF.js failed to load.");
          }
        }, POLL_MS);
        workerPollRef.current = poll;
        return;
      }
      doStart({ onDisplay });
    }, [doStart, retireRender]);
    const refreshViewer = reactExports.useCallback((onDisplay) => {
      doStart({ onDisplay, preserveView: true });
    }, [doStart]);
    const nav = reactExports.useCallback((delta, { search = false } = {}) => {
      const doc = pdfDocRef.current;
      if (!doc) return;
      const next = pageRef.current + delta;
      if (next < 1 || next > doc.numPages) return;
      pageRef.current = next;
      window.pycmd("incremento_pdf_nav:" + cardIdRef.current + ":" + next + (search ? ":find" : ""));
      renderPage(next);
    }, [renderPage]);
    const applyZoom = reactExports.useCallback((value) => {
      if (!pdfDocRef.current || !Number.isFinite(value)) return;
      const clamped = Number(Math.max(ZOOM_MIN, Math.min(value, ZOOM_MAX)).toFixed(4));
      if (clamped === zoomRef.current) return;
      zoomRef.current = clamped;
      setZoom(clamped);
      renderPage(pageRef.current);
      window.pycmd("incremento_pdf_zoom:" + cardIdRef.current + ":" + clamped);
    }, [renderPage]);
    const adjustZoom = reactExports.useCallback((dir) => {
      applyZoom(zoomRef.current + dir * ZOOM_STEP);
    }, [applyZoom]);
    const setZoomPercent = reactExports.useCallback((value) => {
      const text = String(value).trim().replace(",", ".");
      if (/^(?:\d+(?:\.\d*)?|\.\d+)$/.test(text)) applyZoom(Number(text) / 100);
    }, [applyZoom]);
    const fitWidth = reactExports.useCallback(() => {
      renderPage(pageRef.current, { fit: true });
    }, [renderPage]);
    const setReadProgress = reactExports.useCallback((readPageValue, anchor = null, notify = true) => {
      const newRp = Math.max(0, parseInt(readPageValue, 10) || 0);
      readPageRef.current = newRp;
      setReadPage(newRp);
      if (notify) window.pycmd("incremento_pdf_mark_read:" + JSON.stringify({
        cardId: cardIdRef.current,
        readPage: newRp,
        anchor: newRp > 0 ? anchor : null
      }));
    }, []);
    const markRead = reactExports.useCallback((anchor = null) => {
      const p = pageRef.current;
      const cur = readPageRef.current;
      setReadProgress(p <= cur ? 0 : p, anchor);
    }, [setReadProgress]);
    reactExports.useEffect(() => {
      const tl = textLayerRef.current;
      if (!tl) return;
      const stop = (e) => e.stopPropagation();
      tl.addEventListener("selectstart", stop);
      tl.addEventListener("mousedown", stop);
      tl.addEventListener("mouseup", stop);
      tl.addEventListener("click", stop);
      return () => {
        tl.removeEventListener("selectstart", stop);
        tl.removeEventListener("mousedown", stop);
        tl.removeEventListener("mouseup", stop);
        tl.removeEventListener("click", stop);
      };
    }, []);
    reactExports.useEffect(() => {
      var _a;
      const container2 = containerRef.current;
      if (!container2) return;
      const resized2 = () => {
        const canvas = (activeCvsRef.current === "a" ? canvasARef : canvasBRef).current;
        const width = canvas == null ? void 0 : canvas.getBoundingClientRect().width;
        if (!width || !textLayerRef.current) return;
        const tlLeft = centerTextLayer(width);
        setRenderInfo((info) => info.tlLeft === tlLeft ? info : { ...info, tlLeft });
      };
      const observer = new ResizeObserver(resized2);
      observer.observe(container2);
      (_a = window.addEventListener) == null ? void 0 : _a.call(window, "resize", resized2);
      return () => {
        var _a2;
        observer.disconnect();
        (_a2 = window.removeEventListener) == null ? void 0 : _a2.call(window, "resize", resized2);
      };
    }, [centerTextLayer]);
    return {
      // State (read-only)
      page,
      totalPages,
      pageLabels,
      zoom,
      error,
      renderInfo,
      readPage,
      linkAnnotations,
      contents,
      contentsReady,
      // Refs attached to DOM elements in JSX
      canvasARef,
      canvasBRef,
      containerRef,
      textLayerRef,
      // Refs read by PdfViewer for keyboard/snapshot/highlight logic
      pdfDocRef,
      busyRef,
      activeCvsRef,
      cardIdRef,
      pageRef,
      lastScaleRef,
      // Callbacks
      startViewer,
      refreshViewer,
      nav,
      adjustZoom,
      setZoomPercent,
      fitWidth,
      markRead,
      setReadProgress,
      renderSnapshot
    };
  }
  const reader_pdf_focus_mode_hint$2 = "Hide the left Anki pane and show the PDF across the full available width. Works on Decks, Overview, and during review. Answer controls stay visible and your choice is saved.";
  const reader_pdf_focus_mode$2 = "PDF focus";
  const reader_previous_page$2 = "Previous page";
  const reader_next_page$2 = "Next page";
  const reader_go_to_page$2 = "Go to page {page}";
  const reader_page_cards_tooltip_one$1 = "Open the {count} card created on this page in the Anki Browser";
  const reader_page_cards_tooltip_other$2 = "Open the {count} cards created on this page in the Anki Browser";
  const reader_navigation$2 = "Navigation";
  const reader_navigate$2 = "Navigate";
  const reader_zoom$2 = "Zoom";
  const reader_pdf_appearance$2 = "PDF appearance";
  const reader_pdf_appearance_hint$2 = "Switch PDF pages between original colors, neutral dark mode, and warm night mode";
  const reader_pdf_appearance_original$2 = "Original";
  const reader_pdf_appearance_dark$2 = "Dark";
  const reader_pdf_appearance_night$2 = "Night";
  const reader_reading$2 = "Reading";
  const reader_annotation_capture$2 = "Annotation & capture";
  const reader_annotate$2 = "Annotate";
  const reader_capture$2 = "Capture";
  const reader_review_cards$2 = "Review & cards";
  const reader_review$2 = "Review";
  const reader_cards$2 = "Cards";
  const reader_status$2 = "Status";
  const reader_back$2 = "Back";
  const reader_search$2 = "Search";
  const reader_extract$2 = "Extract";
  const reader_bookmark$2 = "Bookmark";
  const reader_review_all$2 = "Review All";
  const reader_pdf_controls$2 = "PDF reader controls";
  const reader_previous_pdf_page$2 = "Previous PDF page";
  const reader_next_pdf_page$2 = "Next PDF page";
  const reader_pdf_page_number$2 = "PDF page number";
  const reader_zoom_out$2 = "Zoom out";
  const reader_zoom_in$2 = "Zoom in";
  const reader_fit_width$2 = "Fit Width";
  const reader_fit_width_hint$2 = "Fit the page to the reader width; scroll vertically to read";
  const reader_links_enable$2 = "Enable clickable links in this PDF";
  const reader_link_preview$2 = "Footnote / link preview";
  const reader_link_preview_zoom$2 = "Footnote preview zoom";
  const reader_link_preview_resize$2 = "Resize preview (arrow keys)";
  const reader_link_preview_loading$2 = "Loading preview…";
  const reader_link_preview_unavailable$2 = "Preview unavailable for this link.";
  const reader_link_preview_limit$2 = "This page is beyond your reading limit.";
  const reader_link_preview_hint$2 = "Scroll to read more. Escape to close.";
  const reader_links_disable$2 = "Disable PDF links and restore uninterrupted text selection";
  const reader_jump_back_page$2 = "Jump back to page {page}";
  const reader_jump_back_hint$2 = "Follow an internal PDF link to enable Jump Back";
  const reader_choose_controls$2 = "Choose which control groups are visible";
  const reader_minimize_controls$2 = "Minimize reader controls to give the PDF more room";
  const reader_read_to_page$2 = "Read up to page {page} — click to toggle progress only";
  const reader_mark_read_to_here$2 = "Mark pages as read up to here without placing an exact marker";
  const reader_move_exact_marker$2 = "Move the exact READ UP UNTIL HERE marker to the current text row. Shift-click to clear it.";
  const reader_place_exact_marker$2 = "Place the exact READ UP UNTIL HERE marker at the current text row";
  const reader_set_exact_marker$2 = "Set exact read marker";
  const reader_read_progress_pages$2 = "Read progress: {read}/{total} pages";
  const reader_read_progress$2 = "Read progress";
  const reader_find$2 = "Find";
  const reader_search_pdf$2 = "Search this PDF";
  const reader_daily_limit$2 = "Daily PDF reading limit for this card";
  const reader_override_active$2 = "Override active";
  const reader_warning$2 = "Warning";
  const reader_use_highlight_color$2 = "Use {color} highlight color";
  const reader_highlight_color$2 = "Highlight {color}";
  const reader_cancel_snapshot$2 = "Cancel snapshot";
  const reader_draw_snapshot$2 = "Draw a rectangle to capture a region";
  const reader_show_highlights$2 = "Show highlights list";
  const reader_bookmark_current$2 = "Bookmark the current page as an interesting place";
  const reader_show_bookmarks$2 = "Show saved interesting-place bookmarks";
  const reader_review_all_tooltip$2 = "Choose Topics, Items, scope, due state, limit, and order for cards attached to this PDF";
  const reader_open_all_cards$2 = "Open all cards created from this PDF in the Anki Browser";
  const reader_finished_tooltip$2 = "Mark this PDF as finished reading — suspends the card so it won't appear again";
  const reader_finished_confirm$2 = "Mark this PDF as finished reading?\nThe card will be suspended and removed from future sessions.";
  const reader_customize_pdf_controls$2 = "Customize PDF controls";
  const reader_customize_controls$2 = "Customize controls";
  const reader_customize_intro$2 = "Choose which groups stay visible in the reader toolbar.";
  const reader_close$2 = "Close";
  const reader_show_all$2 = "Show all";
  const reader_done$2 = "Done";
  const reader_pdf_bookmarks$2 = "PDF Bookmarks";
  const reader_add_current_page$2 = "Add current page";
  const reader_no_bookmarks$2 = "No bookmarks yet.";
  const reader_load_error$2 = "Could not open this PDF. The file may be damaged, incomplete, password-protected, or unavailable. Check the file or download a fresh copy, then choose a replacement PDF.";
  const reader_page_error$2 = "Could not open this PDF page.";
  const reader_render_error$2 = "Could not render this PDF page.";
  const reader_add_highlight_note$2 = "Add highlight note";
  const reader_edit_highlight_note$2 = "Edit highlight note";
  const reader_remove_highlight$2 = "Remove highlight";
  const reader_remove_snapshot_highlight$2 = "Remove snapshot highlight";
  const reader_resize_highlight$2 = "Resize highlight";
  const reader_resize_highlight_start$2 = "Drag to change the start of this highlight";
  const reader_resize_highlight_end$2 = "Drag to change the end of this highlight";
  const reader_page_jump$2 = "Go to PDF page (counts every page)";
  const reader_prev_short$2 = "Prev";
  const reader_next_short$2 = "Next";
  const reader_page_location$2 = "PDF {current} / {total}";
  const reader_pdf_loading$2 = "Opening PDF…";
  const reader_links_state$2 = "Links {state}";
  const reader_on$2 = "On";
  const reader_off$2 = "Off";
  const reader_jump_back$2 = "Jump Back";
  const reader_show_controls$2 = "Show controls";
  const reader_customize$2 = "Customize";
  const reader_minimize_controls_label$2 = "Minimize controls";
  const reader_page$2 = "Page";
  const reader_read_to_here$2 = "Read to here";
  const reader_read_range$2 = "p.1–{page}";
  const reader_search_position$2 = "{current} / {total}";
  const reader_zero_results$2 = "0 results";
  const reader_return_to_search_page$2 = "Return to p.{page}";
  const reader_all$2 = "All";
  const reader_today_pages$2 = "Today: {used}/{total} pages";
  const reader_remaining$2 = "{count} remaining";
  const reader_limit_warning$2 = "Warning";
  const reader_limit_soft_lock$2 = "Soft lock";
  const reader_limit_hard_stop$2 = "Hard stop";
  const reader_stop_point$2 = "Stop point today: page {page}";
  const reader_override_today$2 = "Override today";
  const reader_dismiss$2 = "Dismiss";
  const reader_color_yellow$2 = "yellow";
  const reader_color_green$2 = "green";
  const reader_color_blue$2 = "blue";
  const reader_color_pink$2 = "pink";
  const reader_color_aqua$2 = "aqua";
  const reader_color_orange$2 = "orange";
  const reader_color_red$2 = "red";
  const reader_color_purple$2 = "purple";
  const reader_highlight_when_extracting$2 = "Highlight when extracting";
  const reader_snapshot$2 = "Snapshot";
  const reader_highlights_count$2 = "Highlights ({count})";
  const reader_bookmarks_count$2 = "Bookmarks ({count})";
  const reader_review_due$2 = "Review Due";
  const reader_reading_limit$2 = "Reading Limit";
  const reader_regenerate_cover$2 = "Regenerate Cover";
  const reader_open_all_in_browser$2 = "Open All in Browser";
  const reader_page_cards_count$2 = "Page cards ({count})";
  const reader_add_card$2 = "Add Card";
  const reader_finished_reading$2 = "Finished Reading";
  const reader_jump$2 = "Jump";
  const reader_delete$2 = "Delete";
  const reader_page_number$2 = "Page {page}";
  const reader_pdf_highlights$2 = "PDF Highlights";
  const reader_hide_highlight_controls$2 = "Hide highlight controls";
  const reader_show_highlight_controls$2 = "Show highlight controls";
  const reader_highlight_controls_hint$2 = "Toggle on-page delete, note, and resize controls for clean screenshots. Highlights stay visible.";
  const reader_previous_highlight$2 = "Previous Highlight";
  const reader_next_highlight$2 = "Next Highlight";
  const reader_whole_pdf$2 = "Whole PDF";
  const reader_this_page$2 = "This page";
  const reader_create_missing_tooltip_one$1 = "Create cards for {count} unlinked highlight in this PDF";
  const reader_create_missing_tooltip_other$2 = "Create cards for {count} unlinked highlights in this PDF";
  const reader_no_unlinked_highlights$2 = "No unlinked text highlights remain in this PDF";
  const reader_create_missing_cards$2 = "Preview cards for whole PDF ({count})…";
  const reader_pdf_tools$2 = "PDF tools";
  const reader_color$2 = "Color";
  const reader_show_more$2 = "Show more";
  const reader_show_less$2 = "Show less";
  const reader_reset_filters$2 = "Show all highlights";
  const reader_empty_highlight_page$2 = "No highlights on this page.";
  const reader_notes_only$2 = "With notes";
  const reader_no_highlight_notes_page$2 = "No highlight notes on this page yet.";
  const reader_no_highlight_notes$2 = "No highlight notes yet.";
  const reader_no_highlights$2 = "Select text in the PDF and choose a highlight color to save your first passage.";
  const reader_no_text$2 = "(no text)";
  const reader_preview_card$2 = "Preview Card";
  const reader_create_card$2 = "Create Card";
  const reader_preview_linked_card$2 = "Preview the card already linked to this highlight";
  const reader_prefill_card$2 = "Prefill Add Card from this highlight";
  const reader_edit_note_tooltip$2 = "Edit note for this highlight";
  const reader_add_note_tooltip$2 = "Add note to this highlight";
  const reader_edit_note$2 = "Edit note";
  const reader_add_note$2 = "Add note";
  const reader_delete_highlight$2 = "Delete this highlight";
  const reader_highlight_excerpt$2 = "Highlight: {excerpt}";
  const reader_stopped_at$2 = "You stopped at: {text}";
  const reader_stopping_page$2 = "You marked page {page} as your current stopping point";
  const reader_read_marker$2 = "Read Up Until Here";
  const reader_open_external_link$2 = "Open external link";
  const reader_limit_reached_pages$2 = "Daily limit reached: {used}/{total} pages today.";
  const reader_limit_reached_pdf$2 = "Daily limit reached for this PDF.";
  const reader_limit_reached_hard$2 = "{prefix} Come back after your next Incremento day reset.";
  const reader_limit_reached_soft$2 = "{prefix} Use override to keep reading today.";
  const reader_moving_past_limit$2 = "You are moving past today's {count}-page limit for this PDF.";
  const reader_read_past_limit$2 = "Read-through can go past today's {count}-page limit for this PDF.";
  const reader_override_notice$2 = "Daily reading limit override is active for this PDF until the next day reset.";
  const reader_pdf_sync_title$2 = "PDF annotation sync…";
  const reader_more_colors$2 = "More colors…";
  const reader_choose_annotation_color$2 = "Choose annotation color";
  const reader_page_location_labeled$2 = "Printed {label} · PDF {current} / {total}";
  const reader_pdf_page$2 = "PDF page";
  const reader_page_numbering_hint$2 = "Printed page labels come from PDF metadata. PDF page numbers count every page, including covers and front matter.";
  const reader_printed_page_unavailable$2 = "Printed-page numbering is unavailable for this page. The PDF number counts every page, including covers and front matter.";
  const reader_contents$2 = "Contents";
  const reader_contents_hint$2 = "Open chapters and saved places without changing your read marker";
  const reader_reference_title$2 = "PDF reference";
  const reader_reference_page$2 = "PDF page number";
  const reader_reference_pin$2 = "Open beside reading";
  const reader_reference_open$2 = "Open in main reader";
  const reader_reference_search$2 = "Find next in PDF";
  const reader_reference_searching$2 = "Searching…";
  const reader_reference_no_match$2 = "No matching text found.";
  const reader_reference_unavailable$2 = "Linked PDF unavailable. Choose another document or remove the link.";
  const reader_reference_choose$2 = "Choose a PDF reference";
  const reader_reference_links$2 = "Linked PDFs";
  const reader_reference_links_hint$2 = "Select a reference to preview or open beside your reading. Add a PDF to link this source to a document and page.";
  const reader_reference_add$2 = "Link PDF…";
  const reader_reference_preview$2 = "Preview PDF";
  const reader_reference_remove$2 = "Remove link";
  const reader_copy_link_to_place$2 = "Copy Link to This Place";
  const reader_page_links$2 = "Page links";
  const reader_link_this_page$2 = "Link this page…";
  const reader_jump_to_linked_page$2 = "Jump to linked page";
  const reader_page_links_empty$2 = "Connect this page to a page in another PDF.";
  const reader_pdf_copied_label$2 = "{title} — page {page}";
  const reader_destination_title$2 = "Choose where to link";
  const reader_destination_hint$2 = "Browse pages or search. Click a spot or select a passage, then choose Link to this spot.";
  const reader_destination_confirm$2 = "Link to this spot";
  const reader_destination_marker$2 = "Destination";
  const reader_destination_saving$2 = "Checking destination…";
  const reader_cancel$2 = "Cancel";
  const reader_more$2 = "More";
  const reader_marked_read$2 = "Marked read {percent}%";
  const reader_read_sections$2 = "Sections 1–{count}";
  const reader_exact_read_marker$2 = "Exact read marker";
  const study_resources$2 = "Study resources";
  const study_link_recording$2 = "Link recording…";
  const reader_default_annotation_color$2 = "Default color";
  const reader_default_annotation_color_help$2 = "Choose the saved color for new highlights. Other color choices do not change this default.";
  const reader_annotation_style$2 = "Style";
  const reader_annotation_appearance$2 = "Annotation appearance";
  const reader_annotation_style_help$2 = "Choose a style and color, then mark selected text.";
  const reader_mark_selection$2 = "Mark selection";
  const reader_style_highlight$2 = "Highlight";
  const reader_style_underline$2 = "Underline";
  const reader_style_squiggly$2 = "Squiggly";
  const reader_style_dashed$2 = "Dashed";
  const reader_style_dotted$2 = "Dotted";
  const reader_style_strikeout$2 = "Strikethrough";
  const reader_choose_replacement_pdf$2 = "Choose Replacement PDF";
  const writing_excerpt_backlinks$2 = "Writing excerpts";
  const reader_coverage_summary$2 = "Viewed {viewed}% · Marked read {marked}%";
  const reader_coverage_unavailable$2 = "Reading coverage unavailable";
  const reader_coverage_accessible$2 = "Document coverage";
  const reader_mark_page_read$2 = "Mark this page read";
  const reader_mark_page_unread$2 = "Unmark this page";
  const reader_mark_range_read$2 = "Mark pages read…";
  const reader_page_range_prompt$2 = "Page or range (for example, 5–12):";
  const reader_mark_passage_read$2 = "Mark this passage read";
  const reader_mark_passage_unread$2 = "Unmark this passage";
  const reader_mark_section_read$2 = "Mark this section read";
  const reader_passage_unavailable$2 = "Opened the saved location; the exact passage could not be matched.";
  const reader_return_document$2 = "Return to the previous document and position";
  const reader_coverage_viewed$2 = "Viewed {percent}%";
  const reader_coverage_marked$2 = "Marked read {percent}%";
  const reader_linear_progress$2 = "Read to here {percent}%";
  const reader_default_toolbar$2 = "Default toolbar";
  const reader_my_toolbar$2 = "My toolbar";
  const reader_toolbar_help$2 = "Drag ⠿ to move a whole section, or drag an individual tool. Drag the right edge to resize.";
  const reader_move_section$2 = "Move section {number} (drag or use ↑ and ↓)";
  const reader_links_back$2 = "Links and Jump Back";
  const reader_palette$2 = "Highlight colors";
  const reader_page_cards$2 = "Page cards";
  const reader_remove_tool$2 = "Remove";
  const reader_earlier$2 = "Move earlier";
  const reader_later$2 = "Move later";
  const reader_available_tools$2 = "Available tools";
  const reader_edit_toolbar$2 = "Edit toolbar";
  const reader_split_row$2 = "Split row";
  const reader_join_row$2 = "Join rows";
  const reader_new_row$2 = "Drop here for a new row";
  const reader_larger$2 = "Larger";
  const reader_smaller$2 = "Smaller";
  const reader_resize_tool$2 = "Resize tool";
  const en = {
    reader_pdf_focus_mode_hint: reader_pdf_focus_mode_hint$2,
    reader_pdf_focus_mode: reader_pdf_focus_mode$2,
    reader_previous_page: reader_previous_page$2,
    reader_next_page: reader_next_page$2,
    reader_go_to_page: reader_go_to_page$2,
    reader_page_cards_tooltip_one: reader_page_cards_tooltip_one$1,
    reader_page_cards_tooltip_other: reader_page_cards_tooltip_other$2,
    reader_navigation: reader_navigation$2,
    reader_navigate: reader_navigate$2,
    reader_zoom: reader_zoom$2,
    reader_pdf_appearance: reader_pdf_appearance$2,
    reader_pdf_appearance_hint: reader_pdf_appearance_hint$2,
    reader_pdf_appearance_original: reader_pdf_appearance_original$2,
    reader_pdf_appearance_dark: reader_pdf_appearance_dark$2,
    reader_pdf_appearance_night: reader_pdf_appearance_night$2,
    reader_reading: reader_reading$2,
    reader_annotation_capture: reader_annotation_capture$2,
    reader_annotate: reader_annotate$2,
    reader_capture: reader_capture$2,
    reader_review_cards: reader_review_cards$2,
    reader_review: reader_review$2,
    reader_cards: reader_cards$2,
    reader_status: reader_status$2,
    reader_back: reader_back$2,
    reader_search: reader_search$2,
    reader_extract: reader_extract$2,
    reader_bookmark: reader_bookmark$2,
    reader_review_all: reader_review_all$2,
    reader_pdf_controls: reader_pdf_controls$2,
    reader_previous_pdf_page: reader_previous_pdf_page$2,
    reader_next_pdf_page: reader_next_pdf_page$2,
    reader_pdf_page_number: reader_pdf_page_number$2,
    reader_zoom_out: reader_zoom_out$2,
    reader_zoom_in: reader_zoom_in$2,
    reader_fit_width: reader_fit_width$2,
    reader_fit_width_hint: reader_fit_width_hint$2,
    reader_links_enable: reader_links_enable$2,
    reader_link_preview: reader_link_preview$2,
    reader_link_preview_zoom: reader_link_preview_zoom$2,
    reader_link_preview_resize: reader_link_preview_resize$2,
    reader_link_preview_loading: reader_link_preview_loading$2,
    reader_link_preview_unavailable: reader_link_preview_unavailable$2,
    reader_link_preview_limit: reader_link_preview_limit$2,
    reader_link_preview_hint: reader_link_preview_hint$2,
    reader_links_disable: reader_links_disable$2,
    reader_jump_back_page: reader_jump_back_page$2,
    reader_jump_back_hint: reader_jump_back_hint$2,
    reader_choose_controls: reader_choose_controls$2,
    reader_minimize_controls: reader_minimize_controls$2,
    reader_read_to_page: reader_read_to_page$2,
    reader_mark_read_to_here: reader_mark_read_to_here$2,
    reader_move_exact_marker: reader_move_exact_marker$2,
    reader_place_exact_marker: reader_place_exact_marker$2,
    reader_set_exact_marker: reader_set_exact_marker$2,
    reader_read_progress_pages: reader_read_progress_pages$2,
    reader_read_progress: reader_read_progress$2,
    reader_find: reader_find$2,
    reader_search_pdf: reader_search_pdf$2,
    reader_daily_limit: reader_daily_limit$2,
    reader_override_active: reader_override_active$2,
    reader_warning: reader_warning$2,
    reader_use_highlight_color: reader_use_highlight_color$2,
    reader_highlight_color: reader_highlight_color$2,
    reader_cancel_snapshot: reader_cancel_snapshot$2,
    reader_draw_snapshot: reader_draw_snapshot$2,
    reader_show_highlights: reader_show_highlights$2,
    reader_bookmark_current: reader_bookmark_current$2,
    reader_show_bookmarks: reader_show_bookmarks$2,
    reader_review_all_tooltip: reader_review_all_tooltip$2,
    reader_open_all_cards: reader_open_all_cards$2,
    reader_finished_tooltip: reader_finished_tooltip$2,
    reader_finished_confirm: reader_finished_confirm$2,
    reader_customize_pdf_controls: reader_customize_pdf_controls$2,
    reader_customize_controls: reader_customize_controls$2,
    reader_customize_intro: reader_customize_intro$2,
    reader_close: reader_close$2,
    reader_show_all: reader_show_all$2,
    reader_done: reader_done$2,
    reader_pdf_bookmarks: reader_pdf_bookmarks$2,
    reader_add_current_page: reader_add_current_page$2,
    reader_no_bookmarks: reader_no_bookmarks$2,
    reader_load_error: reader_load_error$2,
    reader_page_error: reader_page_error$2,
    reader_render_error: reader_render_error$2,
    reader_add_highlight_note: reader_add_highlight_note$2,
    reader_edit_highlight_note: reader_edit_highlight_note$2,
    reader_remove_highlight: reader_remove_highlight$2,
    reader_remove_snapshot_highlight: reader_remove_snapshot_highlight$2,
    reader_resize_highlight: reader_resize_highlight$2,
    reader_resize_highlight_start: reader_resize_highlight_start$2,
    reader_resize_highlight_end: reader_resize_highlight_end$2,
    reader_page_jump: reader_page_jump$2,
    reader_prev_short: reader_prev_short$2,
    reader_next_short: reader_next_short$2,
    reader_page_location: reader_page_location$2,
    reader_pdf_loading: reader_pdf_loading$2,
    reader_links_state: reader_links_state$2,
    reader_on: reader_on$2,
    reader_off: reader_off$2,
    reader_jump_back: reader_jump_back$2,
    reader_show_controls: reader_show_controls$2,
    reader_customize: reader_customize$2,
    reader_minimize_controls_label: reader_minimize_controls_label$2,
    reader_page: reader_page$2,
    reader_read_to_here: reader_read_to_here$2,
    reader_read_range: reader_read_range$2,
    reader_search_position: reader_search_position$2,
    reader_zero_results: reader_zero_results$2,
    reader_return_to_search_page: reader_return_to_search_page$2,
    reader_all: reader_all$2,
    reader_today_pages: reader_today_pages$2,
    reader_remaining: reader_remaining$2,
    reader_limit_warning: reader_limit_warning$2,
    reader_limit_soft_lock: reader_limit_soft_lock$2,
    reader_limit_hard_stop: reader_limit_hard_stop$2,
    reader_stop_point: reader_stop_point$2,
    reader_override_today: reader_override_today$2,
    reader_dismiss: reader_dismiss$2,
    reader_color_yellow: reader_color_yellow$2,
    reader_color_green: reader_color_green$2,
    reader_color_blue: reader_color_blue$2,
    reader_color_pink: reader_color_pink$2,
    reader_color_aqua: reader_color_aqua$2,
    reader_color_orange: reader_color_orange$2,
    reader_color_red: reader_color_red$2,
    reader_color_purple: reader_color_purple$2,
    reader_highlight_when_extracting: reader_highlight_when_extracting$2,
    reader_snapshot: reader_snapshot$2,
    reader_highlights_count: reader_highlights_count$2,
    reader_bookmarks_count: reader_bookmarks_count$2,
    reader_review_due: reader_review_due$2,
    reader_reading_limit: reader_reading_limit$2,
    reader_regenerate_cover: reader_regenerate_cover$2,
    reader_open_all_in_browser: reader_open_all_in_browser$2,
    reader_page_cards_count: reader_page_cards_count$2,
    reader_add_card: reader_add_card$2,
    reader_finished_reading: reader_finished_reading$2,
    reader_jump: reader_jump$2,
    reader_delete: reader_delete$2,
    reader_page_number: reader_page_number$2,
    reader_pdf_highlights: reader_pdf_highlights$2,
    reader_hide_highlight_controls: reader_hide_highlight_controls$2,
    reader_show_highlight_controls: reader_show_highlight_controls$2,
    reader_highlight_controls_hint: reader_highlight_controls_hint$2,
    reader_previous_highlight: reader_previous_highlight$2,
    reader_next_highlight: reader_next_highlight$2,
    reader_whole_pdf: reader_whole_pdf$2,
    reader_this_page: reader_this_page$2,
    reader_create_missing_tooltip_one: reader_create_missing_tooltip_one$1,
    reader_create_missing_tooltip_other: reader_create_missing_tooltip_other$2,
    reader_no_unlinked_highlights: reader_no_unlinked_highlights$2,
    reader_create_missing_cards: reader_create_missing_cards$2,
    reader_pdf_tools: reader_pdf_tools$2,
    reader_color: reader_color$2,
    reader_show_more: reader_show_more$2,
    reader_show_less: reader_show_less$2,
    reader_reset_filters: reader_reset_filters$2,
    reader_empty_highlight_page: reader_empty_highlight_page$2,
    reader_notes_only: reader_notes_only$2,
    reader_no_highlight_notes_page: reader_no_highlight_notes_page$2,
    reader_no_highlight_notes: reader_no_highlight_notes$2,
    reader_no_highlights: reader_no_highlights$2,
    reader_no_text: reader_no_text$2,
    reader_preview_card: reader_preview_card$2,
    reader_create_card: reader_create_card$2,
    reader_preview_linked_card: reader_preview_linked_card$2,
    reader_prefill_card: reader_prefill_card$2,
    reader_edit_note_tooltip: reader_edit_note_tooltip$2,
    reader_add_note_tooltip: reader_add_note_tooltip$2,
    reader_edit_note: reader_edit_note$2,
    reader_add_note: reader_add_note$2,
    reader_delete_highlight: reader_delete_highlight$2,
    reader_highlight_excerpt: reader_highlight_excerpt$2,
    reader_stopped_at: reader_stopped_at$2,
    reader_stopping_page: reader_stopping_page$2,
    reader_read_marker: reader_read_marker$2,
    reader_open_external_link: reader_open_external_link$2,
    reader_limit_reached_pages: reader_limit_reached_pages$2,
    reader_limit_reached_pdf: reader_limit_reached_pdf$2,
    reader_limit_reached_hard: reader_limit_reached_hard$2,
    reader_limit_reached_soft: reader_limit_reached_soft$2,
    reader_moving_past_limit: reader_moving_past_limit$2,
    reader_read_past_limit: reader_read_past_limit$2,
    reader_override_notice: reader_override_notice$2,
    reader_pdf_sync_title: reader_pdf_sync_title$2,
    reader_more_colors: reader_more_colors$2,
    reader_choose_annotation_color: reader_choose_annotation_color$2,
    reader_page_location_labeled: reader_page_location_labeled$2,
    reader_pdf_page: reader_pdf_page$2,
    reader_page_numbering_hint: reader_page_numbering_hint$2,
    reader_printed_page_unavailable: reader_printed_page_unavailable$2,
    reader_contents: reader_contents$2,
    reader_contents_hint: reader_contents_hint$2,
    reader_reference_title: reader_reference_title$2,
    reader_reference_page: reader_reference_page$2,
    reader_reference_pin: reader_reference_pin$2,
    reader_reference_open: reader_reference_open$2,
    reader_reference_search: reader_reference_search$2,
    reader_reference_searching: reader_reference_searching$2,
    reader_reference_no_match: reader_reference_no_match$2,
    reader_reference_unavailable: reader_reference_unavailable$2,
    reader_reference_choose: reader_reference_choose$2,
    reader_reference_links: reader_reference_links$2,
    reader_reference_links_hint: reader_reference_links_hint$2,
    reader_reference_add: reader_reference_add$2,
    reader_reference_preview: reader_reference_preview$2,
    reader_reference_remove: reader_reference_remove$2,
    reader_copy_link_to_place: reader_copy_link_to_place$2,
    reader_page_links: reader_page_links$2,
    reader_link_this_page: reader_link_this_page$2,
    reader_jump_to_linked_page: reader_jump_to_linked_page$2,
    reader_page_links_empty: reader_page_links_empty$2,
    reader_pdf_copied_label: reader_pdf_copied_label$2,
    reader_destination_title: reader_destination_title$2,
    reader_destination_hint: reader_destination_hint$2,
    reader_destination_confirm: reader_destination_confirm$2,
    reader_destination_marker: reader_destination_marker$2,
    reader_destination_saving: reader_destination_saving$2,
    reader_cancel: reader_cancel$2,
    reader_more: reader_more$2,
    reader_marked_read: reader_marked_read$2,
    reader_read_sections: reader_read_sections$2,
    reader_exact_read_marker: reader_exact_read_marker$2,
    study_resources: study_resources$2,
    study_link_recording: study_link_recording$2,
    reader_default_annotation_color: reader_default_annotation_color$2,
    reader_default_annotation_color_help: reader_default_annotation_color_help$2,
    reader_annotation_style: reader_annotation_style$2,
    reader_annotation_appearance: reader_annotation_appearance$2,
    reader_annotation_style_help: reader_annotation_style_help$2,
    reader_mark_selection: reader_mark_selection$2,
    reader_style_highlight: reader_style_highlight$2,
    reader_style_underline: reader_style_underline$2,
    reader_style_squiggly: reader_style_squiggly$2,
    reader_style_dashed: reader_style_dashed$2,
    reader_style_dotted: reader_style_dotted$2,
    reader_style_strikeout: reader_style_strikeout$2,
    reader_choose_replacement_pdf: reader_choose_replacement_pdf$2,
    writing_excerpt_backlinks: writing_excerpt_backlinks$2,
    reader_coverage_summary: reader_coverage_summary$2,
    reader_coverage_unavailable: reader_coverage_unavailable$2,
    reader_coverage_accessible: reader_coverage_accessible$2,
    reader_mark_page_read: reader_mark_page_read$2,
    reader_mark_page_unread: reader_mark_page_unread$2,
    reader_mark_range_read: reader_mark_range_read$2,
    reader_page_range_prompt: reader_page_range_prompt$2,
    reader_mark_passage_read: reader_mark_passage_read$2,
    reader_mark_passage_unread: reader_mark_passage_unread$2,
    reader_mark_section_read: reader_mark_section_read$2,
    reader_passage_unavailable: reader_passage_unavailable$2,
    reader_return_document: reader_return_document$2,
    reader_coverage_viewed: reader_coverage_viewed$2,
    reader_coverage_marked: reader_coverage_marked$2,
    reader_linear_progress: reader_linear_progress$2,
    reader_default_toolbar: reader_default_toolbar$2,
    reader_my_toolbar: reader_my_toolbar$2,
    reader_toolbar_help: reader_toolbar_help$2,
    reader_move_section: reader_move_section$2,
    reader_links_back: reader_links_back$2,
    reader_palette: reader_palette$2,
    reader_page_cards: reader_page_cards$2,
    reader_remove_tool: reader_remove_tool$2,
    reader_earlier: reader_earlier$2,
    reader_later: reader_later$2,
    reader_available_tools: reader_available_tools$2,
    reader_edit_toolbar: reader_edit_toolbar$2,
    reader_split_row: reader_split_row$2,
    reader_join_row: reader_join_row$2,
    reader_new_row: reader_new_row$2,
    reader_larger: reader_larger$2,
    reader_smaller: reader_smaller$2,
    reader_resize_tool: reader_resize_tool$2
  };
  const reader_pdf_focus_mode_hint$1 = "Sakrijte lijevi Anki prikaz i proširite PDF preko pune raspoložive širine. Radi na zaslonima Špilovi i Pregled te tijekom ponavljanja. Gumbi za odgovore ostaju vidljivi, a odabir se sprema.";
  const reader_pdf_focus_mode$1 = "Fokus na PDF";
  const reader_previous_page$1 = "Prethodna stranica";
  const reader_next_page$1 = "Sljedeća stranica";
  const reader_go_to_page$1 = "Idi na stranicu {page}";
  const reader_page_cards_tooltip_one = "Otvori {count} karticu stvorenu na ovoj stranici u pregledniku Anki";
  const reader_page_cards_tooltip_few = "Otvori {count} kartice stvorene na ovoj stranici u pregledniku Anki";
  const reader_page_cards_tooltip_other$1 = "Otvori {count} kartica stvorenih na ovoj stranici u pregledniku Anki";
  const reader_navigation$1 = "Navigacija";
  const reader_navigate$1 = "Navigacija";
  const reader_zoom$1 = "Zumiranje";
  const reader_pdf_appearance$1 = "Izgled PDF-a";
  const reader_pdf_appearance_hint$1 = "Prikaži stranice PDF-a u izvornim bojama, neutralnom tamnom ili toplom noćnom načinu";
  const reader_pdf_appearance_original$1 = "Izvorno";
  const reader_pdf_appearance_dark$1 = "Tamno";
  const reader_pdf_appearance_night$1 = "Noćno";
  const reader_reading$1 = "Čitanje";
  const reader_annotation_capture$1 = "Bilješke i snimanje";
  const reader_annotate$1 = "Označavanje";
  const reader_capture$1 = "Snimanje";
  const reader_review_cards$1 = "Ponavljanje i kartice";
  const reader_review$1 = "Ponavljanje";
  const reader_cards$1 = "Kartice";
  const reader_status$1 = "Stanje";
  const reader_back$1 = "Natrag";
  const reader_search$1 = "Pretraži";
  const reader_extract$1 = "Izdvoji";
  const reader_bookmark$1 = "Označi mjesto";
  const reader_review_all$1 = "Ponovi sve";
  const reader_pdf_controls$1 = "Kontrole PDF čitača";
  const reader_previous_pdf_page$1 = "Prethodna stranica PDF-a";
  const reader_next_pdf_page$1 = "Sljedeća stranica PDF-a";
  const reader_pdf_page_number$1 = "Broj stranice PDF-a";
  const reader_zoom_out$1 = "Smanji prikaz";
  const reader_zoom_in$1 = "Povećaj prikaz";
  const reader_fit_width$1 = "Prilagodi širini";
  const reader_fit_width_hint$1 = "Prilagodi stranicu širini čitača; za čitanje pomiči okomito";
  const reader_links_enable$1 = "Uključi poveznice u ovom PDF-u";
  const reader_link_preview$1 = "Pregled fusnote / poveznice";
  const reader_link_preview_zoom$1 = "Povećanje pregleda fusnote";
  const reader_link_preview_resize$1 = "Promijeni veličinu pregleda (tipke sa strelicama)";
  const reader_link_preview_loading$1 = "Učitavanje pregleda…";
  const reader_link_preview_unavailable$1 = "Pregled ove poveznice nije dostupan.";
  const reader_link_preview_limit$1 = "Ova je stranica izvan vašeg ograničenja čitanja.";
  const reader_link_preview_hint$1 = "Pomičite za nastavak čitanja. Escape zatvara pregled.";
  const reader_links_disable$1 = "Isključi poveznice u PDF-u i vrati neprekinut odabir teksta";
  const reader_jump_back_page$1 = "Vrati se na stranicu {page}";
  const reader_jump_back_hint$1 = "Slijedi unutarnju poveznicu u PDF-u za povratak";
  const reader_choose_controls$1 = "Odaberi vidljive skupine kontrola";
  const reader_minimize_controls$1 = "Smanji kontrole kako bi PDF imao više prostora";
  const reader_read_to_page$1 = "Pročitano do stranice {page} — klikni za promjenu napretka";
  const reader_mark_read_to_here$1 = "Označi stranice pročitanima do ovdje bez točne oznake";
  const reader_move_exact_marker$1 = "Pomakni točnu oznaku čitanja na trenutačni redak. Shift-klik uklanja oznaku.";
  const reader_place_exact_marker$1 = "Postavi točnu oznaku čitanja na trenutačni redak";
  const reader_set_exact_marker$1 = "Postavi točnu oznaku čitanja";
  const reader_read_progress_pages$1 = "Napredak čitanja: {read}/{total} stranica";
  const reader_read_progress$1 = "Napredak čitanja";
  const reader_find$1 = "Pronađi";
  const reader_search_pdf$1 = "Pretraži ovaj PDF";
  const reader_daily_limit$1 = "Dnevno ograničenje čitanja PDF-a za ovu karticu";
  const reader_override_active$1 = "Iznimka je aktivna";
  const reader_warning$1 = "Upozorenje";
  const reader_use_highlight_color$1 = "Koristi {color} boju označavanja";
  const reader_highlight_color$1 = "Označi bojom {color}";
  const reader_cancel_snapshot$1 = "Odustani od snimke";
  const reader_draw_snapshot$1 = "Nacrtaj pravokutnik za snimanje područja";
  const reader_show_highlights$1 = "Prikaži popis oznaka";
  const reader_bookmark_current$1 = "Označi trenutačnu stranicu kao zanimljivo mjesto";
  const reader_show_bookmarks$1 = "Prikaži spremljena zanimljiva mjesta";
  const reader_review_all_tooltip$1 = "Odaberi teme, stavke, opseg, dospjelost, ograničenje i redoslijed kartica povezanih s ovim PDF-om";
  const reader_open_all_cards$1 = "Otvori sve kartice stvorene iz ovog PDF-a u pregledniku Anki";
  const reader_finished_tooltip$1 = "Označi PDF pročitanim — kartica će se suspendirati";
  const reader_finished_confirm$1 = "Označiti ovaj PDF pročitanim?\nKartica će se suspendirati i ukloniti iz budućih sesija.";
  const reader_customize_pdf_controls$1 = "Prilagodi kontrole PDF-a";
  const reader_customize_controls$1 = "Prilagodi kontrole";
  const reader_customize_intro$1 = "Odaberi skupine koje ostaju vidljive u alatnoj traci čitača.";
  const reader_close$1 = "Zatvori";
  const reader_show_all$1 = "Prikaži sve";
  const reader_done$1 = "Gotovo";
  const reader_pdf_bookmarks$1 = "Oznake mjesta u PDF-u";
  const reader_add_current_page$1 = "Dodaj trenutačnu stranicu";
  const reader_no_bookmarks$1 = "Još nema oznaka mjesta.";
  const reader_load_error$1 = "Nije moguće otvoriti ovaj PDF. Datoteka je možda oštećena, nepotpuna, zaštićena lozinkom ili nedostupna. Provjerite datoteku ili preuzmite novu kopiju, a zatim odaberite zamjenski PDF.";
  const reader_page_error$1 = "Nije moguće otvoriti ovu stranicu PDF-a.";
  const reader_render_error$1 = "Nije moguće prikazati ovu stranicu PDF-a.";
  const reader_add_highlight_note$1 = "Dodaj bilješku oznaci";
  const reader_edit_highlight_note$1 = "Uredi bilješku oznake";
  const reader_remove_highlight$1 = "Ukloni oznaku";
  const reader_remove_snapshot_highlight$1 = "Ukloni oznaku snimke";
  const reader_resize_highlight$1 = "Promijeni raspon oznake";
  const reader_resize_highlight_start$1 = "Povuci za promjenu početka oznake";
  const reader_resize_highlight_end$1 = "Povuci za promjenu kraja oznake";
  const reader_page_jump$1 = "Idi na PDF stranicu (broji sve stranice)";
  const reader_prev_short$1 = "Preth.";
  const reader_next_short$1 = "Sljed.";
  const reader_page_location$1 = "PDF {current} / {total}";
  const reader_pdf_loading$1 = "Otvaranje PDF-a…";
  const reader_links_state$1 = "Poveznice {state}";
  const reader_on$1 = "uklj.";
  const reader_off$1 = "isklj.";
  const reader_jump_back$1 = "Povratak";
  const reader_show_controls$1 = "Prikaži kontrole";
  const reader_customize$1 = "Prilagodi";
  const reader_minimize_controls_label$1 = "Smanji kontrole";
  const reader_page$1 = "Stranica";
  const reader_read_to_here$1 = "Pročitano do ovdje";
  const reader_read_range$1 = "str. 1–{page}";
  const reader_search_position$1 = "{current} / {total}";
  const reader_zero_results$1 = "0 rezultata";
  const reader_return_to_search_page$1 = "Vrati se na str. {page}";
  const reader_all$1 = "Sve";
  const reader_today_pages$1 = "Danas: {used}/{total} stranica";
  const reader_remaining$1 = "Preostaje {count}";
  const reader_limit_warning$1 = "Upozorenje";
  const reader_limit_soft_lock$1 = "Meko zaključavanje";
  const reader_limit_hard_stop$1 = "Strogo zaustavljanje";
  const reader_stop_point$1 = "Današnja točka zaustavljanja: stranica {page}";
  const reader_override_today$1 = "Dopusti danas";
  const reader_dismiss$1 = "Odbaci";
  const reader_color_yellow$1 = "žuta";
  const reader_color_green$1 = "zelena";
  const reader_color_blue$1 = "plava";
  const reader_color_pink$1 = "ružičasta";
  const reader_color_aqua$1 = "tirkizna";
  const reader_color_orange$1 = "narančasta";
  const reader_color_red$1 = "crvena";
  const reader_color_purple$1 = "ljubičasta";
  const reader_highlight_when_extracting$1 = "Označi pri izdvajanju";
  const reader_snapshot$1 = "Snimka";
  const reader_highlights_count$1 = "Oznake ({count})";
  const reader_bookmarks_count$1 = "Oznake mjesta ({count})";
  const reader_review_due$1 = "Ponovi dospjele";
  const reader_reading_limit$1 = "Ograničenje čitanja";
  const reader_regenerate_cover$1 = "Obnovi naslovnicu";
  const reader_open_all_in_browser$1 = "Otvori sve u pregledniku";
  const reader_page_cards_count$1 = "Kartice stranice ({count})";
  const reader_add_card$1 = "Dodaj karticu";
  const reader_finished_reading$1 = "Završeno čitanje";
  const reader_jump$1 = "Idi";
  const reader_delete$1 = "Izbriši";
  const reader_page_number$1 = "Stranica {page}";
  const reader_pdf_highlights$1 = "Oznake u PDF-u";
  const reader_hide_highlight_controls$1 = "Sakrij kontrole oznaka";
  const reader_show_highlight_controls$1 = "Prikaži kontrole oznaka";
  const reader_highlight_controls_hint$1 = "Prikaži ili sakrij kontrole za brisanje, bilješke i promjenu raspona za čiste snimke zaslona. Oznake ostaju vidljive.";
  const reader_previous_highlight$1 = "Prethodna oznaka";
  const reader_next_highlight$1 = "Sljedeća oznaka";
  const reader_whole_pdf$1 = "Cijeli PDF";
  const reader_this_page$1 = "Ova stranica";
  const reader_create_missing_tooltip_one = "Stvori kartice za {count} nepovezanu oznaku u ovom PDF-u";
  const reader_create_missing_tooltip_few = "Stvori kartice za {count} nepovezane oznake u ovom PDF-u";
  const reader_create_missing_tooltip_other$1 = "Stvori kartice za {count} nepovezanih oznaka u ovom PDF-u";
  const reader_no_unlinked_highlights$1 = "U ovom PDF-u nema nepovezanih tekstnih oznaka";
  const reader_create_missing_cards$1 = "Pregled kartica za cijeli PDF ({count})…";
  const reader_pdf_tools$1 = "PDF alati";
  const reader_color$1 = "Boja";
  const reader_show_more$1 = "Prikaži više";
  const reader_show_less$1 = "Prikaži manje";
  const reader_reset_filters$1 = "Prikaži sve oznake";
  const reader_empty_highlight_page$1 = "Na ovoj stranici nema oznaka.";
  const reader_notes_only$1 = "S bilješkama";
  const reader_no_highlight_notes_page$1 = "Na ovoj stranici još nema bilješki oznaka.";
  const reader_no_highlight_notes$1 = "Još nema bilješki oznaka.";
  const reader_no_highlights$1 = "Odaberi tekst u PDF-u i boju oznake za spremanje prvog odlomka.";
  const reader_no_text$1 = "(bez teksta)";
  const reader_preview_card$1 = "Pregledaj karticu";
  const reader_create_card$1 = "Stvori karticu";
  const reader_preview_linked_card$1 = "Pregledaj karticu već povezanu s ovom oznakom";
  const reader_prefill_card$1 = "Ispuni novu karticu iz ove oznake";
  const reader_edit_note_tooltip$1 = "Uredi bilješku za ovu oznaku";
  const reader_add_note_tooltip$1 = "Dodaj bilješku ovoj oznaci";
  const reader_edit_note$1 = "Uredi bilješku";
  const reader_add_note$1 = "Dodaj bilješku";
  const reader_delete_highlight$1 = "Izbriši ovu oznaku";
  const reader_highlight_excerpt$1 = "Oznaka: {excerpt}";
  const reader_stopped_at$1 = "Zaustavili ste se na: {text}";
  const reader_stopping_page$1 = "Označili ste stranicu {page} kao trenutačnu točku zaustavljanja";
  const reader_read_marker$1 = "Pročitano do ovdje";
  const reader_open_external_link$1 = "Otvori vanjsku poveznicu";
  const reader_limit_reached_pages$1 = "Dosegnuto dnevno ograničenje: {used}/{total} stranica danas.";
  const reader_limit_reached_pdf$1 = "Dosegnuto dnevno ograničenje za ovaj PDF.";
  const reader_limit_reached_hard$1 = "{prefix} Vratite se nakon sljedećeg dnevnog resetiranja Incrementa.";
  const reader_limit_reached_soft$1 = "{prefix} Koristite iznimku za nastavak čitanja danas.";
  const reader_moving_past_limit$1 = "Prelazite današnje ograničenje od {count} stranica za ovaj PDF.";
  const reader_read_past_limit$1 = "Označavanje pročitanoga može prijeći današnje ograničenje od {count} stranica za ovaj PDF.";
  const reader_override_notice$1 = "Iznimka dnevnog ograničenja čitanja aktivna je za ovaj PDF do sljedećeg dnevnog resetiranja.";
  const reader_pdf_sync_title$1 = "Sinkronizacija PDF bilješki…";
  const reader_more_colors$1 = "Više boja…";
  const reader_choose_annotation_color$1 = "Odaberite boju bilješke";
  const reader_page_location_labeled$1 = "Tiskana {label} · PDF {current} / {total}";
  const reader_pdf_page$1 = "PDF stranica";
  const reader_page_numbering_hint$1 = "Oznake tiskanih stranica dolaze iz PDF metapodataka. PDF brojevi računaju sve stranice, uključujući korice i uvodne stranice.";
  const reader_printed_page_unavailable$1 = "Broj tiskane stranice nije dostupan za ovu stranicu. PDF broj računa sve stranice, uključujući korice i uvodne stranice.";
  const reader_contents$1 = "Sadržaj";
  const reader_contents_hint$1 = "Otvori poglavlja i spremljena mjesta bez promjene oznake pročitanog";
  const reader_reference_title$1 = "PDF referenca";
  const reader_reference_page$1 = "Broj PDF stranice";
  const reader_reference_pin$1 = "Otvori uz čitanje";
  const reader_reference_open$1 = "Otvori u glavnom čitaču";
  const reader_reference_search$1 = "Pronađi sljedeće u PDF-u";
  const reader_reference_searching$1 = "Pretraživanje…";
  const reader_reference_no_match$1 = "Nije pronađen odgovarajući tekst.";
  const reader_reference_unavailable$1 = "Povezani PDF nije dostupan. Odaberite drugi dokument ili uklonite poveznicu.";
  const reader_reference_choose$1 = "Odaberi PDF referencu";
  const reader_reference_links$1 = "Povezani PDF-ovi";
  const reader_reference_links_hint$1 = "Odaberite referencu za pregled ili otvaranje uz čitanje. Dodajte PDF za povezivanje ovog izvora s dokumentom i stranicom.";
  const reader_reference_add$1 = "Poveži PDF…";
  const reader_reference_preview$1 = "Pregledaj PDF";
  const reader_reference_remove$1 = "Ukloni poveznicu";
  const reader_copy_link_to_place$1 = "Kopiraj poveznicu na ovo mjesto";
  const reader_page_links$1 = "Povezane stranice";
  const reader_link_this_page$1 = "Poveži ovu stranicu…";
  const reader_jump_to_linked_page$1 = "Idi na povezanu stranicu";
  const reader_page_links_empty$1 = "Povežite ovu stranicu sa stranicom u drugom PDF-u.";
  const reader_pdf_copied_label$1 = "{title} — stranica {page}";
  const reader_destination_title$1 = "Odaberite odredište poveznice";
  const reader_destination_hint$1 = "Pregledajte stranice ili pretražite tekst. Kliknite mjesto ili odaberite odlomak, a zatim odaberite Poveži s ovim mjestom.";
  const reader_destination_confirm$1 = "Poveži s ovim mjestom";
  const reader_destination_marker$1 = "Odredište";
  const reader_destination_saving$1 = "Provjera odredišta…";
  const reader_cancel$1 = "Odustani";
  const reader_more$1 = "Više";
  const reader_marked_read$1 = "Označeno pročitano {percent}%";
  const reader_read_sections$1 = "Odjeljci 1–{count}";
  const reader_exact_read_marker$1 = "Točna oznaka čitanja";
  const study_resources$1 = "Materijali za učenje";
  const study_link_recording$1 = "Poveži snimku…";
  const reader_default_annotation_color$1 = "Zadana boja";
  const reader_default_annotation_color_help$1 = "Odaberite spremljenu boju za nova označavanja. Odabir drugih boja ne mijenja ovu zadanu boju.";
  const reader_annotation_style$1 = "Stil";
  const reader_annotation_appearance$1 = "Izgled oznake";
  const reader_annotation_style_help$1 = "Odaberite stil i boju, zatim označite odabrani tekst.";
  const reader_mark_selection$1 = "Označi odabir";
  const reader_style_highlight$1 = "Isticanje";
  const reader_style_underline$1 = "Podcrtano";
  const reader_style_squiggly$1 = "Valovito";
  const reader_style_dashed$1 = "Isprekidano";
  const reader_style_dotted$1 = "Točkasto";
  const reader_style_strikeout$1 = "Precrtano";
  const reader_choose_replacement_pdf$1 = "Odaberi zamjenski PDF";
  const writing_excerpt_backlinks$1 = "Odlomci u pisanju";
  const reader_coverage_summary$1 = "Pregledano {viewed}% · Označeno pročitanim {marked}%";
  const reader_coverage_unavailable$1 = "Podaci o pregledanom sadržaju nisu dostupni";
  const reader_coverage_accessible$1 = "Pregledanost dokumenta";
  const reader_mark_page_read$1 = "Označi ovu stranicu pročitanom";
  const reader_mark_page_unread$1 = "Ukloni oznaku pročitanosti ove stranice";
  const reader_mark_range_read$1 = "Označi stranice pročitanima…";
  const reader_page_range_prompt$1 = "Stranica ili raspon (na primjer, 5–12):";
  const reader_mark_passage_read$1 = "Označi ovaj odlomak pročitanim";
  const reader_mark_passage_unread$1 = "Ukloni oznaku pročitanosti ovog odlomka";
  const reader_mark_section_read$1 = "Označi ovaj odjeljak pročitanim";
  const reader_passage_unavailable$1 = "Otvorena je spremljena pozicija; točan odlomak nije pronađen.";
  const reader_return_document$1 = "Povratak na prethodni dokument i poziciju";
  const reader_coverage_viewed$1 = "Pregledano {percent}%";
  const reader_coverage_marked$1 = "Označeno pročitanim {percent}%";
  const reader_linear_progress$1 = "Pročitano do ovdje {percent}%";
  const reader_default_toolbar$1 = "Zadana alatna traka";
  const reader_my_toolbar$1 = "Moja alatna traka";
  const reader_toolbar_help$1 = "Povucite ⠿ za pomicanje cijelog odjeljka ili povucite pojedini alat. Povucite desni rub za promjenu veličine.";
  const reader_move_section$1 = "Pomakni odjeljak {number} (povuci ili koristi ↑ i ↓)";
  const reader_links_back$1 = "Poveznice i povratak";
  const reader_palette$1 = "Boje isticanja";
  const reader_page_cards$1 = "Kartice stranice";
  const reader_remove_tool$1 = "Ukloni";
  const reader_earlier$1 = "Pomakni prema početku";
  const reader_later$1 = "Pomakni prema kraju";
  const reader_available_tools$1 = "Dostupni alati";
  const reader_edit_toolbar$1 = "Uredi alatnu traku";
  const reader_split_row$1 = "Podijeli redak";
  const reader_join_row$1 = "Spoji retke";
  const reader_new_row$1 = "Povucite ovdje za novi redak";
  const reader_larger$1 = "Povećaj";
  const reader_smaller$1 = "Smanji";
  const reader_resize_tool$1 = "Promijeni veličinu alata";
  const hr = {
    reader_pdf_focus_mode_hint: reader_pdf_focus_mode_hint$1,
    reader_pdf_focus_mode: reader_pdf_focus_mode$1,
    reader_previous_page: reader_previous_page$1,
    reader_next_page: reader_next_page$1,
    reader_go_to_page: reader_go_to_page$1,
    reader_page_cards_tooltip_one,
    reader_page_cards_tooltip_few,
    reader_page_cards_tooltip_other: reader_page_cards_tooltip_other$1,
    reader_navigation: reader_navigation$1,
    reader_navigate: reader_navigate$1,
    reader_zoom: reader_zoom$1,
    reader_pdf_appearance: reader_pdf_appearance$1,
    reader_pdf_appearance_hint: reader_pdf_appearance_hint$1,
    reader_pdf_appearance_original: reader_pdf_appearance_original$1,
    reader_pdf_appearance_dark: reader_pdf_appearance_dark$1,
    reader_pdf_appearance_night: reader_pdf_appearance_night$1,
    reader_reading: reader_reading$1,
    reader_annotation_capture: reader_annotation_capture$1,
    reader_annotate: reader_annotate$1,
    reader_capture: reader_capture$1,
    reader_review_cards: reader_review_cards$1,
    reader_review: reader_review$1,
    reader_cards: reader_cards$1,
    reader_status: reader_status$1,
    reader_back: reader_back$1,
    reader_search: reader_search$1,
    reader_extract: reader_extract$1,
    reader_bookmark: reader_bookmark$1,
    reader_review_all: reader_review_all$1,
    reader_pdf_controls: reader_pdf_controls$1,
    reader_previous_pdf_page: reader_previous_pdf_page$1,
    reader_next_pdf_page: reader_next_pdf_page$1,
    reader_pdf_page_number: reader_pdf_page_number$1,
    reader_zoom_out: reader_zoom_out$1,
    reader_zoom_in: reader_zoom_in$1,
    reader_fit_width: reader_fit_width$1,
    reader_fit_width_hint: reader_fit_width_hint$1,
    reader_links_enable: reader_links_enable$1,
    reader_link_preview: reader_link_preview$1,
    reader_link_preview_zoom: reader_link_preview_zoom$1,
    reader_link_preview_resize: reader_link_preview_resize$1,
    reader_link_preview_loading: reader_link_preview_loading$1,
    reader_link_preview_unavailable: reader_link_preview_unavailable$1,
    reader_link_preview_limit: reader_link_preview_limit$1,
    reader_link_preview_hint: reader_link_preview_hint$1,
    reader_links_disable: reader_links_disable$1,
    reader_jump_back_page: reader_jump_back_page$1,
    reader_jump_back_hint: reader_jump_back_hint$1,
    reader_choose_controls: reader_choose_controls$1,
    reader_minimize_controls: reader_minimize_controls$1,
    reader_read_to_page: reader_read_to_page$1,
    reader_mark_read_to_here: reader_mark_read_to_here$1,
    reader_move_exact_marker: reader_move_exact_marker$1,
    reader_place_exact_marker: reader_place_exact_marker$1,
    reader_set_exact_marker: reader_set_exact_marker$1,
    reader_read_progress_pages: reader_read_progress_pages$1,
    reader_read_progress: reader_read_progress$1,
    reader_find: reader_find$1,
    reader_search_pdf: reader_search_pdf$1,
    reader_daily_limit: reader_daily_limit$1,
    reader_override_active: reader_override_active$1,
    reader_warning: reader_warning$1,
    reader_use_highlight_color: reader_use_highlight_color$1,
    reader_highlight_color: reader_highlight_color$1,
    reader_cancel_snapshot: reader_cancel_snapshot$1,
    reader_draw_snapshot: reader_draw_snapshot$1,
    reader_show_highlights: reader_show_highlights$1,
    reader_bookmark_current: reader_bookmark_current$1,
    reader_show_bookmarks: reader_show_bookmarks$1,
    reader_review_all_tooltip: reader_review_all_tooltip$1,
    reader_open_all_cards: reader_open_all_cards$1,
    reader_finished_tooltip: reader_finished_tooltip$1,
    reader_finished_confirm: reader_finished_confirm$1,
    reader_customize_pdf_controls: reader_customize_pdf_controls$1,
    reader_customize_controls: reader_customize_controls$1,
    reader_customize_intro: reader_customize_intro$1,
    reader_close: reader_close$1,
    reader_show_all: reader_show_all$1,
    reader_done: reader_done$1,
    reader_pdf_bookmarks: reader_pdf_bookmarks$1,
    reader_add_current_page: reader_add_current_page$1,
    reader_no_bookmarks: reader_no_bookmarks$1,
    reader_load_error: reader_load_error$1,
    reader_page_error: reader_page_error$1,
    reader_render_error: reader_render_error$1,
    reader_add_highlight_note: reader_add_highlight_note$1,
    reader_edit_highlight_note: reader_edit_highlight_note$1,
    reader_remove_highlight: reader_remove_highlight$1,
    reader_remove_snapshot_highlight: reader_remove_snapshot_highlight$1,
    reader_resize_highlight: reader_resize_highlight$1,
    reader_resize_highlight_start: reader_resize_highlight_start$1,
    reader_resize_highlight_end: reader_resize_highlight_end$1,
    reader_page_jump: reader_page_jump$1,
    reader_prev_short: reader_prev_short$1,
    reader_next_short: reader_next_short$1,
    reader_page_location: reader_page_location$1,
    reader_pdf_loading: reader_pdf_loading$1,
    reader_links_state: reader_links_state$1,
    reader_on: reader_on$1,
    reader_off: reader_off$1,
    reader_jump_back: reader_jump_back$1,
    reader_show_controls: reader_show_controls$1,
    reader_customize: reader_customize$1,
    reader_minimize_controls_label: reader_minimize_controls_label$1,
    reader_page: reader_page$1,
    reader_read_to_here: reader_read_to_here$1,
    reader_read_range: reader_read_range$1,
    reader_search_position: reader_search_position$1,
    reader_zero_results: reader_zero_results$1,
    reader_return_to_search_page: reader_return_to_search_page$1,
    reader_all: reader_all$1,
    reader_today_pages: reader_today_pages$1,
    reader_remaining: reader_remaining$1,
    reader_limit_warning: reader_limit_warning$1,
    reader_limit_soft_lock: reader_limit_soft_lock$1,
    reader_limit_hard_stop: reader_limit_hard_stop$1,
    reader_stop_point: reader_stop_point$1,
    reader_override_today: reader_override_today$1,
    reader_dismiss: reader_dismiss$1,
    reader_color_yellow: reader_color_yellow$1,
    reader_color_green: reader_color_green$1,
    reader_color_blue: reader_color_blue$1,
    reader_color_pink: reader_color_pink$1,
    reader_color_aqua: reader_color_aqua$1,
    reader_color_orange: reader_color_orange$1,
    reader_color_red: reader_color_red$1,
    reader_color_purple: reader_color_purple$1,
    reader_highlight_when_extracting: reader_highlight_when_extracting$1,
    reader_snapshot: reader_snapshot$1,
    reader_highlights_count: reader_highlights_count$1,
    reader_bookmarks_count: reader_bookmarks_count$1,
    reader_review_due: reader_review_due$1,
    reader_reading_limit: reader_reading_limit$1,
    reader_regenerate_cover: reader_regenerate_cover$1,
    reader_open_all_in_browser: reader_open_all_in_browser$1,
    reader_page_cards_count: reader_page_cards_count$1,
    reader_add_card: reader_add_card$1,
    reader_finished_reading: reader_finished_reading$1,
    reader_jump: reader_jump$1,
    reader_delete: reader_delete$1,
    reader_page_number: reader_page_number$1,
    reader_pdf_highlights: reader_pdf_highlights$1,
    reader_hide_highlight_controls: reader_hide_highlight_controls$1,
    reader_show_highlight_controls: reader_show_highlight_controls$1,
    reader_highlight_controls_hint: reader_highlight_controls_hint$1,
    reader_previous_highlight: reader_previous_highlight$1,
    reader_next_highlight: reader_next_highlight$1,
    reader_whole_pdf: reader_whole_pdf$1,
    reader_this_page: reader_this_page$1,
    reader_create_missing_tooltip_one,
    reader_create_missing_tooltip_few,
    reader_create_missing_tooltip_other: reader_create_missing_tooltip_other$1,
    reader_no_unlinked_highlights: reader_no_unlinked_highlights$1,
    reader_create_missing_cards: reader_create_missing_cards$1,
    reader_pdf_tools: reader_pdf_tools$1,
    reader_color: reader_color$1,
    reader_show_more: reader_show_more$1,
    reader_show_less: reader_show_less$1,
    reader_reset_filters: reader_reset_filters$1,
    reader_empty_highlight_page: reader_empty_highlight_page$1,
    reader_notes_only: reader_notes_only$1,
    reader_no_highlight_notes_page: reader_no_highlight_notes_page$1,
    reader_no_highlight_notes: reader_no_highlight_notes$1,
    reader_no_highlights: reader_no_highlights$1,
    reader_no_text: reader_no_text$1,
    reader_preview_card: reader_preview_card$1,
    reader_create_card: reader_create_card$1,
    reader_preview_linked_card: reader_preview_linked_card$1,
    reader_prefill_card: reader_prefill_card$1,
    reader_edit_note_tooltip: reader_edit_note_tooltip$1,
    reader_add_note_tooltip: reader_add_note_tooltip$1,
    reader_edit_note: reader_edit_note$1,
    reader_add_note: reader_add_note$1,
    reader_delete_highlight: reader_delete_highlight$1,
    reader_highlight_excerpt: reader_highlight_excerpt$1,
    reader_stopped_at: reader_stopped_at$1,
    reader_stopping_page: reader_stopping_page$1,
    reader_read_marker: reader_read_marker$1,
    reader_open_external_link: reader_open_external_link$1,
    reader_limit_reached_pages: reader_limit_reached_pages$1,
    reader_limit_reached_pdf: reader_limit_reached_pdf$1,
    reader_limit_reached_hard: reader_limit_reached_hard$1,
    reader_limit_reached_soft: reader_limit_reached_soft$1,
    reader_moving_past_limit: reader_moving_past_limit$1,
    reader_read_past_limit: reader_read_past_limit$1,
    reader_override_notice: reader_override_notice$1,
    reader_pdf_sync_title: reader_pdf_sync_title$1,
    reader_more_colors: reader_more_colors$1,
    reader_choose_annotation_color: reader_choose_annotation_color$1,
    reader_page_location_labeled: reader_page_location_labeled$1,
    reader_pdf_page: reader_pdf_page$1,
    reader_page_numbering_hint: reader_page_numbering_hint$1,
    reader_printed_page_unavailable: reader_printed_page_unavailable$1,
    reader_contents: reader_contents$1,
    reader_contents_hint: reader_contents_hint$1,
    reader_reference_title: reader_reference_title$1,
    reader_reference_page: reader_reference_page$1,
    reader_reference_pin: reader_reference_pin$1,
    reader_reference_open: reader_reference_open$1,
    reader_reference_search: reader_reference_search$1,
    reader_reference_searching: reader_reference_searching$1,
    reader_reference_no_match: reader_reference_no_match$1,
    reader_reference_unavailable: reader_reference_unavailable$1,
    reader_reference_choose: reader_reference_choose$1,
    reader_reference_links: reader_reference_links$1,
    reader_reference_links_hint: reader_reference_links_hint$1,
    reader_reference_add: reader_reference_add$1,
    reader_reference_preview: reader_reference_preview$1,
    reader_reference_remove: reader_reference_remove$1,
    reader_copy_link_to_place: reader_copy_link_to_place$1,
    reader_page_links: reader_page_links$1,
    reader_link_this_page: reader_link_this_page$1,
    reader_jump_to_linked_page: reader_jump_to_linked_page$1,
    reader_page_links_empty: reader_page_links_empty$1,
    reader_pdf_copied_label: reader_pdf_copied_label$1,
    reader_destination_title: reader_destination_title$1,
    reader_destination_hint: reader_destination_hint$1,
    reader_destination_confirm: reader_destination_confirm$1,
    reader_destination_marker: reader_destination_marker$1,
    reader_destination_saving: reader_destination_saving$1,
    reader_cancel: reader_cancel$1,
    reader_more: reader_more$1,
    reader_marked_read: reader_marked_read$1,
    reader_read_sections: reader_read_sections$1,
    reader_exact_read_marker: reader_exact_read_marker$1,
    study_resources: study_resources$1,
    study_link_recording: study_link_recording$1,
    reader_default_annotation_color: reader_default_annotation_color$1,
    reader_default_annotation_color_help: reader_default_annotation_color_help$1,
    reader_annotation_style: reader_annotation_style$1,
    reader_annotation_appearance: reader_annotation_appearance$1,
    reader_annotation_style_help: reader_annotation_style_help$1,
    reader_mark_selection: reader_mark_selection$1,
    reader_style_highlight: reader_style_highlight$1,
    reader_style_underline: reader_style_underline$1,
    reader_style_squiggly: reader_style_squiggly$1,
    reader_style_dashed: reader_style_dashed$1,
    reader_style_dotted: reader_style_dotted$1,
    reader_style_strikeout: reader_style_strikeout$1,
    reader_choose_replacement_pdf: reader_choose_replacement_pdf$1,
    writing_excerpt_backlinks: writing_excerpt_backlinks$1,
    reader_coverage_summary: reader_coverage_summary$1,
    reader_coverage_unavailable: reader_coverage_unavailable$1,
    reader_coverage_accessible: reader_coverage_accessible$1,
    reader_mark_page_read: reader_mark_page_read$1,
    reader_mark_page_unread: reader_mark_page_unread$1,
    reader_mark_range_read: reader_mark_range_read$1,
    reader_page_range_prompt: reader_page_range_prompt$1,
    reader_mark_passage_read: reader_mark_passage_read$1,
    reader_mark_passage_unread: reader_mark_passage_unread$1,
    reader_mark_section_read: reader_mark_section_read$1,
    reader_passage_unavailable: reader_passage_unavailable$1,
    reader_return_document: reader_return_document$1,
    reader_coverage_viewed: reader_coverage_viewed$1,
    reader_coverage_marked: reader_coverage_marked$1,
    reader_linear_progress: reader_linear_progress$1,
    reader_default_toolbar: reader_default_toolbar$1,
    reader_my_toolbar: reader_my_toolbar$1,
    reader_toolbar_help: reader_toolbar_help$1,
    reader_move_section: reader_move_section$1,
    reader_links_back: reader_links_back$1,
    reader_palette: reader_palette$1,
    reader_page_cards: reader_page_cards$1,
    reader_remove_tool: reader_remove_tool$1,
    reader_earlier: reader_earlier$1,
    reader_later: reader_later$1,
    reader_available_tools: reader_available_tools$1,
    reader_edit_toolbar: reader_edit_toolbar$1,
    reader_split_row: reader_split_row$1,
    reader_join_row: reader_join_row$1,
    reader_new_row: reader_new_row$1,
    reader_larger: reader_larger$1,
    reader_smaller: reader_smaller$1,
    reader_resize_tool: reader_resize_tool$1
  };
  const reader_pdf_focus_mode_hint = "隐藏左侧 Anki 区域，让 PDF 占满可用宽度。可在牌组列表、概览和复习时使用。回答按钮仍保持可见，您的选择会自动保存。";
  const reader_pdf_focus_mode = "PDF 专注模式";
  const reader_previous_page = "上一页";
  const reader_next_page = "下一页";
  const reader_go_to_page = "跳转到第 {page} 页";
  const reader_page_cards_tooltip_other = "在 Anki 浏览器中打开本页创建的 {count} 张卡片";
  const reader_navigation = "导航";
  const reader_navigate = "导航";
  const reader_zoom = "缩放";
  const reader_pdf_appearance = "PDF 外观";
  const reader_pdf_appearance_hint = "在原始颜色、中性深色模式和暖色夜间模式之间切换 PDF 页面";
  const reader_pdf_appearance_original = "原始";
  const reader_pdf_appearance_dark = "深色";
  const reader_pdf_appearance_night = "夜间";
  const reader_reading = "阅读";
  const reader_annotation_capture = "批注与摘录";
  const reader_annotate = "批注";
  const reader_capture = "摘录";
  const reader_review_cards = "复习与卡片";
  const reader_review = "复习";
  const reader_cards = "卡片";
  const reader_status = "状态";
  const reader_back = "返回";
  const reader_search = "搜索";
  const reader_extract = "摘录";
  const reader_bookmark = "书签";
  const reader_review_all = "复习全部";
  const reader_pdf_controls = "PDF 阅读器控件";
  const reader_previous_pdf_page = "PDF 上一页";
  const reader_next_pdf_page = "PDF 下一页";
  const reader_pdf_page_number = "PDF 页码";
  const reader_zoom_out = "缩小";
  const reader_zoom_in = "放大";
  const reader_fit_width = "适合宽度";
  const reader_fit_width_hint = "将页面缩放至阅读器宽度；垂直滚动以阅读";
  const reader_links_enable = "启用此 PDF 中的可点击链接";
  const reader_link_preview = "脚注／链接预览";
  const reader_link_preview_zoom = "脚注预览缩放";
  const reader_link_preview_resize = "调整预览大小（方向键）";
  const reader_link_preview_loading = "正在加载预览…";
  const reader_link_preview_unavailable = "无法预览此链接。";
  const reader_link_preview_limit = "此页超出了您的阅读限制。";
  const reader_link_preview_hint = "滚动以阅读更多内容。按 Escape 关闭。";
  const reader_links_disable = "禁用 PDF 链接并恢复连续文本选择";
  const reader_jump_back_page = "返回第 {page} 页";
  const reader_jump_back_hint = "点击 PDF 内部链接后可使用返回跳转";
  const reader_choose_controls = "选择显示的控件组";
  const reader_minimize_controls = "收起控件以扩大 PDF 显示区域";
  const reader_read_to_page = "已读至第 {page} 页 — 点击切换进度";
  const reader_mark_read_to_here = "将此前页面标记为已读，不放置精确标记";
  const reader_move_exact_marker = "将精确阅读标记移至当前文字行。按住 Shift 点击可清除。";
  const reader_place_exact_marker = "在当前文字行放置精确阅读标记";
  const reader_set_exact_marker = "设置精确阅读标记";
  const reader_read_progress_pages = "阅读进度：{read}/{total} 页";
  const reader_read_progress = "阅读进度";
  const reader_find = "查找";
  const reader_search_pdf = "搜索此 PDF";
  const reader_daily_limit = "此卡片的 PDF 每日阅读上限";
  const reader_override_active = "已启用临时豁免";
  const reader_warning = "警告";
  const reader_use_highlight_color = "使用{color}高亮颜色";
  const reader_highlight_color = "以{color}色高亮";
  const reader_cancel_snapshot = "取消截图";
  const reader_draw_snapshot = "拖动矩形框截取区域";
  const reader_show_highlights = "显示高亮列表";
  const reader_bookmark_current = "将当前页加入书签";
  const reader_show_bookmarks = "显示已保存的书签";
  const reader_review_all_tooltip = "选择此 PDF 关联卡片的主题、项目、范围、到期状态、数量和顺序";
  const reader_open_all_cards = "在 Anki 浏览器中打开由此 PDF 创建的全部卡片";
  const reader_finished_tooltip = "标记此 PDF 已读完并暂停此卡片";
  const reader_finished_confirm = "将此 PDF 标记为已读完？\n此卡片将被暂停并从今后的学习会话中移除。";
  const reader_customize_pdf_controls = "自定义 PDF 控件";
  const reader_customize_controls = "自定义控件";
  const reader_customize_intro = "选择在阅读器工具栏中保持可见的控件组。";
  const reader_close = "关闭";
  const reader_show_all = "显示全部";
  const reader_done = "完成";
  const reader_pdf_bookmarks = "PDF 书签";
  const reader_add_current_page = "添加当前页";
  const reader_no_bookmarks = "暂无书签。";
  const reader_load_error = "无法打开此 PDF。文件可能已损坏、下载不完整、受密码保护或无法访问。请检查文件或重新下载，然后选择替换 PDF。";
  const reader_page_error = "无法打开此 PDF 页面。";
  const reader_render_error = "无法呈现此 PDF 页面。";
  const reader_add_highlight_note = "添加高亮笔记";
  const reader_edit_highlight_note = "编辑高亮笔记";
  const reader_remove_highlight = "删除高亮";
  const reader_remove_snapshot_highlight = "删除截图高亮";
  const reader_resize_highlight = "调整高亮范围";
  const reader_resize_highlight_start = "拖动以更改高亮起点";
  const reader_resize_highlight_end = "拖动以更改高亮终点";
  const reader_page_jump = "跳转到 PDF 页码（包括所有页面）";
  const reader_prev_short = "上一页";
  const reader_next_short = "下一页";
  const reader_page_location = "PDF {current} / {total}";
  const reader_pdf_loading = "正在打开 PDF…";
  const reader_links_state = "链接{state}";
  const reader_on = "开启";
  const reader_off = "关闭";
  const reader_jump_back = "返回跳转";
  const reader_show_controls = "显示控件";
  const reader_customize = "自定义";
  const reader_minimize_controls_label = "收起控件";
  const reader_page = "页码";
  const reader_read_to_here = "已读至此";
  const reader_read_range = "第 1–{page} 页";
  const reader_search_position = "{current} / {total}";
  const reader_zero_results = "0 条结果";
  const reader_return_to_search_page = "返回第 {page} 页";
  const reader_all = "全部";
  const reader_today_pages = "今日：{used}/{total} 页";
  const reader_remaining = "剩余 {count}";
  const reader_limit_warning = "警告";
  const reader_limit_soft_lock = "软限制";
  const reader_limit_hard_stop = "强制停止";
  const reader_stop_point = "今日停止位置：第 {page} 页";
  const reader_override_today = "今日临时豁免";
  const reader_dismiss = "关闭";
  const reader_color_yellow = "黄色";
  const reader_color_green = "绿色";
  const reader_color_blue = "蓝色";
  const reader_color_pink = "粉色";
  const reader_color_aqua = "青色";
  const reader_color_orange = "橙色";
  const reader_color_red = "红色";
  const reader_color_purple = "紫色";
  const reader_highlight_when_extracting = "摘录时高亮";
  const reader_snapshot = "截图";
  const reader_highlights_count = "高亮 ({count})";
  const reader_bookmarks_count = "书签 ({count})";
  const reader_review_due = "复习到期卡片";
  const reader_reading_limit = "阅读上限";
  const reader_regenerate_cover = "重新生成封面";
  const reader_open_all_in_browser = "在浏览器中打开全部";
  const reader_page_cards_count = "本页卡片 ({count})";
  const reader_add_card = "添加卡片";
  const reader_finished_reading = "已读完";
  const reader_jump = "跳转";
  const reader_delete = "删除";
  const reader_page_number = "第 {page} 页";
  const reader_pdf_highlights = "PDF 高亮";
  const reader_hide_highlight_controls = "隐藏高亮控件";
  const reader_show_highlight_controls = "显示高亮控件";
  const reader_highlight_controls_hint = "切换页面上的删除、笔记和调整范围控件，方便截取干净的截图。高亮仍然可见。";
  const reader_previous_highlight = "上一处高亮";
  const reader_next_highlight = "下一处高亮";
  const reader_whole_pdf = "整个 PDF";
  const reader_this_page = "此页";
  const reader_create_missing_tooltip_other = "为此 PDF 中 {count} 处未关联高亮创建卡片";
  const reader_no_unlinked_highlights = "此 PDF 中没有未关联的文字高亮";
  const reader_create_missing_cards = "预览整个 PDF 的待建卡片 ({count})…";
  const reader_pdf_tools = "PDF 工具";
  const reader_color = "颜色";
  const reader_show_more = "展开";
  const reader_show_less = "收起";
  const reader_reset_filters = "显示所有高亮";
  const reader_empty_highlight_page = "本页没有高亮。";
  const reader_notes_only = "有笔记";
  const reader_no_highlight_notes_page = "此页暂无高亮笔记。";
  const reader_no_highlight_notes = "暂无高亮笔记。";
  const reader_no_highlights = "在 PDF 中选择文字并选取高亮颜色，即可保存第一段摘录。";
  const reader_no_text = "（无文字）";
  const reader_preview_card = "预览卡片";
  const reader_create_card = "创建卡片";
  const reader_preview_linked_card = "预览已关联此高亮的卡片";
  const reader_prefill_card = "根据此高亮预填新卡片";
  const reader_edit_note_tooltip = "编辑此高亮的笔记";
  const reader_add_note_tooltip = "为此高亮添加笔记";
  const reader_edit_note = "编辑笔记";
  const reader_add_note = "添加笔记";
  const reader_delete_highlight = "删除此高亮";
  const reader_highlight_excerpt = "高亮：{excerpt}";
  const reader_stopped_at = "停止于：{text}";
  const reader_stopping_page = "已将第 {page} 页标记为当前停止位置";
  const reader_read_marker = "已读至此";
  const reader_open_external_link = "打开外部链接";
  const reader_limit_reached_pages = "已达每日上限：今日 {used}/{total} 页。";
  const reader_limit_reached_pdf = "已达此 PDF 的每日上限。";
  const reader_limit_reached_hard = "{prefix} 请在下次 Incremento 每日重置后继续。";
  const reader_limit_reached_soft = "{prefix} 可使用临时豁免继续今日阅读。";
  const reader_moving_past_limit = "即将超过此 PDF 今日 {count} 页的上限。";
  const reader_read_past_limit = "标记已读可能超过此 PDF 今日 {count} 页的上限。";
  const reader_override_notice = "此 PDF 的每日阅读上限临时豁免已启用，直至下次每日重置。";
  const reader_pdf_sync_title = "PDF 批注同步…";
  const reader_more_colors = "更多颜色…";
  const reader_choose_annotation_color = "选择批注颜色";
  const reader_page_location_labeled = "印刷页码 {label} · PDF {current} / {total}";
  const reader_pdf_page = "PDF 页码";
  const reader_page_numbering_hint = "印刷页码来自 PDF 元数据。PDF 页码计算所有页面，包括封面和前言。";
  const reader_printed_page_unavailable = "此页面没有印刷页码元数据。PDF 页码计算所有页面，包括封面和前言。";
  const reader_contents = "目录";
  const reader_contents_hint = "打开章节和已保存位置，不改变阅读标记";
  const reader_reference_title = "PDF 参考文档";
  const reader_reference_page = "PDF 页码";
  const reader_reference_pin = "在阅读旁打开";
  const reader_reference_open = "在主阅读器中打开";
  const reader_reference_search = "在 PDF 中查找下一个";
  const reader_reference_searching = "正在搜索…";
  const reader_reference_no_match = "未找到匹配文本。";
  const reader_reference_unavailable = "链接的 PDF 不可用。请选择其他文档或移除链接。";
  const reader_reference_choose = "选择 PDF 参考文档";
  const reader_reference_links = "链接的 PDF";
  const reader_reference_links_hint = "选择参考文档以预览或在阅读旁打开。添加 PDF 可将此来源链接到文档及其页面。";
  const reader_reference_add = "链接 PDF…";
  const reader_reference_preview = "预览 PDF";
  const reader_reference_remove = "移除链接";
  const reader_copy_link_to_place = "复制此位置的链接";
  const reader_page_links = "页面链接";
  const reader_link_this_page = "链接此页…";
  const reader_jump_to_linked_page = "跳转到链接页面";
  const reader_page_links_empty = "将此页链接到另一个 PDF 中的页面。";
  const reader_pdf_copied_label = "{title} — 第 {page} 页";
  const reader_destination_title = "选择链接位置";
  const reader_destination_hint = "浏览页面或搜索。点击一个位置或选中一段文字，然后选择“链接到此处”。";
  const reader_destination_confirm = "链接到此处";
  const reader_destination_marker = "目标位置";
  const reader_destination_saving = "正在检查目标位置…";
  const reader_cancel = "取消";
  const reader_more = "更多";
  const reader_marked_read = "已标记读完 {percent}%";
  const reader_read_sections = "第 1–{count} 节";
  const reader_exact_read_marker = "精确阅读标记";
  const study_resources = "学习资源";
  const study_link_recording = "关联录音或视频…";
  const reader_default_annotation_color = "默认颜色";
  const reader_default_annotation_color_help = "选择新高亮的默认颜色。选择其他颜色不会更改此默认值。";
  const reader_annotation_style = "样式";
  const reader_annotation_appearance = "标注外观";
  const reader_annotation_style_help = "选择样式和颜色，然后标记所选文字。";
  const reader_mark_selection = "标记所选文字";
  const reader_style_highlight = "高亮";
  const reader_style_underline = "下划线";
  const reader_style_squiggly = "波浪线";
  const reader_style_dashed = "虚线";
  const reader_style_dotted = "点线";
  const reader_style_strikeout = "删除线";
  const reader_choose_replacement_pdf = "选择替换 PDF";
  const writing_excerpt_backlinks = "写作摘录";
  const reader_coverage_summary = "已浏览 {viewed}% · 已标记读完 {marked}%";
  const reader_coverage_unavailable = "阅读覆盖数据不可用";
  const reader_coverage_accessible = "文档覆盖情况";
  const reader_mark_page_read = "将此页标记为已读";
  const reader_mark_page_unread = "取消此页的已读标记";
  const reader_mark_range_read = "将页面范围标记为已读…";
  const reader_page_range_prompt = "页码或范围（例如 5–12）：";
  const reader_mark_passage_read = "将此段落标记为已读";
  const reader_mark_passage_unread = "取消此段落的已读标记";
  const reader_mark_section_read = "将此节标记为已读";
  const reader_passage_unavailable = "已打开保存的位置，但未能匹配到确切段落。";
  const reader_return_document = "返回上一个文档及位置";
  const reader_coverage_viewed = "已浏览 {percent}%";
  const reader_coverage_marked = "已标记读完 {percent}%";
  const reader_linear_progress = "已读至此 {percent}%";
  const reader_default_toolbar = "默认工具栏";
  const reader_my_toolbar = "我的工具栏";
  const reader_toolbar_help = "拖动 ⠿ 可移动整个分区，也可单独拖动工具。拖动右边缘可调整大小。";
  const reader_move_section = "移动分区 {number}（拖动或使用 ↑ 和 ↓）";
  const reader_links_back = "链接和跳回";
  const reader_palette = "高亮颜色";
  const reader_page_cards = "页面卡片";
  const reader_remove_tool = "移除";
  const reader_earlier = "向前移动";
  const reader_later = "向后移动";
  const reader_available_tools = "可用工具";
  const reader_edit_toolbar = "编辑工具栏";
  const reader_split_row = "拆分行";
  const reader_join_row = "合并行";
  const reader_new_row = "拖到此处新建一行";
  const reader_larger = "放大";
  const reader_smaller = "缩小";
  const reader_resize_tool = "调整工具大小";
  const zhHans = {
    reader_pdf_focus_mode_hint,
    reader_pdf_focus_mode,
    reader_previous_page,
    reader_next_page,
    reader_go_to_page,
    reader_page_cards_tooltip_other,
    reader_navigation,
    reader_navigate,
    reader_zoom,
    reader_pdf_appearance,
    reader_pdf_appearance_hint,
    reader_pdf_appearance_original,
    reader_pdf_appearance_dark,
    reader_pdf_appearance_night,
    reader_reading,
    reader_annotation_capture,
    reader_annotate,
    reader_capture,
    reader_review_cards,
    reader_review,
    reader_cards,
    reader_status,
    reader_back,
    reader_search,
    reader_extract,
    reader_bookmark,
    reader_review_all,
    reader_pdf_controls,
    reader_previous_pdf_page,
    reader_next_pdf_page,
    reader_pdf_page_number,
    reader_zoom_out,
    reader_zoom_in,
    reader_fit_width,
    reader_fit_width_hint,
    reader_links_enable,
    reader_link_preview,
    reader_link_preview_zoom,
    reader_link_preview_resize,
    reader_link_preview_loading,
    reader_link_preview_unavailable,
    reader_link_preview_limit,
    reader_link_preview_hint,
    reader_links_disable,
    reader_jump_back_page,
    reader_jump_back_hint,
    reader_choose_controls,
    reader_minimize_controls,
    reader_read_to_page,
    reader_mark_read_to_here,
    reader_move_exact_marker,
    reader_place_exact_marker,
    reader_set_exact_marker,
    reader_read_progress_pages,
    reader_read_progress,
    reader_find,
    reader_search_pdf,
    reader_daily_limit,
    reader_override_active,
    reader_warning,
    reader_use_highlight_color,
    reader_highlight_color,
    reader_cancel_snapshot,
    reader_draw_snapshot,
    reader_show_highlights,
    reader_bookmark_current,
    reader_show_bookmarks,
    reader_review_all_tooltip,
    reader_open_all_cards,
    reader_finished_tooltip,
    reader_finished_confirm,
    reader_customize_pdf_controls,
    reader_customize_controls,
    reader_customize_intro,
    reader_close,
    reader_show_all,
    reader_done,
    reader_pdf_bookmarks,
    reader_add_current_page,
    reader_no_bookmarks,
    reader_load_error,
    reader_page_error,
    reader_render_error,
    reader_add_highlight_note,
    reader_edit_highlight_note,
    reader_remove_highlight,
    reader_remove_snapshot_highlight,
    reader_resize_highlight,
    reader_resize_highlight_start,
    reader_resize_highlight_end,
    reader_page_jump,
    reader_prev_short,
    reader_next_short,
    reader_page_location,
    reader_pdf_loading,
    reader_links_state,
    reader_on,
    reader_off,
    reader_jump_back,
    reader_show_controls,
    reader_customize,
    reader_minimize_controls_label,
    reader_page,
    reader_read_to_here,
    reader_read_range,
    reader_search_position,
    reader_zero_results,
    reader_return_to_search_page,
    reader_all,
    reader_today_pages,
    reader_remaining,
    reader_limit_warning,
    reader_limit_soft_lock,
    reader_limit_hard_stop,
    reader_stop_point,
    reader_override_today,
    reader_dismiss,
    reader_color_yellow,
    reader_color_green,
    reader_color_blue,
    reader_color_pink,
    reader_color_aqua,
    reader_color_orange,
    reader_color_red,
    reader_color_purple,
    reader_highlight_when_extracting,
    reader_snapshot,
    reader_highlights_count,
    reader_bookmarks_count,
    reader_review_due,
    reader_reading_limit,
    reader_regenerate_cover,
    reader_open_all_in_browser,
    reader_page_cards_count,
    reader_add_card,
    reader_finished_reading,
    reader_jump,
    reader_delete,
    reader_page_number,
    reader_pdf_highlights,
    reader_hide_highlight_controls,
    reader_show_highlight_controls,
    reader_highlight_controls_hint,
    reader_previous_highlight,
    reader_next_highlight,
    reader_whole_pdf,
    reader_this_page,
    reader_create_missing_tooltip_other,
    reader_no_unlinked_highlights,
    reader_create_missing_cards,
    reader_pdf_tools,
    reader_color,
    reader_show_more,
    reader_show_less,
    reader_reset_filters,
    reader_empty_highlight_page,
    reader_notes_only,
    reader_no_highlight_notes_page,
    reader_no_highlight_notes,
    reader_no_highlights,
    reader_no_text,
    reader_preview_card,
    reader_create_card,
    reader_preview_linked_card,
    reader_prefill_card,
    reader_edit_note_tooltip,
    reader_add_note_tooltip,
    reader_edit_note,
    reader_add_note,
    reader_delete_highlight,
    reader_highlight_excerpt,
    reader_stopped_at,
    reader_stopping_page,
    reader_read_marker,
    reader_open_external_link,
    reader_limit_reached_pages,
    reader_limit_reached_pdf,
    reader_limit_reached_hard,
    reader_limit_reached_soft,
    reader_moving_past_limit,
    reader_read_past_limit,
    reader_override_notice,
    reader_pdf_sync_title,
    reader_more_colors,
    reader_choose_annotation_color,
    reader_page_location_labeled,
    reader_pdf_page,
    reader_page_numbering_hint,
    reader_printed_page_unavailable,
    reader_contents,
    reader_contents_hint,
    reader_reference_title,
    reader_reference_page,
    reader_reference_pin,
    reader_reference_open,
    reader_reference_search,
    reader_reference_searching,
    reader_reference_no_match,
    reader_reference_unavailable,
    reader_reference_choose,
    reader_reference_links,
    reader_reference_links_hint,
    reader_reference_add,
    reader_reference_preview,
    reader_reference_remove,
    reader_copy_link_to_place,
    reader_page_links,
    reader_link_this_page,
    reader_jump_to_linked_page,
    reader_page_links_empty,
    reader_pdf_copied_label,
    reader_destination_title,
    reader_destination_hint,
    reader_destination_confirm,
    reader_destination_marker,
    reader_destination_saving,
    reader_cancel,
    reader_more,
    reader_marked_read,
    reader_read_sections,
    reader_exact_read_marker,
    study_resources,
    study_link_recording,
    reader_default_annotation_color,
    reader_default_annotation_color_help,
    reader_annotation_style,
    reader_annotation_appearance,
    reader_annotation_style_help,
    reader_mark_selection,
    reader_style_highlight,
    reader_style_underline,
    reader_style_squiggly,
    reader_style_dashed,
    reader_style_dotted,
    reader_style_strikeout,
    reader_choose_replacement_pdf,
    writing_excerpt_backlinks,
    reader_coverage_summary,
    reader_coverage_unavailable,
    reader_coverage_accessible,
    reader_mark_page_read,
    reader_mark_page_unread,
    reader_mark_range_read,
    reader_page_range_prompt,
    reader_mark_passage_read,
    reader_mark_passage_unread,
    reader_mark_section_read,
    reader_passage_unavailable,
    reader_return_document,
    reader_coverage_viewed,
    reader_coverage_marked,
    reader_linear_progress,
    reader_default_toolbar,
    reader_my_toolbar,
    reader_toolbar_help,
    reader_move_section,
    reader_links_back,
    reader_palette,
    reader_page_cards,
    reader_remove_tool,
    reader_earlier,
    reader_later,
    reader_available_tools,
    reader_edit_toolbar,
    reader_split_row,
    reader_join_row,
    reader_new_row,
    reader_larger,
    reader_smaller,
    reader_resize_tool
  };
  const CATALOGS = { en, hr, "zh-Hans": zhHans };
  function normalizeReaderLocale(value) {
    if (typeof value !== "string") return "en";
    const tag = value.trim().replaceAll("_", "-").toLowerCase();
    const parts = tag.split("-");
    if (!parts.every((part) => /^[a-z0-9]+$/.test(part))) return "en";
    if (parts[0] === "en" || parts[0] === "hr") return parts[0];
    if (parts[0] === "zh") {
      if (parts.includes("hant") || parts.some((part) => ["tw", "hk", "mo"].includes(part))) return "en";
      if (tag === "zh" || parts.includes("hans") || parts.some((part) => ["cn", "sg"].includes(part))) return "zh-Hans";
    }
    return "en";
  }
  function interpolate(template, values) {
    let missing = false;
    const result = template.replace(/\{([a-z][a-z0-9_]*)\}/gi, (_match, key) => {
      if (!Object.hasOwn(values, key)) {
        missing = true;
        return "";
      }
      return String(values[key]);
    });
    return missing ? null : result;
  }
  function messageFromCatalogs(catalogs, locale, id, values = {}) {
    var _a;
    const selected = catalogs[normalizeReaderLocale(locale)] ?? catalogs.en ?? {};
    for (const template of [selected[id], (_a = catalogs.en) == null ? void 0 : _a[id]]) {
      if (typeof template !== "string") continue;
      const rendered = interpolate(template, values);
      if (rendered !== null) return rendered;
    }
    return "Translation unavailable";
  }
  function readerMessage(locale, id, values = {}) {
    return messageFromCatalogs(CATALOGS, locale, id, values);
  }
  function pluralFromCatalogs(catalogs, locale, id, count, values = {}) {
    var _a, _b;
    const normalized = normalizeReaderLocale(locale);
    const selectedKey = `${id}_${new Intl.PluralRules(normalized).select(Number(count))}`;
    const selectedTemplate = (_a = catalogs[normalized]) == null ? void 0 : _a[selectedKey];
    if (typeof selectedTemplate === "string") {
      const rendered = interpolate(selectedTemplate, {
        ...values,
        count: new Intl.NumberFormat(normalized).format(count)
      });
      if (rendered !== null) return rendered;
    }
    const englishKey = `${id}_${new Intl.PluralRules("en").select(Number(count))}`;
    const englishTemplate = (_b = catalogs.en) == null ? void 0 : _b[englishKey];
    if (typeof englishTemplate !== "string") return "Translation unavailable";
    return interpolate(englishTemplate, {
      ...values,
      count: new Intl.NumberFormat("en").format(count)
    }) ?? "Translation unavailable";
  }
  function readerPlural(locale, id, count, values = {}) {
    return pluralFromCatalogs(CATALOGS, locale, id, count, values);
  }
  function canonicalCustomLocale(value) {
    if (typeof value !== "string" || value.length > 64) return null;
    try {
      return Intl.getCanonicalLocales(value.trim().replaceAll("_", "-"))[0] ?? null;
    } catch (_error) {
      return null;
    }
  }
  function customReaderSnapshot(locale, payload) {
    if (!payload || typeof payload !== "object" || Array.isArray(payload)) return null;
    const canonical = canonicalCustomLocale(locale);
    if (!canonical || canonicalCustomLocale(payload.locale) !== canonical) return null;
    if (!payload.messages || typeof payload.messages !== "object" || Array.isArray(payload.messages)) return null;
    const messages = /* @__PURE__ */ Object.create(null);
    for (const [key, value] of Object.entries(payload.messages)) {
      const plural = /^([a-z][a-z0-9_]*)::(zero|one|two|few|many|other)$/.exec(key);
      const source = plural ? en[`${plural[1]}_other`] : en[key];
      if (typeof source !== "string" || typeof value !== "string" || !value.trim()) continue;
      const fields = (text) => [...new Set([...text.matchAll(/\{([a-z][a-z0-9_]*)\}/gi)].map((match) => match[1]))].sort().join(",");
      if (fields(value) !== fields(source)) continue;
      messages[key] = value;
    }
    return { locale: canonical, messages: Object.freeze(messages) };
  }
  function createReaderLanguage(locale, customPayload = null) {
    const custom = customReaderSnapshot(locale, customPayload);
    if (!custom) {
      const selected = customPayload == null ? normalizeReaderLocale(locale) : "en";
      return Object.freeze({
        locale: selected,
        tr: (id, values) => readerMessage(selected, id, values),
        plural: (id, count, values) => readerPlural(selected, id, count, values)
      });
    }
    const numericLocale = Intl.PluralRules.supportedLocalesOf(custom.locale).length && Intl.NumberFormat.supportedLocalesOf(custom.locale).length ? custom.locale : "en";
    const pluralRules = new Intl.PluralRules(numericLocale);
    const numberFormat = new Intl.NumberFormat(numericLocale);
    return Object.freeze({
      locale: custom.locale,
      tr: (id, values = {}) => {
        const template = custom.messages[id];
        return (typeof template === "string" ? interpolate(template, values) : null) ?? readerMessage("en", id, values);
      },
      plural: (id, count, values = {}) => {
        const template = custom.messages[`${id}::${pluralRules.select(Number(count))}`];
        return (typeof template === "string" ? interpolate(template, { ...values, count: numberFormat.format(count) }) : null) ?? readerPlural("en", id, count, values);
      }
    });
  }
  const HL_COLORS = {
    yellow: "rgba(255,220,0,0.45)",
    green: "rgba(0,200,80,0.4)",
    blue: "rgba(30,144,255,0.4)",
    pink: "rgba(255,80,140,0.4)",
    aqua: "rgba(45,212,191,0.42)",
    orange: "rgba(251,146,60,0.42)",
    red: "rgba(248,113,113,0.42)",
    purple: "rgba(168,85,247,0.4)"
  };
  const HL_SOLID = {
    yellow: "#FFE000",
    green: "#00C850",
    blue: "#1E90FF",
    pink: "#FF508C",
    aqua: "#2DD4BF",
    orange: "#FB923C",
    red: "#F87171",
    purple: "#A855F7",
    snapshot: "#2563EB"
  };
  function normalizeHighlightColor(value) {
    const color = String(value || "").trim().toLowerCase();
    if (Object.hasOwn(HL_COLORS, color)) return color;
    if (/^#[0-9a-f]{3}$/.test(color)) return "#" + [...color.slice(1)].map((c) => c + c).join("");
    return /^#[0-9a-f]{6}$/.test(color) ? color : null;
  }
  function highlightSolidColor(value) {
    const color = value === "snapshot" ? value : normalizeHighlightColor(value);
    return Object.hasOwn(HL_SOLID, color) ? HL_SOLID[color] : color || "#9CA3AF";
  }
  function highlightBackgroundColor(value) {
    const color = normalizeHighlightColor(value);
    if (!color) return HL_COLORS.yellow;
    if (HL_COLORS[color]) return HL_COLORS[color];
    return `rgba(${[1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16)).join(",")},0.42)`;
  }
  const ANNOTATION_STYLES = ["highlight", "underline", "squiggly", "dashed", "dotted", "strikeout"];
  const kinds = {
    highlight: "Highlight",
    underline: "Underline",
    squiggly: "Squiggly",
    dashed: "Underline",
    dotted: "Underline",
    strikeout: "StrikeOut"
  };
  function annotationStyle(mark) {
    if ((mark == null ? void 0 : mark.color) === "snapshot") return null;
    const native = mark == null ? void 0 : mark.pdf_annotation;
    if ((native == null ? void 0 : native.kind) && !Object.values(kinds).includes(native.kind)) return null;
    if (ANNOTATION_STYLES.includes(native == null ? void 0 : native.incremento_style) && kinds[native.incremento_style] === native.kind) {
      return native.incremento_style;
    }
    if (native == null ? void 0 : native.kind) return Object.keys(kinds).find((key) => kinds[key] === native.kind);
    return ANNOTATION_STYLES.includes(mark == null ? void 0 : mark.style) ? mark.style : "highlight";
  }
  function withAnnotationStyle(mark, style) {
    if (!ANNOTATION_STYLES.includes(style) || annotationStyle(mark) === null) return null;
    const native = {
      ...mark.pdf_annotation,
      kind: kinds[style],
      incremento_style: style,
      opacity: style === "highlight" ? 0.42 : 1
    };
    delete native.quads;
    delete native.xref;
    return { ...mark, pdf_annotation: native };
  }
  function annotationLine(style, width, height) {
    if (!ANNOTATION_STYLES.includes(style) || style === "highlight" || !Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) return null;
    const y = style === "strikeout" ? height / 2 : Math.max(1, height - 2);
    let path = `M0 ${y} L${width} ${y}`;
    if (style === "squiggly") {
      path = `M0 ${y}`;
      const step = Math.max(4, width / 2e3);
      for (let x = 0, i = 0; x < width; x += step, i++) {
        const end = Math.min(width, x + step);
        path += ` Q${(x + end) / 2} ${y + (i % 2 ? 2 : -2)} ${end} ${y}`;
      }
    }
    return {
      path,
      dash: style === "dashed" ? "4 3" : style === "dotted" ? "0 3" : void 0,
      cap: style === "dotted" ? "round" : "butt"
    };
  }
  const DEFAULT_LANGUAGE$1 = createReaderLanguage("en");
  function isSnapshotHighlight(highlight) {
    return String((highlight == null ? void 0 : highlight.color) || "") === "snapshot";
  }
  function isResizableTextHighlight(highlight) {
    return !isSnapshotHighlight(highlight) && annotationStyle(highlight) !== null && Array.isArray(highlight == null ? void 0 : highlight.rects) && highlight.rects.length > 0;
  }
  function highlightBackground(highlight, nativeHighlightsVisible) {
    if (isSnapshotHighlight(highlight)) return "rgba(37,99,235,0.12)";
    const native = highlight.pdf_annotation;
    if (native && (native.kind !== "Highlight" || nativeHighlightsVisible)) return "transparent";
    if (Array.isArray(native == null ? void 0 : native.color) && native.color.length === 3 && native.color.every((value) => Number.isFinite(value) && value >= 0 && value <= 1) && Number.isFinite(native.opacity) && native.opacity >= 0 && native.opacity <= 1) {
      return `rgba(${native.color.map((value) => Math.round(value * 255)).join(",")},${native.opacity})`;
    }
    return highlightBackgroundColor(highlight.color);
  }
  function HighlightLayer({
    language = DEFAULT_LANGUAGE$1,
    nativeHighlightsVisible = false,
    showHighlightControls = true,
    showHighlightDeleteButtons = true,
    pageHighlights,
    renderInfo,
    deleteHighlight,
    editHighlightNote,
    editHighlightColor,
    activateHighlightResize,
    resizingHighlightId,
    beginHighlightResize,
    moveHighlightResize,
    endHighlightResize,
    cancelHighlightResize,
    focusedHighlightId
  }) {
    const displayHighlights = pdfDisplayHighlights(pageHighlights);
    const renderNoteIcon = (hasNote) => /* @__PURE__ */ jsxRuntimeExports.jsxs(
      "svg",
      {
        "aria-hidden": "true",
        viewBox: "0 0 16 16",
        width: "10",
        height: "10",
        style: { display: "block" },
        children: [
          /* @__PURE__ */ jsxRuntimeExports.jsx(
            "path",
            {
              d: "M3 2.5h6.5L13 6v7a.5.5 0 0 1-.5.5h-9A.5.5 0 0 1 3 13z",
              fill: hasNote ? "rgba(191,219,254,0.98)" : "none",
              stroke: "currentColor",
              strokeWidth: "1.2",
              strokeLinejoin: "round"
            }
          ),
          /* @__PURE__ */ jsxRuntimeExports.jsx(
            "path",
            {
              d: "M9.5 2.5V6H13",
              fill: "none",
              stroke: "currentColor",
              strokeWidth: "1.2",
              strokeLinejoin: "round"
            }
          ),
          /* @__PURE__ */ jsxRuntimeExports.jsx(
            "path",
            {
              d: "M5.2 8.1h5.2M5.2 10.2h4",
              fill: "none",
              stroke: "currentColor",
              strokeWidth: "1.1",
              strokeLinecap: "round"
            }
          )
        ]
      }
    );
    return /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
      /* @__PURE__ */ jsxRuntimeExports.jsx("style", { children: `
        .incremento-pdf-highlight-actions > button {
          opacity: 0;
          pointer-events: none;
        }
        .incremento-pdf-highlight-actions[data-highlight-hovered] > button,
        .incremento-pdf-highlight-actions:hover > button,
        .incremento-pdf-highlight-actions:focus-within > button {
          opacity: 1;
          pointer-events: auto;
        }
      ` }),
      displayHighlights.map(
        (h) => h.rects.map((r, ri) => {
          var _a;
          const line = !nativeHighlightsVisible || !((_a = h.pdf_annotation) == null ? void 0 : _a.xref) ? annotationLine(annotationStyle(h), r.w, r.h) : null;
          return /* @__PURE__ */ jsxRuntimeExports.jsx(
            "div",
            {
              "data-annotation-style": annotationStyle(h) || void 0,
              style: {
                position: "absolute",
                left: renderInfo.tlLeft + r.x * renderInfo.scale,
                top: r.y * renderInfo.scale,
                width: r.w * renderInfo.scale,
                height: r.h * renderInfo.scale,
                background: highlightBackground(h, nativeHighlightsVisible),
                border: isSnapshotHighlight(h) ? "2px solid rgba(37,99,235,0.95)" : "none",
                boxSizing: "border-box",
                mixBlendMode: isSnapshotHighlight(h) ? "normal" : "multiply",
                outline: showHighlightControls && h.id === focusedHighlightId ? "2px solid rgba(255,255,255,0.95)" : "none",
                boxShadow: showHighlightControls && h.id === focusedHighlightId ? "0 0 0 3px rgba(56,189,248,0.55)" : "none",
                pointerEvents: "none",
                zIndex: 1
              },
              children: line && /* @__PURE__ */ jsxRuntimeExports.jsx(
                "svg",
                {
                  "aria-hidden": "true",
                  viewBox: `0 0 ${r.w} ${r.h}`,
                  preserveAspectRatio: "none",
                  width: "100%",
                  height: "100%",
                  style: { display: "block", overflow: "visible" },
                  children: /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "path",
                    {
                      d: line.path,
                      fill: "none",
                      stroke: highlightSolidColor(h.color),
                      strokeWidth: "1.4",
                      strokeDasharray: line.dash,
                      strokeLinecap: line.cap
                    }
                  )
                }
              )
            },
            `${h.id}-${ri}`
          );
        })
      ),
      showHighlightControls && displayHighlights.map((h) => {
        if (!h.rects.length) return null;
        const r = h.rects[0];
        const hasNote = hasAnnotationNote(h);
        return /* @__PURE__ */ jsxRuntimeExports.jsxs(
          "div",
          {
            className: "incremento-pdf-highlight-actions",
            "data-highlight-id": String(h.id ?? ""),
            style: {
              position: "absolute",
              left: renderInfo.tlLeft + (r.x + r.w) * renderInfo.scale - (isSnapshotHighlight(h) ? 28 : 48),
              top: r.y * renderInfo.scale - 8,
              display: "inline-flex",
              alignItems: "center",
              gap: 4,
              zIndex: 10
            },
            children: [
              !isSnapshotHighlight(h) && /* @__PURE__ */ jsxRuntimeExports.jsx(
                "button",
                {
                  type: "button",
                  className: "incremento-pdf-color-action",
                  "aria-label": language.tr("reader_choose_annotation_color"),
                  title: language.tr("reader_choose_annotation_color"),
                  "aria-haspopup": "dialog",
                  onClick: () => editHighlightColor == null ? void 0 : editHighlightColor(h),
                  style: {
                    width: 16,
                    height: 16,
                    padding: 0,
                    borderRadius: "50%",
                    border: "1px solid #64748b",
                    background: highlightSolidColor(h.color),
                    cursor: "pointer"
                  }
                }
              ),
              /* @__PURE__ */ jsxRuntimeExports.jsx(
                "button",
                {
                  className: "incremento-pdf-note-action",
                  "aria-label": language.tr(hasNote ? "reader_edit_highlight_note" : "reader_add_highlight_note"),
                  title: language.tr(hasNote ? "reader_edit_highlight_note" : "reader_add_highlight_note"),
                  onClick: () => editHighlightNote(h.id),
                  style: {
                    width: 16,
                    height: 16,
                    display: "inline-flex",
                    alignItems: "center",
                    justifyContent: "center",
                    padding: 0,
                    border: hasNote ? "1px solid rgba(96,165,250,0.92)" : "1px solid rgba(148,163,184,0.9)",
                    background: hasNote ? "rgba(37,99,235,0.92)" : "rgba(55,65,81,0.9)",
                    color: "#fff",
                    borderRadius: "50%",
                    cursor: "pointer",
                    boxShadow: hasNote ? "0 0 0 1px rgba(191,219,254,0.3)" : "none"
                  },
                  children: renderNoteIcon(hasNote)
                }
              ),
              isResizableTextHighlight(h) && /* @__PURE__ */ jsxRuntimeExports.jsx(
                "button",
                {
                  className: "incremento-pdf-resize-action",
                  "aria-label": language.tr("reader_resize_highlight"),
                  title: language.tr("reader_resize_highlight"),
                  onClick: () => activateHighlightResize == null ? void 0 : activateHighlightResize(h),
                  style: {
                    width: 16,
                    height: 16,
                    display: "inline-flex",
                    alignItems: "center",
                    justifyContent: "center",
                    padding: 0,
                    border: "1px solid rgba(125,211,252,0.9)",
                    background: h.id === resizingHighlightId ? "rgba(2,132,199,0.98)" : "rgba(55,65,81,0.9)",
                    color: "#fff",
                    borderRadius: "50%",
                    cursor: "ew-resize",
                    fontSize: 11,
                    lineHeight: 1
                  },
                  children: "↔"
                }
              ),
              showHighlightDeleteButtons && /* @__PURE__ */ jsxRuntimeExports.jsx(
                "button",
                {
                  title: language.tr(isSnapshotHighlight(h) ? "reader_remove_snapshot_highlight" : "reader_remove_highlight"),
                  onClick: () => deleteHighlight(h.id),
                  style: {
                    width: 16,
                    height: 16,
                    fontSize: 10,
                    lineHeight: "16px",
                    textAlign: "center",
                    padding: 0,
                    border: "none",
                    background: "rgba(80,80,80,0.85)",
                    color: "#fff",
                    borderRadius: "50%",
                    cursor: "pointer"
                  },
                  children: "×"
                }
              )
            ]
          },
          `actions-${h.id}`
        );
      }),
      showHighlightControls && displayHighlights.map((h) => {
        if (h.id !== resizingHighlightId || !isResizableTextHighlight(h) || !h.rects.length) return null;
        const first = h.rects[0];
        const last = h.rects[h.rects.length - 1];
        const handles = [
          {
            endpoint: "start",
            left: renderInfo.tlLeft + first.x * renderInfo.scale - 12,
            top: first.y * renderInfo.scale - 28,
            stemTop: 14,
            dotTop: 2
          },
          {
            endpoint: "end",
            left: renderInfo.tlLeft + (last.x + last.w) * renderInfo.scale - 12,
            top: (last.y + last.h) * renderInfo.scale,
            stemTop: 0,
            dotTop: 14
          }
        ];
        return handles.map((handle) => /* @__PURE__ */ jsxRuntimeExports.jsxs(
          "button",
          {
            type: "button",
            className: "incremento-pdf-highlight-resize-handle",
            "data-endpoint": handle.endpoint,
            "aria-label": language.tr(
              handle.endpoint === "start" ? "reader_resize_highlight_start" : "reader_resize_highlight_end"
            ),
            title: language.tr(
              handle.endpoint === "start" ? "reader_resize_highlight_start" : "reader_resize_highlight_end"
            ),
            onPointerDown: (event) => beginHighlightResize == null ? void 0 : beginHighlightResize(h, handle.endpoint, event),
            onPointerMove: moveHighlightResize,
            onPointerUp: endHighlightResize,
            onPointerCancel: cancelHighlightResize,
            style: {
              position: "absolute",
              left: handle.left,
              top: handle.top,
              width: 24,
              height: 28,
              margin: 0,
              padding: 0,
              border: 0,
              background: "transparent",
              cursor: "ew-resize",
              touchAction: "none",
              zIndex: 14
            },
            children: [
              /* @__PURE__ */ jsxRuntimeExports.jsx("span", { "aria-hidden": "true", style: {
                position: "absolute",
                left: 11,
                top: handle.stemTop,
                width: 2,
                height: 12,
                borderRadius: 2,
                background: "rgb(14,116,144)",
                boxShadow: "0 0 0 1px rgba(255,255,255,0.78)"
              } }),
              /* @__PURE__ */ jsxRuntimeExports.jsx("span", { "aria-hidden": "true", style: {
                position: "absolute",
                left: 6,
                top: handle.dotTop,
                width: 12,
                height: 12,
                borderRadius: "50%",
                background: "rgb(14,116,144)",
                border: "2px solid #fff",
                boxSizing: "border-box",
                boxShadow: "0 1px 4px rgba(0,0,0,0.45)"
              } })
            ]
          },
          `resize-${h.id}-${handle.endpoint}`
        ));
      })
    ] });
  }
  function caretRangeAtPoint(document2, x, y) {
    if (!document2 || !Number.isFinite(x) || !Number.isFinite(y)) return null;
    if (typeof document2.caretRangeFromPoint === "function") {
      return document2.caretRangeFromPoint(x, y);
    }
    if (typeof document2.caretPositionFromPoint === "function") {
      const position = document2.caretPositionFromPoint(x, y);
      if (position == null ? void 0 : position.offsetNode) {
        const range = document2.createRange();
        range.setStart(position.offsetNode, position.offset);
        range.collapse(true);
        return range;
      }
    }
    return null;
  }
  function preciseRangeFromAnchor(document2, anchor, caret) {
    if (!document2 || !anchor || !caret || typeof caret.compareBoundaryPoints !== "function") return null;
    try {
      const next = document2.createRange();
      const caretIsBeforeAnchor = caret.compareBoundaryPoints(0, anchor) < 0;
      if (caretIsBeforeAnchor) {
        next.setStart(caret.startContainer, caret.startOffset);
        next.setEnd(anchor.startContainer, anchor.startOffset);
      } else {
        next.setStart(anchor.startContainer, anchor.startOffset);
        next.setEnd(caret.startContainer, caret.startOffset);
      }
      return next;
    } catch (_error) {
      return null;
    }
  }
  function replaceSelection(window2, range) {
    var _a;
    const selection = (_a = window2 == null ? void 0 : window2.getSelection) == null ? void 0 : _a.call(window2);
    if (!selection || !range) return false;
    if (typeof selection.setBaseAndExtent === "function") {
      selection.setBaseAndExtent(range.startContainer, range.startOffset, range.endContainer, range.endOffset);
    } else {
      selection.removeAllRanges();
      selection.addRange(range);
    }
    return true;
  }
  function caretVisualPoint(document2, caret) {
    var _a, _b;
    if (!document2 || !caret) return null;
    try {
      let rect = (_a = caret.getBoundingClientRect) == null ? void 0 : _a.call(caret);
      let useRightEdge = false;
      if (!rect || !Number.isFinite(rect.top) || !(Number(rect.height) > 0)) {
        const node = caret.startContainer;
        const length = (node == null ? void 0 : node.nodeType) === 3 ? String(node.nodeValue || "").length : 0;
        if (!length) return null;
        const offset = Math.max(0, Math.min(Number(caret.startOffset) || 0, length));
        const probe = document2.createRange();
        if (offset < length) {
          probe.setStart(node, offset);
          probe.setEnd(node, offset + 1);
        } else {
          probe.setStart(node, offset - 1);
          probe.setEnd(node, offset);
          useRightEdge = true;
        }
        rect = (_b = probe.getBoundingClientRect) == null ? void 0 : _b.call(probe);
      }
      if (!rect || !Number.isFinite(rect.top) || !(Number(rect.height) > 0)) return null;
      return {
        x: Number(useRightEdge ? rect.right : rect.left),
        y: Number(rect.top) + Number(rect.height) / 2,
        height: Number(rect.height)
      };
    } catch (_error) {
      return null;
    }
  }
  function mergedTextRows(rects) {
    const rows = [];
    let candidates = [];
    for (const rect of rects.sort((a, b) => a.top - b.top || a.left - b.left)) {
      candidates = candidates.filter((row2) => row2.bottom > rect.top);
      const row = candidates.find((candidate) => {
        const overlap = Math.min(candidate.bottom, rect.bottom) - Math.max(candidate.top, rect.top);
        const minHeight = Math.min(candidate.height, rect.height);
        const horizontalGap = Math.max(0, rect.left - candidate.right, candidate.left - rect.right);
        return overlap >= minHeight * 0.45 && horizontalGap <= Math.max(candidate.height, rect.height) * 4;
      });
      if (!row) {
        rows.push(rect);
        candidates.push(rect);
        continue;
      }
      row.top = Math.min(row.top, rect.top);
      row.bottom = Math.max(row.bottom, rect.bottom);
      row.left = Math.min(row.left, rect.left);
      row.right = Math.max(row.right, rect.right);
      row.height = Math.max(row.height, rect.height);
    }
    return rows;
  }
  function collectTextRowRects(document2, root, left = 0, top = 0) {
    var _a, _b, _c, _d;
    if (!document2 || !root || typeof document2.createTreeWalker !== "function") return [];
    const rows = [];
    try {
      const showText = ((_b = (_a = document2.defaultView) == null ? void 0 : _a.NodeFilter) == null ? void 0 : _b.SHOW_TEXT) ?? 4;
      const walker = document2.createTreeWalker(root, showText);
      const range = document2.createRange();
      while (walker.nextNode() && rows.length < 4e3) {
        const node = walker.currentNode;
        if (!((_c = node == null ? void 0 : node.nodeValue) == null ? void 0 : _c.length)) continue;
        range.selectNodeContents(node);
        for (const rect of ((_d = range.getClientRects) == null ? void 0 : _d.call(range)) || []) {
          if (!rect || !(Number(rect.height) > 0) || !(Number(rect.width) >= 0)) continue;
          rows.push({
            top: Number(rect.top) - top,
            bottom: Number(rect.bottom) - top,
            left: Number(rect.left) - left,
            right: Number(rect.right) - left,
            height: Number(rect.height)
          });
        }
      }
    } catch (_error) {
      return [];
    }
    return mergedTextRows(rows);
  }
  function createPdfSelectionRows(textLayer, { document: document2 = globalThis.document, window: window2 = globalThis.window } = {}) {
    let rows = null, width, height;
    const invalidate = () => {
      rows = null;
    };
    const observer = typeof window2.MutationObserver === "function" ? new window2.MutationObserver(invalidate) : null;
    observer == null ? void 0 : observer.observe(textLayer, { childList: true, subtree: true, characterData: true });
    return {
      read() {
        var _a;
        if (observer == null ? void 0 : observer.takeRecords().length) invalidate();
        const { left = 0, top = 0, width: nextWidth, height: nextHeight } = ((_a = textLayer.getBoundingClientRect) == null ? void 0 : _a.call(textLayer)) || {};
        if (!rows || width !== nextWidth || height !== nextHeight) {
          rows = collectTextRowRects(document2, textLayer, left, top);
          width = nextWidth;
          height = nextHeight;
        }
        return { rows, left, top };
      },
      dispose() {
        observer == null ? void 0 : observer.disconnect();
        invalidate();
      }
    };
  }
  function nearestTextRow(rows, x, y) {
    let nearest = null;
    let nearestDistance = Infinity;
    for (const row of rows) {
      const verticalDistance = y < row.top ? row.top - y : y > row.bottom ? y - row.bottom : 0;
      const horizontalDistance = x < row.left ? row.left - x : x > row.right ? x - row.right : 0;
      const distance = verticalDistance * 1e4 + horizontalDistance;
      if (distance < nearestDistance) {
        nearest = row;
        nearestDistance = distance;
      }
    }
    return nearest;
  }
  function stickyTextRow(session, candidate, y) {
    const active = session.activeRow;
    if (!active || active === candidate) {
      session.activeRow = candidate;
      return candidate;
    }
    const goingDown = candidate.top > active.top;
    const gap = goingDown ? Math.max(0, candidate.top - active.bottom) : Math.max(0, active.top - candidate.bottom);
    const hysteresis = Math.min(gap * 0.2, Math.max(active.height, candidate.height) * 0.25);
    const midpoint = goingDown ? (active.bottom + candidate.top) / 2 + hysteresis : (candidate.bottom + active.top) / 2 - hysteresis;
    if (goingDown && y < midpoint || !goingDown && y > midpoint) return active;
    session.activeRow = candidate;
    return candidate;
  }
  function isWordCharacter(character) {
    return !!character && !/[\s.,;:!?()[\]{}"“”‘’/\\|…—–-]/u.test(character);
  }
  function magneticWordCaret(document2, caret, clientX) {
    var _a;
    const node = caret == null ? void 0 : caret.startContainer;
    if (!node || node.nodeType !== 3) return caret;
    const text = String(node.nodeValue || "");
    const offset = Math.max(0, Math.min(Number(caret.startOffset) || 0, text.length));
    const candidates = [];
    for (let boundary = Math.max(0, offset - 1); boundary <= Math.min(text.length, offset + 1); boundary += 1) {
      if (isWordCharacter(text[boundary - 1]) === isWordCharacter(text[boundary])) continue;
      const range = document2.createRange();
      range.setStart(node, boundary);
      range.collapse(true);
      const point = caretVisualPoint(document2, range);
      if (!point) continue;
      const threshold = Math.max(2, Math.min(6, point.height * 0.22));
      const distance = Math.abs(point.x - Number(clientX));
      if (distance <= threshold) candidates.push({ range, distance });
    }
    candidates.sort((a, b) => a.distance - b.distance);
    return ((_a = candidates[0]) == null ? void 0 : _a.range) || caret;
  }
  function caretAtStablePoint(document2, root, session, clientX, clientY, layout) {
    const x = Number(clientX);
    const y = Number(clientY);
    const nativeCaret = caretRangeAtPoint(document2, x, y);
    const { rows, left, top } = layout;
    if (session.textRows !== rows) {
      session.textRows = rows;
      session.activeRow = null;
    }
    if (!rows.length) return nativeCaret;
    const localX = x - left, localY = y - top;
    const nearest = nearestTextRow(rows, localX, localY);
    if (!nearest) return nativeCaret;
    const targetRow = stickyTextRow(session, nearest, localY);
    const pointerInsideTarget = localX >= targetRow.left && localX <= targetRow.right && localY >= targetRow.top && localY <= targetRow.bottom;
    if (pointerInsideTarget && targetRow === nearest) {
      const nativePoint = caretVisualPoint(document2, nativeCaret);
      if (nativePoint && Math.abs(nativePoint.y - y) <= Math.max(6, nativePoint.height * 1.5)) {
        return magneticWordCaret(document2, nativeCaret, x);
      }
    }
    const inset = Math.min(1, Math.max(0, targetRow.height / 4));
    const probeX = left + Math.max(targetRow.left + inset, Math.min(localX, targetRow.right - inset));
    const probeY = top + Math.max(targetRow.top + inset, Math.min(localY, targetRow.bottom - inset));
    const snapped = caretRangeAtPoint(document2, probeX, probeY);
    const resolved = (snapped == null ? void 0 : snapped.startContainer) && root.contains(snapped.startContainer) ? snapped : nativeCaret;
    if (localX < targetRow.left || localX > targetRow.right) return resolved;
    return magneticWordCaret(document2, resolved, probeX);
  }
  function caretMovementMatchesPointer(document2, session, caret, clientY) {
    const nextPointerY = Number(clientY);
    const nextPoint = caretVisualPoint(document2, caret);
    const previousPointerY = session.lastPointerY;
    const previousPoint = session.lastCaretPoint;
    session.lastPointerY = nextPointerY;
    if (!nextPoint) return true;
    if (!previousPoint || !Number.isFinite(previousPointerY) || !Number.isFinite(nextPointerY)) {
      session.lastCaretPoint = nextPoint;
      return true;
    }
    const pointerDelta = nextPointerY - previousPointerY;
    const caretDelta = nextPoint.y - previousPoint.y;
    const lineHeight = Math.max(1, previousPoint.height, nextPoint.height);
    const movesOpposite = Math.abs(pointerDelta) >= 1 && pointerDelta * caretDelta < 0 && Math.abs(caretDelta) > lineHeight * 0.75;
    const leapsPastPointer = Math.abs(caretDelta) > Math.abs(pointerDelta) + lineHeight * 2.25;
    if (movesOpposite || leapsPastPointer) return false;
    session.lastCaretPoint = nextPoint;
    return true;
  }
  function installPrecisePdfSelectionDrag(textLayer, {
    document: document2 = globalThis.document,
    window: window2 = globalThis.window,
    onSelectionHandlesChange = () => {
    },
    onCollapsedClick = () => {
    },
    onSelectionChange = () => {
    },
    geometry = null
  } = {}) {
    if (!textLayer || !document2 || !window2) return () => {
    };
    let session = null;
    const rows = geometry || createPdfSelectionRows(textLayer, { document: document2, window: window2 });
    const usePointerEvents = typeof window2.PointerEvent === "function";
    const startEvent = usePointerEvents ? "pointerdown" : "mousedown";
    const moveEvent = usePointerEvents ? "pointermove" : "mousemove";
    const endEvent = usePointerEvents ? "pointerup" : "mouseup";
    const releasePointer = () => {
      const pointerId = session == null ? void 0 : session.pointerId;
      if (pointerId === null || pointerId === void 0 || typeof textLayer.releasePointerCapture !== "function") return;
      try {
        textLayer.releasePointerCapture(pointerId);
      } catch (_error) {
      }
    };
    const blockNativeSelection = (event) => {
      var _a;
      if (session) (_a = event.preventDefault) == null ? void 0 : _a.call(event);
    };
    const hideHandlesOutsideSelection = (event) => {
      var _a;
      const target = event == null ? void 0 : event.target;
      if ((_a = target == null ? void 0 : target.closest) == null ? void 0 : _a.call(target, ".incremento-pdf-selection-resize-handle")) return;
      onSelectionHandlesChange(false);
    };
    const update = (event) => {
      var _a;
      if (!session) return false;
      (_a = event.preventDefault) == null ? void 0 : _a.call(event);
      const caret = caretAtStablePoint(document2, textLayer, session, event.clientX, event.clientY, rows.read());
      if (!(caret == null ? void 0 : caret.startContainer) || !textLayer.contains(caret.startContainer)) return false;
      if (!caretMovementMatchesPointer(document2, session, caret, event.clientY)) return false;
      if (session.caretNode === caret.startContainer && session.caretOffset === caret.startOffset) return true;
      const next = preciseRangeFromAnchor(document2, session.anchor, caret);
      if (!next || !textLayer.contains(next.commonAncestorContainer)) return false;
      const replaced = replaceSelection(window2, next);
      if (replaced) {
        session.caretNode = caret.startContainer;
        session.caretOffset = caret.startOffset;
        if (!session.moved && !next.collapsed) {
          session.moved = true;
          onSelectionHandlesChange(true);
        }
        onSelectionChange();
      }
      return replaced;
    };
    const finish = (event) => {
      if (!session) return;
      update(event);
      const clickPoint = session.moved ? null : {
        clientX: Number(event == null ? void 0 : event.clientX),
        clientY: Number(event == null ? void 0 : event.clientY)
      };
      releasePointer();
      session = null;
      if (clickPoint) onCollapsedClick(clickPoint);
    };
    const cancel = () => {
      if (!session) return;
      releasePointer();
      session = null;
      onSelectionHandlesChange(false);
    };
    const start = (event) => {
      var _a, _b;
      if (event.button !== 0 || Number(event.detail || 1) > 1 || usePointerEvents && event.isPrimary === false || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
      const initialSession = {};
      const caret = caretAtStablePoint(
        document2,
        textLayer,
        initialSession,
        event.clientX,
        event.clientY,
        rows.read()
      );
      if (!(caret == null ? void 0 : caret.startContainer) || !textLayer.contains(caret.startContainer)) return;
      (_a = event.preventDefault) == null ? void 0 : _a.call(event);
      const anchor = typeof caret.cloneRange === "function" ? caret.cloneRange() : caret;
      (_b = anchor.collapse) == null ? void 0 : _b.call(anchor, true);
      if (!replaceSelection(window2, anchor)) return;
      const pointerId = usePointerEvents && Number.isFinite(event.pointerId) ? event.pointerId : null;
      session = {
        anchor,
        pointerId,
        lastPointerY: Number(event.clientY),
        lastCaretPoint: caretVisualPoint(document2, caret),
        textRows: initialSession.textRows,
        activeRow: initialSession.activeRow,
        caretNode: caret.startContainer,
        caretOffset: caret.startOffset,
        moved: false
      };
      onSelectionHandlesChange(false);
      onSelectionChange();
      if (pointerId !== null && typeof textLayer.setPointerCapture === "function") {
        try {
          textLayer.setPointerCapture(pointerId);
        } catch (_error) {
        }
      }
    };
    textLayer.addEventListener(startEvent, start, true);
    document2.addEventListener(startEvent, hideHandlesOutsideSelection, true);
    document2.addEventListener(moveEvent, update, true);
    document2.addEventListener(endEvent, finish, true);
    if (usePointerEvents) document2.addEventListener("pointercancel", cancel, true);
    document2.addEventListener("mousedown", blockNativeSelection, true);
    document2.addEventListener("selectstart", blockNativeSelection, true);
    document2.addEventListener("dragstart", blockNativeSelection, true);
    return () => {
      if (!geometry) rows.dispose();
      releasePointer();
      session = null;
      onSelectionHandlesChange(false);
      textLayer.removeEventListener(startEvent, start, true);
      document2.removeEventListener(startEvent, hideHandlesOutsideSelection, true);
      document2.removeEventListener(moveEvent, update, true);
      document2.removeEventListener(endEvent, finish, true);
      if (usePointerEvents) document2.removeEventListener("pointercancel", cancel, true);
      document2.removeEventListener("mousedown", blockNativeSelection, true);
      document2.removeEventListener("selectstart", blockNativeSelection, true);
      document2.removeEventListener("dragstart", blockNativeSelection, true);
    };
  }
  function stablePdfEndpointCaret(textLayer, currentRange, endpoint, clientX, clientY, {
    document: document2 = globalThis.document,
    dragState = {},
    geometry = null
  } = {}) {
    if (!textLayer || !currentRange || !["start", "end"].includes(endpoint)) return null;
    if (dragState && typeof dragState === "object") {
      const layout = (geometry == null ? void 0 : geometry.read()) || {
        rows: dragState.textRows || collectTextRowRects(document2, textLayer),
        left: 0,
        top: 0
      };
      if (dragState.textRows !== layout.rows) {
        dragState.textRows = layout.rows;
        dragState.activeRow = null;
      }
      if (!dragState.activeRow && layout.rows.length) {
        try {
          const boundary = document2.createRange();
          const container2 = endpoint === "start" ? currentRange.startContainer : currentRange.endContainer;
          const offset = endpoint === "start" ? currentRange.startOffset : currentRange.endOffset;
          boundary.setStart(container2, offset);
          boundary.collapse(true);
          const point = caretVisualPoint(document2, boundary);
          if (point) dragState.activeRow = nearestTextRow(layout.rows, point.x - layout.left, point.y - layout.top);
        } catch (_error) {
        }
      }
      return caretAtStablePoint(document2, textLayer, dragState, clientX, clientY, layout);
    }
    return caretRangeAtPoint(document2, Number(clientX), Number(clientY));
  }
  function observePdfHandleRawMoves(handle, pointerId, move, {
    document: document2 = globalThis.document,
    window: window2 = globalThis.window
  } = {}) {
    if (!Number.isFinite(pointerId) || !("onpointerrawupdate" in window2) || !(handle == null ? void 0 : handle.hasPointerCapture)) return null;
    let latestSample = -Infinity;
    let latestRawSample = -Infinity;
    const rawMove = (event) => {
      if (event.pointerId !== pointerId || !(event.buttons & 1) || !handle.hasPointerCapture(pointerId) || event.timeStamp < latestSample) return;
      latestSample = latestRawSample = event.timeStamp;
      move(event);
    };
    const options = { capture: true };
    document2.addEventListener("pointerrawupdate", rawMove, options);
    return {
      acceptPointerMove(event) {
        var _a, _b;
        const stamp = ((_b = (_a = event.getCoalescedEvents) == null ? void 0 : _a.call(event).at(-1)) == null ? void 0 : _b.timeStamp) ?? event.timeStamp;
        if (stamp <= latestRawSample || stamp < latestSample) return false;
        latestSample = stamp;
        return true;
      },
      dispose() {
        document2.removeEventListener("pointerrawupdate", rawMove, options);
      }
    };
  }
  function movePdfSelectionEndpoint(textLayer, currentRange, endpoint, clientX, clientY, {
    document: document2 = globalThis.document,
    window: window2 = globalThis.window,
    dragState = null,
    geometry = null,
    onSelectionChange = () => {
    }
  } = {}) {
    if (!textLayer || !currentRange || !["start", "end"].includes(endpoint)) return null;
    const caret = stablePdfEndpointCaret(
      textLayer,
      currentRange,
      endpoint,
      clientX,
      clientY,
      { document: document2, dragState, geometry }
    );
    if (!(caret == null ? void 0 : caret.startContainer) || !textLayer.contains(caret.startContainer)) return null;
    const atStart = endpoint === "start";
    if (caret.startContainer === (atStart ? currentRange.startContainer : currentRange.endContainer) && caret.startOffset === (atStart ? currentRange.startOffset : currentRange.endOffset)) {
      return !currentRange.collapsed && textLayer.contains(currentRange.commonAncestorContainer) ? currentRange : null;
    }
    try {
      const next = document2.createRange();
      if (endpoint === "start") {
        next.setStart(caret.startContainer, caret.startOffset);
        next.setEnd(currentRange.endContainer, currentRange.endOffset);
      } else {
        next.setStart(currentRange.startContainer, currentRange.startOffset);
        next.setEnd(caret.startContainer, caret.startOffset);
      }
      if (next.collapsed || !textLayer.contains(next.commonAncestorContainer)) return null;
      if (!replaceSelection(window2, next)) return null;
      onSelectionChange();
      return next;
    } catch (_error) {
      return null;
    }
  }
  function isShortResizeRange(document2, range) {
    const walker = document2.createTreeWalker(range.commonAncestorContainer, 4);
    walker.currentNode = range.startContainer;
    for (let count = 1; count < 8; count++) {
      const node = walker.nextNode();
      if (!node) break;
      if (node === range.endContainer) return true;
    }
    return false;
  }
  function observePdfTextSelection(textLayer, onChange, {
    document: document2 = globalThis.document,
    window: window2 = globalThis.window
  } = {}) {
    let frame = null;
    let geometryChanged = false;
    let previous = null;
    const update = (selection = window2.getSelection()) => {
      frame = null;
      const force = geometryChanged;
      geometryChanged = false;
      if (!selection || selection.isCollapsed || !selection.rangeCount) {
        if (force || previous !== null) onChange([]);
        previous = null;
        return;
      }
      const singleRange = selection.rangeCount === 1 ? selection.getRangeAt(0) : null;
      const endpoints = (singleRange == null ? void 0 : singleRange.startContainer) && [
        singleRange.startContainer,
        singleRange.startOffset,
        singleRange.endContainer,
        singleRange.endOffset
      ];
      if (!force && endpoints && previous && endpoints.every((value, index) => previous[index] === value)) return;
      previous = endpoints || [];
      const rects = [];
      const layerRect = textLayer.getBoundingClientRect();
      for (let index = 0; index < selection.rangeCount; index += 1) {
        const range = singleRange || selection.getRangeAt(index);
        if (!textLayer.contains(range.commonAncestorContainer)) {
          onChange([]);
          return;
        }
        rects.push(...Array.from(range.getClientRects(), (rect) => ({
          x: rect.left - layerRect.left,
          y: rect.top - layerRect.top,
          w: rect.width,
          h: rect.height
        })));
      }
      onChange(normalizePdfHighlightRects(rects), layerRect);
    };
    const selectionChanged = () => {
      if (frame === null) frame = window2.requestAnimationFrame(() => update());
    };
    const schedule = () => {
      geometryChanged = true;
      selectionChanged();
    };
    const paint = ({ resize = false } = {}) => {
      var _a, _b;
      const selection = window2.getSelection();
      const range = (selection == null ? void 0 : selection.rangeCount) === 1 ? selection.getRangeAt(0) : null;
      if (!range || ((_a = range.startContainer) == null ? void 0 : _a.nodeType) !== 3 || ((_b = range.endContainer) == null ? void 0 : _b.nodeType) !== 3 || range.startContainer !== range.endContainer && !(resize && textLayer.contains(range.commonAncestorContainer) && isShortResizeRange(document2, range))) {
        selectionChanged();
        return;
      }
      if (frame !== null) window2.cancelAnimationFrame(frame);
      update(selection);
    };
    const observer = new window2.MutationObserver(schedule);
    observer.observe(textLayer, { childList: true, subtree: true, characterData: true });
    document2.addEventListener("selectionchange", selectionChanged);
    schedule();
    const dispose = () => {
      document2.removeEventListener("selectionchange", selectionChanged);
      observer.disconnect();
      if (frame !== null) window2.cancelAnimationFrame(frame);
    };
    return { schedule, paint, dispose };
  }
  function pdfSelectionMarkPosition(boxes, bounds, viewportWidth, toolbarTop, width = 32) {
    const first = boxes[0];
    const last = boxes[boxes.length - 1];
    const right = viewportWidth - bounds.left;
    const bottom = toolbarTop - bounds.top;
    const below = last.y + last.h + 6;
    const above = first.y - 38;
    const useStart = below + 32 > bottom && above + bounds.top >= 4;
    const x = useStart ? first.x : last.x + last.w;
    return {
      left: Math.max(4 - bounds.left, Math.min(
        right - width - 4,
        x + 20 + width <= right ? x + 16 : x - width - 16
      )),
      top: useStart ? above : Math.max(4 - bounds.top, Math.min(bottom - 36, below))
    };
  }
  const DEFAULT_LANGUAGE = createReaderLanguage("en");
  const ACTION_SIZE = 32;
  const ACTION_GAP = 4;
  const selectionButtonStyle = {
    width: ACTION_SIZE,
    height: ACTION_SIZE,
    display: "grid",
    placeItems: "center",
    padding: 0,
    borderRadius: 8,
    background: "#1e293b",
    color: "white",
    border: "1px solid #94a3b8",
    boxShadow: "0 2px 6px #0005",
    cursor: "pointer"
  };
  function PdfSelectionLayer({
    language = DEFAULT_LANGUAGE,
    textLayerRef,
    renderInfo,
    onTextClick = () => {
    },
    onMarkSelection,
    onAnnotateSelection,
    markColor,
    controlsRef
  }) {
    const [rects, setRects] = reactExports.useState([]);
    const [selectionHandlesVisible, setSelectionHandlesVisible] = reactExports.useState(false);
    const [markPosition, setMarkPosition] = reactExports.useState(null);
    const resizeRef = reactExports.useRef(null);
    const clickRef = reactExports.useRef(onTextClick);
    const geometryRef = reactExports.useRef(null);
    const repaintRef = reactExports.useRef(null);
    const paintGestureRef = reactExports.useRef(null);
    const actionWidth = onAnnotateSelection ? 2 * ACTION_SIZE + ACTION_GAP : ACTION_SIZE;
    const retireResize = reactExports.useCallback(() => {
      var _a, _b;
      (_b = (_a = resizeRef.current) == null ? void 0 : _a.rawMoves) == null ? void 0 : _b.dispose();
      resizeRef.current = null;
    }, []);
    reactExports.useEffect(() => {
      clickRef.current = onTextClick;
    }, [onTextClick]);
    reactExports.useEffect(() => {
      const textLayer = textLayerRef.current;
      if (!textLayer) return;
      const geometry = createPdfSelectionRows(textLayer);
      geometryRef.current = geometry;
      let showingSelection = false;
      const { schedule, paint, dispose } = observePdfTextSelection(textLayer, (boxes, bounds) => {
        var _a;
        if (!boxes.length && !showingSelection) return;
        showingSelection = boxes.length > 0;
        if (!showingSelection) retireResize();
        const position = boxes.length ? pdfSelectionMarkPosition(
          boxes,
          bounds,
          window.innerWidth,
          ((_a = controlsRef == null ? void 0 : controlsRef.current) == null ? void 0 : _a.getBoundingClientRect().top) ?? window.innerHeight,
          actionWidth
        ) : null;
        reactDomExports.flushSync(() => {
          setRects((previous) => boxes.length || previous.length ? boxes : previous);
          setMarkPosition(position);
        });
      });
      repaintRef.current = schedule;
      paintGestureRef.current = paint;
      const stopPreciseDrag = installPrecisePdfSelectionDrag(textLayer, {
        geometry,
        onSelectionHandlesChange: setSelectionHandlesVisible,
        onSelectionChange: paint,
        onCollapsedClick: (point) => clickRef.current(point)
      });
      return () => {
        stopPreciseDrag();
        dispose();
        geometry.dispose();
        geometryRef.current = repaintRef.current = paintGestureRef.current = null;
        retireResize();
      };
    }, [textLayerRef, controlsRef, retireResize, actionWidth]);
    reactExports.useEffect(() => {
      var _a;
      (_a = repaintRef.current) == null ? void 0 : _a.call(repaintRef);
    }, [renderInfo]);
    const beginResize = (endpoint, event) => {
      var _a, _b;
      if (event.button !== 0 || event.isPrimary === false || resizeRef.current) return;
      const textLayer = textLayerRef.current;
      const selection = window.getSelection();
      if (!textLayer || !selection || selection.isCollapsed || !selection.rangeCount) return;
      const range = selection.getRangeAt(0);
      if (!textLayer.contains(range.commonAncestorContainer)) return;
      event.preventDefault();
      event.stopPropagation();
      try {
        (_b = (_a = event.currentTarget) == null ? void 0 : _a.setPointerCapture) == null ? void 0 : _b.call(_a, event.pointerId);
      } catch (_) {
      }
      resizeRef.current = {
        endpoint,
        range: range.cloneRange(),
        original: range.cloneRange(),
        pointerId: Number.isFinite(Number(event.pointerId)) ? Number(event.pointerId) : null,
        dragState: {},
        rawMoves: observePdfHandleRawMoves(event.currentTarget, event.pointerId, moveResize)
      };
    };
    const moveResize = (event) => {
      const session = resizeRef.current;
      const textLayer = textLayerRef.current;
      if (!session || !textLayer) return;
      if (session.pointerId !== null && Number(event.pointerId) !== session.pointerId) return;
      const next = movePdfSelectionEndpoint(
        textLayer,
        session.range,
        session.endpoint,
        Number(event.clientX),
        Number(event.clientY),
        {
          dragState: session.dragState,
          geometry: geometryRef.current,
          onSelectionChange: () => {
            var _a;
            return (_a = paintGestureRef.current) == null ? void 0 : _a.call(paintGestureRef, { resize: true });
          }
        }
      );
      if (next) session.range = next;
    };
    const moveResizeWithFallback = (event) => {
      var _a, _b;
      const raw = (_a = resizeRef.current) == null ? void 0 : _a.rawMoves;
      if (((_b = resizeRef.current) == null ? void 0 : _b.pointerId) === event.pointerId && raw && !raw.acceptPointerMove(event.nativeEvent)) return;
      moveResize(event);
    };
    const activeResizeFor = (event) => {
      const session = resizeRef.current;
      return session && (session.pointerId === null || session.pointerId === event.pointerId) ? session : null;
    };
    const endResize = (event) => {
      var _a, _b;
      if (!activeResizeFor(event)) return;
      moveResize(event);
      retireResize();
      if ((_b = (_a = event.currentTarget) == null ? void 0 : _a.hasPointerCapture) == null ? void 0 : _b.call(_a, event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId);
    };
    const cancelResize = (event) => {
      var _a, _b, _c;
      const session = activeResizeFor(event);
      if (!session) return;
      retireResize();
      const selection = window.getSelection();
      if (selection) {
        selection.removeAllRanges();
        selection.addRange(session.original);
        (_a = repaintRef.current) == null ? void 0 : _a.call(repaintRef);
      }
      if ((_c = (_b = event.currentTarget) == null ? void 0 : _b.hasPointerCapture) == null ? void 0 : _c.call(_b, event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId);
    };
    if (!rects.length) return null;
    const first = rects[0];
    const last = rects[rects.length - 1];
    const handles = selectionHandlesVisible ? [
      { endpoint: "start", left: first.x - 12, top: first.y - 28, stemTop: 14, dotTop: 2 },
      { endpoint: "end", left: last.x + last.w - 12, top: last.y + last.h, stemTop: 0, dotTop: 14 }
    ] : [];
    return /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
      /* @__PURE__ */ jsxRuntimeExports.jsx("style", { children: "#pdf-text-layer ::selection { background: transparent; }" }),
      /* @__PURE__ */ jsxRuntimeExports.jsxs(
        "div",
        {
          id: "pdf-selection-layer",
          "aria-hidden": false,
          style: {
            position: "absolute",
            left: renderInfo.tlLeft,
            top: 0,
            pointerEvents: "none",
            userSelect: "none",
            zIndex: handles.length ? 12 : 3
          },
          children: [
            rects.map((rect, index) => /* @__PURE__ */ jsxRuntimeExports.jsx(
              "div",
              {
                style: {
                  position: "absolute",
                  left: rect.x,
                  top: rect.y,
                  width: rect.w,
                  height: rect.h,
                  background: "rgba(0,100,255,0.3)",
                  mixBlendMode: "multiply"
                }
              },
              index
            )),
            onMarkSelection && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: {
              position: "absolute",
              ...markPosition,
              display: "flex",
              gap: ACTION_GAP,
              pointerEvents: "auto"
            }, children: [
              /* @__PURE__ */ jsxRuntimeExports.jsx(
                "button",
                {
                  type: "button",
                  "aria-label": language.tr("reader_mark_selection"),
                  title: language.tr("reader_mark_selection"),
                  onMouseDown: (event) => event.preventDefault(),
                  onClick: onMarkSelection,
                  style: selectionButtonStyle,
                  children: /* @__PURE__ */ jsxRuntimeExports.jsxs("svg", { "aria-hidden": "true", width: "22", height: "22", viewBox: "0 0 24 24", children: [
                    /* @__PURE__ */ jsxRuntimeExports.jsx(
                      "path",
                      {
                        d: "M5 14 16 3l5 5-11 11H5v-5Zm2-2 5 5",
                        fill: highlightSolidColor(markColor),
                        stroke: "currentColor",
                        strokeWidth: "1.8",
                        strokeLinejoin: "round"
                      }
                    ),
                    /* @__PURE__ */ jsxRuntimeExports.jsx("path", { d: "M3 22h18", stroke: highlightSolidColor(markColor), strokeWidth: "3" })
                  ] })
                }
              ),
              onAnnotateSelection && /* @__PURE__ */ jsxRuntimeExports.jsx(
                "button",
                {
                  type: "button",
                  "aria-label": language.tr("reader_add_note"),
                  title: language.tr("reader_add_note"),
                  onMouseDown: (event) => event.preventDefault(),
                  onClick: onAnnotateSelection,
                  style: selectionButtonStyle,
                  children: /* @__PURE__ */ jsxRuntimeExports.jsx("svg", { "aria-hidden": "true", width: "21", height: "21", viewBox: "0 0 16 16", children: /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "path",
                    {
                      d: "M3 2.5h6.5L13 6v7H3zM9.5 2.5V6H13M5.2 8.1h5.2M5.2 10.2h4",
                      fill: "none",
                      stroke: "currentColor",
                      strokeWidth: "1.2",
                      strokeLinejoin: "round",
                      strokeLinecap: "round"
                    }
                  ) })
                }
              )
            ] }),
            handles.map((handle) => /* @__PURE__ */ jsxRuntimeExports.jsxs(
              "button",
              {
                type: "button",
                className: "incremento-pdf-selection-resize-handle",
                "data-endpoint": handle.endpoint,
                "aria-label": language.tr(
                  handle.endpoint === "start" ? "reader_resize_highlight_start" : "reader_resize_highlight_end"
                ),
                title: language.tr(
                  handle.endpoint === "start" ? "reader_resize_highlight_start" : "reader_resize_highlight_end"
                ),
                onPointerDown: (event) => beginResize(handle.endpoint, event),
                onPointerMove: moveResizeWithFallback,
                onPointerUp: endResize,
                onPointerCancel: cancelResize,
                onLostPointerCapture: (event) => {
                  if (activeResizeFor(event)) retireResize();
                },
                style: {
                  position: "absolute",
                  left: handle.left,
                  top: handle.top,
                  width: 24,
                  height: 28,
                  margin: 0,
                  padding: 0,
                  border: 0,
                  background: "transparent",
                  cursor: "ew-resize",
                  pointerEvents: "auto",
                  touchAction: "none",
                  zIndex: 4
                },
                children: [
                  /* @__PURE__ */ jsxRuntimeExports.jsx("span", { "aria-hidden": "true", style: {
                    position: "absolute",
                    left: 11,
                    top: handle.stemTop,
                    width: 2,
                    height: 12,
                    borderRadius: 2,
                    background: "rgb(14,116,144)",
                    boxShadow: "0 0 0 1px rgba(255,255,255,0.78)"
                  } }),
                  /* @__PURE__ */ jsxRuntimeExports.jsx("span", { "aria-hidden": "true", style: {
                    position: "absolute",
                    left: 6,
                    top: handle.dotTop,
                    width: 12,
                    height: 12,
                    borderRadius: "50%",
                    background: "rgb(14,116,144)",
                    border: "2px solid #fff",
                    boxSizing: "border-box",
                    boxShadow: "0 1px 4px rgba(0,0,0,0.45)"
                  } })
                ]
              },
              handle.endpoint
            ))
          ]
        }
      )
    ] });
  }
  function SnapshotImage({ doc, page, rect, large, tr }) {
    const host = reactExports.useRef(null);
    const [status, setStatus] = reactExports.useState("loading");
    reactExports.useEffect(() => {
      const node = host.current;
      const controller = new globalThis.AbortController();
      const { signal } = controller;
      setStatus("loading");
      const paint = async () => {
        const canvas = document.createElement("canvas");
        try {
          await renderSavedSnapshot(doc, page, rect, canvas, large ? 3200 : 800, signal);
          if (signal.aborted) return;
          canvas.style.cssText = "display:block;width:100%;height:100%;object-fit:contain";
          node.replaceChildren(canvas);
          setStatus("ready");
        } catch {
          if (!signal.aborted) setStatus("error");
        }
      };
      let observer;
      if (large) void paint();
      else {
        observer = new globalThis.IntersectionObserver((entries) => {
          if (signal.aborted || !entries.some((entry) => entry.isIntersecting)) return;
          observer.disconnect();
          void paint();
        });
        observer.observe(node);
      }
      return () => {
        controller.abort();
        observer == null ? void 0 : observer.disconnect();
        node.replaceChildren();
      };
    }, [doc, page, rect, large]);
    return /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { position: "relative", height: "100%" }, children: [
      /* @__PURE__ */ jsxRuntimeExports.jsx("div", { role: "img", "aria-label": tr("reader_snapshot"), ref: host, style: { height: "100%" } }),
      status !== "ready" && /* @__PURE__ */ jsxRuntimeExports.jsx("span", { role: "status", style: { position: "absolute", inset: 0, display: "grid", placeItems: "center" }, children: tr(status === "error" ? "reader_render_error" : "reader_link_preview_loading") })
    ] });
  }
  function SnapshotDialog({ tr, onClose, ...image }) {
    const dialog = reactExports.useRef(null);
    const pane = reactExports.useRef(null);
    const drag = reactExports.useRef(null);
    const [zoom, setZoom] = reactExports.useState(1);
    const previous = reactExports.useRef(1);
    const adjust = (delta) => setZoom((value) => Math.min(8, Math.max(1, value + delta)));
    reactExports.useLayoutEffect(() => {
      const node = dialog.current;
      node.showModal();
      return () => node.close();
    }, []);
    reactExports.useLayoutEffect(() => {
      const node = pane.current;
      const ratio = zoom / previous.current;
      node.scrollLeft = (node.scrollLeft + node.clientWidth / 2) * ratio - node.clientWidth / 2;
      node.scrollTop = (node.scrollTop + node.clientHeight / 2) * ratio - node.clientHeight / 2;
      previous.current = zoom;
    }, [zoom]);
    const label = tr("reader_snapshot") + " · " + tr("reader_page_number", { page: image.page });
    return /* @__PURE__ */ jsxRuntimeExports.jsx(
      "dialog",
      {
        ref: dialog,
        "aria-label": label,
        onClose,
        onClick: (e) => e.stopPropagation(),
        onKeyDown: (e) => {
          e.stopPropagation();
          if (["+", "=", "-", "0"].includes(e.key)) {
            e.preventDefault();
            if (e.key === "0") setZoom(1);
            else adjust(e.key === "-" ? -0.5 : 0.5);
          }
        },
        style: {
          width: "94vw",
          height: "90vh",
          background: "#202124",
          color: "#eee",
          border: "1px solid #666",
          borderRadius: 10,
          padding: 0,
          overflow: "hidden"
        },
        children: /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { height: "100%", display: "flex", flexDirection: "column" }, children: [
          /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { display: "flex", alignItems: "center", flexWrap: "wrap", padding: 10, gap: 8 }, children: [
            /* @__PURE__ */ jsxRuntimeExports.jsx("strong", { style: { marginRight: "auto" }, children: label }),
            /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-label": tr("reader_zoom_out"), title: tr("reader_zoom_out"), disabled: zoom <= 1, onClick: () => adjust(-0.5), children: "−" }),
            /* @__PURE__ */ jsxRuntimeExports.jsxs("output", { children: [
              zoom * 100,
              "%"
            ] }),
            /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-label": tr("reader_zoom_in"), title: tr("reader_zoom_in"), disabled: zoom >= 8, onClick: () => adjust(0.5), children: "+" }),
            /* @__PURE__ */ jsxRuntimeExports.jsx("button", { title: tr("reader_zoom") + " 100% (0)", onClick: () => setZoom(1), children: "100%" }),
            /* @__PURE__ */ jsxRuntimeExports.jsx("button", { onClick: () => dialog.current.close(), children: tr("reader_close") })
          ] }),
          /* @__PURE__ */ jsxRuntimeExports.jsx(
            "div",
            {
              ref: pane,
              tabIndex: 0,
              style: {
                flex: 1,
                overflow: "auto",
                background: "#141414",
                cursor: zoom > 1 ? "grab" : "default",
                touchAction: "none",
                userSelect: "none"
              },
              onPointerDown: (e) => {
                if (e.button !== 0 || zoom === 1) return;
                const node = e.currentTarget;
                node.setPointerCapture(e.pointerId);
                drag.current = { x: node.scrollLeft + e.clientX, y: node.scrollTop + e.clientY };
              },
              onPointerMove: (e) => {
                if (!drag.current || !e.currentTarget.hasPointerCapture(e.pointerId)) return;
                e.currentTarget.scrollTo(drag.current.x - e.clientX, drag.current.y - e.clientY);
              },
              onLostPointerCapture: () => {
                drag.current = null;
              },
              children: /* @__PURE__ */ jsxRuntimeExports.jsx("div", { style: { width: zoom * 100 + "%", height: zoom * 100 + "%" }, children: /* @__PURE__ */ jsxRuntimeExports.jsx(SnapshotImage, { ...image, tr, large: true }) })
            }
          )
        ] })
      }
    );
  }
  function PdfSnapshotPreview({ doc, page, rect, tr }) {
    const [open, setOpen] = reactExports.useState(false);
    const label = tr("reader_snapshot") + " · " + tr("reader_zoom_in");
    return /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
      /* @__PURE__ */ jsxRuntimeExports.jsx(
        "button",
        {
          type: "button",
          "aria-label": label,
          title: label,
          style: { width: "100%", height: "clamp(90px, 22vh, 180px)", padding: 4, cursor: "zoom-in" },
          onClick: (e) => {
            e.stopPropagation();
            setOpen(true);
          },
          children: /* @__PURE__ */ jsxRuntimeExports.jsx(SnapshotImage, { doc, page, rect, tr })
        }
      ),
      open && /* @__PURE__ */ jsxRuntimeExports.jsx(SnapshotDialog, { doc, page, rect, tr, onClose: () => setOpen(false) })
    ] });
  }
  function PdfSnapshotButton({ mode, tr, onToggle }) {
    const active = reactExports.useSyncExternalStore(mode.subscribe, mode.getSnapshot);
    return /* @__PURE__ */ jsxRuntimeExports.jsxs(
      "button",
      {
        type: "button",
        title: active ? tr("reader_cancel_snapshot") : tr("reader_draw_snapshot"),
        "aria-pressed": active,
        style: {
          background: active ? "rgba(37,99,235,0.2)" : "transparent",
          border: "1px solid rgba(37,99,235,0.5)",
          borderRadius: 8,
          color: active ? "rgb(37,99,235)" : "inherit",
          cursor: "pointer",
          padding: "4px 10px",
          fontSize: 12,
          fontWeight: active ? "bold" : "normal"
        },
        onClick: () => {
          onToggle();
          mode.setActive(!mode.getSnapshot());
        },
        children: [
          "📷 ",
          tr("reader_snapshot")
        ]
      }
    );
  }
  function PdfSnapshotLayer({ mode, previewRef, onStart, onMove, onEnd }) {
    const active = reactExports.useSyncExternalStore(mode.subscribe, mode.getSnapshot);
    if (!active) return null;
    return /* @__PURE__ */ jsxRuntimeExports.jsx(
      "div",
      {
        "data-pdf-snapshot-overlay": "true",
        style: { position: "absolute", inset: 0, cursor: "crosshair", zIndex: 20, userSelect: "none" },
        onMouseDown: onStart,
        onMouseMove: onMove,
        onMouseUp: onEnd,
        children: /* @__PURE__ */ jsxRuntimeExports.jsx("div", { ref: previewRef, style: {
          display: "none",
          position: "absolute",
          border: "2px dashed rgb(37,99,235)",
          background: "rgba(37,99,235,0.08)",
          pointerEvents: "none",
          boxSizing: "border-box"
        } })
      }
    );
  }
  const DEFAULT_PDF_LINK_PREVIEW_ZOOM = 1.5;
  const MAX_WIDTH = 4096;
  const MAX_HEIGHT = 640;
  const MAX_PIXELS = 4 * 1024 * 1024;
  const CONTEXT = 24;
  const CACHE_SIZE = 4;
  const CACHE_BYTES = 32 * 1024 * 1024;
  function normalizePdfLinkPreviewZoom(raw) {
    const value = typeof raw === "number" || typeof raw === "string" && raw.trim() ? Number(raw) : NaN;
    return Number.isFinite(value) ? Math.round(Math.max(1, Math.min(4, value)) * 4) / 4 : DEFAULT_PDF_LINK_PREVIEW_ZOOM;
  }
  function normalizePdfLinkPreviewSize(raw) {
    if (!raw || !["width", "height"].every((key) => typeof raw[key] === "number" && Number.isFinite(raw[key]) && raw[key] > 0)) return null;
    return {
      width: Math.round(Math.min(4096, Math.max(280, raw.width))),
      height: Math.round(Math.min(4096, Math.max(160, raw.height)))
    };
  }
  function pdfLinkPreviewLayout(size, anchor, viewportWidth, viewportHeight, position = null) {
    const preferred = normalizePdfLinkPreviewSize(size) || { width: 560, height: 360 };
    const width = Math.max(1, Math.min(preferred.width, viewportWidth - 24));
    const height = Math.max(1, Math.min(preferred.height, viewportHeight - 24));
    const left = Math.max(12, Math.min((position == null ? void 0 : position.left) ?? anchor.x - 24, viewportWidth - width - 12));
    const top = position ? Math.max(12, Math.min(position.top, viewportHeight - height - 12)) : anchor.y + height + 20 < viewportHeight ? anchor.y + 20 : Math.max(12, anchor.y - height - 20);
    return {
      width,
      height,
      left,
      top,
      maxWidth: Math.max(1, viewportWidth - left - 12),
      maxHeight: Math.max(1, viewportHeight - top - 12)
    };
  }
  function pdfLinkAtPoint(links, x, y) {
    if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
    return links.find((link) => link.kind === "internal" && x >= link.left && x <= link.left + link.width && y >= link.top && y <= link.top + link.height) || null;
  }
  function pdfPreviewRegion(page, destination, pixelRatio = 1, zoom = DEFAULT_PDF_LINK_PREVIEW_ZOOM) {
    var _a;
    const scale = normalizePdfLinkPreviewZoom(zoom);
    const viewport = page.getViewport({ scale });
    if (![viewport.width, viewport.height].every((value) => Number.isFinite(value) && value > 0)) return null;
    const type = (_a = destination == null ? void 0 : destination[1]) == null ? void 0 : _a.name;
    const rawX = type === "XYZ" || type === "FitR" || type === "FitV" || type === "FitBV" ? destination[2] : null;
    const rawY = type === "XYZ" ? destination[3] : type === "FitH" || type === "FitBH" ? destination[2] : type === "FitR" ? destination[5] : null;
    let x = 0, y = 0;
    if (Number.isFinite(rawX) || Number.isFinite(rawY)) {
      const view = page.view || [0, 0, viewport.width / scale, viewport.height / scale];
      [x, y] = viewport.convertToViewportPoint(
        Number.isFinite(rawX) ? rawX : view[0],
        Number.isFinite(rawY) ? rawY : view[3]
      );
    }
    const width = Math.min(MAX_WIDTH, Math.ceil(viewport.width));
    const left = Math.max(0, Math.min(Number.isFinite(x) ? x - CONTEXT : 0, viewport.width - width));
    const top = Math.max(0, Math.min(Number.isFinite(y) ? y - CONTEXT : 0, viewport.height - CONTEXT));
    const height = Math.min(MAX_HEIGHT, Math.ceil(viewport.height - top));
    return {
      viewport,
      left,
      top,
      width,
      height,
      scrollLeft: Math.max(0, x - left - CONTEXT),
      pixelRatio: Math.max(1, Math.min(2, Number(pixelRatio) || 1, Math.sqrt((MAX_PIXELS - 16384) / (width * height))))
    };
  }
  function previewText(content, region) {
    var _a;
    const text = [];
    let length = 0;
    for (const item of ((content == null ? void 0 : content.items) || []).slice(0, 2e4)) {
      if (!item.str || !((_a = item.transform) == null ? void 0 : _a.slice(4, 6).every(Number.isFinite))) continue;
      const [x, y] = region.viewport.convertToViewportPoint(item.transform[4], item.transform[5]);
      if (x < region.left || x > region.left + region.width || y < region.top || y > region.top + region.height) continue;
      text.push(String(item.str).slice(0, 6e3 - length));
      length += String(item.str).length + 1;
      if (length >= 6e3) break;
    }
    return text.join(" ");
  }
  function createPdfPreviewRenderer({ createCanvas, onChange, pixelRatio = 1, zoom: initialZoom }) {
    let sequence = 0, task = null, document2 = null;
    let zoom = normalizePdfLinkPreviewZoom(initialZoom), activeRequest = null;
    const cache2 = /* @__PURE__ */ new Map();
    const release = (entry) => {
      entry.canvas.width = entry.canvas.height = 0;
      releasePdfPage(entry.page, entry.owner);
    };
    const clearCache = () => {
      for (const entry of cache2.values()) release(entry);
      cache2.clear();
    };
    const clear = () => {
      ++sequence;
      try {
        task == null ? void 0 : task.cancel();
      } catch (_) {
      }
      task = null;
      activeRequest = null;
      onChange(null);
    };
    const dispose = () => {
      clear();
      clearCache();
      document2 = null;
    };
    const renderer = {
      clear,
      dispose,
      setZoom(value) {
        const next = normalizePdfLinkPreviewZoom(value);
        if (next === zoom) return;
        zoom = next;
        if (activeRequest) return renderer.show(...activeRequest);
      },
      async show(doc, link, anchor, maxPage = null) {
        clear();
        if (doc !== document2) {
          clearCache();
          document2 = doc;
        }
        if (!doc || (link == null ? void 0 : link.kind) !== "internal" || !Number.isInteger(link.targetPage) || link.targetPage < 1 || link.targetPage > doc.numPages) return;
        const current = sequence;
        const state = { link, anchor };
        activeRequest = [doc, link, anchor, maxPage];
        if (maxPage != null && link.targetPage > maxPage) {
          onChange({ ...state, status: "limited" });
          return;
        }
        const key = JSON.stringify([link.targetPage, link.destination, zoom]);
        if (cache2.has(key)) {
          const entry = cache2.get(key);
          cache2.delete(key);
          cache2.set(key, entry);
          onChange({ ...state, ...entry.result, status: "ready" });
          return;
        }
        onChange({ ...state, status: "loading" });
        let page, canvas, cached = false;
        const owner = {};
        try {
          page = await doc.getPage(link.targetPage);
          retainPdfPage(page, owner);
          if (current !== sequence) return;
          const region = pdfPreviewRegion(page, link.destination, pixelRatio, zoom);
          if (!region) throw new Error("Invalid preview region");
          canvas = createCanvas();
          const dpr = region.pixelRatio;
          canvas.width = Math.ceil(region.width * dpr);
          canvas.height = Math.ceil(region.height * dpr);
          const rendering = page.render({
            canvasContext: canvas.getContext("2d"),
            viewport: region.viewport,
            transform: [dpr, 0, 0, dpr, (0 - region.left) * dpr, (0 - region.top) * dpr]
          });
          task = rendering;
          const content = pdfPageTextContent(page).catch(() => null);
          await rendering.promise;
          if (current !== sequence) return;
          task = null;
          const result = { canvas, region, text: "" };
          cache2.set(key, {
            result,
            canvas,
            page,
            owner,
            bytes: canvas.width * canvas.height * 4 + estimatePdfPageBytes(page)
          });
          cached = true;
          let bytes = [...cache2.values()].reduce((sum, entry) => sum + entry.bytes, 0);
          while (cache2.size > 1 && (cache2.size > CACHE_SIZE || bytes > CACHE_BYTES)) {
            const oldest = cache2.keys().next().value, entry = cache2.get(oldest);
            cache2.delete(oldest);
            bytes -= entry.bytes;
            release(entry);
          }
          onChange({ ...state, ...result, status: "ready" });
          const textContent = await content;
          if (current !== sequence) return;
          result.text = previewText(textContent, region);
          onChange({ ...state, ...result, status: "ready" });
        } catch (_) {
          if (current === sequence) {
            task = null;
            onChange({ ...state, status: "unavailable" });
          }
        } finally {
          if (!cached) {
            if (canvas) canvas.width = canvas.height = 0;
            if (page) releasePdfPage(page, owner);
          }
        }
      }
    };
    return renderer;
  }
  function attachPdfLinkPreview({ container: container2, popup, host, links, tlLeft, doc, preview, maxPage = null, onResize }) {
    let active = null, dismissed = null, timer = null, interacting = false, initialSize = null;
    let leftResize = null;
    const resizeFromLeft = (rect, dx, dy = 0) => {
      const width = Math.min(rect.right - 12, Math.max(Math.min(280, rect.right - 12), rect.width - dx));
      const height = Math.min(
        host.innerHeight - rect.top - 12,
        Math.max(Math.min(160, host.innerHeight - rect.top - 12), rect.height + dy)
      );
      const left = rect.right - width;
      Object.assign(popup.style, {
        left: left + "px",
        width: width + "px",
        height: height + "px",
        maxWidth: host.innerWidth - left - 12 + "px"
      });
      return { left, top: rect.top, width, height };
    };
    const cancelLeftResize = () => {
      if (leftResize) resizeFromLeft(leftResize.rect, 0);
      leftResize = null;
    };
    const resizeGrip = (event) => {
      var _a, _b;
      const grip = (_b = (_a = event.target) == null ? void 0 : _a.closest) == null ? void 0 : _b.call(_a, "[data-pdf-preview-resize]");
      return grip && popup.contains(grip) ? grip : null;
    };
    const saveSize = (rect) => {
      const size = normalizePdfLinkPreviewSize(rect);
      if (size) onResize == null ? void 0 : onResize(size, { left: rect.left, top: rect.top });
    };
    const cancelClose = () => {
      if (timer != null) host.clearTimeout(timer);
      timer = null;
    };
    const close = () => {
      cancelClose();
      cancelLeftResize();
      active = null;
      interacting = false;
      initialSize = null;
      preview.clear();
    };
    const scheduleClose = () => {
      if (!interacting && timer == null) timer = host.setTimeout(close, 180);
    };
    const leave = () => {
      dismissed = null;
      scheduleClose();
    };
    const open = (link, x, y) => {
      cancelClose();
      if (dismissed && dismissed !== link) dismissed = null;
      if (link === active || link === dismissed) return;
      active = link;
      void preview.show(doc, link, { x, y }, maxPage);
    };
    const move = (event) => {
      if (interacting) return;
      if (event.buttons || event.pointerType === "touch") {
        if (active) close();
        return;
      }
      const rect = container2.getBoundingClientRect();
      const link = pdfLinkAtPoint(links, event.clientX - rect.left - tlLeft, event.clientY - rect.top);
      if (link) open(link, event.clientX, event.clientY);
      else {
        dismissed = null;
        scheduleClose();
      }
    };
    const focus = (event) => {
      var _a, _b;
      const target = (_b = (_a = event.target).closest) == null ? void 0 : _b.call(_a, "[data-pdf-link-index]");
      const link = links[Number(target == null ? void 0 : target.dataset.pdfLinkIndex)];
      if (!target || (link == null ? void 0 : link.kind) !== "internal") return;
      const rect = target.getBoundingClientRect();
      open(link, rect.left, rect.bottom);
    };
    const key = (event) => {
      if (event.key === "Escape" && active) {
        dismissed = active;
        close();
        return;
      }
      if (interacting || !resizeGrip(event)) return;
      const delta = { ArrowLeft: [-20, 0], ArrowRight: [20, 0], ArrowUp: [0, -20], ArrowDown: [0, 20] }[event.key];
      if (!delta) return;
      event.preventDefault();
      saveSize(resizeFromLeft(popup.getBoundingClientRect(), ...delta));
    };
    const scroll = (event) => {
      if (!popup.contains(event.target)) close();
    };
    const pointerDown = (event) => {
      if (!popup.contains(event.target)) {
        close();
        return;
      }
      interacting = true;
      initialSize = popup.getBoundingClientRect();
      cancelClose();
      const grip = resizeGrip(event);
      if (grip && event.button === 0) {
        event.preventDefault();
        leftResize = {
          rect: initialSize,
          x: event.clientX,
          y: event.clientY,
          corner: grip.dataset.pdfPreviewResize === "corner"
        };
      }
    };
    const pointerMove = (event) => {
      var _a;
      if (!leftResize) return;
      (_a = event.preventDefault) == null ? void 0 : _a.call(event);
      resizeFromLeft(
        leftResize.rect,
        event.clientX - leftResize.x,
        leftResize.corner ? event.clientY - leftResize.y : 0
      );
    };
    const pointerUp = (event) => {
      if (!interacting) return;
      interacting = false;
      leftResize = null;
      const rect = popup.getBoundingClientRect();
      if (initialSize && (rect.width !== initialSize.width || rect.height !== initialSize.height)) {
        saveSize(rect);
      }
      initialSize = null;
      if (!popup.contains(event.target)) scheduleClose();
    };
    const pointerCancel = (event) => {
      cancelLeftResize();
      initialSize = null;
      pointerUp(event);
    };
    const listeners = [
      [container2, "pointermove", move],
      [container2, "pointerleave", leave],
      [container2, "focusin", focus],
      [container2, "focusout", scheduleClose],
      [popup, "pointerenter", cancelClose],
      [popup, "pointerleave", scheduleClose],
      [popup, "focusin", cancelClose],
      [popup, "focusout", scheduleClose],
      [host, "keydown", key],
      [host, "scroll", scroll],
      [host, "resize", close],
      [host, "blur", close],
      [host, "pointerdown", pointerDown],
      [host, "pointermove", pointerMove],
      [host, "pointerup", pointerUp],
      [host, "pointercancel", pointerCancel]
    ];
    const capture = (name) => !["pointerenter", "pointerleave", "blur"].includes(name);
    for (const [target, name, callback] of listeners) target.addEventListener(name, callback, capture(name));
    return () => {
      cancelClose();
      for (const [target, name, callback] of listeners) target.removeEventListener(name, callback, capture(name));
      close();
    };
  }
  function PdfLinkPreview({
    containerRef,
    pdfDocRef,
    links,
    tlLeft,
    sourcePage,
    documentToken,
    disabled,
    snapshotMode = INACTIVE_PDF_SNAPSHOT_MODE,
    maxPage,
    pageLabels,
    appearance,
    tr,
    zoom,
    onZoom,
    size = null,
    onResize
  }) {
    var _a;
    const capturing = reactExports.useSyncExternalStore(snapshotMode.subscribe, snapshotMode.getSnapshot);
    const unavailable = disabled || capturing;
    const [preview, setPreview] = reactExports.useState(null);
    const [position, setPosition] = reactExports.useState(null);
    const popupRef = reactExports.useRef(null);
    const contentRef = reactExports.useRef(null);
    const rendererRef = reactExports.useRef(null);
    const zoomRef = reactExports.useRef(zoom);
    zoomRef.current = zoom;
    const onResizeRef = reactExports.useRef(onResize);
    onResizeRef.current = onResize;
    reactExports.useEffect(() => {
      const container2 = containerRef.current, popup = popupRef.current;
      const doc = pdfDocRef.current;
      if (!container2 || !popup || !doc || unavailable || !links.length) return;
      const renderer = createPdfPreviewRenderer({
        createCanvas: () => document.createElement("canvas"),
        onChange: (value) => {
          if (!value) setPosition(null);
          setPreview(value);
        },
        pixelRatio: window.devicePixelRatio,
        zoom: zoomRef.current
      });
      rendererRef.current = renderer;
      const detach = attachPdfLinkPreview({
        container: container2,
        popup,
        host: window,
        links,
        tlLeft,
        doc,
        preview: renderer,
        maxPage,
        onResize: (value, nextPosition) => {
          var _a2;
          setPosition(nextPosition);
          (_a2 = onResizeRef.current) == null ? void 0 : _a2.call(onResizeRef, value);
        }
      });
      return () => {
        detach();
        renderer.dispose();
        rendererRef.current = null;
      };
    }, [containerRef, pdfDocRef, links, tlLeft, sourcePage, documentToken, unavailable, maxPage]);
    reactExports.useEffect(() => {
      var _a2;
      void ((_a2 = rendererRef.current) == null ? void 0 : _a2.setZoom(zoom));
    }, [zoom]);
    const canvas = preview == null ? void 0 : preview.canvas;
    reactExports.useEffect(() => {
      if (!canvas || !contentRef.current) return;
      canvas.style.width = preview.region.width + "px";
      canvas.style.height = preview.region.height + "px";
      contentRef.current.replaceChildren(canvas);
      contentRef.current.scrollLeft = preview.region.scrollLeft;
      contentRef.current.scrollTop = 0;
    }, [canvas]);
    reactExports.useEffect(() => {
      if (!canvas) return;
      canvas.setAttribute("role", "img");
      canvas.setAttribute("aria-label", preview.text || tr("reader_link_preview"));
      canvas.style.filter = appearance.filter;
    }, [canvas, preview == null ? void 0 : preview.text, appearance.filter, tr]);
    const { width, height, left, top, maxWidth, maxHeight } = pdfLinkPreviewLayout(
      size,
      (preview == null ? void 0 : preview.anchor) || { x: 0, y: 0 },
      window.innerWidth,
      window.innerHeight,
      position
    );
    const targetPage = (_a = preview == null ? void 0 : preview.link) == null ? void 0 : _a.targetPage;
    const pageLabel = (pageLabels == null ? void 0 : pageLabels[targetPage - 1]) || targetPage;
    return /* @__PURE__ */ jsxRuntimeExports.jsxs(
      "aside",
      {
        ref: popupRef,
        id: "pdf-link-preview",
        role: "dialog",
        "aria-modal": "false",
        "aria-label": tr("reader_link_preview"),
        style: {
          display: preview && !unavailable ? "flex" : "none",
          flexDirection: "column",
          position: "fixed",
          left,
          top,
          width,
          height,
          minWidth: Math.min(280, maxWidth),
          minHeight: Math.min(160, maxHeight),
          maxWidth,
          maxHeight,
          resize: "both",
          boxSizing: "border-box",
          zIndex: 180,
          textAlign: "left",
          background: "#252525",
          color: "#f4f4f5",
          border: "1px solid #777",
          borderRadius: 8,
          boxShadow: "0 8px 28px rgba(0,0,0,0.45)",
          overflow: "hidden"
        },
        children: [
          /* @__PURE__ */ jsxRuntimeExports.jsx("style", { children: `#pdf-link-preview [data-pdf-preview-resize]:focus-visible {
        outline: 2px solid #93c5fd; outline-offset: -2px;
      }` }),
          /* @__PURE__ */ jsxRuntimeExports.jsxs(
            "div",
            {
              role: "separator",
              tabIndex: 0,
              "aria-orientation": "vertical",
              "aria-label": tr("reader_link_preview_resize"),
              title: tr("reader_link_preview_resize"),
              "aria-valuemin": Math.min(280, width + left - 12),
              "aria-valuemax": width + left - 12,
              "aria-valuenow": width,
              "data-pdf-preview-resize": "left",
              style: {
                position: "absolute",
                left: 0,
                top: 0,
                bottom: 0,
                width: 8,
                zIndex: 2,
                cursor: "ew-resize",
                touchAction: "none",
                userSelect: "none"
              },
              children: [
                /* @__PURE__ */ jsxRuntimeExports.jsx("span", { "aria-hidden": "true", style: {
                  position: "absolute",
                  left: 2,
                  top: "50%",
                  width: 2,
                  height: 24,
                  marginTop: -12,
                  borderRadius: 2,
                  background: "#999",
                  pointerEvents: "none"
                } }),
                /* @__PURE__ */ jsxRuntimeExports.jsx(
                  "span",
                  {
                    "aria-hidden": "true",
                    "data-pdf-preview-resize": "corner",
                    style: {
                      position: "absolute",
                      left: 0,
                      bottom: 0,
                      width: 16,
                      height: 16,
                      cursor: "nesw-resize",
                      background: "repeating-linear-gradient(45deg, transparent 0 3px, #aaa 3px 4px, transparent 4px 6px)",
                      clipPath: "polygon(0 0, 0 100%, 100% 100%)"
                    }
                  }
                )
              ]
            }
          ),
          /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { display: "flex", flexShrink: 0, alignItems: "center", gap: 12, padding: "8px 12px", fontSize: 13 }, children: [
            /* @__PURE__ */ jsxRuntimeExports.jsx("strong", { style: { flex: 1 }, children: tr("reader_link_preview") }),
            /* @__PURE__ */ jsxRuntimeExports.jsx("span", { children: targetPage ? tr("reader_page_number", { page: pageLabel }) : "" }),
            /* @__PURE__ */ jsxRuntimeExports.jsx(
              "button",
              {
                type: "button",
                "aria-label": tr("reader_close"),
                onClick: () => {
                  var _a2;
                  return (_a2 = rendererRef.current) == null ? void 0 : _a2.clear();
                },
                style: { padding: "2px 7px" },
                children: "×"
              }
            )
          ] }),
          /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: {
            position: "relative",
            minHeight: 48,
            flex: 1,
            background: appearance.background,
            color: "#f4f4f5"
          }, children: [
            /* @__PURE__ */ jsxRuntimeExports.jsx(
              "div",
              {
                ref: contentRef,
                tabIndex: (preview == null ? void 0 : preview.status) === "ready" ? 0 : -1,
                "aria-label": tr("reader_link_preview"),
                style: {
                  height: "100%",
                  overflow: "auto",
                  overscrollBehavior: "contain",
                  display: (preview == null ? void 0 : preview.status) === "ready" ? "block" : "none"
                }
              }
            ),
            preview && preview.status !== "ready" && /* @__PURE__ */ jsxRuntimeExports.jsx(
              "div",
              {
                role: "status",
                style: { padding: 16, background: "#252525", height: "100%", boxSizing: "border-box" },
                children: tr(preview.status === "loading" ? "reader_link_preview_loading" : preview.status === "limited" ? "reader_link_preview_limit" : "reader_link_preview_unavailable")
              }
            )
          ] }),
          /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: {
            display: "flex",
            flexShrink: 0,
            flexWrap: "wrap",
            alignItems: "center",
            gap: 10,
            padding: "7px 20px 12px 20px",
            fontSize: 11,
            color: "#d4d4d8"
          }, children: [
            /* @__PURE__ */ jsxRuntimeExports.jsxs(
              "div",
              {
                role: "group",
                "aria-label": tr("reader_link_preview_zoom"),
                style: { display: "flex", alignItems: "center", gap: 7 },
                children: [
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "button",
                    {
                      type: "button",
                      "aria-label": tr("reader_zoom_out"),
                      disabled: zoom <= 1,
                      onClick: () => onZoom(zoom - 0.25),
                      style: { padding: "2px 8px" },
                      children: "−"
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsxs("output", { "aria-live": "polite", style: { minWidth: 36, textAlign: "center" }, children: [
                    Math.round(zoom * 100),
                    "%"
                  ] }),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "button",
                    {
                      type: "button",
                      "aria-label": tr("reader_zoom_in"),
                      disabled: zoom >= 4,
                      onClick: () => onZoom(zoom + 0.25),
                      style: { padding: "2px 8px" },
                      children: "+"
                    }
                  )
                ]
              }
            ),
            /* @__PURE__ */ jsxRuntimeExports.jsx("span", { children: tr("reader_link_preview_hint") })
          ] })
        ]
      }
    );
  }
  function observePdfToolbarHeight(element, changed, Observer) {
    if (!element) return () => {
    };
    let active = true, previous = 0;
    const measure = () => {
      if (!active) return;
      const height = Math.ceil(element.getBoundingClientRect().height);
      if (height > 0 && height !== previous) {
        previous = height;
        changed(height);
      }
    };
    const observer = Observer ? new Observer(measure) : null;
    measure();
    observer == null ? void 0 : observer.observe(element);
    return () => {
      active = false;
      observer == null ? void 0 : observer.disconnect();
    };
  }
  function pdfPageLinksViewport({ scrollY, wrapperTop, pageHeight, windowHeight, controlsHeight }) {
    const visibleHeight = Math.max(1, windowHeight - controlsHeight);
    return {
      pageTop: scrollY + wrapperTop,
      pageHeight,
      visibleHeight,
      maxOffset: Math.max(0, pageHeight - visibleHeight)
    };
  }
  function createPdfPageLinks(send, changed) {
    let current = null, serial = 0, links = [], writing = [];
    function refresh() {
      links = [];
      writing = [];
      if (!current) {
        changed({ links, writing, loading: false, error: false });
        return;
      }
      current = { ...current, request: ++serial };
      changed({ ...current, links, writing, loading: true, error: false });
      send({ ...current, operation: "list" });
    }
    function command(operation, extra = {}) {
      if (current) send({ ...current, operation, ...extra });
    }
    return {
      start(cardId, page, generation) {
        current = Number.isSafeInteger(cardId) && cardId > 0 && Number.isInteger(page) && page > 0 ? { cardId, page, generation } : null;
        refresh();
      },
      refresh,
      receive(data) {
        if (!current || !data || !["request", "cardId", "page", "generation"].every((key) => data[key] === current[key])) return;
        links = Array.isArray(data.links) ? data.links.slice(0, 200).filter((row) => row && Number.isSafeInteger(row.id) && row.id > 0 && ["outgoing", "incoming"].includes(row.direction) && Number.isInteger(row.target_page) && row.target_page > 0 && typeof row.title === "string" && typeof row.available === "boolean") : [];
        writing = Array.isArray(data.writing) ? data.writing.slice(0, 200).filter((row) => row && typeof row.anchor === "string" && /^[a-f0-9]{32}$/.test(row.anchor) && typeof row.title === "string" && typeof row.quote === "string") : [];
        changed({ ...current, links, writing, loading: false, error: !!data.error });
      },
      openWriting(row) {
        if (writing.includes(row)) command("writing", { anchor: row.anchor });
      },
      jump(row, mode = "jump") {
        if (links.includes(row) && row.available && ["jump", "beside"].includes(mode)) {
          command("jump", { id: row.id, direction: row.direction, mode });
        }
      },
      remove(row) {
        if (links.includes(row)) command("remove", { id: row.id, direction: row.direction });
      },
      create() {
        command("create");
      },
      manage() {
        command("manage");
      },
      recordings() {
        command("recordings");
      },
      linkRecording() {
        command("link_recording");
      },
      close() {
        current = null;
        links = [];
        writing = [];
      }
    };
  }
  function usePdfPageLinks({ cardId, page, generation, enabled = true, onCommand, captureSource }) {
    const [view, setView] = reactExports.useState({ links: [], writing: [], loading: false, error: false });
    const send = reactExports.useRef(onCommand);
    send.current = onCommand;
    const capture = reactExports.useRef(captureSource), source = reactExports.useRef(null);
    capture.current = captureSource;
    const model = reactExports.useRef(null);
    if (!model.current) model.current = createPdfPageLinks((message) => send.current({
      ...message,
      ...["create", "manage"].includes(message.operation) && source.current ? { passage: source.current } : {}
    }), setView);
    reactExports.useEffect(() => {
      model.current.start(enabled ? cardId : 0, page, generation);
      source.current = null;
      return () => model.current.close();
    }, [cardId, page, generation, enabled]);
    reactExports.useEffect(() => {
      window.incrementoReceivePdfPageLinks = (data) => model.current.receive(data);
      window.incrementoRefreshPdfPageLinks = () => model.current.refresh();
      return () => {
        delete window.incrementoReceivePdfPageLinks;
        delete window.incrementoRefreshPdfPageLinks;
      };
    }, []);
    const current = enabled && view.cardId === cardId && view.page === page && view.generation === generation;
    return {
      cardId,
      page,
      generation,
      enabled,
      links: current ? view.links : [],
      writing: current ? view.writing : [],
      openWriting: (row) => model.current.openWriting(row),
      loading: !current || view.loading,
      error: current && view.error,
      create: () => model.current.create(),
      manage: () => model.current.manage(),
      rememberSelection: () => {
        var _a;
        source.current = ((_a = capture.current) == null ? void 0 : _a.call(capture)) || null;
      },
      recordings: () => model.current.recordings(),
      linkRecording: () => model.current.linkRecording(),
      remove: (row) => model.current.remove(row),
      jump: (row, mode) => model.current.jump(row, mode)
    };
  }
  function PdfPageLinks({ linksState, tr }) {
    const { cardId, page, generation, enabled, links, loading, error, create, manage, jump, remove, recordings, linkRecording } = linksState;
    const [openedFor, setOpenedFor] = reactExports.useState(null);
    const root = reactExports.useRef(null), trigger = reactExports.useRef(null), panel = reactExports.useRef(null);
    const key = `${cardId}:${page}:${generation}`;
    const expanded = enabled && openedFor === key;
    const close = () => {
      var _a;
      setOpenedFor(null);
      (_a = trigger.current) == null ? void 0 : _a.focus();
    };
    reactExports.useEffect(() => {
      setOpenedFor(null);
    }, [key, enabled]);
    reactExports.useEffect(() => {
      if (!expanded) return;
      const outside = (event) => {
        var _a, _b;
        if (!((_a = root.current) == null ? void 0 : _a.contains(event.target)) && !((_b = panel.current) == null ? void 0 : _b.contains(event.target))) setOpenedFor(null);
      };
      const escape = (event) => {
        var _a;
        if (event.key !== "Escape") return;
        event.preventDefault();
        event.stopPropagation();
        setOpenedFor(null);
        (_a = trigger.current) == null ? void 0 : _a.focus();
      };
      window.addEventListener("pointerdown", outside, true);
      window.addEventListener("keydown", escape, true);
      return () => {
        window.removeEventListener("pointerdown", outside, true);
        window.removeEventListener("keydown", escape, true);
      };
    }, [expanded]);
    const act = (command) => {
      close();
      command();
    };
    return /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { ref: root, "data-pdf-page-links": "true", style: { display: "contents" }, children: [
      /* @__PURE__ */ jsxRuntimeExports.jsx("style", { children: `[data-pdf-page-links] button:focus-visible {outline: 3px solid #93c5fd; outline-offset: 2px;}` }),
      /* @__PURE__ */ jsxRuntimeExports.jsxs(
        "button",
        {
          ref: trigger,
          type: "button",
          disabled: !enabled,
          "aria-label": tr("reader_page_links"),
          onMouseDown: (event) => {
            var _a;
            (_a = linksState.rememberSelection) == null ? void 0 : _a.call(linksState);
            event.preventDefault();
          },
          "aria-haspopup": "dialog",
          "aria-expanded": !!expanded,
          "aria-controls": expanded ? "pdf-page-links-panel" : void 0,
          onClick: () => setOpenedFor(expanded ? null : key),
          children: [
            tr("reader_page_links"),
            links.length > 0 ? ` (${links.length})` : ""
          ]
        }
      ),
      expanded && reactDomExports.createPortal(/* @__PURE__ */ jsxRuntimeExports.jsxs(
        "section",
        {
          ref: panel,
          id: "pdf-page-links-panel",
          "data-pdf-page-links": "true",
          role: "dialog",
          "aria-label": tr("reader_page_links"),
          onMouseDown: (event) => {
            if (event.target.closest("button")) event.preventDefault();
          },
          style: {
            position: "fixed",
            bottom: "calc(var(--pdf-controls-height, 58px) + 6px)",
            left: 8,
            zIndex: 60,
            width: "min(520px, calc(100vw - 16px))",
            boxSizing: "border-box",
            maxHeight: "min(320px, calc(100vh - var(--pdf-controls-height, 58px) - 16px))",
            overflow: "auto",
            background: "#27272a",
            color: "#f3f7ff",
            border: "1px solid #555",
            borderRadius: 8,
            boxShadow: "0 -3px 12px #0006",
            padding: 10,
            fontSize: 13
          },
          children: [
            /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", gap: 8, marginBottom: 8 }, children: [
              /* @__PURE__ */ jsxRuntimeExports.jsx("strong", { style: { whiteSpace: "nowrap" }, children: tr("reader_page_links") }),
              /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", onClick: () => act(create), children: tr("reader_link_this_page") }),
              /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", onClick: () => act(manage), children: tr("reader_reference_links") }),
              /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", onClick: () => act(linkRecording), children: tr("study_link_recording") }),
              /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", onClick: () => act(recordings), children: tr("study_resources") }),
              /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", "aria-label": tr("reader_close"), onClick: close, style: { marginLeft: "auto" }, children: "×" })
            ] }),
            /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { display: "flex", flexDirection: "column", gap: 6 }, "aria-live": "polite", children: [
              links.map((row) => {
                const label = tr("reader_pdf_copied_label", { title: row.title, page: row.target_page });
                return /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { display: "flex", flexWrap: "wrap", gap: 4, minWidth: 0 }, children: [
                  /* @__PURE__ */ jsxRuntimeExports.jsxs(
                    "button",
                    {
                      type: "button",
                      disabled: !row.available,
                      title: tr("reader_jump_to_linked_page"),
                      "aria-label": tr("reader_jump_to_linked_page") + ": " + label,
                      style: {
                        flex: "1 1 220px",
                        minWidth: 0,
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                        textAlign: "left",
                        whiteSpace: "nowrap",
                        padding: "6px 10px",
                        border: "1px solid #6ca9e8",
                        borderRadius: 6,
                        cursor: "pointer"
                      },
                      onClick: () => act(() => jump(row)),
                      children: [
                        "↗ ",
                        label
                      ]
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "button",
                    {
                      type: "button",
                      disabled: !row.available,
                      title: tr("reader_reference_pin"),
                      "aria-label": tr("reader_reference_pin") + ": " + label,
                      style: { flexShrink: 0, whiteSpace: "nowrap" },
                      onClick: () => act(() => jump(row, "beside")),
                      children: tr("reader_reference_pin")
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "button",
                    {
                      type: "button",
                      "aria-label": tr("reader_reference_remove") + ": " + label,
                      onClick: () => act(() => remove(row)),
                      children: tr("reader_reference_remove")
                    }
                  )
                ] }, row.id + ":" + row.direction);
              }),
              !links.length && /* @__PURE__ */ jsxRuntimeExports.jsx("span", { role: "status", style: { color: "#cbd8e9" }, children: tr(error ? "reader_reference_unavailable" : loading ? "reader_link_preview_loading" : "reader_page_links_empty") })
            ] })
          ]
        }
      ), document.body)
    ] });
  }
  function PdfWritingMargin({ linksState, tr, textLayer, wrapper, renderInfo }) {
    const { writing = [], openWriting } = linksState;
    const [positions, setPositions] = reactExports.useState({});
    reactExports.useEffect(() => {
      if (!writing.length || !wrapper.current) return;
      const top = wrapper.current.getBoundingClientRect().top;
      const anchors = writing.map((row, index) => {
        const range = (renderInfo == null ? void 0 : renderInfo.textReady) && pdfExcerptRange(textLayer.current, row.quote);
        const rect = range && Array.from(range.getClientRects()).find((rect2) => rect2.width && rect2.height);
        return { anchor: row.anchor, y: rect ? Math.max(2, rect.top - top) : 4 + index * 26 };
      }).sort((a, b) => a.y - b.y);
      let bottom = -26;
      const next = {};
      for (const { anchor, y } of anchors) {
        next[anchor] = Math.max(y, bottom + 2);
        bottom = next[anchor] + 24;
      }
      setPositions(next);
    }, [writing, renderInfo, textLayer, wrapper]);
    if (!writing.length) return null;
    return /* @__PURE__ */ jsxRuntimeExports.jsxs(
      "aside",
      {
        id: "pdf-writing-margin",
        "aria-label": tr("writing_excerpt_backlinks"),
        style: { flex: "0 0 32px", width: 32, alignSelf: "stretch", position: "relative" },
        children: [
          /* @__PURE__ */ jsxRuntimeExports.jsx("style", { children: `#pdf-writing-margin button:focus-visible {outline: 3px solid #93c5fd; outline-offset: 1px;}` }),
          writing.map((row, index) => /* @__PURE__ */ jsxRuntimeExports.jsx(
            "button",
            {
              type: "button",
              onClick: () => openWriting(row),
              "aria-label": tr("writing_excerpt_backlinks") + ": " + row.title,
              title: row.title + "\n" + row.quote.slice(0, 180),
              style: {
                position: "absolute",
                left: 4,
                top: positions[row.anchor] ?? 4 + index * 26,
                width: 24,
                height: 24,
                padding: 0,
                borderRadius: 4,
                fontSize: 17,
                lineHeight: "22px",
                background: "#292b31",
                color: "#c4d8ff",
                border: "1px solid #687795",
                cursor: "pointer"
              },
              children: "↗"
            },
            row.anchor
          ))
        ]
      }
    );
  }
  const clamp = (value) => Math.max(0, Math.min(value, 1));
  function capturePdfDestination(scroll, page, selection = null, clientY = null) {
    if (!scroll || !page) return null;
    const rect = page.getBoundingClientRect();
    if (!Number.isFinite(rect.height) || rect.height <= 0 || !Number.isFinite(rect.top)) return null;
    let selectedTop = null;
    if (selection && !selection.isCollapsed && selection.rangeCount) {
      const range = selection.getRangeAt(0);
      if (page.contains(range.commonAncestorContainer)) {
        const first = Array.from(range.getClientRects()).find((item) => item.width > 0 && item.height > 0);
        if (first) selectedTop = first.top;
      }
    }
    const top = selectedTop ?? (Number.isFinite(clientY) ? clientY : scroll.getBoundingClientRect().top);
    const extent = scroll.scrollHeight - scroll.clientHeight;
    return {
      page_y: clamp((top - rect.top) / rect.height),
      scroll_ratio: extent > 0 ? clamp(scroll.scrollTop / extent) : 0
    };
  }
  function pdfDestinationScrollRatio(point, pageHeight, visibleHeight) {
    const extent = pageHeight - visibleHeight;
    if (typeof point !== "number" || !Number.isFinite(point) || extent <= 0) return 0;
    return clamp((clamp(point) * pageHeight - 0.25 * visibleHeight) / extent);
  }
  const DEFAULT_MAX_LINK_HISTORY = 50;
  function normalizePdfLinkLocation(location) {
    const page = Number(location == null ? void 0 : location.page);
    if (!Number.isInteger(page) || page < 1) return null;
    const rawScrollRatio = Number(location == null ? void 0 : location.scrollRatio);
    const scrollRatio = Number.isFinite(rawScrollRatio) ? Math.max(0, Math.min(rawScrollRatio, 1)) : 0;
    return { page, scrollRatio };
  }
  function pushPdfLinkHistory(history, location, maxEntries = DEFAULT_MAX_LINK_HISTORY) {
    const normalized = normalizePdfLinkLocation(location);
    if (!normalized) return history;
    const existing = Array.isArray(history) ? history : [];
    const boundedMax = Math.max(1, Math.floor(Number(maxEntries) || DEFAULT_MAX_LINK_HISTORY));
    return [...existing, normalized].slice(-boundedMax);
  }
  function takePdfLinkHistory(history) {
    if (!Array.isArray(history) || history.length === 0) {
      return { location: null, history: [] };
    }
    return {
      location: normalizePdfLinkLocation(history.at(-1)),
      history: history.slice(0, -1)
    };
  }
  function normalizedPage(value) {
    const page = Number(value);
    return Number.isInteger(page) && page > 0 ? page : null;
  }
  function capturePdfFindStartPage(startPage, currentPage) {
    return normalizedPage(startPage) ?? normalizedPage(currentPage);
  }
  function pdfFindReturnDelta(startPage, currentPage) {
    const target = normalizedPage(startPage);
    const current = normalizedPage(currentPage);
    if (target === null || current === null) return null;
    return target - current;
  }
  function finiteNumber(value) {
    const number = Number(value);
    return Number.isFinite(number) ? number : null;
  }
  function pdfAnchorScrollRatio({
    clientY,
    wrapperTop,
    pageHeight,
    visibleHeight,
    preferredViewportRatio = 0.25
  } = {}) {
    const y = finiteNumber(clientY);
    const top = finiteNumber(wrapperTop);
    const height = finiteNumber(pageHeight);
    const viewport = finiteNumber(visibleHeight);
    const preferred = finiteNumber(preferredViewportRatio);
    if (y === null || top === null || height === null || viewport === null || preferred === null || height <= 0 || viewport <= 0) {
      return null;
    }
    const maxOffset = Math.max(0, height - viewport);
    if (maxOffset <= 0) return 0;
    const pointOffset = Math.max(0, Math.min(y - top, height));
    const preferredOffset = viewport * Math.max(0, Math.min(preferred, 1));
    const targetOffset = Math.max(0, Math.min(pointOffset - preferredOffset, maxOffset));
    return targetOffset / maxOffset;
  }
  function pdfImagePoint(clientX, clientY, rect) {
    if (!rect) return null;
    const { left, top, width, height } = rect;
    if (![clientX, clientY, left, top, width, height].every(Number.isFinite) || width <= 0 || height <= 0) return null;
    const x = (clientX - left) / width;
    const y = (clientY - top) / height;
    return x >= 0 && x <= 1 && y >= 0 && y <= 1 ? { x, y } : null;
  }
  function pdfFocusState(state, cardId) {
    if (!Number.isSafeInteger(cardId) || cardId <= 0 || (state == null ? void 0 : state.cardId) !== cardId) {
      return { enabled: false, available: false };
    }
    return { enabled: state.enabled === true, available: state.available === true };
  }
  function pdfFocusCommand(state, cardId) {
    const current = pdfFocusState(state, cardId);
    return current.available ? "incremento_pdf_focus:" + JSON.stringify({ cardId, enabled: !current.enabled }) : null;
  }
  const PDF_APPEARANCE_MODES = Object.freeze(["original", "dark", "night"]);
  const PAGE_APPEARANCE = Object.freeze({
    original: Object.freeze({
      background: "#1e1e1e",
      filter: "none"
    }),
    dark: Object.freeze({
      background: "#09090b",
      filter: "invert(0.9) hue-rotate(180deg) brightness(0.92) contrast(0.92)"
    }),
    night: Object.freeze({
      background: "#17130d",
      filter: "invert(0.88) hue-rotate(180deg) sepia(0.24) saturate(0.78) brightness(0.82) contrast(0.9)"
    })
  });
  function normalizePdfAppearanceMode(value) {
    return PDF_APPEARANCE_MODES.includes(value) ? value : "original";
  }
  function pdfPageAppearance(value) {
    return PAGE_APPEARANCE[normalizePdfAppearanceMode(value)];
  }
  const CONTROLS_HEIGHT = 250;
  const COLLAPSED_CONTROLS_HEIGHT = 138;
  const NO_HIGHLIGHTS = [];
  const DEFAULT_LIMIT_STATUS = {
    enabled: false,
    daily_page_limit: 0,
    enforcement_mode: "warning",
    enforcement_label: "Warning",
    current_page: 1,
    baseline_page: 0,
    highest_page: 0,
    pages_used: 0,
    pages_remaining: 0,
    allowed_max_page: null,
    override_enabled: false,
    limit_reached: false,
    blocking_active: false,
    can_override: false
  };
  const TOOLBAR_GROUP_STYLE = {
    display: "grid",
    alignItems: "center",
    gridTemplateColumns: "110px minmax(0, 1fr)",
    gap: 12,
    padding: "6px 8px",
    flexWrap: "wrap",
    width: "100%",
    boxSizing: "border-box",
    minWidth: 0,
    borderTop: "1px solid #39393e"
  };
  const TOOLBAR_LABEL_STYLE = {
    fontSize: 11,
    fontWeight: 600,
    color: "#a7a7af"
  };
  const TOOLBAR_STACK_STYLE = {
    display: "flex",
    alignItems: "center",
    flexWrap: "wrap",
    gap: 8
  };
  const TOOLBAR_SEPARATOR_STYLE = {
    width: 1,
    height: 24,
    alignSelf: "center",
    background: "#454548"
  };
  const PDF_APPEARANCE_SELECT_STYLE = {
    colorScheme: "dark",
    color: "#f4f4f5",
    backgroundColor: "#27272a",
    border: "1px solid rgba(180,180,180,0.46)",
    borderRadius: 8,
    padding: "0 8px"
  };
  const PDF_APPEARANCE_OPTION_STYLE = {
    color: "#f4f4f5",
    backgroundColor: "#27272a"
  };
  const CONTROL_GROUPS = [
    ["navigation", "reader_navigation"],
    ["reading", "reader_reading"],
    ["annotation", "reader_annotation_capture"],
    ["review", "reader_review_cards"]
  ];
  const DEFAULT_CONTROL_VISIBILITY = {
    navigation: true,
    reading: true,
    annotation: true,
    review: true
  };
  function isSelectionInside(sel, container2) {
    if (!sel || !container2 || !sel.rangeCount) return false;
    for (let i = 0; i < sel.rangeCount; i += 1) {
      const node = sel.getRangeAt(i).commonAncestorContainer;
      if (!container2.contains(node)) return false;
    }
    return true;
  }
  function findTextSpan(node, container2) {
    let current = node;
    while (current && current !== container2) {
      if (current.nodeType === Node.ELEMENT_NODE && current.tagName === "SPAN") {
        return current;
      }
      current = current.parentNode;
    }
    return null;
  }
  function rectToPdfCoords(rect, layerRect, scale) {
    if (!rect || !layerRect || !scale) return null;
    const width = rect.width / scale;
    const height = rect.height / scale;
    if (width <= 0 || height <= 0) return null;
    return {
      x: (rect.left - layerRect.left) / scale,
      y: (rect.top - layerRect.top) / scale,
      w: width,
      h: height
    };
  }
  function caretRangeAtClientPoint(doc, x, y) {
    if (!doc || !Number.isFinite(x) || !Number.isFinite(y)) return null;
    if (typeof doc.caretRangeFromPoint === "function") {
      return doc.caretRangeFromPoint(x, y);
    }
    if (typeof doc.caretPositionFromPoint === "function") {
      const position = doc.caretPositionFromPoint(x, y);
      if (position == null ? void 0 : position.offsetNode) {
        const range = doc.createRange();
        range.setStart(position.offsetNode, position.offset);
        range.collapse(true);
        return range;
      }
    }
    return null;
  }
  function textRangeForPdfHighlight(highlight, textLayer, scale) {
    const rects = normalizePdfHighlightRects(highlight == null ? void 0 : highlight.rects);
    const doc = textLayer == null ? void 0 : textLayer.ownerDocument;
    if (!doc || !rects.length || !Number.isFinite(scale) || scale <= 0) return null;
    const layerRect = textLayer.getBoundingClientRect();
    const first = rects[0];
    const last = rects[rects.length - 1];
    const start = caretRangeAtClientPoint(
      doc,
      layerRect.left + first.x * scale + 1,
      layerRect.top + (first.y + first.h / 2) * scale
    );
    const end = caretRangeAtClientPoint(
      doc,
      layerRect.left + (last.x + last.w) * scale - 1,
      layerRect.top + (last.y + last.h / 2) * scale
    );
    if (!(start == null ? void 0 : start.startContainer) || !(end == null ? void 0 : end.startContainer)) return null;
    if (!textLayer.contains(start.startContainer) || !textLayer.contains(end.startContainer)) return null;
    try {
      const range = doc.createRange();
      range.setStart(start.startContainer, start.startOffset);
      range.setEnd(end.startContainer, end.startOffset);
      return range.collapsed ? null : range;
    } catch (_error) {
      return null;
    }
  }
  function resizedPdfHighlight(highlight, range, textLayer, scale) {
    if (!highlight || !range || !textLayer || !Number.isFinite(scale) || scale <= 0) return null;
    const layerRect = textLayer.getBoundingClientRect();
    const rects = normalizePdfHighlightRects(Array.from(range.getClientRects()).map((rect) => rectToPdfCoords(rect, layerRect, scale)).filter(Boolean));
    const text = selectionCleaned({ rangeCount: 1, getRangeAt: () => range }, textLayer);
    if (!rects.length || !text) return null;
    const next = { ...highlight, text, rects };
    if (highlight.pdf_annotation && typeof highlight.pdf_annotation === "object") {
      next.pdf_annotation = { ...highlight.pdf_annotation };
      delete next.pdf_annotation.quads;
      delete next.pdf_annotation.xref;
    }
    return next;
  }
  function makeClientHighlightId(prefix = "hl") {
    return `${prefix}-${Date.now().toString(36)}${Math.random().toString(36).slice(2, 7)}`;
  }
  function escapeHtml(text) {
    return String(text || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function findBestVisibleTextSpan(textLayer) {
    if (!textLayer) return null;
    const spans = Array.from(textLayer.querySelectorAll("span")).filter((span) => /\S/.test(span.textContent || ""));
    if (!spans.length) return null;
    const viewportMid = window.innerHeight / 2;
    let best = null;
    let bestDistance = Infinity;
    for (const span of spans) {
      const rect = span.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0) continue;
      if (rect.bottom < 0 || rect.top > window.innerHeight) continue;
      const spanMid = rect.top + rect.height / 2;
      const distance = Math.abs(spanMid - viewportMid);
      if (distance < bestDistance) {
        best = span;
        bestDistance = distance;
      }
    }
    return best || spans[0];
  }
  function firstHighlightRect(highlight) {
    const rects = Array.isArray(highlight == null ? void 0 : highlight.rects) ? highlight.rects : [];
    const first = rects[0] || {};
    return {
      x: Number(first.x ?? Number.MAX_SAFE_INTEGER),
      y: Number(first.y ?? Number.MAX_SAFE_INTEGER)
    };
  }
  function compareHighlights(a, b) {
    const pageDiff = Number((a == null ? void 0 : a.page) || 0) - Number((b == null ? void 0 : b.page) || 0);
    if (pageDiff !== 0) return pageDiff;
    const aRect = firstHighlightRect(a);
    const bRect = firstHighlightRect(b);
    if (aRect.y !== bRect.y) return aRect.y - bRect.y;
    if (aRect.x !== bRect.x) return aRect.x - bRect.x;
    return String((a == null ? void 0 : a.id) || "").localeCompare(String((b == null ? void 0 : b.id) || ""));
  }
  function clearSearchHitStyles(textLayer) {
    if (!textLayer) return;
    textLayer.querySelectorAll("span").forEach((span) => {
      if (span.dataset.incSearchHit === "1") {
        if (typeof span.dataset.incSearchOriginalText === "string") {
          if (span.textContent === span.dataset.incSearchOriginalText) {
            span.textContent = span.dataset.incSearchOriginalText;
          }
          delete span.dataset.incSearchOriginalText;
        }
        span.dataset.incSearchHit = "0";
        delete span.dataset.incSearchQuery;
      }
    });
  }
  function buildSearchHighlightRegex(query) {
    const phrase = String(query || "").trim();
    if (!phrase) return null;
    const parts = [phrase, ...phrase.split(/\s+/).filter((token) => token.length >= 2)].map((part) => part.trim()).filter(Boolean).sort((a, b) => b.length - a.length);
    const unique = Array.from(new Set(parts.map((part) => part.toLowerCase()))).map((lowered) => parts.find((part) => part.toLowerCase() === lowered)).filter(Boolean);
    if (!unique.length) return null;
    const pattern = unique.map((part) => part.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|");
    return new RegExp(`(${pattern})`, "gi");
  }
  function highlightSpanText(span, regex) {
    if (!span || !regex) return false;
    const originalText = String(span.textContent || "");
    if (!originalText) return false;
    regex.lastIndex = 0;
    if (!regex.test(originalText)) {
      if (span.textContent !== originalText) span.textContent = originalText;
      delete span.dataset.incSearchOriginalText;
      return false;
    }
    regex.lastIndex = 0;
    span.dataset.incSearchOriginalText = originalText;
    span.innerHTML = escapeHtml(originalText).replace(
      regex,
      '<span data-inc-search-fragment="1" style="background: rgba(59, 130, 246, 0.28); outline: 1px solid rgba(37, 99, 235, 0.9); border-radius: 2px;">$1</span>'
    );
    return true;
  }
  function applySearchHitStyles(textLayer, query) {
    if (!textLayer) return null;
    const q = String(query || "").trim().toLowerCase();
    if (!q) {
      clearSearchHitStyles(textLayer);
      return null;
    }
    const spans = Array.from(textLayer.querySelectorAll("span")).filter(
      (span) => span.dataset.incSearchFragment !== "1"
    );
    const regex = buildSearchHighlightRegex(query);
    let firstHit = null;
    for (const span of spans) {
      if (span.dataset.incSearchQuery === q && span.textContent === span.dataset.incSearchOriginalText) {
        if (!firstHit) firstHit = span;
        continue;
      }
      const hit = highlightSpanText(span, regex);
      if (!hit) {
        span.dataset.incSearchHit = "0";
        delete span.dataset.incSearchQuery;
        continue;
      }
      span.dataset.incSearchHit = "1";
      span.dataset.incSearchQuery = q;
      if (!firstHit) firstHit = span;
    }
    return firstHit;
  }
  function clampScrollRatio(value) {
    const ratio = Number(value);
    if (!Number.isFinite(ratio)) return 0;
    return Math.max(0, Math.min(ratio, 1));
  }
  function getPdfViewportMetrics(wrapper) {
    if (!wrapper) return null;
    const rect = wrapper.getBoundingClientRect();
    const pageHeight = Math.max(0, wrapper.offsetHeight || rect.height || 0);
    const configuredControlsHeight = Number.parseInt(
      window.getComputedStyle(document.documentElement).getPropertyValue("--pdf-controls-height"),
      10
    );
    const controlsHeight = Number.isFinite(configuredControlsHeight) ? configuredControlsHeight : CONTROLS_HEIGHT;
    return pdfPageLinksViewport({
      scrollY: window.scrollY,
      wrapperTop: rect.top,
      pageHeight,
      windowHeight: window.innerHeight,
      controlsHeight
    });
  }
  function PdfViewer({ readingOnly = false, referenceControls = null } = {}) {
    const [language, setLanguage] = reactExports.useState(() => createReaderLanguage("en"));
    const [buttonHints, setButtonHints] = reactExports.useState(() => window._incPdfButtonHints);
    const buttonHint = (action, fallback) => buttonHints ? buttonHints[action] : fallback;
    reactExports.useEffect(() => {
      window.incrementoSetPdfButtonHints = (hints) => {
        window._incPdfButtonHints = hints;
        window._incButtonHoverHelpEnabled = Object.keys(hints).length > 0;
        setButtonHints(hints);
      };
      setButtonHints(window._incPdfButtonHints);
      return () => {
        delete window.incrementoSetPdfButtonHints;
      };
    }, []);
    const [pageLinksDocument, setPageLinksDocument] = reactExports.useState({ cardId: 0, generation: 0 });
    const { tr, plural } = language;
    const {
      page,
      totalPages,
      pageLabels,
      zoom,
      error,
      renderInfo,
      readPage,
      linkAnnotations,
      contents,
      contentsReady,
      canvasARef,
      canvasBRef,
      containerRef,
      textLayerRef,
      pdfDocRef,
      busyRef,
      activeCvsRef,
      cardIdRef,
      pageRef,
      lastScaleRef,
      startViewer,
      refreshViewer,
      nav: rawNav,
      adjustZoom,
      setZoomPercent,
      fitWidth,
      setReadProgress: rawSetReadProgress,
      renderSnapshot
    } = usePdfRender();
    const sourceSelection = reactExports.useRef(null);
    const sourceSelectionKey = `${pageLinksDocument.cardId}:${pageLinksDocument.generation}:${page}`;
    const captureSourcePassage = () => {
      var _a;
      const passage = capturePdfPassage(containerRef.current, textLayerRef.current);
      if (passage.quote) sourceSelection.current = { key: sourceSelectionKey, passage };
      return ((_a = sourceSelection.current) == null ? void 0 : _a.key) === sourceSelectionKey ? sourceSelection.current.passage : passage;
    };
    reactExports.useEffect(() => {
      const remember = () => {
        const passage = capturePdfPassage(containerRef.current, textLayerRef.current);
        if (passage.quote) sourceSelection.current = { key: sourceSelectionKey, passage };
      };
      const clear = (event) => {
        var _a;
        if ((_a = containerRef.current) == null ? void 0 : _a.contains(event.target)) sourceSelection.current = null;
      };
      document.addEventListener("selectionchange", remember);
      document.addEventListener("pointerdown", clear, true);
      return () => {
        document.removeEventListener("selectionchange", remember);
        document.removeEventListener("pointerdown", clear, true);
      };
    }, [sourceSelectionKey, containerRef, textLayerRef]);
    const pageLinksState = usePdfPageLinks({
      cardId: pageLinksDocument.cardId,
      page,
      generation: pageLinksDocument.generation,
      captureSource: captureSourcePassage,
      enabled: !!pdfDocRef.current && !error && renderInfo.cardId === pageLinksDocument.cardId && renderInfo.page === page,
      onCommand: (message) => {
        var _a;
        const metrics = getPdfViewportMetrics(containerRef.current);
        const point = (metrics == null ? void 0 : metrics.pageHeight) > 0 ? clampScrollRatio((window.scrollY - metrics.pageTop) / metrics.pageHeight) : null;
        (_a = window.pycmd) == null ? void 0 : _a.call(window, "incremento_pdf_page_links:" + JSON.stringify({
          ...message,
          page_y: point,
          passage: message.passage || captureSourcePassage()
        }));
      }
    });
    const pageLocationText = error && !totalPages ? tr("reader_pdf_page") : pdfPageLocation(page, totalPages, pageLabels, tr);
    const zoomPercent = String(Number((zoom * 100).toFixed(2)));
    const zoomInput = /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { className: "reader-control-cluster", style: { gap: 2 }, children: [
      /* @__PURE__ */ jsxRuntimeExports.jsx(
        "input",
        {
          type: "text",
          inputMode: "decimal",
          "aria-label": tr("reader_zoom"),
          defaultValue: zoomPercent,
          disabled: !totalPages,
          maxLength: 7,
          style: { width: 48, minWidth: 0, textAlign: "right" },
          onFocus: (event) => event.currentTarget.select(),
          onBlur: (event) => {
            setZoomPercent(event.currentTarget.value);
            event.currentTarget.value = zoomPercent;
          },
          onKeyDown: (event) => {
            if (event.key !== "Enter" && event.key !== "Escape") return;
            event.preventDefault();
            if (event.key === "Escape") event.currentTarget.value = zoomPercent;
            event.currentTarget.blur();
          }
        },
        zoomPercent
      ),
      "%"
    ] });
    const pageLocationTitle = tr("reader_page_jump") + "\n" + tr(
      (pageLabels == null ? void 0 : pageLabels[page - 1]) ? "reader_page_numbering_hint" : "reader_printed_page_unavailable"
    );
    const [highlights, setVisibleHighlights] = reactExports.useState([]);
    const [nativeHighlightsVisible, setNativeHighlightsVisible] = reactExports.useState(false);
    const pendingDocumentHighlights = reactExports.useRef(null);
    const setHighlights = reactExports.useCallback((update) => {
      const pending = pendingDocumentHighlights.current;
      if (pending) {
        pending.highlights = typeof update === "function" ? update(pending.highlights) : update;
        if (!pending.preserveView) return;
      }
      setVisibleHighlights(update);
    }, []);
    const stageDocumentHighlights = reactExports.useCallback((items, nativeVisible, preserveView = false) => {
      const pending = {
        highlights: Array.isArray(items) ? items.slice().sort(compareHighlights) : [],
        nativeVisible: nativeVisible === true,
        preserveView
      };
      pendingDocumentHighlights.current = pending;
      return () => {
        if (pendingDocumentHighlights.current !== pending) return;
        pendingDocumentHighlights.current = null;
        setVisibleHighlights(pending.highlights);
        setNativeHighlightsVisible(pending.nativeVisible);
      };
    }, []);
    const [showHighlightControls, setShowHighlightControls] = reactExports.useState(true);
    const [showHighlightDeleteButtons, setShowHighlightDeleteButtons] = reactExports.useState(true);
    const [hlColor, setHlColor] = reactExports.useState("yellow");
    const hlColorRef = reactExports.useRef("yellow");
    const [defaultHighlightColor, setDefaultHighlightColor] = reactExports.useState("yellow");
    const defaultHighlightColorRef = reactExports.useRef("yellow");
    const applyDefaultHighlightColor = reactExports.useCallback((value) => {
      const color = normalizeHighlightColor(value) || "yellow";
      defaultHighlightColorRef.current = color;
      setDefaultHighlightColor(color);
      hlColorRef.current = color;
      setHlColor(color);
    }, []);
    const [autoHighlight, setAutoHighlight] = reactExports.useState(false);
    const [markStyle, setMarkStyle] = reactExports.useState("highlight");
    const markStyleRef = reactExports.useRef("highlight");
    const [resizingHighlightId, setResizingHighlightId] = reactExports.useState(null);
    const [highlightColorPopover, setHighlightColorPopover] = reactExports.useState(null);
    const highlightColorPopoverRef = reactExports.useRef(null);
    const hoveredHighlightActionRef = reactExports.useRef(null);
    const hoveredHighlightPointRef = reactExports.useRef(null);
    const resizeHighlightRef = reactExports.useRef(null);
    const highlightRangeCacheRef = reactExports.useRef(/* @__PURE__ */ new Map());
    const scrollToTopOnPageChangeRef = reactExports.useRef(true);
    const pendingHighlightSelectionRef = reactExports.useRef(null);
    const autoHighlightRef = reactExports.useRef(false);
    const applyAutoHighlightSetting = reactExports.useCallback((value) => {
      const enabled = !!value;
      autoHighlightRef.current = enabled;
      setAutoHighlight(enabled);
    }, []);
    const applyScrollToTopOnPageChangeSetting = reactExports.useCallback((value) => {
      scrollToTopOnPageChangeRef.current = !!value;
    }, []);
    const [snapshotMode] = reactExports.useState(createPdfSnapshotMode);
    const snapPreviewRef = reactExports.useRef(null);
    const snapStartRef = reactExports.useRef(null);
    const [pageCards, setPageCards] = reactExports.useState([]);
    const [showHighlightsPanel, setShowHighlightsPanel] = reactExports.useState(false);
    const [highlightPanelOffset, setHighlightPanelOffset] = reactExports.useState(0);
    const [bookmarks, setBookmarks] = reactExports.useState([]);
    const [showBookmarksPanel, setShowBookmarksPanel] = reactExports.useState(false);
    const [findOpen, setFindOpen] = reactExports.useState(false);
    const [searchQuery, setSearchQuery] = reactExports.useState("");
    const [searchHits, setSearchHits] = reactExports.useState([]);
    const [activeSearchHitIndex, setActiveSearchHitIndex] = reactExports.useState(-1);
    const [searchPending, setSearchPending] = reactExports.useState(false);
    const searchQueryRef = reactExports.useRef("");
    const [findStartPage, setFindStartPage] = reactExports.useState(null);
    const [readAnchor, setReadAnchor] = reactExports.useState(null);
    const [limitStatus, setLimitStatus] = reactExports.useState(DEFAULT_LIMIT_STATUS);
    const [limitNotice, setLimitNotice] = reactExports.useState(null);
    const [highlightTooltip] = reactExports.useState(() => createPdfHighlightTooltip({
      schedule: (run) => window.requestAnimationFrame(run),
      cancel: (id) => window.cancelAnimationFrame(id)
    }));
    reactExports.useEffect(() => () => highlightTooltip.hide(), [highlightTooltip]);
    const [highlightsScope, setHighlightsScope] = reactExports.useState("all");
    const [highlightsNotesOnly, setHighlightsNotesOnly] = reactExports.useState(false);
    const [focusedHighlightId, setFocusedHighlightId] = reactExports.useState(null);
    const [activeHighlightId, setActiveHighlightId] = reactExports.useState(null);
    const [highlightJumpNonce, setHighlightJumpNonce] = reactExports.useState(0);
    const [pageJumpEditing, setPageJumpEditing] = reactExports.useState(false);
    const [pageJumpValue, setPageJumpValue] = reactExports.useState("");
    const pendingHighlightScrollRef = reactExports.useRef(null);
    const pendingExcerptJumpRef = reactExports.useRef("");
    const [excerptCue, setExcerptCue] = reactExports.useState(null);
    const pendingReadAnchorScrollRef = reactExports.useRef(false);
    const pendingPageTopScrollRef = reactExports.useRef(false);
    const pendingResumeScrollRef = reactExports.useRef(null);
    const pendingContentsFractionRef = reactExports.useRef(null);
    const pendingDestinationPointRef = reactExports.useRef(null);
    const contentsGenerationRef = reactExports.useRef(0);
    const pendingResumePageRef = reactExports.useRef(null);
    const suppressScrollPersistUntilRef = reactExports.useRef(0);
    const restoredScrollYRef = reactExports.useRef(null);
    const lastReadingPositionRef = reactExports.useRef(null);
    const lastReadAnchorSpanRef = reactExports.useRef(null);
    const pageJumpInputRef = reactExports.useRef(null);
    const findInputRef = reactExports.useRef(null);
    const suppressSearchSyncRef = reactExports.useRef(false);
    const [toolbarEdit, setToolbarEdit] = reactExports.useState(null);
    const [savedCollapsed, setControlsCollapsed] = reactExports.useState(() => {
      var _a;
      return typeof ((_a = window._incPdfPending) == null ? void 0 : _a.controlsCollapsed) === "boolean" ? window._incPdfPending.controlsCollapsed : true;
    });
    const controlsCollapsed = !toolbarEdit && savedCollapsed;
    const [compactPanel, setCompactPanel] = reactExports.useState(null);
    const applyControlsCollapsed = reactExports.useCallback((collapsed) => {
      setControlsCollapsed(collapsed);
      setCompactPanel(null);
      const cardId = Number(cardIdRef.current || 0);
      if (cardId > 0) window.pycmd("incremento_pdf_controls:" + JSON.stringify({ cardId, collapsed }));
    }, [cardIdRef]);
    const [savedPdfFocusState, setPdfFocusState] = reactExports.useState(null);
    const focusState = pdfFocusState(savedPdfFocusState, pageLinksDocument.cardId);
    const focusButton = readingOnly ? null : /* @__PURE__ */ jsxRuntimeExports.jsx(
      "button",
      {
        type: "button",
        "aria-pressed": focusState.enabled,
        disabled: !focusState.available,
        title: tr("reader_pdf_focus_mode_hint"),
        onClick: () => {
          const command = pdfFocusCommand(savedPdfFocusState, cardIdRef.current);
          if (command) window.pycmd(command);
        },
        style: {
          border: focusState.enabled ? "1px solid rgba(96,165,250,0.78)" : "1px solid rgba(180,180,180,0.35)",
          background: focusState.enabled ? "rgba(59,130,246,0.20)" : "rgba(255,255,255,0.04)",
          color: focusState.enabled ? "rgb(147,197,253)" : "inherit",
          fontWeight: focusState.enabled ? 700 : 400,
          ...controlsCollapsed ? {} : { padding: "2px 9px", fontSize: 11 }
        },
        children: tr("reader_pdf_focus_mode")
      }
    );
    const controlsRef = reactExports.useRef(null);
    const [measuredControlsHeight, setMeasuredControlsHeight] = reactExports.useState(0);
    const [toolbar, setToolbar] = reactExports.useState(() => {
      var _a;
      return (_a = window._incPdfPending) == null ? void 0 : _a.toolbar;
    });
    const [controlVisibility, setControlVisibility] = reactExports.useState(DEFAULT_CONTROL_VISIBILITY);
    const [clickableLinks, setClickableLinks] = reactExports.useState(false);
    const [linkPreviewZoom, setLinkPreviewZoom] = reactExports.useState(DEFAULT_PDF_LINK_PREVIEW_ZOOM);
    const [linkPreviewSize, setLinkPreviewSize] = reactExports.useState(null);
    const applyLinkPreviewSize = reactExports.useCallback((value) => {
      const size = normalizePdfLinkPreviewSize(value);
      if (!size) return;
      setLinkPreviewSize(size);
      const cardId = Number(cardIdRef.current || 0);
      if (cardId > 0) window.pycmd("incremento_pdf_link_preview_size:" + JSON.stringify({ cardId, size }));
    }, []);
    const applyLinkPreviewZoom = reactExports.useCallback((value) => {
      const zoom2 = normalizePdfLinkPreviewZoom(value);
      setLinkPreviewZoom(zoom2);
      const cardId = Number(cardIdRef.current || 0);
      if (cardId > 0) window.pycmd("incremento_pdf_link_preview_zoom:" + JSON.stringify({ cardId, zoom: zoom2 }));
    }, [cardIdRef]);
    const [linkBackHistory, setLinkBackHistory] = reactExports.useState([]);
    const [documentBackAvailable, setDocumentBackAvailable] = reactExports.useState(false);
    const [queueNext, setQueueNext] = reactExports.useState(null);
    const [coverage, setCoverage] = reactExports.useState(null);
    const [passageUnavailable, setPassageUnavailable] = reactExports.useState(false);
    reactExports.useEffect(() => {
      let retryAfter = 0;
      window.incrementoReceiveCoverage = (value) => {
        if (value == null ? void 0 : value.error) retryAfter = 0;
        else if (retryAfter) retryAfter = Infinity;
        setCoverage((previous) => previous && value && previous.error === value.error && previous.viewed_percent === value.viewed_percent && previous.marked_percent === value.marked_percent ? previous : value);
      };
      const report = (event) => {
        var _a;
        if ((event == null ? void 0 : event.type) === "visibilitychange") retryAfter = 0;
        if (Date.now() < retryAfter || !window.pycmd) return;
        const bounds = (_a = containerRef.current) == null ? void 0 : _a.getBoundingClientRect();
        if (document.hidden || !bounds || bounds.bottom <= 0 || bounds.top >= window.innerHeight || renderInfo.page !== page || renderInfo.cardId !== cardIdRef.current || !totalPages) return;
        retryAfter = Date.now() + 1e3;
        window.pycmd("incremento_reader_coverage:" + JSON.stringify({
          cardId: cardIdRef.current,
          position: 0,
          start: page - 1,
          end: page,
          totalPages
        }));
      };
      report();
      document.addEventListener("visibilitychange", report);
      window.addEventListener("scroll", report, { passive: true });
      return () => {
        delete window.incrementoReceiveCoverage;
        document.removeEventListener("visibilitychange", report);
        window.removeEventListener("scroll", report);
      };
    }, [page, totalPages, renderInfo, cardIdRef, containerRef]);
    reactExports.useEffect(() => {
      window.incrementoSetDocumentBackAvailable = (value) => setDocumentBackAvailable(value === true);
      setDocumentBackAvailable(window._incDocumentBackAvailable === true);
      return () => {
        delete window.incrementoSetDocumentBackAvailable;
      };
    }, []);
    reactExports.useEffect(() => {
      if (readingOnly) return;
      window.incrementoSetPdfReadingQueueNext = setQueueNext;
      setQueueNext(window._incPdfReadingQueueNext ?? null);
      return () => {
        delete window.incrementoSetPdfReadingQueueNext;
      };
    }, [readingOnly]);
    const [linkBackScrollNonce, setLinkBackScrollNonce] = reactExports.useState(0);
    const [appearanceMode, setAppearanceMode] = reactExports.useState("original");
    const pageAppearance = pdfPageAppearance(appearanceMode);
    const applyAppearanceMode = reactExports.useCallback((value) => {
      const mode = normalizePdfAppearanceMode(value);
      setAppearanceMode(mode);
      const cardId = Number(cardIdRef.current || 0);
      if (cardId > 0) {
        window.pycmd("incremento_pdf_appearance:" + JSON.stringify({ cardId, mode }));
      }
    }, [cardIdRef]);
    const visibleControlsHeight = measuredControlsHeight || (controlsCollapsed ? COLLAPSED_CONTROLS_HEIGHT : CONTROLS_HEIGHT);
    reactExports.useEffect(() => observePdfToolbarHeight(controlsRef.current, setMeasuredControlsHeight, window.ResizeObserver), []);
    reactExports.useEffect(() => {
      document.documentElement.style.setProperty("--pdf-controls-height", `${visibleControlsHeight}px`);
      return () => document.documentElement.style.removeProperty("--pdf-controls-height");
    }, [visibleControlsHeight]);
    const clearPendingResumeScroll = reactExports.useCallback(() => {
      pendingResumeScrollRef.current = null;
      pendingResumePageRef.current = null;
      pendingContentsFractionRef.current = null;
      pendingDestinationPointRef.current = null;
    }, []);
    const openFind = reactExports.useCallback(() => {
      setControlVisibility((current) => ({ ...current, reading: true }));
      setToolbarEdit(null);
      setFindOpen(true);
      window.setTimeout(() => {
        if (findInputRef.current) {
          findInputRef.current.focus();
          findInputRef.current.select();
        }
      }, 0);
    }, []);
    const suppressScrollPersistence = reactExports.useCallback((ms = 500) => {
      suppressScrollPersistUntilRef.current = Date.now() + Math.max(0, Number(ms) || 0);
    }, []);
    const restorePdfScroll = reactExports.useCallback((top) => {
      window.scrollTo({ top: Math.max(0, top), left: window.scrollX, behavior: "instant" });
      restoredScrollYRef.current = window.scrollY;
      suppressScrollPersistUntilRef.current = 0;
    }, []);
    const highlightIndex = reactExports.useMemo(() => buildPdfHighlightIndex(highlights, compareHighlights), [highlights]);
    const pageHighlights = highlightIndex.byPage.get(page) || NO_HIGHLIGHTS;
    const clearHoveredHighlight = reactExports.useCallback(() => {
      var _a;
      (_a = hoveredHighlightActionRef.current) == null ? void 0 : _a.removeAttribute("data-highlight-hovered");
      hoveredHighlightActionRef.current = null;
    }, []);
    const hoverHighlightAtClientPoint = reactExports.useCallback((event) => {
      var _a, _b, _c, _d;
      hoveredHighlightPointRef.current = { clientX: event.clientX, clientY: event.clientY, buttons: event.buttons || 0 };
      const wrapper = containerRef.current;
      if (!showHighlightControls || !wrapper || snapshotMode.getSnapshot()) {
        clearHoveredHighlight();
        highlightTooltip.hide();
        return;
      }
      if (event.buttons) {
        clearHoveredHighlight();
        highlightTooltip.hide();
        return;
      }
      const actions = (_b = (_a = event.target) == null ? void 0 : _a.closest) == null ? void 0 : _b.call(_a, ".incremento-pdf-highlight-actions");
      if (actions && actions === hoveredHighlightActionRef.current) return;
      const highlight = pdfHighlightAtClientPoint(
        pdfDisplayHighlights(pageHighlights),
        renderInfo,
        wrapper.getBoundingClientRect(),
        event.clientX,
        event.clientY,
        { normalizedRects: true }
      );
      if (hasAnnotationNote(highlight)) {
        if (((_c = highlightTooltip.getSnapshot()) == null ? void 0 : _c.id) === String(highlight.id ?? "")) {
          highlightTooltip.cancelHide();
          highlightTooltip.move(event);
        } else {
          highlightTooltip.show(highlight, event);
        }
      } else if (highlightTooltip.getSnapshot()) {
        highlightTooltip.scheduleHide();
      }
      const id = highlight && highlight.color !== "snapshot" ? String(highlight.id ?? "") : null;
      if (id !== null && ((_d = hoveredHighlightActionRef.current) == null ? void 0 : _d.dataset.highlightId) === id) return;
      clearHoveredHighlight();
      if (id === null) return;
      const target = Array.from(wrapper.querySelectorAll(".incremento-pdf-highlight-actions")).find((node) => node.dataset.highlightId === id);
      target == null ? void 0 : target.setAttribute("data-highlight-hovered", "true");
      hoveredHighlightActionRef.current = target || null;
    }, [clearHoveredHighlight, containerRef, highlightTooltip, pageHighlights, renderInfo, showHighlightControls, snapshotMode]);
    const leaveHighlightHover = reactExports.useCallback(() => {
      hoveredHighlightPointRef.current = null;
      clearHoveredHighlight();
      highlightTooltip.scheduleHide();
    }, [clearHoveredHighlight, highlightTooltip]);
    reactExports.useEffect(() => {
      clearHoveredHighlight();
      if (hoveredHighlightPointRef.current) hoverHighlightAtClientPoint(hoveredHighlightPointRef.current);
      return () => {
        clearHoveredHighlight();
        highlightTooltip.hide();
      };
    }, [clearHoveredHighlight, highlightTooltip, hoverHighlightAtClientPoint]);
    const minViewerWidth = (renderInfo == null ? void 0 : renderInfo.pageWidth) ? Math.ceil(renderInfo.pageWidth) : 0;
    const showReadMarker = readAnchor && readPage > 0 && page === readPage && Number(readAnchor.page || 0) === page;
    const readMarkerRect = showReadMarker && Number.isFinite(Number(readAnchor.x)) && Number.isFinite(Number(readAnchor.y)) && Number.isFinite(Number(readAnchor.w)) && Number.isFinite(Number(readAnchor.h)) ? {
      x: Number(readAnchor.x || 0),
      y: Number(readAnchor.y || 0),
      w: Number(readAnchor.w || 0),
      h: Number(readAnchor.h || 0)
    } : null;
    const progressPct = totalPages > 0 && readPage > 0 ? Math.max(0, Math.min(100, Math.round(readPage / totalPages * 100))) : 0;
    const progressSegments = 10;
    const filledSegments = Math.round(progressPct / 100 * progressSegments);
    const sortedHighlights = highlightIndex.sorted;
    const scopedHighlightsForPanel = highlightsScope === "page" ? highlightIndex.sortedByPage.get(page) || NO_HIGHLIGHTS : sortedHighlights;
    const highlightsForPanel = reactExports.useMemo(() => highlightsNotesOnly ? scopedHighlightsForPanel.filter(hasAnnotationNote) : scopedHighlightsForPanel, [scopedHighlightsForPanel, highlightsNotesOnly]);
    const missingCardHighlightCount = highlightIndex.missingCards;
    const highlightPanelPage = pageWindow(highlightsForPanel.length, highlightPanelOffset);
    const highlightOpener = reactExports.useRef(null);
    const closeHighlightsButton = reactExports.useRef(null);
    const highlightList = reactExports.useRef(null);
    const [confirmDeleteId, setConfirmDeleteId] = reactExports.useState(null);
    const [expandedExcerpts, setExpandedExcerpts] = reactExports.useState(/* @__PURE__ */ new Set());
    const currentHighlightIndex = reactExports.useMemo(
      () => !activeHighlightId ? -1 : highlightsForPanel.findIndex((hl) => String(hl.id) === String(activeHighlightId)),
      [activeHighlightId, highlightsForPanel]
    );
    const scopePage = highlightsScope === "page" ? page : null;
    reactExports.useLayoutEffect(() => {
      setHighlightPanelOffset(0);
      setExpandedExcerpts(/* @__PURE__ */ new Set());
    }, [scopePage, highlightsScope, highlightsNotesOnly]);
    reactExports.useLayoutEffect(() => {
      setConfirmDeleteId(null);
      if (highlightList.current) highlightList.current.scrollTop = 0;
    }, [showHighlightsPanel, highlightPanelPage.start, scopePage, highlightsScope, highlightsNotesOnly]);
    reactExports.useLayoutEffect(() => {
      var _a, _b;
      (_b = (_a = highlightList.current) == null ? void 0 : _a.querySelector('[aria-current="true"]')) == null ? void 0 : _b.scrollIntoView({ block: "nearest" });
    }, [showHighlightsPanel, highlightJumpNonce, highlightPanelPage.start]);
    const closeHighlightPanel = reactExports.useCallback(() => {
      var _a;
      setShowHighlightsPanel(false);
      (_a = highlightOpener.current) == null ? void 0 : _a.focus({ preventScroll: true });
    }, []);
    const limitEnabled = !!(limitStatus == null ? void 0 : limitStatus.enabled);
    const limitMode = String((limitStatus == null ? void 0 : limitStatus.enforcement_mode) || "warning");
    const limitUsed = Number((limitStatus == null ? void 0 : limitStatus.pages_used) || 0);
    const limitTotal = Number((limitStatus == null ? void 0 : limitStatus.daily_page_limit) || 0);
    const limitRemaining = Number((limitStatus == null ? void 0 : limitStatus.pages_remaining) || 0);
    const allowedMaxPage = (limitStatus == null ? void 0 : limitStatus.allowed_max_page) == null ? null : Number(limitStatus.allowed_max_page);
    const limitReached = !!(limitStatus == null ? void 0 : limitStatus.limit_reached);
    const overrideEnabled = !!(limitStatus == null ? void 0 : limitStatus.override_enabled);
    const previewMaxPage = limitEnabled && limitMode !== "warning" && !overrideEnabled && allowedMaxPage != null ? Math.max(page, allowedMaxPage) : null;
    const hasPdfCard = Number(cardIdRef.current || 0) > 0;
    const clearLimitNotice = reactExports.useCallback(() => setLimitNotice(null), []);
    const refreshBookmarks = reactExports.useCallback(() => {
      if (!cardIdRef.current) return;
      window.pycmd(`incremento_pdf_bookmark_list:${cardIdRef.current}`);
    }, [cardIdRef]);
    const addBookmark = reactExports.useCallback(() => {
      if (!cardIdRef.current) return;
      window.pycmd("incremento_pdf_bookmark_add:" + JSON.stringify({
        cardId: cardIdRef.current,
        page: pageRef.current
      }));
      setShowBookmarksPanel(true);
    }, [cardIdRef, pageRef]);
    const deleteBookmark = reactExports.useCallback((id) => {
      if (!cardIdRef.current || !id) return;
      window.pycmd("incremento_pdf_bookmark_delete:" + JSON.stringify({
        cardId: cardIdRef.current,
        id
      }));
    }, [cardIdRef]);
    const hideHighlightNote = highlightTooltip.hide;
    const describeLimitReached = reactExports.useCallback(() => {
      const prefix = limitTotal > 0 ? tr("reader_limit_reached_pages", { used: Math.max(limitUsed, limitTotal), total: limitTotal }) : tr("reader_limit_reached_pdf");
      if (limitMode === "hard_stop") {
        return tr("reader_limit_reached_hard", { prefix });
      }
      return tr("reader_limit_reached_soft", { prefix });
    }, [limitMode, limitTotal, limitUsed, tr]);
    const canMoveToPage = reactExports.useCallback((targetPage) => {
      if (!limitEnabled || targetPage <= pageRef.current) {
        return true;
      }
      if (overrideEnabled || allowedMaxPage == null) {
        return true;
      }
      if (targetPage <= allowedMaxPage) {
        return true;
      }
      if (limitMode === "warning") {
        setLimitNotice({
          kind: "warning",
          text: tr("reader_moving_past_limit", { count: limitTotal })
        });
        return true;
      }
      setLimitNotice({
        kind: limitMode === "soft_lock" ? "soft_lock" : "hard_stop",
        text: describeLimitReached()
      });
      return false;
    }, [allowedMaxPage, describeLimitReached, limitEnabled, limitMode, limitTotal, overrideEnabled, pageRef, tr]);
    const canMarkReadAtPage = reactExports.useCallback((targetPage) => {
      if (!limitEnabled) {
        return true;
      }
      if (overrideEnabled || allowedMaxPage == null || targetPage <= allowedMaxPage) {
        return true;
      }
      if (limitMode === "warning") {
        setLimitNotice({
          kind: "warning",
          text: tr("reader_read_past_limit", { count: limitTotal })
        });
        return true;
      }
      setLimitNotice({
        kind: limitMode === "soft_lock" ? "soft_lock" : "hard_stop",
        text: describeLimitReached()
      });
      return false;
    }, [allowedMaxPage, describeLimitReached, limitEnabled, limitMode, limitTotal, overrideEnabled, tr]);
    const buildReadAnchor = reactExports.useCallback(() => {
      const tl = textLayerRef.current;
      const scale = Number(lastScaleRef.current || 0);
      if (!tl || !scale) return null;
      const tlRect = tl.getBoundingClientRect();
      const selection = window.getSelection();
      if (selection && !selection.isCollapsed && selection.rangeCount && isSelectionInside(selection, tl)) {
        const range = selection.getRangeAt(0);
        const rects = Array.from(range.getClientRects()).filter((rect) => rect.width > 0 && rect.height > 0);
        const targetRect = rects.length ? rects[rects.length - 1] : null;
        const coords2 = rectToPdfCoords(targetRect, tlRect, scale);
        if (coords2) {
          return {
            page: pageRef.current,
            ...coords2,
            text: truncatePdfText(selectionCleaned(selection, tl), 240)
          };
        }
      }
      let span = lastReadAnchorSpanRef.current;
      if (!span || !tl.contains(span)) {
        span = findBestVisibleTextSpan(tl);
      }
      if (!span) return null;
      const coords = rectToPdfCoords(span.getBoundingClientRect(), tlRect, scale);
      if (!coords) return null;
      return {
        page: pageRef.current,
        ...coords,
        text: truncatePdfText(String(span.textContent || "").trim(), 240)
      };
    }, [lastScaleRef, pageRef, textLayerRef]);
    const requestLimitOverride = reactExports.useCallback(() => {
      if (!cardIdRef.current) return;
      window.pycmd(`incremento_pdf_limit_override:${cardIdRef.current}`);
    }, [cardIdRef]);
    reactExports.useEffect(() => {
      if (!limitEnabled) {
        setLimitNotice(null);
        return;
      }
      if (overrideEnabled && limitReached) {
        setLimitNotice({
          kind: "info",
          text: tr("reader_override_notice")
        });
        return;
      }
      if (!limitReached && (limitNotice == null ? void 0 : limitNotice.kind) !== "warning") {
        setLimitNotice(null);
      }
    }, [limitEnabled, limitNotice == null ? void 0 : limitNotice.kind, limitReached, overrideEnabled, tr]);
    reactExports.useLayoutEffect(() => {
      var _a, _b;
      const pendingId = pendingHighlightScrollRef.current;
      const wrapper = containerRef.current;
      if (!wrapper || renderInfo.cardId !== cardIdRef.current || renderInfo.page !== page || page !== pageRef.current) return;
      const scrollToPdfRect = (rect, leftBias = 0.25, topPad = 24) => {
        var _a2;
        if (!rect) return false;
        const wrapperRect = wrapper.getBoundingClientRect();
        const scale = (renderInfo == null ? void 0 : renderInfo.scale) || 1;
        const tlLeft = (renderInfo == null ? void 0 : renderInfo.tlLeft) || 0;
        const pageTop = ((_a2 = getPdfViewportMetrics(wrapper)) == null ? void 0 : _a2.pageTop) ?? window.scrollY + wrapperRect.top;
        const targetTop = pageTop + rect.y * scale - topPad;
        const targetLeft = Math.max(
          0,
          window.scrollX + tlLeft + rect.x * scale - window.innerWidth * leftBias
        );
        window.scrollTo({
          top: Math.max(0, targetTop),
          left: targetLeft,
          behavior: "smooth"
        });
        return true;
      };
      if (pendingId) {
        const target = highlights.find((h) => h.id === pendingId);
        if (!target || target.page !== page || !((_a = target.rects) == null ? void 0 : _a.length)) return;
        if (!scrollToPdfRect(target.rects[0])) return;
        clearPendingResumeScroll();
        suppressScrollPersistence(900);
        setActiveHighlightId(String(pendingId));
        setFocusedHighlightId(pendingId);
        window.setTimeout(() => setFocusedHighlightId(null), 1400);
        pendingHighlightScrollRef.current = null;
        return;
      }
      const jumpExcerpt = pendingExcerptJumpRef.current;
      if (jumpExcerpt) {
        if (!(renderInfo == null ? void 0 : renderInfo.textReady) || renderInfo.page !== pageRef.current || renderInfo.page !== page || renderInfo.cardId !== cardIdRef.current) return;
        setExcerptCue({ quote: jumpExcerpt, page, cardId: cardIdRef.current, until: Date.now() + 4e3 });
        pendingExcerptJumpRef.current = "";
        pendingReadAnchorScrollRef.current = false;
      }
      if (pendingReadAnchorScrollRef.current && showReadMarker) {
        if (readMarkerRect) {
          clearPendingResumeScroll();
          suppressScrollPersistence(900);
          scrollToPdfRect(readMarkerRect, 0.15, 80);
        }
        pendingReadAnchorScrollRef.current = false;
        return;
      }
      if (pendingPageTopScrollRef.current) {
        pendingPageTopScrollRef.current = false;
        clearPendingResumeScroll();
        restorePdfScroll(((_b = getPdfViewportMetrics(wrapper)) == null ? void 0 : _b.pageTop) || 0);
        return;
      }
      const pendingResumePage = pendingResumePageRef.current;
      const pendingResumeScroll = pendingResumeScrollRef.current;
      if (pendingResumePage != null && pendingResumeScroll != null && Number(pendingResumePage) === page) {
        const metrics = getPdfViewportMetrics(wrapper);
        if (!metrics) return;
        const pageFraction = pendingContentsFractionRef.current;
        const destinationPoint = pendingDestinationPointRef.current;
        const ratio = destinationPoint != null ? pdfDestinationScrollRatio(destinationPoint, metrics.pageHeight, metrics.visibleHeight) : pageFraction == null ? clampScrollRatio(pendingResumeScroll) : metrics.maxOffset > 0 ? clampScrollRatio(pageFraction * metrics.pageHeight / metrics.maxOffset) : 0;
        clearPendingResumeScroll();
        restorePdfScroll(metrics.pageTop + ratio * metrics.maxOffset);
      }
    }, [
      page,
      renderInfo,
      highlights,
      containerRef,
      highlightJumpNonce,
      showReadMarker,
      readMarkerRect,
      textLayerRef,
      clearPendingResumeScroll,
      restorePdfScroll,
      suppressScrollPersistence,
      linkBackScrollNonce,
      cardIdRef,
      pageRef
    ]);
    const revealedExcerptRef = reactExports.useRef(null);
    reactExports.useEffect(() => {
      if (!excerptCue) return;
      const remaining = excerptCue.until - Date.now();
      if (remaining <= 0 || excerptCue.cardId !== cardIdRef.current || excerptCue.page !== pageRef.current) {
        setExcerptCue(null);
        return;
      }
      if (!(renderInfo == null ? void 0 : renderInfo.textReady) || renderInfo.page !== excerptCue.page || renderInfo.cardId !== excerptCue.cardId || !textLayerRef.current || !containerRef.current) return;
      const scroll = !renderInfo.preserveViewport || revealedExcerptRef.current !== excerptCue;
      const clear = revealPdfExcerpt(
        textLayerRef.current,
        containerRef.current,
        excerptCue.quote,
        { scroll, duration: remaining, onDismiss: () => setExcerptCue((current) => current === excerptCue ? null : current) }
      );
      if (clear) {
        revealedExcerptRef.current = excerptCue;
        setPassageUnavailable(false);
        if (scroll) {
          clearPendingResumeScroll();
          suppressScrollPersistence(900);
        }
      } else {
        setPassageUnavailable(true);
      }
      return () => clear == null ? void 0 : clear(false);
    }, [
      excerptCue,
      page,
      renderInfo,
      cardIdRef,
      pageRef,
      textLayerRef,
      containerRef,
      clearPendingResumeScroll,
      suppressScrollPersistence
    ]);
    const revealedSearchHitRef = reactExports.useRef(null);
    reactExports.useEffect(() => {
      const tl = textLayerRef.current;
      if (!tl || !searchQuery || searchPending) return;
      const hit = searchHits[activeSearchHitIndex];
      if ((hit == null ? void 0 : hit.page) === pageRef.current && hit.page !== page) return;
      if ((hit == null ? void 0 : hit.page) === page) {
        if (!(renderInfo == null ? void 0 : renderInfo.textReady) || renderInfo.page !== page || pageRef.current !== page || renderInfo.cardId !== cardIdRef.current || !containerRef.current) return;
        const scroll = !renderInfo.preserveViewport || revealedSearchHitRef.current !== hit;
        const clear = revealPdfExcerpt(
          tl,
          containerRef.current,
          searchQuery,
          { scroll, searchOccurrence: hit.occurrence ?? 0, duration: null, scrollBehavior: "instant" }
        );
        if (clear) {
          revealedSearchHitRef.current = hit;
          if (scroll) {
            clearPendingResumeScroll();
            suppressScrollPersistence(900);
          }
        }
        return clear || void 0;
      }
      if (!searchHits.some((result) => result.page === page)) return;
      return observeSearchText(tl, {
        render: () => applySearchHitStyles(tl, searchQuery),
        clear: () => clearSearchHitStyles(tl)
      });
    }, [
      searchQuery,
      searchPending,
      searchHits,
      activeSearchHitIndex,
      page,
      renderInfo,
      cardIdRef,
      pageRef,
      containerRef,
      textLayerRef,
      clearPendingResumeScroll,
      suppressScrollPersistence
    ]);
    reactExports.useEffect(() => {
      if (String(searchQuery || "").trim()) {
        const currentPage = pageRef.current;
        setFindStartPage((startPage) => capturePdfFindStartPage(startPage, currentPage));
      } else {
        setFindStartPage(null);
      }
      if (suppressSearchSyncRef.current) {
        suppressSearchSyncRef.current = false;
        return;
      }
      if (typeof window.pycmd === "function") {
        window.pycmd("incremento_pdf_find:" + JSON.stringify({ query: searchQuery || "" }));
      }
    }, [pageRef, searchQuery]);
    reactExports.useEffect(() => {
      const onKeyDown = (event) => {
        var _a, _b, _c, _d;
        if ((_b = (_a = event.target) == null ? void 0 : _a.closest) == null ? void 0 : _b.call(_a, "dialog")) return;
        if (!window._incrementoNativeReaderShortcuts && (event.metaKey || event.ctrlKey) && String(event.key || "").toLowerCase() === "f") {
          event.preventDefault();
          event.stopPropagation();
          openFind();
          return;
        }
        if (event.key === "Escape" && findOpen && !((_d = (_c = event.target) == null ? void 0 : _c.closest) == null ? void 0 : _d.call(_c, ".pdf-highlights"))) {
          event.preventDefault();
          setFindOpen(false);
        }
      };
      window.addEventListener("keydown", onKeyDown, true);
      return () => window.removeEventListener("keydown", onKeyDown, true);
    }, [findOpen, openFind]);
    reactExports.useEffect(() => {
      let timer = 0;
      const captureReadingPosition = () => {
        const position = lastReadingPositionRef.current;
        return (position == null ? void 0 : position.cardId) === cardIdRef.current && (position == null ? void 0 : position.page) === pageRef.current ? position : null;
      };
      window.incrementoPdfCaptureResumePosition = captureReadingPosition;
      const scheduleReport = () => {
        const cardId = cardIdRef.current;
        const page2 = pageRef.current;
        const canvas = (activeCvsRef.current === "a" ? canvasARef : canvasBRef).current;
        if (!cardId || document.hidden || window.innerHeight <= 0 || busyRef.current || Number(canvas == null ? void 0 : canvas.dataset.pdfCard) !== cardId || Number(canvas == null ? void 0 : canvas.dataset.pdfPage) !== page2 || pendingResumePageRef.current === page2 || Date.now() < suppressScrollPersistUntilRef.current || restoredScrollYRef.current === window.scrollY) return;
        const wrapper = containerRef.current;
        const metrics = getPdfViewportMetrics(wrapper);
        if (!(metrics == null ? void 0 : metrics.pageHeight)) return;
        restoredScrollYRef.current = null;
        const scrollRatio = metrics.maxOffset <= 0 ? 0 : clampScrollRatio((window.scrollY - metrics.pageTop) / metrics.maxOffset);
        lastReadingPositionRef.current = { cardId, page: page2, scrollRatio };
        if (timer) window.clearTimeout(timer);
        timer = window.setTimeout(() => {
          timer = 0;
          const position = captureReadingPosition();
          if (position) window.pycmd("incremento_pdf_scroll:" + JSON.stringify(position));
        }, 180);
      };
      window.addEventListener("scroll", scheduleReport, { passive: true });
      return () => {
        if (timer) window.clearTimeout(timer);
        delete window.incrementoPdfCaptureResumePosition;
        window.removeEventListener("scroll", scheduleReport);
      };
    }, [activeCvsRef, busyRef, canvasARef, canvasBRef, cardIdRef, containerRef, pageRef]);
    reactExports.useEffect(() => {
      const tl = textLayerRef.current;
      if (!tl) return;
      const rememberSpan = (event) => {
        const span = findTextSpan(event.target, tl);
        if (span) {
          lastReadAnchorSpanRef.current = span;
        }
      };
      tl.addEventListener("mousedown", rememberSpan, true);
      tl.addEventListener("click", rememberSpan, true);
      return () => {
        tl.removeEventListener("mousedown", rememberSpan, true);
        tl.removeEventListener("click", rememberSpan, true);
      };
    }, [page, textLayerRef]);
    const handleSnapStart = reactExports.useCallback((e) => {
      const rect = e.currentTarget.getBoundingClientRect();
      snapStartRef.current = { x: e.clientX - rect.left, y: e.clientY - rect.top };
      paintPdfSnapshotPreview(snapPreviewRef.current, null);
      e.preventDefault();
    }, []);
    const handleSnapMove = reactExports.useCallback((e) => {
      if (!snapStartRef.current) return;
      const rect = e.currentTarget.getBoundingClientRect();
      const cx = e.clientX - rect.left;
      const cy = e.clientY - rect.top;
      const { x: sx, y: sy } = snapStartRef.current;
      paintPdfSnapshotPreview(snapPreviewRef.current, {
        x: Math.min(sx, cx),
        y: Math.min(sy, cy),
        w: Math.abs(cx - sx),
        h: Math.abs(cy - sy)
      });
    }, []);
    const makeSnapshotHighlight = reactExports.useCallback((canvasRect) => {
      const cardId = Number(cardIdRef.current || 0);
      const scale = Number(lastScaleRef.current || 0);
      if (!cardId || !scale || !canvasRect) return false;
      const rect = {
        x: canvasRect.x / scale,
        y: canvasRect.y / scale,
        w: canvasRect.w / scale,
        h: canvasRect.h / scale
      };
      if (rect.w <= 0 || rect.h <= 0) return false;
      const hl = {
        id: makeClientHighlightId("snapshot"),
        page: pageRef.current,
        color: "snapshot",
        text: "Snapshot region",
        note: "",
        rects: [rect]
      };
      setHighlights((prev) => [...prev, hl]);
      window.pycmd("incremento_pdf_hl_add:" + JSON.stringify({ cardId, highlight: hl }));
      return true;
    }, [cardIdRef, lastScaleRef, pageRef]);
    const handleSnapEnd = reactExports.useCallback((e) => {
      if (!snapStartRef.current) return;
      const overlayRect = e.currentTarget.getBoundingClientRect();
      const ex = e.clientX - overlayRect.left;
      const ey = e.clientY - overlayRect.top;
      const { x: sx, y: sy } = snapStartRef.current;
      snapStartRef.current = null;
      snapshotMode.setActive(false);
      paintPdfSnapshotPreview(snapPreviewRef.current, null);
      const rx = Math.min(sx, ex), ry = Math.min(sy, ey);
      const rw = Math.abs(ex - sx), rh = Math.abs(ey - sy);
      if (rw < 5 || rh < 5) return;
      const cvs = activeCvsRef.current === "a" ? canvasARef.current : canvasBRef.current;
      if (!cvs) return;
      const cvsRect = cvs.getBoundingClientRect();
      const cvsLeft = cvsRect.left - overlayRect.left;
      const cvsTop = cvsRect.top - overlayRect.top;
      const cx = Math.max(0, rx - cvsLeft);
      const cy = Math.max(0, ry - cvsTop);
      const cx2 = Math.min(rx + rw - cvsLeft, cvsRect.width);
      const cy2 = Math.min(ry + rh - cvsTop, cvsRect.height);
      const cw = cx2 - cx;
      const ch = cy2 - cy;
      if (cw < 5 || ch < 5) return;
      const selection = { x: cx, y: cy, w: cw, h: ch };
      const cardId = cardIdRef.current;
      const page2 = pageRef.current;
      const scale = lastScaleRef.current;
      const generation = contentsGenerationRef.current;
      const isCurrent = () => {
        var _a;
        return !!((_a = containerRef.current) == null ? void 0 : _a.isConnected) && cardId === cardIdRef.current && page2 === pageRef.current && scale === lastScaleRef.current && generation === contentsGenerationRef.current;
      };
      renderSnapshot(selection, () => document.createElement("canvas")).then((canvas) => {
        if (!canvas || !isCurrent()) return null;
        return encodePdfSnapshot(canvas, isCurrent);
      }).then((image) => {
        if (!image || !isCurrent()) return;
        makeSnapshotHighlight(selection);
        window.pycmd("incremento_pdf_snapshot:" + JSON.stringify({ cardId, page: page2, image }));
      }).catch(() => {
        console.warn("PDF snapshot capture failed");
      });
    }, [activeCvsRef, canvasARef, canvasBRef, cardIdRef, containerRef, lastScaleRef, makeSnapshotHighlight, pageRef, renderSnapshot, snapshotMode]);
    const deleteHighlight = reactExports.useCallback((id) => {
      var _a;
      setHighlights((prev) => prev.filter((h) => h.id !== id));
      highlightRangeCacheRef.current.delete(String(id || ""));
      if (((_a = resizeHighlightRef.current) == null ? void 0 : _a.id) === String(id || "")) {
        resizeHighlightRef.current = null;
        setResizingHighlightId(null);
      }
      window.pycmd("incremento_pdf_hl_del:" + JSON.stringify({ cardId: cardIdRef.current, id }));
    }, [cardIdRef]);
    const editHighlightNote = reactExports.useCallback((id) => {
      window.pycmd("incremento_pdf_hl_note:" + JSON.stringify({ id }));
    }, []);
    const updateHighlightNote = reactExports.useCallback((id, note, noteHtml) => {
      setHighlights((prev) => prev.map((h) => h.id === id ? { ...h, note: String(note || ""), note_html: String(noteHtml || "") } : h));
    }, []);
    const activateHighlightResize = reactExports.useCallback((highlight) => {
      const tl = textLayerRef.current;
      const scale = Number(lastScaleRef.current || 0);
      if (!highlight || !tl || !scale) return false;
      const id = String(highlight.id || "");
      let range = highlightRangeCacheRef.current.get(id) || null;
      if (!(range == null ? void 0 : range.commonAncestorContainer) || !tl.contains(range.commonAncestorContainer)) {
        highlightRangeCacheRef.current.delete(id);
        range = textRangeForPdfHighlight(highlight, tl, scale);
        if (range) highlightRangeCacheRef.current.set(id, range.cloneRange());
      }
      if (!range) return false;
      resizeHighlightRef.current = {
        id,
        range: range.cloneRange(),
        original: highlight,
        preview: highlight,
        dragging: false,
        pointerId: null,
        dragState: {}
      };
      setResizingHighlightId(id);
      return true;
    }, [lastScaleRef, textLayerRef]);
    const deactivateHighlightResize = reactExports.useCallback(() => {
      resizeHighlightRef.current = null;
      setResizingHighlightId(null);
    }, []);
    const showHighlightColorPopover = reactExports.useCallback((highlight, point) => {
      if (!showHighlightControls || !highlight || highlight.color === "snapshot") {
        setHighlightColorPopover(null);
        return;
      }
      hideHighlightNote();
      setHighlightColorPopover({
        id: highlight.id,
        page: pageRef.current,
        cardId: cardIdRef.current,
        x: Number(point.clientX),
        y: Number(point.clientY)
      });
    }, [cardIdRef, hideHighlightNote, pageRef, showHighlightControls]);
    const activateHighlightAtClientPoint = reactExports.useCallback((point) => {
      if (!showHighlightControls) return false;
      const wrapper = containerRef.current;
      if (!wrapper) return false;
      const highlight = pdfHighlightAtClientPoint(
        pageHighlights,
        renderInfo,
        wrapper.getBoundingClientRect(),
        Number(point == null ? void 0 : point.clientX),
        Number(point == null ? void 0 : point.clientY)
      );
      showHighlightColorPopover(highlight, point);
      if (isResizableTextHighlight(highlight)) return activateHighlightResize(highlight);
      deactivateHighlightResize();
      return false;
    }, [activateHighlightResize, containerRef, deactivateHighlightResize, pageHighlights, renderInfo, showHighlightControls, showHighlightColorPopover]);
    const activateHighlightFromPageClick = reactExports.useCallback((event) => {
      var _a, _b, _c;
      if (snapshotMode.getSnapshot() || (event == null ? void 0 : event.defaultPrevented)) return;
      const interactive = (_b = (_a = event == null ? void 0 : event.target) == null ? void 0 : _a.closest) == null ? void 0 : _b.call(_a, 'button,a,input,textarea,select,[contenteditable="true"]');
      if (interactive) return;
      const selection = (_c = window.getSelection) == null ? void 0 : _c.call(window);
      if (selection && !selection.isCollapsed) {
        setHighlightColorPopover(null);
        deactivateHighlightResize();
        return;
      }
      activateHighlightAtClientPoint(event);
    }, [activateHighlightAtClientPoint, deactivateHighlightResize, snapshotMode]);
    const colorPopoverHighlight = showHighlightControls && (highlightColorPopover == null ? void 0 : highlightColorPopover.page) === page && (highlightColorPopover == null ? void 0 : highlightColorPopover.cardId) === cardIdRef.current ? pageHighlights.find((h) => h.id === highlightColorPopover.id && h.color !== "snapshot") : null;
    reactExports.useEffect(() => {
      var _a;
      if (!colorPopoverHighlight) return void 0;
      const dismiss = () => setHighlightColorPopover(null);
      const outside = (event) => {
        var _a2;
        if (!((_a2 = highlightColorPopoverRef.current) == null ? void 0 : _a2.contains(event.target))) dismiss();
      };
      const onKey = (event) => {
        if (event.key === "Escape") {
          event.preventDefault();
          dismiss();
        }
      };
      const scrollX = window.scrollX;
      const scrollY = window.scrollY;
      const onScroll = (event) => {
        if (event.target !== document || window.scrollX !== scrollX || window.scrollY !== scrollY) dismiss();
      };
      const popup = highlightColorPopoverRef.current;
      (_a = (popup == null ? void 0 : popup.querySelector('button[aria-pressed="true"]')) || (popup == null ? void 0 : popup.querySelector("button"))) == null ? void 0 : _a.focus({ preventScroll: true });
      document.addEventListener("pointerdown", outside, true);
      document.addEventListener("keydown", onKey);
      window.addEventListener("scroll", onScroll, true);
      window.addEventListener("resize", dismiss);
      return () => {
        document.removeEventListener("pointerdown", outside, true);
        document.removeEventListener("keydown", onKey);
        window.removeEventListener("scroll", onScroll, true);
        window.removeEventListener("resize", dismiss);
      };
    }, [colorPopoverHighlight, highlightColorPopover]);
    reactExports.useEffect(() => {
      if (!resizingHighlightId) return void 0;
      const dismissHighlightResizeOutside = (event) => {
        var _a, _b;
        const target = event == null ? void 0 : event.target;
        if ((_a = target == null ? void 0 : target.closest) == null ? void 0 : _a.call(target, ".incremento-pdf-highlight-resize-handle, .incremento-pdf-highlight-actions")) return;
        if (target && ((_b = containerRef.current) == null ? void 0 : _b.contains(target))) return;
        deactivateHighlightResize();
      };
      document.addEventListener("pointerdown", dismissHighlightResizeOutside, true);
      return () => document.removeEventListener("pointerdown", dismissHighlightResizeOutside, true);
    }, [containerRef, deactivateHighlightResize, resizingHighlightId]);
    const updateHighlightResizePreview = reactExports.useCallback((event) => {
      const session = resizeHighlightRef.current;
      const tl = textLayerRef.current;
      const scale = Number(lastScaleRef.current || 0);
      if (!(session == null ? void 0 : session.dragging) || !tl || !scale) return false;
      if (session.pointerId !== null && Number(event == null ? void 0 : event.pointerId) !== session.pointerId) return false;
      const caret = stablePdfEndpointCaret(
        tl,
        session.range,
        session.endpoint,
        Number(event == null ? void 0 : event.clientX),
        Number(event == null ? void 0 : event.clientY),
        { document: tl.ownerDocument, dragState: session.dragState }
      );
      if (!(caret == null ? void 0 : caret.startContainer) || !tl.contains(caret.startContainer)) return false;
      try {
        const nextRange = tl.ownerDocument.createRange();
        if (session.endpoint === "start") {
          nextRange.setStart(caret.startContainer, caret.startOffset);
          nextRange.setEnd(session.range.endContainer, session.range.endOffset);
        } else {
          nextRange.setStart(session.range.startContainer, session.range.startOffset);
          nextRange.setEnd(caret.startContainer, caret.startOffset);
        }
        if (nextRange.collapsed) return false;
        const nextHighlight = resizedPdfHighlight(session.preview, nextRange, tl, scale);
        if (!nextHighlight) return false;
        session.range = nextRange;
        session.preview = nextHighlight;
        setHighlights((previous) => previous.map((item) => String(item.id || "") === session.id ? nextHighlight : item));
        return true;
      } catch (_error) {
        return false;
      }
    }, [lastScaleRef, textLayerRef]);
    const beginHighlightResize = reactExports.useCallback((highlight, endpoint, event) => {
      var _a, _b, _c, _d;
      if (!activateHighlightResize(highlight)) return;
      setHighlightColorPopover(null);
      const session = resizeHighlightRef.current;
      if (!session || endpoint !== "start" && endpoint !== "end") return;
      (_a = event == null ? void 0 : event.preventDefault) == null ? void 0 : _a.call(event);
      (_b = event == null ? void 0 : event.stopPropagation) == null ? void 0 : _b.call(event);
      (_d = (_c = event == null ? void 0 : event.currentTarget) == null ? void 0 : _c.setPointerCapture) == null ? void 0 : _d.call(_c, event.pointerId);
      session.original = highlight;
      session.preview = highlight;
      session.endpoint = endpoint;
      session.dragging = true;
      session.pointerId = Number.isFinite(Number(event == null ? void 0 : event.pointerId)) ? Number(event.pointerId) : null;
      hideHighlightNote();
    }, [activateHighlightResize, hideHighlightNote]);
    const moveHighlightResize = reactExports.useCallback((event) => {
      updateHighlightResizePreview(event);
    }, [updateHighlightResizePreview]);
    const endHighlightResize = reactExports.useCallback((event) => {
      var _a, _b;
      const session = resizeHighlightRef.current;
      if (!(session == null ? void 0 : session.dragging)) return;
      updateHighlightResizePreview(event);
      session.dragging = false;
      (_b = (_a = event == null ? void 0 : event.currentTarget) == null ? void 0 : _a.releasePointerCapture) == null ? void 0 : _b.call(_a, event.pointerId);
      if (session.preview && String(session.preview.id || "") === session.id) {
        window.pycmd("incremento_pdf_hl_update:" + JSON.stringify({
          cardId: cardIdRef.current,
          highlight: session.preview
        }));
        session.original = session.preview;
        highlightRangeCacheRef.current.set(session.id, session.range.cloneRange());
      }
      session.pointerId = null;
      session.endpoint = null;
      session.dragState = {};
    }, [cardIdRef, updateHighlightResizePreview]);
    const cancelHighlightResize = reactExports.useCallback((event) => {
      var _a, _b;
      const session = resizeHighlightRef.current;
      if (!(session == null ? void 0 : session.dragging)) return;
      session.dragging = false;
      (_b = (_a = event == null ? void 0 : event.currentTarget) == null ? void 0 : _a.releasePointerCapture) == null ? void 0 : _b.call(_a, event.pointerId);
      const original = session.original;
      setHighlights((previous) => previous.map((item) => String(item.id || "") === session.id ? original : item));
      session.preview = original;
      session.pointerId = null;
      resizeHighlightRef.current = null;
      setResizingHighlightId(null);
    }, []);
    reactExports.useEffect(() => {
      const session = resizeHighlightRef.current;
      if ((session == null ? void 0 : session.dragging) && session.original) {
        setHighlights((previous) => previous.map((item) => String(item.id || "") === session.id ? session.original : item));
      }
      resizeHighlightRef.current = null;
      setResizingHighlightId(null);
      setHighlightColorPopover(null);
      highlightRangeCacheRef.current.clear();
    }, [page]);
    const recolorHighlight = reactExports.useCallback((id, value) => {
      const color = normalizeHighlightColor(value);
      const original = highlights.find((h) => h.id === id);
      if (!color || !original || original.color === "snapshot") return;
      const highlight = { ...original, color };
      if (original.pdf_annotation) {
        const hex = highlightSolidColor(color);
        highlight.pdf_annotation = {
          ...original.pdf_annotation,
          color: [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
        };
      }
      setHighlights((previous) => previous.map((h) => h.id === id ? highlight : h));
      window.pycmd("incremento_pdf_hl_update:" + JSON.stringify({ cardId: cardIdRef.current, highlight }));
    }, [highlights, cardIdRef]);
    const restyleHighlight = reactExports.useCallback((id, style) => {
      const original = highlights.find((h) => h.id === id);
      if (!original) return;
      const highlight = withAnnotationStyle(original, style);
      if (!highlight) return;
      setHighlights((previous) => previous.map((h) => h.id === id ? highlight : h));
      deactivateHighlightResize();
      window.pycmd("incremento_pdf_hl_update:" + JSON.stringify({
        cardId: cardIdRef.current,
        highlight: { ...highlight, style }
      }));
    }, [highlights, cardIdRef, deactivateHighlightResize]);
    const makeHighlight = reactExports.useCallback((sel, forcedColor = null, openNote = false) => {
      var _a;
      if (!sel || sel.isCollapsed || !sel.rangeCount) return false;
      const tl = textLayerRef.current;
      const range = sel.getRangeAt(0);
      if (!tl || !tl.contains(range.commonAncestorContainer)) return false;
      const tlRect = tl.getBoundingClientRect();
      const scale = lastScaleRef.current;
      const rects = normalizePdfHighlightRects(Array.from(range.getClientRects()).map((r) => ({
        x: (r.left - tlRect.left) / scale,
        y: (r.top - tlRect.top) / scale,
        w: r.width / scale,
        h: r.height / scale
      }))).filter((r) => r.w > 0 && r.h > 0);
      if (!rects.length) return false;
      const id = Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
      let hl = {
        id,
        page: pageRef.current,
        color: forcedColor || defaultHighlightColorRef.current,
        text: selectionCleaned(sel, tl),
        rects
      };
      if (markStyleRef.current !== "highlight") hl = withAnnotationStyle(hl, markStyleRef.current);
      setHighlights((prev) => [...prev, hl]);
      highlightRangeCacheRef.current.set(
        id,
        typeof range.cloneRange === "function" ? range.cloneRange() : range
      );
      resizeHighlightRef.current = null;
      setResizingHighlightId(null);
      (_a = sel.removeAllRanges) == null ? void 0 : _a.call(sel);
      window.pycmd("incremento_pdf_hl_add:" + JSON.stringify({
        cardId: cardIdRef.current,
        highlight: hl,
        ...openNote ? { openNote: true } : {}
      }));
      return true;
    }, [textLayerRef, lastScaleRef, pageRef, cardIdRef]);
    const pickHighlightColor = reactExports.useCallback((color, applyNow = false) => {
      color = normalizeHighlightColor(color);
      if (!color) return;
      hlColorRef.current = color;
      setHlColor(color);
      if (!applyNow) return;
      const sel = window.getSelection();
      if (makeHighlight(sel, color) && (sel == null ? void 0 : sel.removeAllRanges)) {
        sel.removeAllRanges();
      }
    }, [makeHighlight]);
    const openHighlightColorPicker = reactExports.useCallback((highlight = null, chooseDefault = false) => {
      var _a;
      const sel = window.getSelection();
      const range = sel && !sel.isCollapsed && sel.rangeCount ? sel.getRangeAt(0) : null;
      pendingHighlightSelectionRef.current = chooseDefault ? { defaultColor: true, page: pageRef.current, cardId: cardIdRef.current } : highlight ? { id: highlight.id, page: pageRef.current, cardId: cardIdRef.current } : range && ((_a = textLayerRef.current) == null ? void 0 : _a.contains(range.commonAncestorContainer)) ? { range: range.cloneRange(), page: pageRef.current, cardId: cardIdRef.current } : null;
      window.pycmd("incremento_pdf_hl_color:" + JSON.stringify({
        cardId: cardIdRef.current,
        currentColor: chooseDefault ? defaultHighlightColorRef.current : (highlight == null ? void 0 : highlight.color) || hlColorRef.current,
        ...chooseDefault ? { defaultColor: true } : {}
      }));
    }, [cardIdRef, textLayerRef, pageRef]);
    const finishHighlightColorPicker = reactExports.useCallback((value) => {
      var _a;
      const pending = pendingHighlightSelectionRef.current;
      pendingHighlightSelectionRef.current = null;
      const color = normalizeHighlightColor(value);
      if (!color) return;
      if (pending == null ? void 0 : pending.defaultColor) {
        if (pending.page === pageRef.current && pending.cardId === cardIdRef.current) applyDefaultHighlightColor(color);
        return;
      }
      pickHighlightColor(color);
      if (!pending || pending.page !== pageRef.current || pending.cardId !== cardIdRef.current) return;
      if (pending.id) {
        recolorHighlight(pending.id, color);
        return;
      }
      const range = pending.range;
      if (range && makeHighlight({
        rangeCount: 1,
        isCollapsed: range.collapsed,
        getRangeAt: () => range,
        toString: () => range.toString()
      }, color)) (_a = window.getSelection()) == null ? void 0 : _a.removeAllRanges();
    }, [applyDefaultHighlightColor, pickHighlightColor, makeHighlight, recolorHighlight, pageRef, cardIdRef]);
    const limitAwareNav = reactExports.useCallback((delta, options = {}) => {
      const scrollToTop = options.scrollToTop !== void 0 ? !!options.scrollToTop : delta > 0;
      if (delta > 0) {
        const nextPage = pageRef.current + delta;
        if (!canMoveToPage(nextPage)) {
          return false;
        }
      }
      clearPendingResumeScroll();
      if (delta) {
        lastReadingPositionRef.current = null;
        restoredScrollYRef.current = null;
      }
      if (readingOnly && delta && !options.search) setSearchPending(false);
      pendingPageTopScrollRef.current = !!(scrollToTop && scrollToTopOnPageChangeRef.current);
      suppressScrollPersistence(600);
      rawNav(delta, { search: options.search });
      return true;
    }, [canMoveToPage, clearPendingResumeScroll, pageRef, rawNav, readingOnly, suppressScrollPersistence]);
    const returnToFindStartPage = reactExports.useCallback(() => {
      const delta = pdfFindReturnDelta(findStartPage, pageRef.current);
      if (delta === null) return false;
      if (delta === 0) return true;
      return limitAwareNav(delta, { scrollToTop: false, search: true });
    }, [findStartPage, limitAwareNav, pageRef]);
    const capturePdfLinkLocation = reactExports.useCallback(() => {
      const currentPage = Number(pageRef.current || 0);
      if (!Number.isInteger(currentPage) || currentPage < 1) return null;
      const metrics = getPdfViewportMetrics(containerRef.current);
      const scrollRatio = !metrics || metrics.maxOffset <= 0 ? 0 : clampScrollRatio((window.scrollY - metrics.pageTop) / metrics.maxOffset);
      return { page: currentPage, scrollRatio };
    }, [containerRef, pageRef]);
    const referenceToolbar = referenceControls == null ? void 0 : referenceControls({
      ready: !error && renderInfo.cardId === cardIdRef.current && renderInfo.page === page && renderInfo.textReady === true && !busyRef.current,
      copyLocation: () => {
        if (busyRef.current || renderInfo.page !== pageRef.current || renderInfo.cardId !== cardIdRef.current) return null;
        const location = capturePdfLinkLocation();
        return location && { ...location, cardId: cardIdRef.current, passage: captureSourcePassage() };
      }
    });
    reactExports.useEffect(() => {
      window.incrementoPdfImagePointAtPoint = (x, y) => {
        if (!pdfDocRef.current || busyRef.current) return null;
        const canvas = activeCvsRef.current === "a" ? canvasARef.current : canvasBRef.current;
        if (!canvas || Number(canvas.dataset.pdfCard) !== cardIdRef.current || Number(canvas.dataset.pdfPage) !== pageRef.current) return null;
        return pdfImagePoint(x, y, canvas.getBoundingClientRect());
      };
      return () => {
        delete window.incrementoPdfImagePointAtPoint;
      };
    }, [activeCvsRef, busyRef, canvasARef, canvasBRef, cardIdRef, pageRef, pdfDocRef]);
    reactExports.useEffect(() => {
      window.incrementoPdfAnchorAtPoint = (clientX, clientY) => {
        const wrapper = containerRef.current;
        const cardId = Number(cardIdRef.current || 0);
        const currentPage = Number(pageRef.current || 0);
        const canvas = activeCvsRef.current === "a" ? canvasARef.current : canvasBRef.current;
        if (!wrapper || !Number.isInteger(cardId) || cardId <= 0) return null;
        if (!Number.isInteger(currentPage) || currentPage <= 0) return null;
        if (!pdfDocRef.current || Number(canvas == null ? void 0 : canvas.dataset.pdfCard) !== cardId || Number(canvas == null ? void 0 : canvas.dataset.pdfPage) !== currentPage) return null;
        const x = Number(clientX);
        const y = Number(clientY);
        if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
        const target = document.elementFromPoint(x, y);
        if (!target || !wrapper.contains(target)) return null;
        const rect = wrapper.getBoundingClientRect();
        const metrics = getPdfViewportMetrics(wrapper);
        const scrollRatio = pdfAnchorScrollRatio({
          clientY: y,
          wrapperTop: rect.top,
          pageHeight: metrics == null ? void 0 : metrics.pageHeight,
          visibleHeight: metrics == null ? void 0 : metrics.visibleHeight
        });
        if (scrollRatio === null) return null;
        const passage = capturePdfPassage(wrapper, textLayerRef.current);
        let highlightText;
        if (renderInfo.cardId === cardId && renderInfo.page === currentPage) {
          const textHighlights = pdfDisplayHighlights(pageHighlights).filter((highlight2) => highlight2.color !== "snapshot" && typeof highlight2.text === "string" && highlight2.text.trim());
          const highlight = pdfHighlightAtClientPoint(textHighlights, renderInfo, rect, x, y, { normalizedRects: true });
          highlightText = highlight == null ? void 0 : highlight.text;
        }
        return {
          cardId,
          page: currentPage,
          pageLabel: (pageLabels == null ? void 0 : pageLabels[currentPage - 1]) || "",
          scrollRatio,
          ...Object.keys(passage).length ? { passage } : {},
          ...highlightText ? { highlightText } : {}
        };
      };
      return () => {
        delete window.incrementoPdfAnchorAtPoint;
      };
    }, [
      activeCvsRef,
      canvasARef,
      canvasBRef,
      cardIdRef,
      containerRef,
      pageHighlights,
      pageLabels,
      pageRef,
      pdfDocRef,
      renderInfo,
      textLayerRef
    ]);
    const jumpBackFromPdfLink = reactExports.useCallback(() => {
      var _a;
      const taken = takePdfLinkHistory(linkBackHistory);
      const target = taken.location;
      if (!target) {
        if (documentBackAvailable) (_a = window.pycmd) == null ? void 0 : _a.call(window, "incremento_pdf_passage_back:");
        return;
      }
      const delta = target.page - pageRef.current;
      if (delta !== 0 && !limitAwareNav(delta, { scrollToTop: false })) return;
      pendingHighlightScrollRef.current = null;
      pendingExcerptJumpRef.current = "";
      pendingReadAnchorScrollRef.current = false;
      pendingPageTopScrollRef.current = false;
      pendingResumePageRef.current = target.page;
      pendingResumeScrollRef.current = target.scrollRatio;
      pendingContentsFractionRef.current = null;
      suppressScrollPersistence(700);
      setLinkBackHistory(taken.history);
      if (delta === 0) setLinkBackScrollNonce((value) => value + 1);
    }, [limitAwareNav, linkBackHistory, documentBackAvailable, pageRef, suppressScrollPersistence]);
    const openContents = reactExports.useCallback(() => {
      if (!contentsReady || !cardIdRef.current) return;
      window.pycmd("incremento_pdf_contents:" + JSON.stringify({
        cardId: cardIdRef.current,
        totalPages,
        token: contentsGenerationRef.current,
        location: capturePdfLinkLocation(),
        entries: contents.map(({ id, title, depth, page: targetPage }) => ({ id, title, depth, page: targetPage }))
      }));
    }, [cardIdRef, capturePdfLinkLocation, contents, contentsReady, totalPages]);
    reactExports.useEffect(() => {
      window.incrementoPdfOpenContents = openContents;
      window.incrementoPdfContentsJump = async (entry, token) => {
        if (token !== contentsGenerationRef.current) return;
        const doc = pdfDocRef.current;
        const source = capturePdfLinkLocation();
        if (!doc || !source) return;
        const target = entry.saved_place ? { page: Number(entry.page), scrollRatio: clampScrollRatio(entry.scroll_ratio) } : await resolvePdfContentsLocation(doc, contents.find((item) => item.id === entry.id));
        if (!target || doc !== pdfDocRef.current || token !== contentsGenerationRef.current || pageRef.current !== source.page) return;
        if (!Number.isInteger(target.page) || target.page < 1 || target.page > doc.numPages) return;
        const delta = target.page - source.page;
        if (delta !== 0 && !limitAwareNav(delta, { scrollToTop: false })) return;
        pendingHighlightScrollRef.current = null;
        pendingExcerptJumpRef.current = "";
        pendingReadAnchorScrollRef.current = false;
        pendingPageTopScrollRef.current = false;
        pendingResumePageRef.current = target.page;
        pendingResumeScrollRef.current = target.scrollRatio ?? 0;
        pendingContentsFractionRef.current = target.pageFraction ?? null;
        suppressScrollPersistence(700);
        setLinkBackHistory((history) => pushPdfLinkHistory(history, source));
        if (delta === 0) setLinkBackScrollNonce((value) => value + 1);
      };
      return () => {
        delete window.incrementoPdfOpenContents;
        delete window.incrementoPdfContentsJump;
      };
    }, [capturePdfLinkLocation, contents, limitAwareNav, openContents, pageRef, pdfDocRef, suppressScrollPersistence]);
    const activatePdfLink = reactExports.useCallback((event, link) => {
      var _a;
      if (!clickableLinks || !((_a = event == null ? void 0 : event.nativeEvent) == null ? void 0 : _a.isTrusted) || !link) return;
      event.preventDefault();
      event.stopPropagation();
      if (link.kind === "internal") {
        const targetPage = Number(link.targetPage || 0);
        const delta = targetPage - pageRef.current;
        if (Number.isInteger(targetPage) && targetPage > 0 && delta !== 0) {
          const sourceLocation = capturePdfLinkLocation();
          if (limitAwareNav(delta, { scrollToTop: false }) && sourceLocation) {
            setLinkBackHistory((history) => pushPdfLinkHistory(history, sourceLocation));
          }
        }
        return;
      }
      if (link.kind === "external" && link.url && cardIdRef.current) {
        window.pycmd("incremento_pdf_open_link:" + JSON.stringify({
          cardId: cardIdRef.current,
          url: String(link.url)
        }));
      }
    }, [cardIdRef, capturePdfLinkLocation, clickableLinks, limitAwareNav, pageRef]);
    const jumpToHighlight = reactExports.useCallback((highlight, { closePanel = false } = {}) => {
      if (!(highlight == null ? void 0 : highlight.id)) return;
      const targetPage = Math.max(1, parseInt(highlight.page || 1, 10));
      const delta = targetPage - pageRef.current;
      pendingHighlightScrollRef.current = String(highlight.id);
      setActiveHighlightId(String(highlight.id));
      setHighlightJumpNonce((n) => n + 1);
      if (delta !== 0) {
        limitAwareNav(delta, { scrollToTop: false });
      }
      if (closePanel) closeHighlightPanel();
    }, [closeHighlightPanel, limitAwareNav, pageRef]);
    const moveHighlightCursor = (direction) => {
      const count = highlightsForPanel.length;
      if (!count) return;
      let next = currentHighlightIndex + direction;
      if (currentHighlightIndex < 0) {
        const first = highlightsForPanel.findIndex((hl) => Number(hl.page) >= page);
        next = (first < 0 ? count : first) - (direction < 0 ? 1 : 0);
      }
      const index = (next + count) % count;
      setConfirmDeleteId(null);
      setHighlightPanelOffset(index);
      jumpToHighlight(highlightsForPanel[index]);
    };
    const openPageJump = reactExports.useCallback(() => {
      if (totalPages <= 0) return;
      setPageJumpValue(String(pageRef.current || page || 1));
      setPageJumpEditing(true);
    }, [page, pageRef, totalPages]);
    const commitPageJump = reactExports.useCallback(() => {
      const target = parseInt(pageJumpValue, 10);
      setPageJumpEditing(false);
      if (!Number.isFinite(target)) return;
      const clamped = Math.max(1, Math.min(target, totalPages || target));
      const delta = clamped - pageRef.current;
      if (delta !== 0) {
        limitAwareNav(delta, { scrollToTop: false });
      }
    }, [limitAwareNav, pageJumpValue, pageRef, totalPages]);
    const cancelPageJump = reactExports.useCallback(() => {
      setPageJumpEditing(false);
      setPageJumpValue("");
    }, []);
    reactExports.useEffect(() => {
      if (!pageJumpEditing) return;
      const input = pageJumpInputRef.current;
      if (!input) return;
      input.focus();
      input.select();
    }, [pageJumpEditing]);
    const jumpToBookmark = reactExports.useCallback((bookmark) => {
      var _a;
      const targetPage = Number(((_a = bookmark == null ? void 0 : bookmark.location) == null ? void 0 : _a.page) || 0);
      if (!Number.isFinite(targetPage) || targetPage < 1) return;
      limitAwareNav(targetPage - pageRef.current, { scrollToTop: false });
    }, [limitAwareNav, pageRef]);
    const limitAwareMarkRead = reactExports.useCallback(() => {
      if (!canMarkReadAtPage(pageRef.current)) {
        return;
      }
      const nextReadPage = pageRef.current <= readPage ? 0 : pageRef.current;
      setReadAnchor(null);
      rawSetReadProgress(nextReadPage, null);
    }, [canMarkReadAtPage, pageRef, rawSetReadProgress, readPage]);
    const clearReadAnchor = reactExports.useCallback(() => {
      const currentPage = pageRef.current;
      if (!canMarkReadAtPage(currentPage)) {
        return;
      }
      setReadAnchor(null);
      rawSetReadProgress(currentPage, null);
    }, [canMarkReadAtPage, pageRef, rawSetReadProgress]);
    const limitAwareMarkReadAnchor = reactExports.useCallback((event = null) => {
      const currentPage = pageRef.current;
      if (!canMarkReadAtPage(currentPage)) {
        return;
      }
      if (event == null ? void 0 : event.shiftKey) {
        clearReadAnchor();
        return;
      }
      const anchor = buildReadAnchor();
      if (!anchor) {
        return;
      }
      setReadAnchor(anchor);
      rawSetReadProgress(currentPage, anchor);
    }, [buildReadAnchor, canMarkReadAtPage, clearReadAnchor, pageRef, rawSetReadProgress]);
    reactExports.useEffect(() => {
      const startWithHighlights = (cardId, filename, startPage, startZoom, startScrollRatio = 0, startReadPage = 0, startReadAnchor = null, startSearchQuery = "", startSearchHits = [], startActiveSearchHitIndex = -1, startJumpExcerpt = "", startJumpHighlightId = "", startScrollToReadAnchor = false, startLimitStatus = null, startAutoHighlightOnExtract = void 0, startScrollToTopOnPageChange = true, startBookmarks = null, startLocale = "en", startCustomLanguage = null, startAppearanceMode = "original", startShowHighlightDeleteButtons = true, startLinkPreviewZoom = DEFAULT_PDF_LINK_PREVIEW_ZOOM, startPageY = null, startControlsCollapsed = null, startDefaultHighlightColor = "yellow", startLinkPreviewSize = null, startPassage = null, startToolbar = void 0) => {
        var _a, _b, _c;
        setExcerptCue(null);
        setCoverage(null);
        setPassageUnavailable(false);
        setPageLinksDocument((current) => ({ cardId: Number(cardId), generation: current.generation + 1 }));
        contentsGenerationRef.current += 1;
        snapshotMode.setActive(false);
        snapStartRef.current = null;
        pendingContentsFractionRef.current = null;
        pendingDestinationPointRef.current = typeof startPageY === "number" && Number.isFinite(startPageY) && startPageY >= 0 && startPageY <= 1 ? startPageY : null;
        if (Number(cardIdRef.current || 0) !== Number(cardId || 0)) {
          setFindStartPage(null);
          setShowHighlightsPanel(false);
          setHighlightsScope("all");
          setHighlightsNotesOnly(false);
          setHighlightPanelOffset(0);
          setExpandedExcerpts(/* @__PURE__ */ new Set());
        }
        const nextLanguage = createReaderLanguage(startLocale, startCustomLanguage);
        setLanguage(nextLanguage);
        document.documentElement.lang = nextLanguage.locale;
        setAppearanceMode(normalizePdfAppearanceMode(startAppearanceMode));
        setPdfFocusState(window._incPdfFocusState);
        if (startToolbar !== void 0) setToolbar(startToolbar);
        setToolbarEdit(null);
        setControlsCollapsed(typeof startControlsCollapsed === "boolean" ? startControlsCollapsed : true);
        setCompactPanel(null);
        applyDefaultHighlightColor(startDefaultHighlightColor);
        setShowHighlightDeleteButtons(startShowHighlightDeleteButtons !== false);
        setLinkPreviewZoom(normalizePdfLinkPreviewZoom(startLinkPreviewZoom));
        setLinkPreviewSize(normalizePdfLinkPreviewSize(startLinkPreviewSize));
        setLinkBackHistory([]);
        const showHighlights = stageDocumentHighlights(window._incPdfHighlights, window._pdfNativeHighlightsVisible);
        resizeHighlightRef.current = null;
        highlightRangeCacheRef.current.clear();
        setResizingHighlightId(null);
        setHighlightColorPopover(null);
        window._pdfNativeHighlightsVisible = null;
        window._incPdfHighlights = null;
        setBookmarks(Array.isArray(startBookmarks) ? startBookmarks : window._incPdfBookmarks || []);
        window._incPdfBookmarks = null;
        setFindOpen(!!startSearchQuery);
        if (searchQueryRef.current !== (startSearchQuery || "")) suppressSearchSyncRef.current = true;
        searchQueryRef.current = startSearchQuery || "";
        setSearchQuery(startSearchQuery || "");
        setSearchPending(false);
        setSearchHits(Array.isArray(startSearchHits) ? startSearchHits : []);
        setActiveSearchHitIndex(Number.isInteger(startActiveSearchHitIndex) ? startActiveSearchHitIndex : -1);
        setReadAnchor(startReadAnchor && typeof startReadAnchor === "object" ? startReadAnchor : null);
        pendingExcerptJumpRef.current = (startPassage == null ? void 0 : startPassage.quote) || ((_a = startPassage == null ? void 0 : startPassage.rects) == null ? void 0 : _a.length) ? startPassage : String(startJumpExcerpt || "").trim();
        pendingHighlightScrollRef.current = String(startJumpHighlightId || "").trim();
        setActiveHighlightId(String(startJumpHighlightId || "").trim() || null);
        pendingReadAnchorScrollRef.current = !!startScrollToReadAnchor;
        pendingPageTopScrollRef.current = false;
        pendingResumeScrollRef.current = clampScrollRatio(startScrollRatio);
        pendingResumePageRef.current = Math.max(1, parseInt(startPage, 10) || 1);
        lastReadingPositionRef.current = null;
        restoredScrollYRef.current = null;
        suppressScrollPersistence(700);
        setLimitStatus(startLimitStatus || DEFAULT_LIMIT_STATUS);
        pendingHighlightSelectionRef.current = null;
        setLimitNotice(null);
        if (typeof startAutoHighlightOnExtract === "boolean") {
          applyAutoHighlightSetting(startAutoHighlightOnExtract);
        }
        applyScrollToTopOnPageChangeSetting(startScrollToTopOnPageChange);
        startViewer(cardId, filename, startPage, startZoom, startReadPage, showHighlights);
        const workspace = window._incWorkspaceActive;
        if ((workspace == null ? void 0 : workspace.card_id) === Number(cardId)) {
          window._incWorkspacePending = workspace;
          (_b = window.incrementoPdfRestoreWorkspace) == null ? void 0 : _b.call(window, workspace);
        } else {
          window._incWorkspaceActive = null;
          if (((_c = window._incWorkspacePending) == null ? void 0 : _c.card_id) !== Number(cardId)) window._incWorkspacePending = null;
        }
      };
      window.incrementoPickPdfHighlightColor = finishHighlightColorPicker;
      window.incrementoSetDefaultHighlightColor = applyDefaultHighlightColor;
      window.incrementoPdfStart = startWithHighlights;
      window.incrementoPdfRefresh = ({ cardId, highlights: items, nativeHighlightsVisible: nativeVisible } = {}) => {
        if (!Number.isSafeInteger(cardId) || cardId <= 0 || cardId !== cardIdRef.current || !window.pdfjsLib) return false;
        const visibleCanvas = (activeCvsRef.current === "a" ? canvasARef : canvasBRef).current;
        refreshViewer(stageDocumentHighlights(items, nativeVisible, Number(visibleCanvas == null ? void 0 : visibleCanvas.dataset.pdfCard) === cardId));
        return true;
      };
      window.incrementoSetPdfFocusState = setPdfFocusState;
      window.incrementoSetPdfLinkPreviewZoom = (value) => setLinkPreviewZoom(normalizePdfLinkPreviewZoom(value));
      window.incrementoPdfNav = limitAwareNav;
      window.incrementoRevealPdfExcerpt = (value) => {
        var _a;
        if ((value == null ? void 0 : value.cardId) !== cardIdRef.current || !Number.isInteger(value.page) || value.page < 1 || value.page > (((_a = pdfDocRef.current) == null ? void 0 : _a.numPages) || 0)) return false;
        const delta = value.page - pageRef.current;
        if (delta !== 0 && !limitAwareNav(delta, { scrollToTop: false })) return false;
        setExcerptCue(null);
        pendingExcerptJumpRef.current = value.passage || String(value.excerpt || "").slice(0, 2e3);
        pendingHighlightScrollRef.current = null;
        pendingReadAnchorScrollRef.current = false;
        pendingPageTopScrollRef.current = false;
        pendingResumeScrollRef.current = clampScrollRatio(value.scrollRatio);
        pendingResumePageRef.current = value.page;
        pendingContentsFractionRef.current = Number.isFinite(value.pageY) ? value.pageY : null;
        setHighlightJumpNonce((nonce) => nonce + 1);
        return true;
      };
      window.incrementoPdfZoom = adjustZoom;
      window.incrementoPdfMarkRead = limitAwareMarkRead;
      window.incrementoPdfOpenFind = openFind;
      window.incrementoSetAutoHighlightOnExtract = (value) => {
        applyAutoHighlightSetting(value);
      };
      window.incrementoSetScrollToTopOnPageChange = (value) => {
        applyScrollToTopOnPageChangeSetting(value);
      };
      window.incrementoSetPdfAppearanceMode = (mode) => {
        setAppearanceMode(normalizePdfAppearanceMode(mode));
      };
      window.incrementoSetPdfHighlightDeleteButtons = (value) => {
        setShowHighlightDeleteButtons(value !== false);
      };
      window.incrementoReceivePageCards = (data) => {
        if (data.page === pageRef.current) {
          setPageCards(data.cards || []);
        }
      };
      window.incrementoReceivePdfReadProgress = (data) => {
        setReadAnchor(data.anchor || null);
        rawSetReadProgress(data.page || 0, data.anchor || null, false);
      };
      window.incrementoReceivePdfHighlights = (items) => {
        setHighlights(Array.isArray(items) ? items.slice().sort(compareHighlights) : []);
      };
      window.incrementoReceivePdfLimitStatus = (status) => {
        setLimitStatus(status || DEFAULT_LIMIT_STATUS);
      };
      window.incrementoReceivePdfBookmarks = (items) => {
        setBookmarks(Array.isArray(items) ? items : []);
      };
      window.incrementoUpdatePdfHighlightNote = (id, note, noteHtml) => {
        updateHighlightNote(String(id || ""), String(note || ""), String(noteHtml || ""));
      };
      window.incrementoReceivePdfSearchState = (state) => {
        const payload = state && typeof state === "object" ? state : {};
        const query = String(payload.query || "");
        if (query !== searchQueryRef.current) {
          if (!payload.replaceQuery) return;
          suppressSearchSyncRef.current = true;
          searchQueryRef.current = query;
          setSearchQuery(query);
        }
        const hits = Array.isArray(payload.hits) ? payload.hits : [];
        const hit = hits[payload.activeIndex];
        if (payload.jump && hit) {
          const startPage = pageRef.current;
          setFindStartPage((current) => capturePdfFindStartPage(current, startPage));
          const delta = hit.page - startPage;
          if (delta) limitAwareNav(delta, { scrollToTop: true, search: true });
        }
        setSearchPending(payload.pending === true);
        setSearchHits(hits);
        setActiveSearchHitIndex(Number.isInteger(payload.activeIndex) ? payload.activeIndex : -1);
        if (query) setFindOpen(true);
      };
      const pending = window._incPdfPending;
      if (pending) {
        window._incPdfPending = null;
        startWithHighlights(
          pending.cardId,
          pending.filename,
          pending.page,
          pending.zoom,
          pending.scrollRatio || 0,
          pending.readPage || 0,
          pending.readAnchor || null,
          pending.searchQuery || "",
          pending.searchHits || [],
          pending.activeSearchHitIndex ?? -1,
          pending.jumpExcerpt || "",
          pending.jumpHighlightId || "",
          pending.scrollToReadAnchor || false,
          pending.limitStatus || DEFAULT_LIMIT_STATUS,
          pending.autoHighlightOnExtract,
          pending.scrollToTopOnPageChange,
          pending.bookmarks || [],
          pending.locale || "en",
          pending.customLanguage || null,
          pending.appearanceMode || "original",
          pending.showHighlightDeleteButtons,
          pending.linkPreviewZoom,
          pending.pageY,
          pending.controlsCollapsed,
          pending.defaultHighlightColor,
          pending.linkPreviewSize,
          pending.jumpPassage,
          pending.toolbar
        );
      }
      return () => {
        delete window.incrementoPickPdfHighlightColor;
        delete window.incrementoSetDefaultHighlightColor;
        delete window.incrementoPdfStart;
        delete window.incrementoPdfRefresh;
        delete window.incrementoSetPdfFocusState;
        delete window.incrementoSetPdfLinkPreviewZoom;
        delete window.incrementoPdfNav;
        delete window.incrementoRevealPdfExcerpt;
        delete window.incrementoPdfZoom;
        delete window.incrementoPdfMarkRead;
        delete window.incrementoPdfOpenFind;
        delete window.incrementoSetAutoHighlightOnExtract;
        delete window.incrementoSetScrollToTopOnPageChange;
        delete window.incrementoSetPdfAppearanceMode;
        delete window.incrementoSetPdfHighlightDeleteButtons;
        delete window.incrementoReceivePageCards;
        delete window.incrementoReceivePdfHighlights;
        delete window.incrementoReceivePdfReadProgress;
        delete window.incrementoReceivePdfLimitStatus;
        delete window.incrementoReceivePdfBookmarks;
        delete window.incrementoUpdatePdfHighlightNote;
        delete window.incrementoReceivePdfSearchState;
      };
    }, [
      startViewer,
      refreshViewer,
      stageDocumentHighlights,
      setHighlights,
      cardIdRef,
      activeCvsRef,
      canvasARef,
      canvasBRef,
      finishHighlightColorPicker,
      applyDefaultHighlightColor,
      limitAwareNav,
      adjustZoom,
      limitAwareMarkRead,
      pageRef,
      updateHighlightNote,
      applyAutoHighlightSetting,
      applyScrollToTopOnPageChangeSetting,
      openFind,
      suppressScrollPersistence,
      snapshotMode
    ]);
    reactExports.useEffect(() => {
      var _a;
      window.incrementoPdfWorkspaceState = () => {
        const metrics = getPdfViewportMetrics(containerRef.current);
        return {
          card_id: Number(cardIdRef.current || 0),
          page: pageRef.current,
          zoom,
          scroll: metrics && metrics.maxOffset > 0 ? clampScrollRatio((window.scrollY - metrics.pageTop) / metrics.maxOffset) : 0,
          controls: {
            collapsed: savedCollapsed,
            groups: { ...controlVisibility },
            links: clickableLinks,
            appearance: appearanceMode
          }
        };
      };
      window.incrementoPdfRestoreWorkspace = (state) => {
        if (!state || state.card_id !== Number(cardIdRef.current || 0)) return;
        const controls = state.controls || {};
        if (typeof controls.collapsed === "boolean") setControlsCollapsed(controls.collapsed);
        if (typeof controls.links === "boolean") setClickableLinks(controls.links);
        if (["original", "dark", "night"].includes(controls.appearance)) setAppearanceMode(controls.appearance);
        const groups = controls.groups || {};
        setControlVisibility((current) => Object.fromEntries(Object.keys(current).map((key) => [key, typeof groups[key] === "boolean" ? groups[key] : current[key]])));
        setCompactPanel(null);
        window._incWorkspaceActive = state;
        window._incWorkspacePending = null;
      };
      if (window._incWorkspacePending) window.incrementoPdfRestoreWorkspace(window._incWorkspacePending);
      else if (((_a = window._incWorkspaceActive) == null ? void 0 : _a.card_id) === Number(cardIdRef.current || 0)) {
        window._incWorkspaceActive = window.incrementoPdfWorkspaceState();
      }
      return () => {
        delete window.incrementoPdfWorkspaceState;
        delete window.incrementoPdfRestoreWorkspace;
      };
    }, [
      appearanceMode,
      cardIdRef,
      clickableLinks,
      containerRef,
      savedCollapsed,
      controlVisibility,
      pageLinksDocument.generation,
      pageRef,
      zoom
    ]);
    reactExports.useEffect(() => {
      if (!pdfDocRef.current || !cardIdRef.current) return;
      setPageCards([]);
      window.pycmd("incremento_get_page_cards:" + cardIdRef.current + ":" + page);
    }, [page, pdfDocRef, cardIdRef]);
    reactExports.useEffect(() => {
      const idxFromShortcut = (e) => {
        const byCode = {
          Digit1: 0,
          Digit2: 1,
          Digit3: 2,
          Digit4: 3
        };
        if (Object.prototype.hasOwnProperty.call(byCode, e.code)) {
          return byCode[e.code];
        }
        const n = parseInt(e.key, 10);
        if (Number.isNaN(n) || n < 1 || n > 4) return null;
        return n - 1;
      };
      const handler = (e) => {
        var _a, _b;
        if (window._incrementoNativeReaderShortcuts || ((_b = (_a = e.target) == null ? void 0 : _a.closest) == null ? void 0 : _b.call(_a, "dialog"))) return;
        if (!e.shiftKey && (e.altKey || e.ctrlKey || e.metaKey) && e.code === "KeyH") {
          if (!highlightSelectedText()) return;
          e.preventDefault();
          e.stopPropagation();
          return;
        }
        if (!(e.metaKey || e.ctrlKey)) return;
        const idx = idxFromShortcut(e);
        if (idx === null) return;
        e.preventDefault();
        e.stopPropagation();
        performExtraction(idx);
      };
      const highlightSelectedText = () => {
        var _a, _b, _c;
        const sel = window.getSelection();
        const tl = textLayerRef.current;
        if (((_c = (_b = (_a = window.document) == null ? void 0 : _a.activeElement) == null ? void 0 : _b.closest) == null ? void 0 : _c.call(_b, "dialog")) || !sel || sel.isCollapsed || !sel.rangeCount || !(tl == null ? void 0 : tl.contains(sel.getRangeAt(0).commonAncestorContainer))) return false;
        makeHighlight(sel);
        sel.removeAllRanges();
        return true;
      };
      const performExtraction = (idx) => {
        var _a, _b, _c;
        if ((_c = (_b = (_a = window.document) == null ? void 0 : _a.activeElement) == null ? void 0 : _b.closest) == null ? void 0 : _c.call(_b, "dialog")) return false;
        const selObj = window.getSelection();
        const tl = textLayerRef.current;
        if (!tl || !selObj || !selObj.rangeCount || !isSelectionInside(selObj, tl)) return false;
        const formatted = selectionFormatted(selObj, tl);
        if (!formatted.text) return false;
        if (autoHighlightRef.current) makeHighlight(selObj);
        window.pycmd("incremento_fill_field:" + JSON.stringify({ idx, ...formatted }));
        return true;
      };
      window.incrementoHandleExtractShortcut = (idx) => {
        const n = Number(idx);
        if (!Number.isInteger(n) || n < 0 || n > 3) return false;
        return performExtraction(n);
      };
      window.incrementoHighlightPdfSelection = highlightSelectedText;
      window.addEventListener("keydown", handler, true);
      return () => {
        window.removeEventListener("keydown", handler, true);
        delete window.incrementoHandleExtractShortcut;
        delete window.incrementoHighlightPdfSelection;
      };
    }, [textLayerRef, makeHighlight]);
    reactExports.useEffect(() => {
      const onCopy = (e) => {
        var _a;
        const tl = textLayerRef.current;
        const sel = window.getSelection();
        if (!tl || !sel || !sel.rangeCount || !isSelectionInside(sel, tl)) return;
        const cleaned = selectionCleaned(sel, tl);
        if (!cleaned) return;
        (_a = e.clipboardData) == null ? void 0 : _a.setData("text/plain", cleaned);
        e.preventDefault();
      };
      document.addEventListener("copy", onCopy);
      return () => document.removeEventListener("copy", onCopy);
    }, [textLayerRef]);
    const highlightsButton = /* @__PURE__ */ jsxRuntimeExports.jsxs(
      "button",
      {
        type: "button",
        ref: highlightOpener,
        "aria-expanded": showHighlightsPanel,
        title: tr("reader_show_highlights"),
        onClick: () => {
          if (!showHighlightsPanel && currentHighlightIndex >= 0) setHighlightPanelOffset(currentHighlightIndex);
          setShowHighlightsPanel((open) => !open);
        },
        children: [
          !controlsCollapsed && "📑 ",
          tr("reader_highlights_count", { count: highlights.length })
        ]
      }
    );
    const bookActions = !readingOnly && (queueNext == null ? void 0 : queueNext.cardId) === pageLinksDocument.cardId ? queueNext : null;
    const planAction = bookActions == null ? void 0 : bookActions.plan;
    const toolbarTools = {
      contents: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsx(
        "button",
        {
          type: "button",
          disabled: !contentsReady,
          onClick: openContents,
          title: buttonHint("contents", tr("reader_contents_hint")),
          "aria-haspopup": "dialog",
          children: tr("reader_contents")
        }
      ) }),
      search: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", onClick: openFind, title: buttonHint("search"), children: tr("reader_search") }) }),
      page: /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
        /* @__PURE__ */ jsxRuntimeExports.jsxs(
          "button",
          {
            "aria-label": tr("reader_previous_pdf_page"),
            title: buttonHint("previous"),
            onClick: () => limitAwareNav(-1),
            children: [
              "← ",
              tr("reader_prev_short")
            ]
          }
        ),
        pageJumpEditing ? /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { style: { minWidth: 170, display: "inline-flex", alignItems: "center", justifyContent: "center", gap: 6, fontSize: 15, fontWeight: 700 }, children: [
          /* @__PURE__ */ jsxRuntimeExports.jsx("span", { children: tr("reader_pdf_page") }),
          /* @__PURE__ */ jsxRuntimeExports.jsx(
            "input",
            {
              ref: pageJumpInputRef,
              "aria-label": tr("reader_pdf_page_number"),
              type: "number",
              min: "1",
              max: totalPages || void 0,
              value: pageJumpValue,
              onChange: (event) => setPageJumpValue(event.target.value),
              onBlur: commitPageJump,
              onKeyDown: (event) => {
                if (event.key === "Enter") {
                  event.preventDefault();
                  commitPageJump();
                } else if (event.key === "Escape") {
                  event.preventDefault();
                  cancelPageJump();
                }
              },
              style: {
                width: 64,
                height: 30,
                boxSizing: "border-box",
                textAlign: "center",
                fontSize: 15,
                fontWeight: 700,
                color: "#f4f4f5",
                background: "rgba(255,255,255,0.08)",
                border: "1px solid rgba(180,180,180,0.46)",
                borderRadius: 8,
                outline: "none"
              }
            }
          ),
          /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { children: [
            "/ ",
            totalPages
          ] })
        ] }) : /* @__PURE__ */ jsxRuntimeExports.jsx(
          "button",
          {
            type: "button",
            disabled: !totalPages,
            onClick: openPageJump,
            title: totalPages > 0 ? pageLocationTitle : void 0,
            style: {
              minWidth: 170,
              height: 32,
              padding: "0 8px",
              textAlign: "center",
              fontSize: 15,
              fontWeight: 700,
              color: "inherit",
              background: "transparent",
              border: "1px solid transparent",
              borderRadius: 8,
              cursor: totalPages > 0 ? "pointer" : "default"
            },
            children: pageLocationText
          }
        ),
        /* @__PURE__ */ jsxRuntimeExports.jsxs(
          "button",
          {
            "aria-label": tr("reader_next_pdf_page"),
            title: buttonHint("next"),
            onClick: () => limitAwareNav(1),
            children: [
              tr("reader_next_short"),
              " →"
            ]
          }
        )
      ] }),
      zoom: /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
        /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-label": tr("reader_zoom_out"), title: buttonHint("zoom_out"), onClick: () => adjustZoom(-1), children: "−" }),
        zoomInput,
        /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-label": tr("reader_zoom_in"), title: buttonHint("zoom_in"), onClick: () => adjustZoom(1), children: "+" })
      ] }),
      fit_width: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsx(
        "button",
        {
          type: "button",
          "aria-label": tr("reader_fit_width"),
          title: tr("reader_fit_width_hint"),
          disabled: !totalPages,
          onClick: fitWidth,
          children: tr("reader_fit_width")
        }
      ) }),
      pdf_appearance: /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
        /* @__PURE__ */ jsxRuntimeExports.jsx("label", { htmlFor: "pdf-appearance-mode", style: TOOLBAR_LABEL_STYLE, children: tr("reader_pdf_appearance") }),
        /* @__PURE__ */ jsxRuntimeExports.jsx(
          "select",
          {
            id: "pdf-appearance-mode",
            "aria-label": tr("reader_pdf_appearance"),
            title: tr("reader_pdf_appearance_hint"),
            value: appearanceMode,
            onChange: (event) => applyAppearanceMode(event.target.value),
            style: {
              ...PDF_APPEARANCE_SELECT_STYLE,
              height: 32,
              minWidth: 104
            },
            children: PDF_APPEARANCE_MODES.map((mode) => /* @__PURE__ */ jsxRuntimeExports.jsx("option", { value: mode, style: PDF_APPEARANCE_OPTION_STYLE, children: tr(`reader_pdf_appearance_${mode}`) }, mode))
          }
        )
      ] }),
      read_to_here: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsxs(
        "button",
        {
          title: buttonHint("mark_read", readPage > 0 ? tr("reader_read_to_page", { page: readPage }) : tr("reader_mark_read_to_here")),
          style: {
            background: readPage > 0 && page <= readPage ? "rgba(34,197,94,0.3)" : "transparent",
            border: "1px solid rgba(34,197,94,0.6)",
            borderRadius: 8,
            color: readPage > 0 && page <= readPage ? "#9ce7b7" : "inherit",
            cursor: "pointer",
            padding: "4px 10px",
            fontSize: 12,
            fontWeight: readPage > 0 && page <= readPage ? "bold" : "normal"
          },
          onClick: limitAwareMarkRead,
          children: [
            "✓ ",
            tr("reader_read_to_here")
          ]
        }
      ) }),
      exact_read_marker: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsx(
        "button",
        {
          title: showReadMarker ? tr("reader_move_exact_marker") : tr("reader_place_exact_marker"),
          "aria-label": tr("reader_set_exact_marker"),
          style: {
            display: "inline-flex",
            alignItems: "center",
            justifyContent: "center",
            minWidth: 34,
            minHeight: 30,
            padding: "4px 10px",
            fontSize: 12,
            fontWeight: 400,
            borderRadius: 8,
            cursor: "pointer",
            background: showReadMarker ? "rgba(14,165,233,0.22)" : "rgba(255,255,255,0.03)",
            color: showReadMarker ? "rgb(125,211,252)" : "inherit",
            border: showReadMarker ? "1px solid rgba(14,165,233,0.75)" : "1px solid rgba(180,180,180,0.32)",
            boxShadow: showReadMarker ? "0 0 0 1px rgba(14,165,233,0.12) inset" : "none"
          },
          onClick: limitAwareMarkReadAnchor,
          children: tr("reader_exact_read_marker")
        }
      ) }),
      links_back: /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
        /* @__PURE__ */ jsxRuntimeExports.jsx(
          "button",
          {
            type: "button",
            "aria-pressed": clickableLinks,
            title: clickableLinks ? tr("reader_links_disable") : tr("reader_links_enable"),
            onClick: () => setClickableLinks((value) => !value),
            style: {
              background: clickableLinks ? "rgba(59,130,246,0.22)" : "rgba(255,255,255,0.03)",
              border: clickableLinks ? "1px solid rgba(96,165,250,0.78)" : "1px solid rgba(180,180,180,0.32)",
              borderRadius: 8,
              color: clickableLinks ? "rgb(147,197,253)" : "inherit",
              cursor: "pointer",
              padding: "4px 10px",
              fontSize: 12,
              fontWeight: clickableLinks ? 700 : 400
            },
            children: tr("reader_links_state", { state: clickableLinks ? tr("reader_on") : tr("reader_off") })
          }
        ),
        /* @__PURE__ */ jsxRuntimeExports.jsxs(
          "button",
          {
            type: "button",
            disabled: linkBackHistory.length === 0 && !documentBackAvailable,
            onClick: jumpBackFromPdfLink,
            title: linkBackHistory.length > 0 ? tr("reader_jump_back_page", { page: linkBackHistory.at(-1).page }) : tr("reader_jump_back_hint"),
            style: {
              background: "rgba(255,255,255,0.03)",
              border: "1px solid rgba(180,180,180,0.32)",
              borderRadius: 8,
              color: "inherit",
              cursor: linkBackHistory.length > 0 || documentBackAvailable ? "pointer" : "default",
              opacity: linkBackHistory.length > 0 || documentBackAvailable ? 1 : 0.48,
              padding: "4px 10px",
              fontSize: 12
            },
            children: [
              "↩ ",
              tr("reader_jump_back")
            ]
          }
        )
      ] }),
      page_links: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsx(PdfPageLinks, { linksState: pageLinksState, tr }) }),
      read_progress: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsxs(
        "span",
        {
          title: totalPages > 0 ? tr("reader_read_progress_pages", { read: readPage, total: totalPages }) : tr("reader_read_progress"),
          style: {
            display: "inline-flex",
            alignItems: "center",
            gap: 8,
            padding: "6px 8px",
            borderRadius: 10,
            background: "rgba(20,20,20,0.45)",
            border: "1px solid rgba(120,120,120,0.35)"
          },
          children: [
            /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { style: { minWidth: 36, textAlign: "right", fontWeight: "bold", fontSize: 12 }, children: [
              progressPct,
              "%"
            ] }),
            /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: { display: "inline-flex", alignItems: "center", gap: 3 }, children: Array.from({ length: progressSegments }).map((_, idx) => /* @__PURE__ */ jsxRuntimeExports.jsx(
              "span",
              {
                style: {
                  width: 14,
                  height: 20,
                  borderRadius: 4,
                  background: idx < filledSegments ? "rgba(14,165,233,0.85)" : "rgba(80,80,80,0.28)",
                  border: idx < filledSegments ? "1px solid rgba(14,165,233,0.95)" : "1px solid rgba(130,130,130,0.55)",
                  boxSizing: "border-box"
                }
              },
              idx
            )) })
          ]
        }
      ) }),
      annotation_style: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsxs("label", { style: { display: "inline-flex", alignItems: "center", gap: 6 }, children: [
        tr("reader_annotation_style"),
        /* @__PURE__ */ jsxRuntimeExports.jsx(
          "select",
          {
            "aria-label": tr("reader_annotation_style"),
            value: markStyle,
            title: tr("reader_annotation_style_help"),
            onChange: (event) => {
              markStyleRef.current = event.target.value;
              setMarkStyle(event.target.value);
            },
            children: ANNOTATION_STYLES.map((style) => /* @__PURE__ */ jsxRuntimeExports.jsx("option", { value: style, children: tr(`reader_style_${style}`) }, style))
          }
        )
      ] }) }),
      mark_selection: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsx(
        "button",
        {
          type: "button",
          onMouseDown: (event) => event.preventDefault(),
          title: buttonHint("highlight", tr("reader_annotation_style_help")),
          onClick: () => makeHighlight(window.getSelection(), hlColorRef.current),
          children: tr("reader_mark_selection")
        }
      ) }),
      default_annotation_color: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsxs(
        "button",
        {
          "aria-label": tr("reader_default_annotation_color"),
          title: tr("reader_default_annotation_color_help"),
          onMouseDown: (e) => e.preventDefault(),
          onClick: () => openHighlightColorPicker(null, true),
          style: {
            background: "transparent",
            border: "1px solid rgba(138,138,138,0.4)",
            color: "#ddd",
            borderRadius: 6,
            padding: "5px 8px",
            cursor: "pointer"
          },
          children: [
            /* @__PURE__ */ jsxRuntimeExports.jsx("span", { "aria-hidden": "true", style: {
              display: "inline-block",
              width: 12,
              height: 12,
              background: highlightSolidColor(defaultHighlightColor),
              borderRadius: 3,
              marginRight: 6
            } }),
            tr("reader_default_annotation_color")
          ]
        }
      ) }),
      palette: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: { display: "inline-flex", alignItems: "center", gap: 8, padding: "2px 4px" }, children: Object.keys(HL_COLORS).map((c) => /* @__PURE__ */ jsxRuntimeExports.jsx(
        "button",
        {
          "aria-label": tr("reader_use_highlight_color", { color: tr(`reader_color_${c}`) }),
          "aria-pressed": hlColor === c,
          title: tr("reader_highlight_color", { color: tr(`reader_color_${c}`) }),
          onMouseDown: (e) => {
            e.preventDefault();
          },
          onClick: () => pickHighlightColor(c, true),
          style: {
            background: HL_SOLID[c],
            border: hlColor === c ? "2px solid white" : "2px solid transparent",
            width: 22,
            height: 22,
            minHeight: 22,
            borderRadius: 6,
            padding: 0,
            cursor: "pointer",
            boxShadow: hlColor === c ? "0 0 0 2px rgba(255,255,255,0.12)" : "none"
          }
        },
        c
      )) }) }),
      more_colors: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsxs(
        "button",
        {
          title: `${tr("reader_choose_annotation_color")} (${highlightSolidColor(hlColor)})`,
          onMouseDown: (e) => e.preventDefault(),
          onClick: () => openHighlightColorPicker(),
          style: {
            background: "transparent",
            border: "1px solid rgba(138,138,138,0.4)",
            color: "#ddd",
            borderRadius: 6,
            padding: "5px 8px",
            cursor: "pointer"
          },
          children: [
            /* @__PURE__ */ jsxRuntimeExports.jsx("span", { "aria-hidden": "true", style: {
              display: "inline-block",
              width: 12,
              height: 12,
              background: highlightSolidColor(hlColor),
              borderRadius: 3,
              marginRight: 6
            } }),
            tr("reader_more_colors")
          ]
        }
      ) }),
      highlight_when_extracting: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsxs("label", { style: {
        fontSize: 12,
        cursor: "pointer",
        display: "flex",
        alignItems: "center",
        gap: 6,
        padding: "6px 10px",
        borderRadius: 999,
        background: "rgba(255,255,255,0.04)",
        border: "1px solid rgba(255,255,255,0.08)"
      }, children: [
        /* @__PURE__ */ jsxRuntimeExports.jsx(
          "input",
          {
            type: "checkbox",
            checked: autoHighlight,
            onChange: (e) => applyAutoHighlightSetting(e.target.checked)
          }
        ),
        tr("reader_highlight_when_extracting")
      ] }) }),
      extract: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: !controlsCollapsed && /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", title: buttonHint("extract"), onMouseDown: (event) => event.preventDefault(), onClick: () => {
        var _a;
        return (_a = window.incrementoHandleExtractShortcut) == null ? void 0 : _a.call(window, 0);
      }, children: tr("reader_extract") }) }),
      snapshot: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsx(PdfSnapshotButton, { mode: snapshotMode, tr, onToggle: () => {
        paintPdfSnapshotPreview(snapPreviewRef.current, null);
        snapStartRef.current = null;
      } }) }),
      show_highlights: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: !controlsCollapsed && highlightsButton }),
      bookmark: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: !controlsCollapsed && /* @__PURE__ */ jsxRuntimeExports.jsxs(
        "button",
        {
          title: buttonHint("bookmark", tr("reader_bookmark_current")),
          onClick: addBookmark,
          children: [
            "★ ",
            tr("reader_bookmark")
          ]
        }
      ) }),
      show_bookmarks: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsx(
        "button",
        {
          title: tr("reader_show_bookmarks"),
          style: {
            background: showBookmarksPanel ? "rgba(250,204,21,0.18)" : "transparent",
            border: showBookmarksPanel ? "1px solid rgba(250,204,21,0.55)" : "1px solid #555",
            borderRadius: 8,
            color: showBookmarksPanel ? "rgb(234,179,8)" : "inherit",
            cursor: "pointer",
            padding: "4px 10px",
            fontSize: 12,
            fontWeight: showBookmarksPanel ? "bold" : "normal"
          },
          onClick: () => {
            refreshBookmarks();
            setShowBookmarksPanel((o) => !o);
          },
          children: tr("reader_bookmarks_count", { count: bookmarks.length })
        }
      ) }),
      review_due: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsxs("button", { onClick: () => window.pycmd(`incremento_pdf_due_review:${cardIdRef.current}:${pageRef.current}`), children: [
        "🧠 ",
        tr("reader_review_due")
      ] }) }),
      review_all: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: !controlsCollapsed && /* @__PURE__ */ jsxRuntimeExports.jsxs(
        "button",
        {
          title: buttonHint("review_all", tr("reader_review_all_tooltip")),
          onClick: () => window.pycmd(`incremento_pdf_review_all:${cardIdRef.current}:${pageRef.current}`),
          children: [
            "▶ ",
            tr("reader_review_all")
          ]
        }
      ) }),
      reading_limit: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsxs("button", { onClick: () => window.pycmd(`incremento_pdf_limit_settings:${cardIdRef.current}`), children: [
        "📖 ",
        tr("reader_reading_limit")
      ] }) }),
      regenerate_cover: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsx("button", { onClick: () => window.pycmd(`incremento_pdf_regenerate_cover:${cardIdRef.current}`), children: tr("reader_regenerate_cover") }) }),
      open_all_in_browser: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsx(
        "button",
        {
          title: tr("reader_open_all_cards"),
          onClick: () => window.pycmd("incremento_open_all_pdf_cards:" + cardIdRef.current),
          children: tr("reader_open_all_in_browser")
        }
      ) }),
      page_cards: /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
        pageCards.length === 0 && (toolbarEdit || (toolbar == null ? void 0 : toolbar.active)) && /* @__PURE__ */ jsxRuntimeExports.jsx("button", { disabled: true, children: tr("reader_page_cards_count", { count: 0 }) }),
        pageCards.length > 0 && /* @__PURE__ */ jsxRuntimeExports.jsxs(
          "button",
          {
            title: plural("reader_page_cards_tooltip", pageCards.length),
            onClick: () => window.pycmd("incremento_open_page_cards:" + JSON.stringify(
              pageCards.map((card) => Number(card.note_id || 0)).filter((noteId) => Number.isInteger(noteId) && noteId > 0)
            )),
            style: {
              background: "rgba(74,144,217,0.12)",
              border: "1px solid rgba(74,144,217,0.6)",
              borderRadius: 8,
              color: "rgb(74,144,217)",
              cursor: "pointer",
              padding: "4px 10px",
              fontSize: 12,
              fontWeight: "bold"
            },
            children: [
              "📄 ",
              tr("reader_page_cards_count", { count: pageCards.length })
            ]
          }
        )
      ] }),
      add_card: /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsxs("button", { onClick: () => window.pycmd("incremento_open_add_card"), children: [
        "+ ",
        tr("reader_add_card")
      ] }) }),
      finished_reading: !planAction && /* @__PURE__ */ jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: /* @__PURE__ */ jsxRuntimeExports.jsxs(
        "button",
        {
          title: tr("reader_finished_tooltip"),
          style: {
            background: "transparent",
            border: "1px solid rgba(220,50,50,0.45)",
            borderRadius: 8,
            color: "rgba(220,70,70,0.9)",
            cursor: "pointer",
            padding: "4px 10px",
            fontSize: 12
          },
          onClick: () => {
            if (window.confirm(tr("reader_finished_confirm"))) {
              window.pycmd("incremento_pdf_finished:" + cardIdRef.current);
            }
          },
          children: [
            "✓ ",
            tr("reader_finished_reading")
          ]
        }
      ) })
    };
    const allowCustom = !readingOnly && hasPdfCard;
    const layout = (toolbarEdit == null ? void 0 : toolbarEdit.layout) ?? toolbar;
    const personal = allowCustom && !controlsCollapsed && (layout == null ? void 0 : layout.active);
    const shown = (toolbarEdit == null ? void 0 : toolbarEdit.visible) ?? controlVisibility;
    const editButton = /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", onClick: () => {
      const initial = toolbar ?? { items: Object.keys(toolbarTools), breaks: ["read_to_here", "annotation_style", "review_due"] };
      setToolbarEdit({ layout: { ...initial, active: allowCustom }, selected: initial.items[0], visible: controlVisibility });
      if (controlsRef.current) controlsRef.current.scrollTop = 0;
    }, title: tr("reader_customize_controls"), style: { padding: "3px 9px" }, children: tr("reader_edit_toolbar") });
    function saveToolbar() {
      setControlVisibility(shown);
      if (allowCustom) {
        setToolbar(layout);
        window.pycmd("incremento_pdf_controls:" + JSON.stringify({ cardId: Number(cardIdRef.current), toolbar: layout }));
      }
      setToolbarEdit(null);
      if (savedCollapsed) applyControlsCollapsed(false);
    }
    return /* @__PURE__ */ jsxRuntimeExports.jsxs(
      "div",
      {
        className: readingOnly ? "incremento-pdf-reading-only" : void 0,
        onPointerDown: hideHighlightNote,
        style: {
          width: "100%",
          minHeight: "100vh",
          minWidth: minViewerWidth > 0 ? `${minViewerWidth}px` : void 0,
          paddingBottom: `${visibleControlsHeight}px`,
          background: pageAppearance.background
        },
        children: [
          /* @__PURE__ */ jsxRuntimeExports.jsx("style", { children: `
        #pdf-controls { container-type: inline-size; max-height: min(50vh, 360px); overflow-y: auto; }
        #pdf-controls div, #pdf-controls span { min-width: 0; flex-wrap: wrap; }
        #pdf-controls button, #pdf-controls select { max-width: 100%; min-height: 28px; }
        #pdf-controls .reader-control-row { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; padding: 4px 0; }
        #pdf-controls .reader-control-cluster { display: inline-flex; align-items: center; gap: 5px; flex-wrap: wrap; }
        #pdf-controls .reader-zoom { margin-left: auto; }
        #pdf-controls .reader-primary-actions { border-bottom: 1px solid #454545; padding-bottom: 8px; }
        #pdf-controls .reader-mark-read { background: #17452e; border: 1px solid #328059; color: #9ce7b7; }
        #pdf-controls .reader-status-row { justify-content: space-between; font-size: 12px; color: #c8c8cf; }
        #pdf-controls .reader-essential-controls button:not(.reader-mark-read),
        #pdf-controls .reader-personal button:not([aria-pressed]),
        #pdf-controls .reader-expanded-group button:not([aria-pressed]) {
          background: #333338; border: 1px solid #62626a; border-radius: 6px; padding: 3px 8px;
        }
        #pdf-controls .reader-personal { padding: 8px 0; }
        #pdf-controls .reader-personal button { font-size: 12px; }
        #pdf-controls button:disabled { opacity: .48; }
        #pdf-controls button:focus-visible { outline: 2px solid #86caff; outline-offset: 1px; }
        #pdf-controls .reader-personal .reader-control-cluster > .reader-control-cluster button:enabled:hover,
        #pdf-controls .reader-essential-controls button:enabled:hover,
        #pdf-controls .reader-expanded-group button:enabled:hover { background-color: #474750; border-color: #92929c; }
        #pdf-controls .reader-essential-controls button[aria-expanded=true],
        #pdf-controls .reader-expanded-group button[aria-expanded=true],
        #pdf-controls .reader-status-row button[aria-pressed=true] { background: #20394f; border-color: #487da5; color: #bde2ff; }
        #pdf-controls .reader-essential-controls button.reader-quick-mark {
          background: #343438; border-color: #515157; font-weight: 600;
        }
        #pdf-controls .reader-quick-mark span { display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 6px; vertical-align: middle; }
        #pdf-controls .reader-status-row button { font-size: 12px; }

        #pdf-controls .reader-progress { display: flex; flex-direction: column; gap: 4px; min-width: 140px; color: #c8c8cf; }
        #pdf-controls .reader-progress-track { display: block; height: 4px; width: 100%; background: #444; border-radius: 3px; }
        #pdf-controls .reader-progress-track > span { display: block; height: 100%; background: #6bc694; border-radius: 3px; }
        #pdf-controls .reader-options { padding: 10px 0; }
        #pdf-controls .reader-expanded-rows { display: flex; flex-direction: column; gap: 6px; }
        #pdf-controls .reader-expanded-heading { color: #c7c7cd; font-size: 11px; font-weight: 600; line-height: 14px; }
        #pdf-controls .reader-expanded-group button, #pdf-controls .reader-expanded-group select { box-sizing: border-box; min-height: 28px; }
        #pdf-controls .reader-expanded-group button { height: 30px; font-size: 12px; }
        #pdf-controls .reader-expanded-body { display: flex; align-items: center; flex-wrap: wrap; gap: 8px 14px; }
        @container (max-width: 1050px) {
          #pdf-controls .reader-expanded-group { grid-template-columns: minmax(0, 1fr) !important; gap: 8px !important; }
        }
        #pdf-controls .reader-expanded-group button[aria-pressed='true'] { border-color: #70a9dc; }


        .incremento-pdf-reading-only #pdf-controls div,
        .incremento-pdf-reading-only #pdf-controls span { min-width: 0; flex-wrap: wrap; }
        #pdf-controls button:focus-visible,
        #pdf-controls input:focus-visible,
        #pdf-controls select:focus-visible,
        #pdf-controls [tabindex]:focus-visible,
        .incremento-pdf-highlight-controls-toggle:focus-visible {
          outline: 3px solid #60a5fa !important;
          outline-offset: 2px;
        }
        #pdf-controls select {
          color-scheme: dark;
        }
        #pdf-controls select option {
          color: #f4f4f5;
          background-color: #27272a;
        }
        @media (prefers-reduced-motion: reduce) {
          #pdf-controls *,
          #pdf-controls *::before,
          #pdf-controls *::after {
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            scroll-behavior: auto !important;
            transition-duration: 0.01ms !important;
          }
        }
      ` }),
          /* @__PURE__ */ jsxRuntimeExports.jsxs(
            "div",
            {
              id: "pdf-controls",
              ref: controlsRef,
              role: "toolbar",
              "aria-label": tr("reader_pdf_controls"),
              style: {
                position: "fixed",
                bottom: 0,
                left: 0,
                right: 0,
                zIndex: 50,
                width: "100vw",
                boxSizing: "border-box",
                padding: "6px 8px 6px",
                userSelect: "none",
                background: "rgba(30, 30, 30, 0.96)",
                backdropFilter: "blur(4px)",
                WebkitBackdropFilter: "blur(4px)",
                borderTop: "1px solid rgba(130,130,130,0.35)",
                boxShadow: "0 -3px 10px rgba(0,0,0,0.28)"
              },
              children: [
                (coverage || passageUnavailable) && /* @__PURE__ */ jsxRuntimeExports.jsxs(
                  "div",
                  {
                    role: "status",
                    "aria-live": "polite",
                    "data-reader-coverage": "true",
                    style: { fontSize: 11, color: "#cbd5e1", width: "100%", flexBasis: "100%", padding: "2px 6px" },
                    children: [
                      coverage && (coverage.error ? tr("reader_coverage_unavailable") : tr("reader_coverage_summary", {
                        viewed: Number(coverage.viewed_percent || 0).toFixed(1).replace(/\.0$/, ""),
                        marked: Number(coverage.marked_percent || 0).toFixed(1).replace(/\.0$/, "")
                      })),
                      passageUnavailable && ` · ${tr("reader_passage_unavailable")}`
                    ]
                  }
                ),
                ((bookActions == null ? void 0 : bookActions.label) || planAction) && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-control-row", children: [
                  bookActions.label && /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", onClick: () => {
                    var _a;
                    return (_a = window.pycmd) == null ? void 0 : _a.call(window, `incremento_pdf_read_next:${bookActions.cardId}`);
                  }, children: bookActions.label }),
                  planAction && /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", onClick: () => {
                    var _a;
                    return (_a = window.pycmd) == null ? void 0 : _a.call(
                      window,
                      `incremento_pdf_plan_completion:${bookActions.cardId}:${planAction.complete ? 1 : 0}`
                    );
                  }, children: planAction.label })
                ] }),
                controlsCollapsed && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-essential-controls", children: [
                  /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-control-row reader-navigation", children: [
                    /* @__PURE__ */ jsxRuntimeExports.jsx(
                      "button",
                      {
                        type: "button",
                        disabled: !contentsReady,
                        onClick: openContents,
                        title: buttonHint("contents", tr("reader_contents_hint")),
                        "aria-haspopup": "dialog",
                        children: tr("reader_contents")
                      }
                    ),
                    /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", onClick: openFind, title: buttonHint("search"), children: tr("reader_search") }),
                    /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { className: "reader-control-cluster", children: [
                      /* @__PURE__ */ jsxRuntimeExports.jsxs("button", { "aria-label": tr("reader_previous_pdf_page"), title: buttonHint("previous"), onClick: () => limitAwareNav(-1), children: [
                        "← ",
                        tr("reader_prev_short")
                      ] }),
                      pageJumpEditing ? /* @__PURE__ */ jsxRuntimeExports.jsxs("label", { className: "reader-control-cluster", children: [
                        tr("reader_pdf_page"),
                        /* @__PURE__ */ jsxRuntimeExports.jsx(
                          "input",
                          {
                            ref: pageJumpInputRef,
                            "aria-label": tr("reader_pdf_page_number"),
                            type: "number",
                            min: "1",
                            max: totalPages || void 0,
                            value: pageJumpValue,
                            onChange: (event) => setPageJumpValue(event.target.value),
                            onBlur: commitPageJump,
                            onKeyDown: (event) => {
                              if (event.key === "Enter") {
                                event.preventDefault();
                                commitPageJump();
                              } else if (event.key === "Escape") {
                                event.preventDefault();
                                cancelPageJump();
                              }
                            },
                            style: { width: 64, minWidth: 0 }
                          }
                        ),
                        /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { children: [
                          "/ ",
                          totalPages
                        ] })
                      ] }) : /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", disabled: !totalPages, onClick: openPageJump, title: pageLocationTitle, children: pageLocationText }),
                      /* @__PURE__ */ jsxRuntimeExports.jsxs("button", { "aria-label": tr("reader_next_pdf_page"), title: buttonHint("next"), onClick: () => limitAwareNav(1), children: [
                        tr("reader_next_short"),
                        " →"
                      ] })
                    ] }),
                    /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { className: "reader-control-cluster reader-zoom", children: [
                      /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-label": tr("reader_zoom_out"), title: buttonHint("zoom_out"), onClick: () => adjustZoom(-1), children: "−" }),
                      zoomInput,
                      /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-label": tr("reader_zoom_in"), title: buttonHint("zoom_in"), onClick: () => adjustZoom(1), children: "+" }),
                      /* @__PURE__ */ jsxRuntimeExports.jsx(
                        "button",
                        {
                          type: "button",
                          "aria-label": tr("reader_fit_width"),
                          title: tr("reader_fit_width_hint"),
                          disabled: !totalPages,
                          onClick: fitWidth,
                          children: tr("reader_fit_width")
                        }
                      )
                    ] })
                  ] }),
                  /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-control-row reader-primary-actions", children: [
                    /* @__PURE__ */ jsxRuntimeExports.jsxs(
                      "button",
                      {
                        type: "button",
                        className: "reader-mark-read",
                        "aria-label": tr("reader_read_to_here"),
                        title: buttonHint("mark_read"),
                        "aria-pressed": readPage > 0 && page <= readPage,
                        onClick: limitAwareMarkRead,
                        children: [
                          "✓ ",
                          tr("reader_read_to_here")
                        ]
                      }
                    ),
                    hasPdfCard && /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
                      /* @__PURE__ */ jsxRuntimeExports.jsxs(
                        "button",
                        {
                          type: "button",
                          className: "reader-quick-mark",
                          "aria-label": tr(`reader_style_${markStyle}`),
                          "aria-description": tr("reader_mark_selection"),
                          title: buttonHint("highlight", tr("reader_annotation_style_help")),
                          onMouseDown: (event) => event.preventDefault(),
                          onClick: () => makeHighlight(window.getSelection(), defaultHighlightColorRef.current),
                          children: [
                            /* @__PURE__ */ jsxRuntimeExports.jsx("span", { "aria-hidden": "true", style: { background: highlightSolidColor(defaultHighlightColor) } }),
                            tr(`reader_style_${markStyle}`)
                          ]
                        }
                      ),
                      /* @__PURE__ */ jsxRuntimeExports.jsx(
                        "button",
                        {
                          type: "button",
                          "aria-expanded": compactPanel === "annotation",
                          "aria-controls": "pdf-secondary-controls",
                          onClick: () => setCompactPanel((value) => value === "annotation" ? null : "annotation"),
                          children: tr("reader_annotate")
                        }
                      ),
                      highlightsButton
                    ] }),
                    /* @__PURE__ */ jsxRuntimeExports.jsx(
                      "button",
                      {
                        type: "button",
                        "aria-label": tr("reader_extract"),
                        onMouseDown: (event) => event.preventDefault(),
                        title: buttonHint("extract"),
                        onClick: () => {
                          var _a;
                          return (_a = window.incrementoHandleExtractShortcut) == null ? void 0 : _a.call(window, 0);
                        },
                        children: tr("reader_extract")
                      }
                    ),
                    /* @__PURE__ */ jsxRuntimeExports.jsxs("button", { type: "button", "aria-label": tr("reader_bookmark"), title: buttonHint("bookmark", tr("reader_bookmark_current")), onClick: addBookmark, children: [
                      "☆ ",
                      tr("reader_bookmark")
                    ] }),
                    !readingOnly && /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { className: "reader-control-cluster", children: [
                      /* @__PURE__ */ jsxRuntimeExports.jsx(
                        "button",
                        {
                          type: "button",
                          "aria-label": tr("reader_review_all"),
                          title: buttonHint("review_all", tr("reader_review_all_tooltip")),
                          onClick: () => window.pycmd(`incremento_pdf_review_all:${cardIdRef.current}:${pageRef.current}`),
                          children: tr("reader_review_all")
                        }
                      ),
                      /* @__PURE__ */ jsxRuntimeExports.jsx(
                        "button",
                        {
                          type: "button",
                          "aria-label": tr("reader_review_cards"),
                          "aria-expanded": compactPanel === "review",
                          "aria-controls": "pdf-secondary-controls",
                          onClick: () => setCompactPanel((value) => value === "review" ? null : "review"),
                          children: "▾"
                        }
                      )
                    ] })
                  ] }),
                  /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-control-row reader-status-row", children: [
                    /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { className: "reader-control-cluster", children: [
                      /* @__PURE__ */ jsxRuntimeExports.jsx(
                        "button",
                        {
                          type: "button",
                          "aria-pressed": clickableLinks,
                          onClick: () => setClickableLinks((value) => !value),
                          title: clickableLinks ? tr("reader_links_disable") : tr("reader_links_enable"),
                          children: tr("reader_links_state", { state: clickableLinks ? tr("reader_on") : tr("reader_off") })
                        }
                      ),
                      /* @__PURE__ */ jsxRuntimeExports.jsxs(
                        "button",
                        {
                          type: "button",
                          disabled: !linkBackHistory.length && !documentBackAvailable,
                          onClick: jumpBackFromPdfLink,
                          title: linkBackHistory.length ? tr("reader_jump_back_page", { page: linkBackHistory.at(-1).page }) : tr("reader_jump_back_hint"),
                          children: [
                            "↩ ",
                            tr("reader_jump_back")
                          ]
                        }
                      ),
                      /* @__PURE__ */ jsxRuntimeExports.jsx(PdfPageLinks, { linksState: pageLinksState, tr })
                    ] }),
                    /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { className: "reader-progress", title: tr("reader_read_progress_pages", { read: readPage, total: totalPages }), children: [
                      /* @__PURE__ */ jsxRuntimeExports.jsx("span", { children: tr("reader_linear_progress", { percent: progressPct }) }),
                      /* @__PURE__ */ jsxRuntimeExports.jsx(
                        "span",
                        {
                          className: "reader-progress-track",
                          role: "progressbar",
                          "aria-label": tr("reader_read_progress"),
                          "aria-valuemin": "0",
                          "aria-valuemax": "100",
                          "aria-valuenow": progressPct,
                          children: /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: { width: `${progressPct}%` } })
                        }
                      )
                    ] }),
                    /* @__PURE__ */ jsxRuntimeExports.jsx(
                      "button",
                      {
                        type: "button",
                        "aria-expanded": compactPanel === "more",
                        "aria-controls": "pdf-secondary-controls",
                        onClick: () => setCompactPanel((value) => value === "more" ? null : "more"),
                        children: tr("reader_more")
                      }
                    ),
                    /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", onClick: () => applyControlsCollapsed(false), "aria-expanded": "false", children: tr("reader_show_controls") })
                  ] })
                ] }),
                findOpen && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { display: "flex", alignItems: "center", justifyContent: "center", gap: 8, marginBottom: 8, flexWrap: "wrap" }, children: [
                  /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: { color: "#d4d4d8", fontWeight: 600 }, children: tr("reader_find") }),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "input",
                    {
                      ref: findInputRef,
                      type: "text",
                      value: searchQuery,
                      maxLength: 200,
                      onChange: (event) => {
                        const value = event.target.value;
                        suppressSearchSyncRef.current = false;
                        searchQueryRef.current = value;
                        setSearchQuery(value);
                        setSearchHits([]);
                        setActiveSearchHitIndex(-1);
                        setSearchPending(!!value.trim());
                      },
                      placeholder: tr("reader_search_pdf"),
                      style: {
                        width: 260,
                        height: 32,
                        padding: "0 10px",
                        borderRadius: 8,
                        border: "1px solid rgba(180,180,180,0.35)",
                        background: "rgba(255,255,255,0.08)",
                        color: "#f5f5f5"
                      }
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "span",
                    {
                      role: "status",
                      "aria-live": "polite",
                      style: { minWidth: 64, textAlign: "center", color: "#a1a1aa", fontSize: 12 },
                      children: searchPending ? tr("reader_reference_searching") : searchQuery.trim() ? searchHits.length ? tr("reader_search_position", { current: Math.max(0, activeSearchHitIndex + 1), total: searchHits.length }) : tr("reader_zero_results") : ""
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "button",
                    {
                      type: "button",
                      disabled: !searchHits.length,
                      onClick: () => window.pycmd("incremento_pdf_find_nav:" + JSON.stringify({ direction: -1 })),
                      children: tr("reader_prev_short")
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "button",
                    {
                      type: "button",
                      disabled: !searchHits.length,
                      onClick: () => window.pycmd("incremento_pdf_find_nav:" + JSON.stringify({ direction: 1 })),
                      children: tr("reader_next_short")
                    }
                  ),
                  findStartPage !== null && /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "button",
                    {
                      type: "button",
                      disabled: Number(page) === Number(findStartPage),
                      onClick: returnToFindStartPage,
                      children: tr("reader_return_to_search_page", { page: findStartPage })
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "button",
                    {
                      type: "button",
                      onClick: () => {
                        setFindOpen(false);
                        suppressSearchSyncRef.current = false;
                        searchQueryRef.current = "";
                        setSearchQuery("");
                        setSearchHits([]);
                        setActiveSearchHitIndex(-1);
                        setSearchPending(false);
                        setFindStartPage(null);
                      },
                      children: tr("reader_close")
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "button",
                    {
                      type: "button",
                      onClick: () => window.pycmd("incremento_pdf_open_find_dialog"),
                      children: tr("reader_all")
                    }
                  )
                ] }),
                limitEnabled && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { display: "flex", alignItems: "center", justifyContent: "center", gap: 10, marginBottom: 6, flexWrap: "wrap" }, children: [
                  /* @__PURE__ */ jsxRuntimeExports.jsxs(
                    "span",
                    {
                      style: {
                        display: "inline-flex",
                        alignItems: "center",
                        gap: 8,
                        padding: "4px 10px",
                        borderRadius: 999,
                        background: limitReached ? "rgba(245,158,11,0.18)" : "rgba(34,197,94,0.12)",
                        border: limitReached ? "1px solid rgba(245,158,11,0.45)" : "1px solid rgba(34,197,94,0.35)",
                        fontSize: 12,
                        fontWeight: 600
                      },
                      title: tr("reader_daily_limit"),
                      children: [
                        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { children: tr("reader_today_pages", { used: limitUsed, total: limitTotal }) }),
                        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: { opacity: 0.72 }, children: "•" }),
                        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { children: tr("reader_remaining", { count: Math.max(0, limitRemaining) }) }),
                        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: { opacity: 0.72 }, children: "•" }),
                        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { children: tr(`reader_limit_${(limitStatus == null ? void 0 : limitStatus.enforcement_mode) || "warning"}`) }),
                        overrideEnabled && /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
                          /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: { opacity: 0.72 }, children: "•" }),
                          /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: { color: "rgb(96,165,250)" }, children: tr("reader_override_active") })
                        ] })
                      ]
                    }
                  ),
                  allowedMaxPage != null && /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: { fontSize: 11, color: "#c8c8c8" }, children: tr("reader_stop_point", { page: allowedMaxPage }) })
                ] }),
                limitNotice && /* @__PURE__ */ jsxRuntimeExports.jsxs(
                  "div",
                  {
                    role: "status",
                    "aria-live": "polite",
                    style: {
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 8,
                      marginBottom: 6,
                      padding: "6px 10px",
                      borderRadius: 8,
                      background: limitNotice.kind === "warning" ? "rgba(245,158,11,0.16)" : limitNotice.kind === "info" ? "rgba(59,130,246,0.15)" : "rgba(239,68,68,0.14)",
                      border: limitNotice.kind === "warning" ? "1px solid rgba(245,158,11,0.40)" : limitNotice.kind === "info" ? "1px solid rgba(59,130,246,0.40)" : "1px solid rgba(239,68,68,0.40)",
                      fontSize: 12
                    },
                    children: [
                      /* @__PURE__ */ jsxRuntimeExports.jsx("span", { children: limitNotice.text }),
                      /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { style: { display: "inline-flex", alignItems: "center", gap: 6 }, children: [
                        limitNotice.kind === "soft_lock" && !overrideEnabled && /* @__PURE__ */ jsxRuntimeExports.jsx("button", { onClick: requestLimitOverride, children: tr("reader_override_today") }),
                        /* @__PURE__ */ jsxRuntimeExports.jsx("button", { onClick: clearLimitNotice, children: tr("reader_dismiss") })
                      ] })
                    ]
                  }
                ),
                (!controlsCollapsed || compactPanel) && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { id: "pdf-secondary-controls", children: [
                  controlsCollapsed && compactPanel === "more" && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-control-row reader-options", children: [
                    /* @__PURE__ */ jsxRuntimeExports.jsx(
                      "select",
                      {
                        "aria-label": tr("reader_pdf_appearance"),
                        value: appearanceMode,
                        onChange: (event) => applyAppearanceMode(event.target.value),
                        style: PDF_APPEARANCE_SELECT_STYLE,
                        children: PDF_APPEARANCE_MODES.map((mode) => /* @__PURE__ */ jsxRuntimeExports.jsx("option", { value: mode, style: PDF_APPEARANCE_OPTION_STYLE, children: tr(`reader_pdf_appearance_${mode}`) }, mode))
                      }
                    ),
                    focusButton,
                    referenceToolbar,
                    editButton,
                    /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", onClick: limitAwareMarkReadAnchor, title: tr("reader_place_exact_marker"), children: tr("reader_exact_read_marker") }),
                    !readingOnly && /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
                      /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", onClick: () => window.pycmd(`incremento_pdf_limit_settings:${cardIdRef.current}`), children: tr("reader_reading_limit") }),
                      /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", onClick: () => window.pycmd(`incremento_pdf_regenerate_cover:${cardIdRef.current}`), children: tr("reader_regenerate_cover") })
                    ] })
                  ] }),
                  !controlsCollapsed && /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
                    !toolbarEdit && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { display: "flex", justifyContent: "flex-end", flexWrap: "wrap", gap: 6, marginBottom: 4 }, children: [
                      focusButton,
                      referenceToolbar,
                      editButton,
                      /* @__PURE__ */ jsxRuntimeExports.jsx(
                        "button",
                        {
                          type: "button",
                          onClick: () => applyControlsCollapsed(true),
                          "aria-expanded": "true",
                          title: tr("reader_minimize_controls"),
                          style: {
                            border: "1px solid rgba(180,180,180,0.35)",
                            background: "rgba(255,255,255,0.04)",
                            color: "rgba(235,235,235,0.82)",
                            padding: "2px 9px",
                            fontSize: 11
                          },
                          children: tr("reader_minimize_controls_label")
                        }
                      )
                    ] }),
                    (toolbarEdit || personal) && /* @__PURE__ */ jsxRuntimeExports.jsx(
                      PdfToolbarEditor,
                      {
                        tools: toolbarTools,
                        tr,
                        layout,
                        edit: toolbarEdit,
                        setEdit: setToolbarEdit,
                        groups: CONTROL_GROUPS.filter(([key]) => pdfReaderGroups(readingOnly).includes(key)),
                        allowCustom,
                        onSave: saveToolbar
                      }
                    ),
                    /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-expanded-rows", style: { marginBottom: 6 }, children: [
                      !personal && shown.navigation && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-expanded-group", role: "group", "aria-label": tr("reader_navigation"), style: TOOLBAR_GROUP_STYLE, children: [
                        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { className: "reader-expanded-heading", children: tr("reader_navigation") }),
                        /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-expanded-body", children: [
                          /* @__PURE__ */ jsxRuntimeExports.jsx("div", { style: TOOLBAR_STACK_STYLE, children: /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { style: { display: "inline-flex", alignItems: "center", gap: 8 }, children: [
                            toolbarTools.contents,
                            toolbarTools.search,
                            toolbarTools.page
                          ] }) }),
                          /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: TOOLBAR_SEPARATOR_STYLE }),
                          /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: TOOLBAR_STACK_STYLE, children: [
                            /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: TOOLBAR_LABEL_STYLE, children: tr("reader_zoom") }),
                            /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { style: { display: "inline-flex", alignItems: "center", gap: 8 }, children: [
                              toolbarTools.zoom,
                              toolbarTools.fit_width
                            ] })
                          ] }),
                          /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: TOOLBAR_SEPARATOR_STYLE }),
                          /* @__PURE__ */ jsxRuntimeExports.jsx("div", { style: TOOLBAR_STACK_STYLE, children: toolbarTools.pdf_appearance })
                        ] })
                      ] }),
                      !personal && shown.reading && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-expanded-group", role: "group", "aria-label": tr("reader_reading"), style: TOOLBAR_GROUP_STYLE, children: [
                        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { className: "reader-expanded-heading", children: tr("reader_reading") }),
                        /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-expanded-body", children: [
                          /* @__PURE__ */ jsxRuntimeExports.jsx("div", { style: TOOLBAR_STACK_STYLE, children: /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { style: { display: "inline-flex", alignItems: "center", gap: 8, flexWrap: "wrap" }, children: [
                            toolbarTools.read_to_here,
                            toolbarTools.exact_read_marker,
                            toolbarTools.links_back,
                            toolbarTools.page_links,
                            readPage > 0 && /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: {
                              fontSize: 11,
                              color: "rgb(22,163,74)",
                              fontWeight: "bold",
                              padding: "4px 8px",
                              borderRadius: 999,
                              background: "rgba(22,163,74,0.12)",
                              border: "1px solid rgba(22,163,74,0.24)"
                            }, children: tr("reader_read_range", { page: readPage }) })
                          ] }) }),
                          /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: TOOLBAR_SEPARATOR_STYLE }),
                          toolbarTools.read_progress
                        ] })
                      ] })
                    ] })
                  ] }),
                  /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-expanded-rows", children: [
                    hasPdfCard && (controlsCollapsed ? compactPanel === "annotation" : !personal && shown.annotation) && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-expanded-group", role: "group", "aria-label": tr("reader_annotation_capture"), style: TOOLBAR_GROUP_STYLE, children: [
                      /* @__PURE__ */ jsxRuntimeExports.jsx("span", { className: "reader-expanded-heading", children: tr("reader_annotation_capture") }),
                      /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-expanded-body", children: [
                        /* @__PURE__ */ jsxRuntimeExports.jsx("div", { style: TOOLBAR_STACK_STYLE, children: /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { style: { display: "inline-flex", alignItems: "center", gap: 8, flexWrap: "wrap" }, children: [
                          toolbarTools.annotation_style,
                          toolbarTools.mark_selection,
                          toolbarTools.default_annotation_color,
                          toolbarTools.palette,
                          toolbarTools.more_colors,
                          toolbarTools.highlight_when_extracting
                        ] }) }),
                        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: TOOLBAR_SEPARATOR_STYLE }),
                        /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: TOOLBAR_STACK_STYLE, children: [
                          /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: TOOLBAR_LABEL_STYLE, children: tr("reader_capture") }),
                          /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { style: { display: "inline-flex", alignItems: "center", gap: 8, flexWrap: "wrap" }, children: [
                            toolbarTools.extract,
                            toolbarTools.snapshot,
                            toolbarTools.show_highlights,
                            toolbarTools.bookmark,
                            toolbarTools.show_bookmarks
                          ] })
                        ] })
                      ] })
                    ] }),
                    !readingOnly && (controlsCollapsed ? compactPanel === "review" : !personal && shown.review) && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-expanded-group", role: "group", "aria-label": tr("reader_review_cards"), style: TOOLBAR_GROUP_STYLE, children: [
                      /* @__PURE__ */ jsxRuntimeExports.jsx("span", { className: "reader-expanded-heading", children: tr("reader_review_cards") }),
                      /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "reader-expanded-body", children: [
                        hasPdfCard && /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
                          /* @__PURE__ */ jsxRuntimeExports.jsx("div", { style: TOOLBAR_STACK_STYLE, children: /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { style: { display: "inline-flex", alignItems: "center", gap: 8, flexWrap: "wrap" }, children: [
                            toolbarTools.review_due,
                            toolbarTools.review_all,
                            toolbarTools.reading_limit,
                            toolbarTools.regenerate_cover
                          ] }) }),
                          /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: TOOLBAR_SEPARATOR_STYLE }),
                          /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: TOOLBAR_STACK_STYLE, children: [
                            /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: TOOLBAR_LABEL_STYLE, children: tr("reader_cards") }),
                            /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { style: { display: "inline-flex", alignItems: "center", gap: 8, flexWrap: "wrap" }, children: [
                              toolbarTools.open_all_in_browser,
                              toolbarTools.page_cards,
                              toolbarTools.add_card
                            ] })
                          ] }),
                          !planAction && /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
                            /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: TOOLBAR_SEPARATOR_STYLE }),
                            /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: TOOLBAR_STACK_STYLE, children: [
                              /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: TOOLBAR_LABEL_STYLE, children: tr("reader_status") }),
                              toolbarTools.finished_reading
                            ] })
                          ] })
                        ] }),
                        !hasPdfCard && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: TOOLBAR_STACK_STYLE, children: [
                          /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: TOOLBAR_LABEL_STYLE, children: tr("reader_cards") }),
                          /* @__PURE__ */ jsxRuntimeExports.jsxs("button", { onClick: () => window.pycmd("incremento_open_add_card"), children: [
                            "+ ",
                            tr("reader_add_card")
                          ] })
                        ] })
                      ] })
                    ] })
                  ] })
                ] })
              ]
            }
          ),
          hasPdfCard && (controlsCollapsed || personal || shown.annotation) && showBookmarksPanel && /* @__PURE__ */ jsxRuntimeExports.jsxs(
            "div",
            {
              style: {
                position: "fixed",
                top: 8,
                right: 12,
                width: "min(420px, calc(100vw - 24px))",
                maxHeight: "calc(100vh - var(--pdf-controls-height, 58px) - 24px)",
                boxSizing: "border-box",
                overflowY: "auto",
                background: "rgba(25,25,25,0.97)",
                border: "1px solid rgba(250,204,21,0.40)",
                borderRadius: 8,
                boxShadow: "0 8px 20px rgba(0,0,0,0.35)",
                padding: 10,
                zIndex: 65
              },
              children: [
                /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 8 }, children: [
                  /* @__PURE__ */ jsxRuntimeExports.jsxs("strong", { style: { fontSize: 13 }, children: [
                    " ",
                    tr("reader_pdf_bookmarks")
                  ] }),
                  /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { style: { display: "inline-flex", alignItems: "center", gap: 6 }, children: [
                    /* @__PURE__ */ jsxRuntimeExports.jsx("button", { onClick: addBookmark, style: { fontSize: 12, padding: "1px 8px" }, children: tr("reader_add_current_page") }),
                    /* @__PURE__ */ jsxRuntimeExports.jsx("button", { onClick: () => setShowBookmarksPanel(false), style: { fontSize: 12, padding: "1px 8px" }, children: tr("reader_close") })
                  ] })
                ] }),
                bookmarks.length === 0 ? /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { fontSize: 12, opacity: 0.75 }, children: [
                  " ",
                  tr("reader_no_bookmarks")
                ] }) : /* @__PURE__ */ jsxRuntimeExports.jsx("div", { style: { display: "flex", flexDirection: "column", gap: 6 }, children: bookmarks.map((bookmark) => {
                  var _a;
                  return /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "div",
                    {
                      style: {
                        border: "1px solid rgba(90,90,90,0.55)",
                        borderRadius: 6,
                        background: "rgba(35,35,35,0.75)",
                        color: "inherit",
                        padding: "8px 10px"
                      },
                      children: /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { display: "flex", justifyContent: "space-between", gap: 8, alignItems: "center" }, children: [
                        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: { fontSize: 12, fontWeight: 700 }, children: bookmark.label || tr("reader_page_number", { page: ((_a = bookmark == null ? void 0 : bookmark.location) == null ? void 0 : _a.page) || 1 }) }),
                        /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { style: { display: "inline-flex", gap: 6, flexShrink: 0 }, children: [
                          /* @__PURE__ */ jsxRuntimeExports.jsx(
                            "button",
                            {
                              onClick: () => {
                                jumpToBookmark(bookmark);
                                setShowBookmarksPanel(false);
                              },
                              style: { fontSize: 11, padding: "1px 7px" },
                              children: tr("reader_jump")
                            }
                          ),
                          /* @__PURE__ */ jsxRuntimeExports.jsx(
                            "button",
                            {
                              onClick: () => deleteBookmark(bookmark.id),
                              style: {
                                border: "1px solid rgba(220,70,70,0.55)",
                                borderRadius: 4,
                                background: "rgba(220,70,70,0.12)",
                                color: "rgba(248,113,113,0.95)",
                                cursor: "pointer",
                                fontSize: 11,
                                padding: "1px 7px"
                              },
                              children: tr("reader_delete")
                            }
                          )
                        ] })
                      ] })
                    },
                    bookmark.id
                  );
                }) })
              ]
            }
          ),
          hasPdfCard && (controlsCollapsed || personal || shown.annotation) && showHighlightsPanel && /* @__PURE__ */ jsxRuntimeExports.jsxs(
            "div",
            {
              className: "pdf-highlights",
              role: "region",
              "aria-label": tr("reader_pdf_highlights"),
              onKeyDown: (event) => {
                var _a, _b;
                if (event.key !== "Escape") return;
                event.preventDefault();
                event.stopPropagation();
                if (confirmDeleteId != null) {
                  (_b = (_a = highlightList.current) == null ? void 0 : _a.querySelector(".remove[aria-expanded=true]")) == null ? void 0 : _b.focus({ preventScroll: true });
                  setConfirmDeleteId(null);
                } else closeHighlightPanel();
              },
              style: {
                position: "fixed",
                top: 8,
                right: 12,
                zIndex: 60,
                width: "min(520px, calc(100vw - 24px))",
                maxHeight: "calc(100vh - var(--pdf-controls-height, 58px) - 24px)",
                overflowY: "auto",
                display: "flex",
                flexDirection: "column",
                boxSizing: "border-box",
                background: "#202124",
                color: "#edf0f4",
                border: "1px solid #494b50",
                borderRadius: 10,
                boxShadow: "0 8px 24px #0006"
              },
              children: [
                /* @__PURE__ */ jsxRuntimeExports.jsx("style", { children: `
            .pdf-highlights { font-size: 13px; overflow-wrap: anywhere; overscroll-behavior: contain; }
            .pdf-highlights header { padding: 10px 12px; border-bottom: 1px solid #45474d; flex: none; }
            .pdf-highlights .line { display: flex; flex-wrap: wrap; align-items: center; gap: 5px; }
            .pdf-highlights button, .pdf-highlights summary {
              background: transparent; border: 1px solid transparent; border-radius: 6px;
              color: #cbd1db; font-size: 12px; padding: 5px 7px; cursor: pointer; min-height: 28px;
              box-sizing: border-box; max-width: 100%;
            }
            .pdf-highlights button:hover, .pdf-highlights summary:hover { background: #41444a; color: white; }
            .pdf-highlights :focus-visible { outline: 2px solid #ffca69; outline-offset: 1px; }
            .pdf-highlights button:disabled { opacity: .5; cursor: default; }
            .pdf-highlights button[aria-pressed] { border-color: #50535a; }
            .pdf-highlights button[aria-pressed=true], .pdf-highlights button.card-action {
              background: #243f5c; border-color: #4376a8; color: #cce6ff;
            }
            .pdf-highlights button[aria-pressed=true]:hover, .pdf-highlights button.card-action:hover { background: #315377; }
            .pdf-highlights button.link { color: #a4d2ff; }
            .pdf-highlights button.remove { margin-inline-start: auto; }
            .pdf-highlights button.remove:hover, .pdf-highlights button.danger { color: #ffb8b8; background: #592e35; }
            .pdf-highlights article { background: #292b2f; border: 1px solid #404247; border-radius: 8px; padding: 9px 12px; }
            .pdf-highlights article + article { margin-top: 8px; }
            .pdf-highlights article[aria-current=true] { border-color: #81bfff; background: #233344; }
            .pdf-highlights .passage { line-height: 1.55; margin: 6px 0 10px; user-select: text; }
            .pdf-highlights .annotation { border-inline-start: 2px solid #8bb9e7; color: #bedcff; padding-inline-start: 10px; margin: 8px 0; }
            .pdf-highlights .entries { padding: 10px; overflow-y: auto; min-height: 90px; overscroll-behavior: contain; }
            @media (max-height: 560px) {
              .pdf-highlights .entries { overflow-y: visible; flex: none; }
            }
          ` }),
                /* @__PURE__ */ jsxRuntimeExports.jsxs("header", { children: [
                  /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "line", children: [
                    /* @__PURE__ */ jsxRuntimeExports.jsx("strong", { style: { fontSize: 15, marginInlineEnd: "auto" }, children: tr("reader_pdf_highlights") }),
                    /* @__PURE__ */ jsxRuntimeExports.jsx(
                      "button",
                      {
                        title: tr("reader_previous_highlight"),
                        "aria-label": tr("reader_previous_highlight"),
                        disabled: !highlightsForPanel.length,
                        onClick: () => moveHighlightCursor(-1),
                        children: "↑"
                      }
                    ),
                    /* @__PURE__ */ jsxRuntimeExports.jsx("span", { role: "status", "aria-live": "polite", style: { fontVariantNumeric: "tabular-nums" }, children: currentHighlightIndex < 0 ? String(highlightsForPanel.length) : `${currentHighlightIndex + 1} / ${highlightsForPanel.length}` }),
                    /* @__PURE__ */ jsxRuntimeExports.jsx(
                      "button",
                      {
                        title: tr("reader_next_highlight"),
                        "aria-label": tr("reader_next_highlight"),
                        disabled: !highlightsForPanel.length,
                        onClick: () => moveHighlightCursor(1),
                        children: "↓"
                      }
                    ),
                    /* @__PURE__ */ jsxRuntimeExports.jsx("button", { ref: closeHighlightsButton, autoFocus: true, "aria-keyshortcuts": "Escape", onClick: closeHighlightPanel, children: tr("reader_close") })
                  ] }),
                  /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "line", style: { marginTop: 7 }, children: [
                    /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-pressed": highlightsScope === "all", onClick: () => setHighlightsScope("all"), children: tr("reader_whole_pdf") }),
                    /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-pressed": highlightsScope === "page", onClick: () => setHighlightsScope("page"), children: tr("reader_this_page") }),
                    /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-pressed": highlightsNotesOnly, onClick: () => setHighlightsNotesOnly((value) => !value), children: tr("reader_notes_only") })
                  ] }),
                  /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "line", style: { marginTop: 4 }, children: [
                    !readingOnly && /* @__PURE__ */ jsxRuntimeExports.jsx(
                      "button",
                      {
                        className: "link",
                        onClick: () => window.pycmd("incremento_pdf_hl_bulk_cards"),
                        disabled: !missingCardHighlightCount,
                        title: missingCardHighlightCount ? plural("reader_create_missing_tooltip", missingCardHighlightCount) : tr("reader_no_unlinked_highlights"),
                        children: tr("reader_create_missing_cards", { count: missingCardHighlightCount })
                      }
                    ),
                    /* @__PURE__ */ jsxRuntimeExports.jsxs("details", { style: { marginInlineStart: "auto" }, children: [
                      /* @__PURE__ */ jsxRuntimeExports.jsx("summary", { children: tr("reader_pdf_tools") }),
                      /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "line", children: [
                        /* @__PURE__ */ jsxRuntimeExports.jsx("button", { onClick: () => {
                          var _a;
                          return (_a = window.pycmd) == null ? void 0 : _a.call(window, "incremento_pdf_annotations");
                        }, children: tr("reader_pdf_sync_title") }),
                        /* @__PURE__ */ jsxRuntimeExports.jsx(
                          "button",
                          {
                            className: "incremento-pdf-highlight-controls-toggle",
                            title: tr("reader_highlight_controls_hint"),
                            onClick: () => {
                              setShowHighlightControls((value) => !value);
                              deactivateHighlightResize();
                              setHighlightColorPopover(null);
                              hideHighlightNote();
                              setFocusedHighlightId(null);
                              closeHighlightPanel();
                            },
                            children: tr(showHighlightControls ? "reader_hide_highlight_controls" : "reader_show_highlight_controls")
                          }
                        )
                      ] })
                    ] })
                  ] }),
                  highlightsForPanel.length > 50 && /* @__PURE__ */ jsxRuntimeExports.jsxs("nav", { className: "line", style: { justifyContent: "space-between" }, children: [
                    /* @__PURE__ */ jsxRuntimeExports.jsx("button", { disabled: !highlightPanelPage.start, onClick: () => setHighlightPanelOffset(highlightPanelPage.previous), children: tr("reader_previous_page") }),
                    /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { children: [
                      highlightPanelPage.start + 1,
                      "–",
                      highlightPanelPage.end,
                      " / ",
                      highlightsForPanel.length
                    ] }),
                    /* @__PURE__ */ jsxRuntimeExports.jsx("button", { disabled: highlightPanelPage.end === highlightsForPanel.length, onClick: () => setHighlightPanelOffset(highlightPanelPage.next), children: tr("reader_next_page") })
                  ] })
                ] }),
                /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "entries", ref: highlightList, children: [
                  !highlightsForPanel.length && /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { role: "status", style: { padding: 10 }, children: [
                    highlightsNotesOnly ? highlightsScope === "page" ? tr("reader_no_highlight_notes_page") : tr("reader_no_highlight_notes") : tr(highlightsScope === "page" ? "reader_empty_highlight_page" : "reader_no_highlights"),
                    sortedHighlights.length > 0 && /* @__PURE__ */ jsxRuntimeExports.jsx("div", { children: /* @__PURE__ */ jsxRuntimeExports.jsx("button", { className: "link", onClick: () => {
                      setHighlightsScope("all");
                      setHighlightsNotesOnly(false);
                    }, children: tr("reader_reset_filters") }) })
                  ] }),
                  highlightsForPanel.slice(highlightPanelPage.start, highlightPanelPage.end).map((hl) => {
                    var _a;
                    const note = String(hl.note || "").trim();
                    const hasNote = hasAnnotationNote(hl);
                    const excerpt = String(hl.text || tr("reader_no_text")).trim();
                    const linkedNoteId = Number(hl.linked_note_id || 0);
                    const hasLinkedCard = Number.isInteger(linkedNoteId) && linkedNoteId > 0;
                    const isActive = String(hl.id || "") === String(activeHighlightId || "");
                    const preview = hl.color === "snapshot" && (previewMaxPage != null && hl.page > previewMaxPage ? tr("reader_link_preview_limit") : pdfDocRef.current && renderInfo.cardId === cardIdRef.current ? /* @__PURE__ */ jsxRuntimeExports.jsx(
                      PdfSnapshotPreview,
                      {
                        doc: pdfDocRef.current,
                        page: hl.page,
                        rect: (_a = hl.rects) == null ? void 0 : _a[0],
                        tr
                      },
                      contentsGenerationRef.current
                    ) : tr("reader_link_preview_loading"));
                    const expanded = expandedExcerpts.has(hl.id);
                    const long = excerpt.length > 360;
                    const annotation = hasNote && /* @__PURE__ */ jsxRuntimeExports.jsx("div", { className: "annotation", children: /* @__PURE__ */ jsxRuntimeExports.jsx(AnnotationNote, { note, html: hl.note_html, onOpenLink: (url) => window.pycmd(
                      "incremento_pdf_open_link:" + JSON.stringify({ cardId: cardIdRef.current, url })
                    ) }) });
                    return /* @__PURE__ */ jsxRuntimeExports.jsxs("article", { "aria-current": isActive ? "true" : void 0, children: [
                      /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "line", children: [
                        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: {
                          width: 10,
                          height: 10,
                          borderRadius: "50%",
                          background: highlightSolidColor(hl.color),
                          border: "1px solid #ffffff55"
                        } }),
                        /* @__PURE__ */ jsxRuntimeExports.jsx("button", { className: "link", onClick: () => jumpToHighlight(hl, { closePanel: true }), children: tr("reader_go_to_page", { page: hl.page || 1 }) }),
                        hl.color === "snapshot" && typeof preview !== "string" && /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { children: [
                          tr("reader_snapshot"),
                          " · ",
                          tr("reader_zoom_in")
                        ] })
                      ] }),
                      /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "passage", children: [
                        highlightsNotesOnly && annotation,
                        preview || /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
                          /* @__PURE__ */ jsxRuntimeExports.jsx("span", { dir: "auto", children: long && !expanded ? excerpt.slice(0, 360).replace(/[\uD800-\uDBFF]$/, "").trimEnd() + "…" : excerpt }),
                          long && /* @__PURE__ */ jsxRuntimeExports.jsx(
                            "button",
                            {
                              className: "link",
                              "aria-expanded": expanded,
                              onClick: () => setExpandedExcerpts((previous) => {
                                const next = new Set(previous);
                                if (next.has(hl.id)) next.delete(hl.id);
                                else next.add(hl.id);
                                return next;
                              }),
                              children: tr(expanded ? "reader_show_less" : "reader_show_more")
                            }
                          )
                        ] }),
                        !highlightsNotesOnly && annotation
                      ] }),
                      /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { className: "line", children: [
                        !readingOnly && /* @__PURE__ */ jsxRuntimeExports.jsx(
                          "button",
                          {
                            className: "card-action",
                            title: tr(hasLinkedCard ? "reader_preview_linked_card" : "reader_prefill_card"),
                            onClick: () => window.pycmd(hasLinkedCard ? `incremento_open_card:${linkedNoteId}` : "incremento_pdf_hl_card:" + JSON.stringify({ id: hl.id })),
                            children: tr(hasLinkedCard ? "reader_preview_card" : "reader_create_card")
                          }
                        ),
                        /* @__PURE__ */ jsxRuntimeExports.jsx(
                          "button",
                          {
                            title: tr(hasNote ? "reader_edit_note_tooltip" : "reader_add_note_tooltip"),
                            onClick: () => editHighlightNote(hl.id),
                            children: tr(hasNote ? "reader_edit_note" : "reader_add_note")
                          }
                        ),
                        hl.color !== "snapshot" && /* @__PURE__ */ jsxRuntimeExports.jsx(
                          "button",
                          {
                            title: tr("reader_choose_annotation_color"),
                            "aria-label": tr("reader_choose_annotation_color"),
                            onClick: () => openHighlightColorPicker(hl),
                            children: tr("reader_color")
                          }
                        ),
                        /* @__PURE__ */ jsxRuntimeExports.jsx(
                          "button",
                          {
                            className: "remove",
                            "aria-expanded": confirmDeleteId === hl.id,
                            onClick: () => setConfirmDeleteId(confirmDeleteId === hl.id ? null : hl.id),
                            children: tr(confirmDeleteId === hl.id ? "reader_cancel" : "reader_delete")
                          }
                        )
                      ] }),
                      confirmDeleteId === hl.id && /* @__PURE__ */ jsxRuntimeExports.jsx("div", { className: "line", style: { marginTop: 6, justifyContent: "flex-end" }, children: /* @__PURE__ */ jsxRuntimeExports.jsx("button", { className: "danger", onClick: (event) => {
                        var _a2;
                        const row = event == null ? void 0 : event.currentTarget.closest("article");
                        const neighbor = (row == null ? void 0 : row.nextElementSibling) || (row == null ? void 0 : row.previousElementSibling);
                        (_a2 = (neighbor == null ? void 0 : neighbor.querySelector("button")) || closeHighlightsButton.current) == null ? void 0 : _a2.focus({ preventScroll: true });
                        setConfirmDeleteId(null);
                        deleteHighlight(hl.id);
                      }, children: tr("reader_delete_highlight") }) })
                    ] }, hl.id);
                  })
                ] })
              ]
            }
          ),
          error && /* @__PURE__ */ jsxRuntimeExports.jsxs(
            "div",
            {
              role: "alert",
              "aria-live": "assertive",
              style: { color: "#fca5a5", padding: "12px 16px", textAlign: "center" },
              children: [
                /* @__PURE__ */ jsxRuntimeExports.jsx("p", { children: tr(error) }),
                error === "reader_load_error" && !readingOnly && /* @__PURE__ */ jsxRuntimeExports.jsx(
                  "button",
                  {
                    type: "button",
                    onClick: () => {
                      var _a;
                      return (_a = window.pycmd) == null ? void 0 : _a.call(window, `incremento_pdf_repair_missing:${cardIdRef.current}`);
                    },
                    children: tr("reader_choose_replacement_pdf")
                  }
                )
              ]
            }
          ),
          colorPopoverHighlight && /* @__PURE__ */ jsxRuntimeExports.jsxs(
            "div",
            {
              ref: highlightColorPopoverRef,
              className: "incremento-pdf-highlight-color-popover",
              role: "dialog",
              "aria-label": tr("reader_annotation_appearance"),
              style: {
                position: "fixed",
                zIndex: 130,
                left: Math.max(8, Math.min(highlightColorPopover.x - 124, window.innerWidth - 256)),
                top: Math.max(8, Math.min(highlightColorPopover.y + 16, window.innerHeight - 310)),
                width: 248,
                maxWidth: "calc(100vw - 16px)",
                boxSizing: "border-box",
                maxHeight: "calc(100vh - 16px)",
                overflowY: "auto",
                padding: 10,
                borderRadius: 10,
                background: "#1f2937",
                color: "#f9fafb",
                border: "1px solid #64748b",
                boxShadow: "0 4px 16px rgba(0,0,0,0.35)"
              },
              children: [
                /* @__PURE__ */ jsxRuntimeExports.jsx("style", { children: `.incremento-pdf-highlight-color-popover button:focus-visible {
            outline: 2px solid #fff; outline-offset: 2px;
          }` }),
                annotationStyle(colorPopoverHighlight) !== null && /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
                  /* @__PURE__ */ jsxRuntimeExports.jsx("div", { style: { fontSize: 12, marginBottom: 6 }, children: tr("reader_annotation_style") }),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "div",
                    {
                      role: "group",
                      "aria-label": tr("reader_annotation_style"),
                      style: { display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4, marginBottom: 10 },
                      children: ANNOTATION_STYLES.map((style) => /* @__PURE__ */ jsxRuntimeExports.jsxs(
                        "button",
                        {
                          type: "button",
                          "aria-label": tr(`reader_style_${style}`),
                          title: tr(`reader_style_${style}`),
                          "aria-pressed": annotationStyle(colorPopoverHighlight) === style,
                          onClick: () => restyleHighlight(colorPopoverHighlight.id, style),
                          style: {
                            display: "flex",
                            alignItems: "center",
                            gap: 6,
                            minHeight: 34,
                            padding: "5px 6px",
                            fontSize: 12,
                            cursor: "pointer",
                            color: "inherit",
                            borderRadius: 5,
                            background: annotationStyle(colorPopoverHighlight) === style ? "#334155" : "transparent",
                            border: annotationStyle(colorPopoverHighlight) === style ? "1px solid #93c5fd" : "1px solid #64748b"
                          },
                          children: [
                            /* @__PURE__ */ jsxRuntimeExports.jsx("span", { "aria-hidden": "true", style: {
                              fontSize: 16,
                              lineHeight: "22px",
                              background: style === "highlight" ? highlightSolidColor(colorPopoverHighlight.color) : "transparent",
                              color: style === "highlight" ? "#111827" : "inherit",
                              textDecorationLine: style === "highlight" ? "none" : style === "strikeout" ? "line-through" : "underline",
                              textDecorationStyle: style === "squiggly" ? "wavy" : ["dashed", "dotted"].includes(style) ? style : "solid",
                              textDecorationColor: highlightSolidColor(colorPopoverHighlight.color),
                              textUnderlineOffset: 3
                            }, children: "Aa" }),
                            tr(`reader_style_${style}`)
                          ]
                        },
                        style
                      ))
                    }
                  )
                ] }),
                /* @__PURE__ */ jsxRuntimeExports.jsx("div", { style: { fontSize: 12, marginBottom: 8 }, children: tr("reader_choose_annotation_color") }),
                /* @__PURE__ */ jsxRuntimeExports.jsx("div", { style: { display: "flex", flexWrap: "wrap", gap: 4 }, children: Object.keys(HL_COLORS).map((color) => /* @__PURE__ */ jsxRuntimeExports.jsx(
                  "button",
                  {
                    type: "button",
                    title: tr("reader_highlight_color", { color: tr(`reader_color_${color}`) }),
                    "aria-label": tr("reader_highlight_color", { color: tr(`reader_color_${color}`) }),
                    "aria-pressed": highlightSolidColor(colorPopoverHighlight.color) === highlightSolidColor(color),
                    onClick: () => {
                      recolorHighlight(colorPopoverHighlight.id, color);
                      deactivateHighlightResize();
                      setHighlightColorPopover(null);
                    },
                    style: {
                      width: 24,
                      height: 24,
                      minWidth: 24,
                      padding: 0,
                      background: highlightSolidColor(color),
                      border: "1px solid rgba(255,255,255,0.6)",
                      borderRadius: "50%",
                      color: "#111827",
                      cursor: "pointer"
                    },
                    children: highlightSolidColor(colorPopoverHighlight.color) === highlightSolidColor(color) ? "✓" : ""
                  },
                  color
                )) }),
                /* @__PURE__ */ jsxRuntimeExports.jsx("button", { type: "button", onClick: () => {
                  openHighlightColorPicker(colorPopoverHighlight);
                  deactivateHighlightResize();
                  setHighlightColorPopover(null);
                }, style: {
                  marginTop: 8,
                  padding: "2px 6px",
                  background: "transparent",
                  border: "1px solid #94a3b8",
                  borderRadius: 4,
                  color: "inherit",
                  cursor: "pointer",
                  fontSize: 12
                }, children: tr("reader_more_colors") })
              ]
            }
          ),
          showHighlightControls && !colorPopoverHighlight && /* @__PURE__ */ jsxRuntimeExports.jsx(PdfHighlightTooltip, { tooltip: highlightTooltip }),
          /* @__PURE__ */ jsxRuntimeExports.jsx(
            PdfLinkPreview,
            {
              containerRef,
              pdfDocRef,
              links: linkAnnotations,
              tlLeft: renderInfo.tlLeft,
              sourcePage: page,
              documentToken: contentsGenerationRef.current,
              snapshotMode,
              disabled: !!resizingHighlightId,
              maxPage: previewMaxPage,
              pageLabels,
              appearance: pageAppearance,
              tr,
              zoom: linkPreviewZoom,
              onZoom: applyLinkPreviewZoom,
              size: linkPreviewSize,
              onResize: applyLinkPreviewSize
            }
          ),
          /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { display: "flex", alignItems: "flex-start" }, children: [
            /* @__PURE__ */ jsxRuntimeExports.jsxs(
              "div",
              {
                id: "pdf-canvas-wrapper",
                ref: containerRef,
                onClick: activateHighlightFromPageClick,
                onMouseMove: hoverHighlightAtClientPoint,
                onMouseLeave: leaveHighlightHover,
                style: {
                  position: "relative",
                  display: "block",
                  flex: 1,
                  minWidth: minViewerWidth || 0,
                  textAlign: "center",
                  background: pageAppearance.background
                },
                children: [
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "canvas",
                    {
                      ref: canvasARef,
                      id: "pdf-canvas-a",
                      style: {
                        display: "block",
                        margin: "0 auto",
                        pointerEvents: "none",
                        filter: pageAppearance.filter
                      }
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "canvas",
                    {
                      ref: canvasBRef,
                      id: "pdf-canvas-b",
                      style: {
                        display: "none",
                        position: "absolute",
                        top: 0,
                        left: "50%",
                        transform: "translateX(-50%)",
                        pointerEvents: "none",
                        filter: pageAppearance.filter
                      }
                    }
                  ),
                  showReadMarker && readMarkerRect && /* @__PURE__ */ jsxRuntimeExports.jsxs(
                    "div",
                    {
                      style: {
                        position: "absolute",
                        top: Math.max(8, readMarkerRect.y * renderInfo.scale + readMarkerRect.h * renderInfo.scale / 2 - 18),
                        left: Math.max(8, renderInfo.tlLeft + readMarkerRect.x * renderInfo.scale - 178),
                        zIndex: 4,
                        display: "inline-flex",
                        alignItems: "center",
                        gap: 10,
                        padding: "10px 12px 10px 10px",
                        borderRadius: 14,
                        background: "linear-gradient(135deg, rgba(8,145,178,0.96), rgba(14,116,144,0.96))",
                        color: "#ecfeff",
                        fontSize: 12,
                        fontWeight: 800,
                        letterSpacing: "0.05em",
                        textTransform: "uppercase",
                        border: "1px solid rgba(103,232,249,0.6)",
                        boxShadow: "0 10px 24px rgba(0,0,0,0.28)",
                        pointerEvents: "none"
                      },
                      title: (readAnchor == null ? void 0 : readAnchor.text) ? tr("reader_stopped_at", { text: readAnchor.text }) : tr("reader_stopping_page", { page: readPage }),
                      children: [
                        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: { fontSize: 26, lineHeight: 1 }, children: "↦" }),
                        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { children: tr("reader_read_marker") })
                      ]
                    }
                  ),
                  showReadMarker && !readMarkerRect && /* @__PURE__ */ jsxRuntimeExports.jsxs(
                    "div",
                    {
                      style: {
                        position: "absolute",
                        top: 18,
                        left: Math.max(10, renderInfo.tlLeft - 6),
                        zIndex: 4,
                        display: "inline-flex",
                        alignItems: "center",
                        gap: 10,
                        padding: "10px 12px 10px 10px",
                        borderRadius: 14,
                        background: "linear-gradient(135deg, rgba(8,145,178,0.96), rgba(14,116,144,0.96))",
                        color: "#ecfeff",
                        fontSize: 12,
                        fontWeight: 800,
                        letterSpacing: "0.05em",
                        textTransform: "uppercase",
                        border: "1px solid rgba(103,232,249,0.6)",
                        boxShadow: "0 10px 24px rgba(0,0,0,0.28)",
                        pointerEvents: "none"
                      },
                      title: tr("reader_stopping_page", { page: readPage }),
                      children: [
                        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { style: { fontSize: 26, lineHeight: 1 }, children: "↦" }),
                        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { children: tr("reader_read_marker") })
                      ]
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "div",
                    {
                      id: "pdf-link-layer",
                      "aria-hidden": !clickableLinks,
                      style: {
                        position: "absolute",
                        inset: 0,
                        zIndex: 3,
                        pointerEvents: "none"
                      },
                      children: linkAnnotations.map((link, index) => /* @__PURE__ */ jsxRuntimeExports.jsx(
                        "button",
                        {
                          type: "button",
                          "data-pdf-link-index": index,
                          tabIndex: clickableLinks ? 0 : -1,
                          "aria-label": link.label || (link.kind === "external" ? tr("reader_open_external_link") : tr("reader_go_to_page", { page: link.targetPage })),
                          title: link.label || (link.kind === "external" ? link.url : tr("reader_go_to_page", { page: link.targetPage })),
                          onClick: (event) => activatePdfLink(event, link),
                          style: {
                            position: "absolute",
                            left: renderInfo.tlLeft + link.left,
                            top: link.top,
                            width: link.width,
                            height: link.height,
                            minWidth: 0,
                            minHeight: 0,
                            margin: 0,
                            padding: 0,
                            borderRadius: 2,
                            border: clickableLinks ? "1px solid rgba(59,130,246,0.42)" : "none",
                            background: clickableLinks ? "rgba(59,130,246,0.07)" : "transparent",
                            color: "transparent",
                            cursor: clickableLinks ? "pointer" : "text",
                            pointerEvents: clickableLinks ? "auto" : "none"
                          }
                        },
                        `${link.kind}-${link.url || link.targetPage || ""}-${index}`
                      ))
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    PdfSelectionLayer,
                    {
                      language,
                      textLayerRef,
                      renderInfo,
                      onTextClick: activateHighlightAtClientPoint,
                      controlsRef,
                      markColor: hlColor,
                      onMarkSelection: showHighlightControls ? () => makeHighlight(window.getSelection(), hlColor) : null,
                      onAnnotateSelection: showHighlightControls ? () => makeHighlight(window.getSelection(), hlColor, true) : null
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    HighlightLayer,
                    {
                      nativeHighlightsVisible,
                      showHighlightControls,
                      showHighlightDeleteButtons,
                      language,
                      pageHighlights,
                      renderInfo,
                      deleteHighlight,
                      editHighlightNote,
                      editHighlightColor: openHighlightColorPicker,
                      activateHighlightResize,
                      resizingHighlightId,
                      beginHighlightResize,
                      moveHighlightResize,
                      endHighlightResize,
                      cancelHighlightResize,
                      focusedHighlightId
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    PdfSnapshotLayer,
                    {
                      mode: snapshotMode,
                      previewRef: snapPreviewRef,
                      onStart: handleSnapStart,
                      onMove: handleSnapMove,
                      onEnd: handleSnapEnd
                    }
                  ),
                  /* @__PURE__ */ jsxRuntimeExports.jsx(
                    "div",
                    {
                      ref: textLayerRef,
                      id: "pdf-text-layer",
                      style: {
                        position: "absolute",
                        top: 0,
                        left: 0,
                        overflow: "hidden",
                        lineHeight: 1,
                        zIndex: 2,
                        pointerEvents: "auto",
                        userSelect: "text",
                        WebkitUserSelect: "text",
                        cursor: "text"
                      }
                    }
                  )
                ]
              }
            ),
            /* @__PURE__ */ jsxRuntimeExports.jsx(
              PdfWritingMargin,
              {
                linksState: pageLinksState,
                tr,
                textLayer: textLayerRef,
                wrapper: containerRef,
                renderInfo
              }
            )
          ] })
        ]
      }
    );
  }
  function referenceActionLocation(requested, rendered) {
    if (!rendered || rendered.page !== requested.page || rendered.zoom !== requested.zoom || rendered.generation !== requested.generation) return null;
    return { page: rendered.page, zoom: rendered.zoom };
  }
  function referenceSelectionText(selection, layer) {
    if (!layer || !selection || selection.isCollapsed || !selection.rangeCount || !layer.contains(selection.getRangeAt(0).commonAncestorContainer)) return "";
    return selection.toString().slice(0, 6e3).trim();
  }
  function referenceRenderPlan(base, width, zoom, pixelRatio) {
    if (![base.width, base.height, width, zoom].every((value) => Number.isFinite(value) && value > 0)) {
      throw new RangeError("Invalid PDF page geometry");
    }
    const scale = Math.min(
      Math.min(width / base.width, 2) * Math.min(4, zoom),
      16384 / base.width,
      16384 / base.height
    );
    const w = base.width * scale, h = base.height * scale;
    const pixels = Math.min(
      Number.isFinite(pixelRatio) && pixelRatio > 0 ? pixelRatio : 1,
      2,
      8192 / w,
      8192 / h,
      Math.sqrt((8e6 - 32768) / (w * h))
    );
    return {
      scale,
      pixels,
      canvasWidth: Math.max(1, Math.ceil(w * pixels)),
      canvasHeight: Math.max(1, Math.ceil(h * pixels))
    };
  }
  function referenceRestoreRatio({ page, renderedPage, ratio, initial = null }) {
    const candidate = initial !== null ? initial : page === renderedPage ? ratio : 0;
    return Number.isFinite(candidate) ? Math.max(0, Math.min(1, candidate)) : 0;
  }
  function referenceScrollSnapshot(current, rendered, previous) {
    if (current.width !== rendered.width || current.height !== rendered.height) return previous;
    return current.extent > 0 ? Math.max(0, Math.min(1, current.top / current.extent)) : 0;
  }
  function referenceExcerptItemIndex(items, excerpt) {
    const normalize2 = (value) => String(value || "").normalize("NFKC").replace(/\s+/g, " ").trim().toLocaleLowerCase();
    const needle = normalize2(excerpt).slice(0, 320);
    if (!needle) return -1;
    let text = "";
    const ends = [];
    for (const item of items.slice(0, 2e4)) {
      text += normalize2(item.str) + " ";
      ends.push(text.length);
      if (text.length > 25e4) break;
    }
    const found = text.indexOf(needle);
    return found < 0 ? -1 : ends.findIndex((end) => end > found);
  }
  function createReferenceReader(onChange = () => {
  }) {
    let doc = null, task = null, generation = 0, searchGeneration = 0, closed = false;
    let page = 1, pages = 0, zoom = 1;
    const history = [];
    const state = () => ({ page, pages, zoom, generation, canBack: history.length > 0 });
    const notify = () => onChange(state());
    const navigate = (target, remember = true) => {
      if (closed || !Number.isInteger(target) || target < 1 || target > pages) return false;
      ++searchGeneration;
      if (target !== page && remember) {
        history.push(page);
        if (history.length > 50) history.shift();
      }
      page = target;
      notify();
      return true;
    };
    return {
      state,
      document: () => doc,
      navigate,
      back() {
        if (history.length) navigate(history.pop(), false);
      },
      setZoom(value) {
        if (!closed && doc && Number.isFinite(value)) {
          zoom = Math.max(0.25, Math.min(4, value));
          notify();
        }
      },
      async load(lib, url, startPage = 1, maxPage = 1e6, byteSource = null) {
        var _a, _b, _c, _d;
        const token = ++generation;
        ++searchGeneration;
        closed = false;
        doc = null;
        pages = 0;
        history.length = 0;
        page = Number.isInteger(startPage) ? Math.max(1, startPage) : 1;
        zoom = 1;
        notify();
        try {
          (_b = (_a = task == null ? void 0 : task.destroy()) == null ? void 0 : _a.catch) == null ? void 0 : _b.call(_a, () => {
          });
        } catch (_) {
        }
        const range = byteSource ? createPdfByteRangeTransport(
          lib,
          byteSource,
          window.pycmd,
          () => {
            var _a2, _b2;
            try {
              (_b2 = (_a2 = task == null ? void 0 : task.destroy()) == null ? void 0 : _a2.catch) == null ? void 0 : _b2.call(_a2, () => {
              });
            } catch (_) {
            }
          }
        ) : null;
        task = lib.getDocument({
          ...range ? {
            range,
            rangeChunkSize: byteSource.chunkSize,
            disableAutoFetch: true,
            disableStream: true
          } : { url },
          isEvalSupported: false,
          canvasMaxAreaInBytes: PDF_IMAGE_CANVAS_BYTES
        });
        try {
          const loaded = await task.promise;
          if (closed || token !== generation) {
            (_d = (_c = loaded.destroy()) == null ? void 0 : _c.catch) == null ? void 0 : _d.call(_c, () => {
            });
            return;
          }
          doc = loaded;
          pages = Math.max(1, Math.min(loaded.numPages, maxPage));
          page = Math.max(1, Math.min(Number.isInteger(startPage) ? startPage : 1, pages));
          notify();
        } catch (error) {
          if (!closed && token === generation) throw error;
        }
      },
      async find(raw) {
        const query = String(raw || "").trim().toLocaleLowerCase().slice(0, 200);
        if (!doc || !query || closed) return null;
        const token = ++searchGeneration, document2 = doc, start = page;
        for (let offset = 1; offset <= pages; offset++) {
          const target = (start - 1 + offset) % pages + 1;
          const pdfPage = await document2.getPage(target);
          if (closed || token !== searchGeneration || doc !== document2) return void 0;
          const content = await pdfPage.getTextContent();
          if (closed || token !== searchGeneration || doc !== document2) return void 0;
          let text = "";
          for (const item of content.items.slice(0, 2e4)) {
            text += String(item.str || "").slice(0, 25e4 - text.length) + " ";
            if (text.length >= 25e4) break;
          }
          if (text.toLocaleLowerCase().includes(query)) {
            navigate(target);
            return target;
          }
        }
        return null;
      },
      close() {
        var _a, _b;
        closed = true;
        ++generation;
        ++searchGeneration;
        try {
          (_b = (_a = task == null ? void 0 : task.destroy()) == null ? void 0 : _a.catch) == null ? void 0 : _b.call(_a, () => {
          });
        } catch (_) {
        }
        task = null;
        doc = null;
      }
    };
  }
  function ReferencePdfViewer() {
    const [config, setConfig] = reactExports.useState(null);
    const [state, setState] = reactExports.useState({ page: 1, pages: 0, zoom: 1 });
    const [query, setQuery] = reactExports.useState("");
    const [status, setStatus] = reactExports.useState("");
    const [width, setWidth] = reactExports.useState(600);
    const [label, setLabel] = reactExports.useState("");
    const [rendered, setRendered] = reactExports.useState(null);
    const [pickPending, setPickPending] = reactExports.useState(false);
    const [chosenSpot, setChosenSpot] = reactExports.useState(null);
    const [searchRender, setSearchRender] = reactExports.useState(0);
    const model = reactExports.useRef(null), host = reactExports.useRef(null), scroll = reactExports.useRef(null);
    const initialScroll = reactExports.useRef(null);
    const initialPoint = reactExports.useRef(null);
    const renderedPage = reactExports.useRef(0), pendingExcerpt = reactExports.useRef("");
    const savedScroll = reactExports.useRef(0), renderedSize = reactExports.useRef({ width: 0, height: 0 });
    if (!model.current) model.current = createReferenceReader(setState);
    const tr = createReaderLanguage((config == null ? void 0 : config.locale) || "en", config == null ? void 0 : config.custom_language).tr;
    const actionLocation = referenceActionLocation(state, rendered);
    const choosing = !!(config == null ? void 0 : config.choose_destination);
    const currentSpot = (chosenSpot == null ? void 0 : chosenSpot.page) === state.page && (chosenSpot == null ? void 0 : chosenSpot.generation) === state.generation ? chosenSpot : null;
    const send = (action, extra = {}) => {
      var _a;
      if (!config) return;
      if (["copy", "extract", "open", "pick"].includes(action) && !actionLocation) return;
      if (pickPending && action !== "close") return;
      const element = scroll.current;
      const ratio = element && element.scrollHeight > element.clientHeight ? element.scrollTop / (element.scrollHeight - element.clientHeight) : 0;
      (_a = window.pycmd) == null ? void 0 : _a.call(window, JSON.stringify({ action, page: state.page, zoom: state.zoom, scroll_ratio: ratio, ...extra }));
    };
    const pageLinksState = usePdfPageLinks({
      cardId: (config == null ? void 0 : config.card_id) || 0,
      page: state.page,
      generation: state.generation || 1,
      enabled: !choosing && !!actionLocation && !!(config == null ? void 0 : config.card_id),
      onCommand: (message) => {
        var _a;
        return send("page_links", {
          ...message,
          page_y: (_a = capturePdfDestination(scroll.current, host.current, window.getSelection())) == null ? void 0 : _a.page_y
        });
      }
    });
    reactExports.useEffect(() => {
      const start = (data) => {
        setConfig(data);
        initialScroll.current = data.scroll_ratio || 0;
        initialPoint.current = typeof data.page_y === "number" && data.page_y >= 0 && data.page_y <= 1 ? data.page_y : null;
        setChosenSpot(null);
        setPickPending(false);
        setRendered(null);
        setLabel("");
        setStatus("reader_link_preview_loading");
        pendingExcerpt.current = data.excerpt || "";
        window.pdfjsLib.GlobalWorkerOptions.workerSrc = data.worker;
        model.current.load(window.pdfjsLib, data.url, data.page, data.max_page, data.byte_range).catch(() => setStatus("reader_load_error"));
      };
      window.incrementoReferenceStart = start;
      window.incrementoReferencePickPending = setPickPending;
      if (window._incReferencePending) {
        start(window._incReferencePending);
        window._incReferencePending = null;
      }
      return () => {
        delete window.incrementoReferenceStart;
        delete window.incrementoReferencePickPending;
        model.current.close();
      };
    }, []);
    reactExports.useEffect(() => {
      if (!scroll.current) return;
      const observer = new ResizeObserver((entries) => setWidth(Math.max(100, entries[0].contentRect.width - 24)));
      observer.observe(scroll.current);
      return () => observer.disconnect();
    }, []);
    reactExports.useEffect(() => {
      var _a;
      const doc = model.current.document();
      setRendered(null);
      if (!doc || !host.current) {
        (_a = host.current) == null ? void 0 : _a.replaceChildren();
        return;
      }
      setStatus("reader_link_preview_loading");
      let retired = false, renderTask, textTask;
      const restoreRatio = referenceRestoreRatio({
        page: state.page,
        renderedPage: renderedPage.current,
        ratio: savedScroll.current,
        initial: initialScroll.current
      });
      const canvas = document.createElement("canvas"), text = document.createElement("div");
      doc.getPage(state.page).then(async (page) => {
        if (retired) return;
        const base = page.getViewport({ scale: 1 });
        const plan = referenceRenderPlan(base, width, state.zoom, window.devicePixelRatio || 1);
        const { scale, pixels } = plan;
        const viewport = page.getViewport({ scale });
        canvas.width = plan.canvasWidth;
        canvas.height = plan.canvasHeight;
        canvas.style.width = viewport.width + "px";
        canvas.style.height = viewport.height + "px";
        renderTask = page.render({
          canvasContext: canvas.getContext("2d"),
          viewport,
          transform: [pixels, 0, 0, pixels, 0, 0]
        });
        await renderTask.promise;
        if (retired) return;
        const wrapper = host.current;
        wrapper.style.width = viewport.width + "px";
        wrapper.style.height = viewport.height + "px";
        text.className = "textLayer";
        text.id = "pdf-text-layer";
        text.style.cssText = `position:absolute;inset:0;width:${viewport.width}px;height:${viewport.height}px;--scale-factor:${scale}`;
        wrapper.replaceChildren(canvas, text);
        textTask = new window.pdfjsLib.TextLayer({ textContentSource: page.streamTextContent(), container: text, viewport });
        textTask.render().then(async () => {
          if (retired) return;
          setRendered({ page: state.page, zoom: state.zoom, generation: state.generation });
          if (!pendingExcerpt.current) return;
          const content = await page.getTextContent();
          if (retired) return;
          const index = referenceExcerptItemIndex(content.items, pendingExcerpt.current);
          pendingExcerpt.current = "";
          const span = textTask.textDivs[index];
          if (span) {
            const top = span.getBoundingClientRect().top - scroll.current.getBoundingClientRect().top;
            scroll.current.scrollTop += top - 40;
          }
        }).catch(() => {
        });
        const ratio = initialPoint.current == null ? restoreRatio : pdfDestinationScrollRatio(initialPoint.current, viewport.height, scroll.current.clientHeight);
        scroll.current.scrollTop = ratio * Math.max(0, scroll.current.scrollHeight - scroll.current.clientHeight);
        savedScroll.current = ratio;
        renderedSize.current = { width: scroll.current.clientWidth, height: scroll.current.clientHeight };
        initialScroll.current = null;
        initialPoint.current = null;
        renderedPage.current = state.page;
        setStatus("");
      }).catch(() => {
        if (!retired) setStatus("reader_render_error");
      });
      doc.getPageLabels().then((labels) => {
        if (!retired) setLabel((labels == null ? void 0 : labels[state.page - 1]) || String(state.page));
      }).catch(() => {
      });
      return () => {
        retired = true;
        renderTask == null ? void 0 : renderTask.cancel();
        textTask == null ? void 0 : textTask.cancel();
      };
    }, [state.page, state.pages, state.zoom, state.generation, width, searchRender]);
    reactExports.useEffect(() => {
      if (!choosing || !currentSpot || !actionLocation || !host.current) return;
      const marker = document.createElement("div");
      marker.dataset.pdfDestination = String(currentSpot.page_y);
      marker.style.cssText = `position:absolute;left:0;right:0;top:${currentSpot.page_y * 100}%;border-top:2px solid #fbbf24;pointer-events:none;user-select:none;z-index:5;color:#181818;font-size:12px`;
      const label2 = document.createElement("span");
      label2.textContent = tr("reader_destination_marker");
      label2.style.cssText = "position:absolute;left:0;bottom:2px;background:#fbbf24;padding:2px 6px";
      marker.appendChild(label2);
      host.current.appendChild(marker);
      return () => marker.remove();
    }, [choosing, currentSpot, rendered]);
    reactExports.useEffect(() => {
      if (config) send("position");
    }, [config, state.page]);
    reactExports.useEffect(() => {
      window.incrementoHandleExtractShortcut = (index) => {
        var _a;
        if (choosing) return;
        const text = referenceSelectionText(window.getSelection(), (_a = host.current) == null ? void 0 : _a.querySelector("#pdf-text-layer"));
        if (text) send("extract", { index, text });
      };
      const handler = (event) => {
        if (event.key === "Escape") send("close");
        if ((event.metaKey || event.ctrlKey) && /^[1-4]$/.test(event.key)) {
          event.preventDefault();
          window.incrementoHandleExtractShortcut(Number(event.key) - 1);
          return;
        }
        if (["INPUT", "TEXTAREA"].includes(event.target.tagName)) return;
        if (pickPending) return;
        if (event.key === "ArrowRight") {
          event.preventDefault();
          model.current.navigate(state.page + 1);
        }
        if (event.key === "ArrowLeft") {
          event.preventDefault();
          model.current.navigate(state.page - 1);
        }
      };
      window.addEventListener("keydown", handler);
      return () => {
        window.removeEventListener("keydown", handler);
        delete window.incrementoHandleExtractShortcut;
      };
    });
    const confirmDestination = () => {
      var _a, _b;
      const selection = window.getSelection();
      const point = capturePdfDestination(scroll.current, host.current, selection);
      if (!point) return;
      const selected = referenceSelectionText(selection, (_a = host.current) == null ? void 0 : _a.querySelector("#pdf-text-layer"));
      send("pick", {
        ...point,
        page_y: selected ? point.page_y : (currentSpot == null ? void 0 : currentSpot.page_y) ?? point.page_y,
        passage: capturePdfPassage(host.current, (_b = host.current) == null ? void 0 : _b.querySelector("#pdf-text-layer"), selection)
      });
    };
    return /* @__PURE__ */ jsxRuntimeExports.jsxs("div", { style: { position: "fixed", inset: 0, overflow: "hidden", display: "flex", flexDirection: "column", color: "#eee", background: "#252525" }, children: [
      /* @__PURE__ */ jsxRuntimeExports.jsxs("nav", { "aria-label": tr("reader_reference_title"), style: { display: "flex", gap: 6, padding: 8, flexWrap: "wrap", alignItems: "center" }, children: [
        /* @__PURE__ */ jsxRuntimeExports.jsx("strong", { children: (config == null ? void 0 : config.title) || tr("reader_reference_title") }),
        /* @__PURE__ */ jsxRuntimeExports.jsx("button", { onClick: () => model.current.back(), disabled: pickPending || !state.canBack, children: tr("reader_jump_back") }),
        /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-label": tr("reader_previous_page"), disabled: pickPending || state.page <= 1, onClick: () => model.current.navigate(state.page - 1), children: "←" }),
        /* @__PURE__ */ jsxRuntimeExports.jsxs("label", { children: [
          tr("reader_page_number", { page: label || state.page }),
          " ",
          /* @__PURE__ */ jsxRuntimeExports.jsx(
            "input",
            {
              type: "number",
              min: "1",
              max: state.pages,
              value: state.page,
              disabled: pickPending,
              "aria-label": tr("reader_reference_page"),
              style: { width: 60 },
              onChange: (event) => model.current.navigate(Number(event.target.value))
            }
          ),
          " / ",
          state.pages
        ] }),
        /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-label": tr("reader_next_page"), disabled: pickPending || state.page >= state.pages, onClick: () => model.current.navigate(state.page + 1), children: "→" }),
        /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-label": tr("reader_zoom_out"), disabled: pickPending, onClick: () => {
          initialScroll.current = scroll.current.scrollTop / Math.max(1, scroll.current.scrollHeight - scroll.current.clientHeight);
          model.current.setZoom(state.zoom - 0.25);
        }, children: "−" }),
        /* @__PURE__ */ jsxRuntimeExports.jsxs("span", { children: [
          Math.round(state.zoom * 100),
          "%"
        ] }),
        /* @__PURE__ */ jsxRuntimeExports.jsx("button", { "aria-label": tr("reader_zoom_in"), disabled: pickPending, onClick: () => {
          initialScroll.current = scroll.current.scrollTop / Math.max(1, scroll.current.scrollHeight - scroll.current.clientHeight);
          model.current.setZoom(state.zoom + 0.25);
        }, children: "+" }),
        choosing ? /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
          /* @__PURE__ */ jsxRuntimeExports.jsx(
            "button",
            {
              disabled: pickPending || !actionLocation,
              onMouseDown: (event) => event.preventDefault(),
              onClick: confirmDestination,
              children: tr(pickPending ? "reader_destination_saving" : "reader_destination_confirm")
            }
          ),
          /* @__PURE__ */ jsxRuntimeExports.jsx("button", { onClick: () => send("close"), children: tr("reader_cancel") })
        ] }) : null
      ] }),
      choosing && /* @__PURE__ */ jsxRuntimeExports.jsx("p", { style: { margin: "0 8px 8px", color: "#d7e5f8" }, children: tr("reader_destination_hint") }),
      /* @__PURE__ */ jsxRuntimeExports.jsxs("form", { style: { display: "flex", gap: 8, padding: "0 8px 8px" }, onSubmit: async (event) => {
        event.preventDefault();
        setStatus("reader_reference_searching");
        if (pickPending) return;
        try {
          const found = await model.current.find(query);
          if (found !== void 0) setStatus(found ? "" : "reader_reference_no_match");
          if (found) {
            pendingExcerpt.current = query;
            setSearchRender((value) => value + 1);
          }
        } catch (_) {
          setStatus("reader_page_error");
        }
      }, children: [
        /* @__PURE__ */ jsxRuntimeExports.jsx("input", { "aria-label": tr("reader_reference_search"), disabled: pickPending, value: query, maxLength: 200, onChange: (event) => setQuery(event.target.value) }),
        /* @__PURE__ */ jsxRuntimeExports.jsx("button", { disabled: pickPending, children: tr("reader_reference_search") }),
        /* @__PURE__ */ jsxRuntimeExports.jsx("span", { role: "status", children: status ? tr(status) : "" })
      ] }),
      /* @__PURE__ */ jsxRuntimeExports.jsx(
        "div",
        {
          ref: scroll,
          tabIndex: "0",
          "aria-label": tr("reader_reference_title"),
          onScroll: (event) => {
            const el = event.currentTarget;
            savedScroll.current = referenceScrollSnapshot({
              width: el.clientWidth,
              height: el.clientHeight,
              top: el.scrollTop,
              extent: el.scrollHeight - el.clientHeight
            }, renderedSize.current, savedScroll.current);
          },
          style: { flex: 1, minHeight: 0, overflow: "auto", padding: 12 },
          children: /* @__PURE__ */ jsxRuntimeExports.jsx("div", { ref: host, onPointerUp: (event) => {
            if (!choosing || !actionLocation || pickPending || event.button !== 0) return;
            const point = capturePdfDestination(scroll.current, host.current, window.getSelection(), event.clientY);
            if (point) setChosenSpot({ ...point, page: state.page, generation: state.generation });
          }, style: { position: "relative", margin: "0 auto", background: "white" } })
        }
      ),
      !choosing && /* @__PURE__ */ jsxRuntimeExports.jsxs(
        "nav",
        {
          role: "toolbar",
          "aria-label": tr("reader_pdf_controls"),
          style: {
            position: "relative",
            display: "flex",
            alignItems: "center",
            flexWrap: "wrap",
            flexShrink: 0,
            gap: 6,
            padding: 8,
            borderTop: "1px solid #555"
          },
          children: [
            /* @__PURE__ */ jsxRuntimeExports.jsx(PdfPageLinks, { linksState: pageLinksState, tr }),
            /* @__PURE__ */ jsxRuntimeExports.jsx("button", { disabled: !actionLocation, onMouseDown: (event) => event.preventDefault(), onClick: () => send("copy"), children: tr("reader_copy_link_to_place") }),
            /* @__PURE__ */ jsxRuntimeExports.jsx("button", { disabled: !actionLocation, onMouseDown: (event) => event.preventDefault(), onClick: () => window.incrementoHandleExtractShortcut(0), children: tr("reader_extract") }),
            /* @__PURE__ */ jsxRuntimeExports.jsx("button", { onClick: () => send("pin"), children: tr("reader_reference_pin") }),
            /* @__PURE__ */ jsxRuntimeExports.jsx("button", { disabled: !actionLocation, onClick: () => send("open"), children: tr("reader_reference_open") }),
            /* @__PURE__ */ jsxRuntimeExports.jsx("button", { onClick: () => send("close"), children: tr("reader_close") })
          ]
        }
      )
    ] });
  }
  function SharedReferencePdfViewer() {
    const [config, setConfig] = reactExports.useState(null);
    const [generation, setGeneration] = reactExports.useState(0);
    reactExports.useEffect(() => {
      let current;
      const setSource = (data) => {
        window._pdfWorkerSrc = data.worker;
        window._pdfFileUrl = data.url;
        window._incPdfByteRange = data.byte_range || null;
      };
      const start = (data) => {
        const { pending, highlights } = sharedPdfReaderStartup(data);
        current = data;
        setSource(data);
        window._incPdfHighlights = highlights;
        window._pdfNativeHighlightsVisible = data.native_highlights_visible === true;
        window._incPdfPending = pending;
        setConfig(data);
        setGeneration((value) => value + 1);
      };
      window.incrementoReferenceStart = start;
      window.incrementoReferenceReload = start;
      window.incrementoReferenceRefresh = (data) => {
        var _a, _b;
        if (!current) {
          start(data);
          return;
        }
        if (data.card_id !== current.card_id || data.filename !== current.filename) return;
        const highlights = data.highlights || [];
        const nativeHighlightsVisible = data.native_highlights_visible === true;
        setSource(data);
        if (((_a = window._incPdfPending) == null ? void 0 : _a.cardId) === data.card_id) {
          window._incPdfHighlights = highlights;
          window._pdfNativeHighlightsVisible = nativeHighlightsVisible;
        } else if (!((_b = window.incrementoPdfRefresh) == null ? void 0 : _b.call(window, { cardId: data.card_id, highlights, nativeHighlightsVisible }))) {
          start(data);
        }
      };
      if (window._incReferencePending) {
        start(window._incReferencePending);
        window._incReferencePending = null;
      }
      return () => {
        delete window.incrementoReferenceStart;
        delete window.incrementoReferenceReload;
        delete window.incrementoReferenceRefresh;
      };
    }, []);
    if (!config) return null;
    const tr = createReaderLanguage(config.locale, config.custom_language).tr;
    const send = (action, location) => {
      var _a;
      return (_a = window.incrementoReferenceCommand) == null ? void 0 : _a.call(window, { action, ...location });
    };
    return /* @__PURE__ */ jsxRuntimeExports.jsx(PdfViewer, { readingOnly: true, referenceControls: ({ ready, copyLocation }) => /* @__PURE__ */ jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [
      /* @__PURE__ */ jsxRuntimeExports.jsx(
        "button",
        {
          disabled: !ready,
          onMouseDown: (event) => event.preventDefault(),
          onClick: () => {
            const location = copyLocation();
            if (location) send("copy", location);
          },
          children: tr("reader_copy_link_to_place")
        }
      ),
      /* @__PURE__ */ jsxRuntimeExports.jsx("button", { onClick: () => send("pin"), children: tr("reader_reference_pin") }),
      /* @__PURE__ */ jsxRuntimeExports.jsx("button", { disabled: !ready, onClick: () => send("open"), children: tr("reader_reference_open") }),
      /* @__PURE__ */ jsxRuntimeExports.jsx("button", { onClick: () => send("close"), children: tr("reader_close") })
    ] }) }, generation);
  }
  const CONTROL = 'button, [role="button"], [role="menuitem"], [role="tab"], input[type="button"], input[type="submit"]';
  function installButtonHoverHelp(root, { enabled, formatShortcut = (description, shortcut) => `${description} (${shortcut})` }) {
    const titles = /* @__PURE__ */ new WeakMap();
    const updateTitle = (event) => {
      var _a, _b;
      const control = (_b = (_a = event.target).closest) == null ? void 0 : _b.call(_a, CONTROL);
      if (!control || !root.contains(control)) return;
      const currentTitle = control.getAttribute("title");
      const previous = titles.get(control);
      const authoredTitle = (previous == null ? void 0 : previous.generated) === currentTitle ? previous.authored : currentTitle;
      const description = (control.getAttribute("data-hover-description") || authoredTitle || control.getAttribute("aria-description") || control.getAttribute("aria-label") || control.tagName === "INPUT" && control.value || control.textContent || "").trim();
      const shortcut = control.getAttribute("data-hover-shortcut") || control.getAttribute("aria-keyshortcuts");
      const generated = !enabled() ? "" : shortcut && description ? formatShortcut(description, shortcut) : description;
      if (generated !== currentTitle) {
        control.setAttribute("title", generated);
        titles.set(control, { authored: authoredTitle, generated });
      }
    };
    root.addEventListener("pointerover", updateTitle, true);
    root.addEventListener("focusin", updateTitle, true);
    return () => {
      root.removeEventListener("pointerover", updateTitle, true);
      root.removeEventListener("focusin", updateTitle, true);
    };
  }
  const container = document.getElementById("pdf-react-root");
  if (container) {
    installButtonHoverHelp(container, { enabled: () => window._incButtonHoverHelpEnabled !== false });
    const reference = new URLSearchParams(window.location.search).get("reference");
    clientExports.createRoot(container).render(reference === "reader" ? /* @__PURE__ */ jsxRuntimeExports.jsx(SharedReferencePdfViewer, {}) : reference === "1" ? /* @__PURE__ */ jsxRuntimeExports.jsx(ReferencePdfViewer, {}) : /* @__PURE__ */ jsxRuntimeExports.jsx(PdfViewer, {}));
  }
})();
//# sourceMappingURL=pdf_viewer.js.map

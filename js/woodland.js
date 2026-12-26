/*
 * Woodland UI behaviours. Plain JavaScript, no dependencies.
 *
 * Load js/woodland-foliage.js first if the page has leaves, then this file:
 *   <script src="js/woodland-foliage.js" defer></script>
 *   <script src="js/woodland.js" defer></script>
 *
 * On DOMContentLoaded it wires up everything already in the page:
 *   - foliage: draws leaves into .wl-foliage-spot elements: the tree of the wood each grows on
 *     (walnut, maple, oak, pine, birch or cherry), or the kit's own vine, and draws them again
 *     when the wood changes
 *   - the breeze: leaves sway when the pointer brushes past or a zone scrolls,
 *     and now and then a soft gust crosses them on its own
 *   - tilt: on a phone or tablet, leaves hang toward the ground as it turns and swing as it moves
 *   - menus: menu bars and menu buttons ([aria-haspopup="menu"])
 *   - tabs: [role="tablist"] (folder, segmented and quiet tabs)
 *   - ranges: keeps the felt fill of .wl-range in step with its input
 *   - [data-wl-dismiss] buttons and the .wl-fav leaf toggle
 *
 * Woodland.init(root) wires up markup you add later.
 */
(function () {
  'use strict';

  var Woodland = window.Woodland = window.Woodland || {};
  var reducedQuery = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;

  function each(root, selector, fn) {
    Array.prototype.forEach.call(root.querySelectorAll(selector), fn);
  }
  function emit(el, name, detail) {
    el.dispatchEvent(new CustomEvent(name, { bubbles: true, detail: detail }));
  }

  /* ------------------------------------------------------------------ */
  /* Foliage                                                            */
  /* ------------------------------------------------------------------ */

  var plantCount = 0;

  // The tree a spot grows: named by the nearest data-wl-tree, or else by the nearest data-wl-wood.
  // With no wood named, the wood is the kit's walnut, so walnut grows. A wood without a tree of its
  // own, such as one you add, grows the kit's vine.
  function treeOf(el) {
    var data = window.WoodlandFoliage;
    // Inside a shadow root, closest stops at the root: then the page's own wood counts.
    var n = (el && el.closest && el.closest('[data-wl-tree], [data-wl-wood]')) || document.documentElement;
    var name = n.getAttribute('data-wl-tree') || n.getAttribute('data-wl-wood') || 'walnut';
    return data && data.defs && data.defs[name] ? name : 'vine';
  }

  // Draws leaves into one .wl-foliage-spot, or draws them again if its tree has changed. Every
  // copy gets its own id prefix so the gradients and leaf shapes of one never clash with another's.
  function plant(spot) {
    var data = window.WoodlandFoliage;
    var kind = spot.getAttribute('data-wl-foliage');
    if (!data || !data[kind]) return;
    var tree = treeOf(spot);
    if (spot.__wlPlanted && spot.__wlTree === tree) return;
    var art = data[kind], extras = art.extras[tree];
    var prefix = 'wl' + (++plantCount) + kind.charAt(0) + '-';
    var markup = (data.defs[tree] + art.parts.map(function (part) {
      return typeof part === 'number' ? extras[part] : part;
    }).join('')).split(data.token).join(prefix);
    spot.setAttribute('aria-hidden', 'true');
    spot.innerHTML = '<svg class="wl-foliage wl-foliage--' + tree + '" xmlns="http://www.w3.org/2000/svg" width="' + art.w + '" height="' + art.h +
      '" viewBox="0 0 ' + art.w + ' ' + art.h + '" focusable="false">' + markup + '</svg>';
    spot.__wlPlanted = true;
    spot.__wlTree = tree;
    // New leaves hang the way the old ones did.
    if (tiltLean.x || tiltLean.y) lean(tiltLean.x, tiltLean.y, true);
  }

  Woodland.foliage = {
    // 'walnut' | 'maple' | 'oak' | 'pine' | 'birch' | 'cherry' | 'vine': what grows on an element.
    treeOf: treeOf,
    // Draws again any leaves in root whose tree has changed, e.g. after you change data-wl-tree.
    // Changes of wood through js/woodland-woods.js do this for you. Leaves not yet drawn are left
    // for Woodland.init.
    refresh: function (root) {
      root = root || document;
      if (root.nodeType === 1 && root.matches('.wl-foliage-spot') && root.__wlPlanted) plant(root);
      each(root, '.wl-foliage-spot[data-wl-foliage]', function (spot) {
        if (spot.__wlPlanted) plant(spot);
      });
    }
  };

  /* ------------------------------------------------------------------ */
  /* The breeze                                                         */
  /* ------------------------------------------------------------------ */

  // The setting is one of 'device' (follow prefers-reduced-motion), 'always' or 'never'.
  var STORE_KEY = 'woodland-breeze';
  var PREFS = ['device', 'always', 'never'];

  function readPref() {
    try {
      var v = window.localStorage.getItem(STORE_KEY);
      return PREFS.indexOf(v) >= 0 ? v : 'device';
    } catch (e) {
      return memoryPref;
    }
  }
  var memoryPref = 'device';

  // Gusts now and then are a second, separate choice: on unless the person turns them off.
  // They only blow while the breeze itself is on.
  var GUST_KEY = 'woodland-breeze-gusts';
  var memoryGusts = true;

  function readGusts() {
    try {
      var v = window.localStorage.getItem(GUST_KEY);
      return v === 'off' ? false : v === 'on' ? true : memoryGusts;
    } catch (e) {
      return memoryGusts;
    }
  }

  var wind = 1;

  var breeze = Woodland.breeze = {
    getPreference: readPref,
    setPreference: function (value) {
      if (PREFS.indexOf(value) < 0) throw new Error('Woodland breeze preference must be device, always or never');
      memoryPref = value;
      try { window.localStorage.setItem(STORE_KEY, value); } catch (e) { /* private mode: keep it for this page */ }
      breezeChanged();
    },
    // True when leaves may move right now.
    isOn: function () {
      var pref = readPref();
      if (pref === 'never') return false;
      if (pref === 'always') return true;
      return !(reducedQuery && reducedQuery.matches);
    },
    getGusts: readGusts,
    setGusts: function (on) {
      memoryGusts = !!on;
      try { window.localStorage.setItem(GUST_KEY, on ? 'on' : 'off'); } catch (e) { /* private mode: keep it for this page */ }
      breezeChanged();
    },
    // How windy it is: 1 is a still day (the default), up to 3 for a gale; js/woodland-seasons.js
    // sets it from the weather. Above 1, gusts come more often and blow harder, and between
    // them the leaves keep fluttering.
    setWind: function (value) {
      var w = Math.max(0.5, Math.min(3, Number(value) || 1));
      if (w === wind) return;
      var rising = w > wind;
      wind = w;
      if (started) {
        scheduleGust(rising);
        flutter();
      }
    },
    getWind: function () {
      return wind;
    },
    // Sends one gust across the leaves in view, like the ones that come now and then.
    // Does nothing, and returns false, while the breeze or gusts are off.
    stir: function () {
      return stir();
    },
    deviceAsksForLessMotion: function () {
      return !!(reducedQuery && reducedQuery.matches);
    },
    // Stops every leaf where it is and lets it settle.
    calm: function () {
      each(document, '.wl-leaf', function (el) {
        if (el.getAnimations) el.getAnimations().forEach(function (a) { a.cancel(); });
      });
    },
    // Sends a gust through the leaves. Mostly for scripts; pointer moves and scrolls call it for you.
    // x, y: where it starts (viewport px). vx, vy: its direction and speed (px per ms).
    // options.radius: how far it reaches (default 84). options.zone: only leaves in that zone.
    gust: function (x, y, vx, vy, options) {
      gust(x, y, vx, vy, (options && options.radius) || 84, options && options.zone);
    }
  };

  function breezeChanged() {
    if (!breeze.isOn()) {
      breeze.calm();
      lean(0, 0);
    } else if (tiltRaw && !tiltFrameId) {
      tiltFrameId = requestAnimationFrame(tiltFrame);
    }
    emit(document, 'wl-breezechange', { preference: readPref(), on: breeze.isOn(), gusts: readGusts(), tilt: tiltStatus });
  }
  if (reducedQuery) {
    if (reducedQuery.addEventListener) reducedQuery.addEventListener('change', breezeChanged);
    else if (reducedQuery.addListener) reducedQuery.addListener(breezeChanged);
  }

  // Each leaf is <g class="wl-leaf" data-m="x y ux uy length">: its stem in viewBox units,
  // the unit vector from stem to tip, and its length. Read once per drawing and cached.
  function leavesOf(svg) {
    if (!svg.__wlLeaves) {
      var vb = svg.viewBox.baseVal;
      var spot = svg.parentNode;
      svg.__wlLeaves = {
        w: vb.width,
        h: vb.height,
        flip: !!(spot && spot.hasAttribute && spot.hasAttribute('data-wl-flip')),
        zone: spot && spot.getAttribute ? spot.getAttribute('data-wl-zone') : null,
        list: Array.prototype.map.call(svg.querySelectorAll('.wl-leaf'), function (el) {
          var m = el.getAttribute('data-m').split(' ').map(Number);
          return { el: el, x: m[0], y: m[1], ux: m[2], uy: m[3], L: m[4], t: -1e4 };
        })
      };
    }
    return svg.__wlLeaves;
  }

  // A damped swing: out, back past rest, and a few smaller swings until it settles.
  var SWING = [0, 1, -0.6, 0.36, -0.18, 0.07, 0];
  var SWING_AT = [0, 0.13, 0.31, 0.49, 0.67, 0.84, 1];

  function kick(leaf, degrees, delay) {
    var el = leaf.el;
    if (!el.animate || el.getAnimations().length > 1) return;
    el.animate(SWING.map(function (v, i) {
      return { offset: SWING_AT[i], transform: 'rotate(' + (v * degrees).toFixed(2) + 'deg)', easing: 'ease-in-out' };
    }), { duration: 1300 + leaf.L * 18, delay: delay, composite: 'add' });
  }

  // A season can hide leaves (bare branches in winter, flowers outside spring); those keep still.
  function shown(el) {
    return el.getClientRects().length > 0;
  }

  // Leaves turn away from a push: the cross product of leaf and push says which way.
  // strength runs from 0 to 1; a quick brush close by is 1.
  function push(leaf, nx, ny, strength, delay) {
    var c = leaf.ux * ny - leaf.uy * nx;
    var dir = c > 0.08 ? 1 : c < -0.08 ? -1 : (Math.random() < 0.5 ? -1 : 1);
    var size = Math.min(1.35, Math.max(0.75, 46 / leaf.L));
    kick(leaf, dir * strength * size * (0.6 + 0.4 * Math.min(1, Math.abs(c) * 1.6)) * 15, delay);
  }

  function gust(px, py, vx, vy, radius, zone) {
    if (!breeze.isOn()) return;
    var speed = Math.hypot(vx, vy) || 1;
    var now = performance.now();
    each(document, '.wl-foliage', function (svg) {
      var lv = leavesOf(svg);
      if (zone && lv.zone !== zone) return;
      var r = svg.getBoundingClientRect();
      if (!r.width) return;
      if (!zone && (px < r.left - radius || px > r.right + radius || py < r.top - radius || py > r.bottom + radius)) return;
      var sx = r.width / lv.w, sy = r.height / lv.h;
      var nx = (lv.flip ? -vx : vx) / speed, ny = vy / speed;
      lv.list.forEach(function (leaf) {
        var lx = r.left + (lv.flip ? lv.w - leaf.x : leaf.x) * sx;
        var ly = r.top + leaf.y * sy;
        var d = zone ? 0 : Math.hypot(px - lx, py - ly);
        if (d > radius || now - leaf.t < (zone ? 560 : 380) || !shown(leaf.el)) return;
        leaf.t = now;
        var near = zone ? 0.5 + Math.random() * 0.5 : 1 - (d / radius) * 0.65;
        var power = Math.min(1, 0.3 + speed * 0.55);
        push(leaf, nx, ny, power * near, zone ? (ly - r.top) * 0.8 + Math.random() * 160 : d * 2.2);
      });
    });
  }

  // A gust now and then: a soft wave of wind crosses the window, usually from the left,
  // and reaches each leaf in turn. It is gentler than a brush, and not every leaf catches it.
  function stir() {
    if (!breeze.isOn() || !readGusts()) return false;
    var harder = wind > 1 ? 1 + (wind - 1) * 0.55 : wind;
    var fromLeft = Math.random() < (wind > 1.2 ? 0.88 : 0.7);
    var travel = (0.7 + Math.random() * 0.4) * Math.max(1, 1 + (wind - 1) * 0.5); // px per ms
    var strength = Math.min(1.15, (0.35 + Math.random() * 0.3) * harder); // a quick brush is 1
    var lift = (Math.random() - 0.5) * 0.5;     // blowing a little up or down
    var len = Math.hypot(1, lift);
    var vw = window.innerWidth, vh = window.innerHeight, now = performance.now();
    each(document, '.wl-foliage', function (svg) {
      var r = svg.getBoundingClientRect();
      if (!r.width || r.bottom < 0 || r.top > vh || r.right < 0 || r.left > vw) return;
      var lv = leavesOf(svg);
      var sx = r.width / lv.w;
      var nx = ((fromLeft ? 1 : -1) * (lv.flip ? -1 : 1)) / len, ny = lift / len;
      lv.list.forEach(function (leaf) {
        if (now - leaf.t < 380 || Math.random() < 0.15 || !shown(leaf.el)) return;
        leaf.t = now;
        var lx = r.left + (lv.flip ? lv.w - leaf.x : leaf.x) * sx;
        var reach = Math.max(0, fromLeft ? lx : vw - lx);
        push(leaf, nx, ny, strength * (0.6 + Math.random() * 0.4), reach / travel + Math.random() * 140);
      });
    });
    return true;
  }

  // On a still day the first gust comes a few seconds after the page opens, then one every 10 to
  // 24 seconds; wind shortens the wait. None blow while the page is hidden, or on a page marked
  // data-wl-gusts="off" (on <html> or <body>).
  function gustsWelcome() {
    var off = document.documentElement.getAttribute('data-wl-gusts') === 'off' ||
      (document.body && document.body.getAttribute('data-wl-gusts') === 'off');
    return !off && document.visibilityState !== 'hidden';
  }
  var gustTimer = null;
  function scheduleGust(first) {
    clearTimeout(gustTimer);
    var wait = (first ? 4000 + Math.random() * 5000 : 10000 + Math.random() * 14000) / (wind * wind);
    gustTimer = setTimeout(function () {
      if (gustsWelcome()) stir();
      scheduleGust(false);
    }, wait);
  }

  // In wind and storms a few leaves flutter between the gusts.
  var flutterTimer = null;
  function flutter() {
    clearTimeout(flutterTimer);
    if (wind <= 1.2) return;
    flutterTimer = setTimeout(function () {
      if (breeze.isOn() && readGusts() && gustsWelcome()) rustle(Math.round((wind - 1) * 2.5));
      flutter();
    }, 220 + Math.random() * 260);
  }
  function rustle(count) {
    var vw = window.innerWidth, vh = window.innerHeight, now = performance.now(), loose = [];
    each(document, '.wl-foliage', function (svg) {
      var r = svg.getBoundingClientRect();
      if (!r.width || r.bottom < 0 || r.top > vh || r.right < 0 || r.left > vw) return;
      var lv = leavesOf(svg);
      lv.list.forEach(function (leaf) {
        if (now - leaf.t >= 380) loose.push({ leaf: leaf, flip: lv.flip });
      });
    });
    while (count > 0 && loose.length) {
      var pick = loose.splice(Math.floor(Math.random() * loose.length), 1)[0];
      if (!shown(pick.leaf.el)) continue;
      count--;
      pick.leaf.t = now;
      var lift = (Math.random() - 0.5) * 0.6;
      push(pick.leaf, (pick.flip ? -1 : 1) / Math.hypot(1, lift), lift / Math.hypot(1, lift),
        (0.12 + Math.random() * 0.16) * (1 + (wind - 1) * 0.4), Math.random() * 120);
    }
  }

  var lastPointer = null;
  function onPointerMove(e) {
    var now = performance.now(), last = lastPointer;
    lastPointer = { x: e.clientX, y: e.clientY, t: now };
    if (!last || now - last.t > 150 || !breeze.isOn()) return;
    var dt = Math.max(8, now - last.t);
    var vx = (e.clientX - last.x) / dt, vy = (e.clientY - last.y) / dt;
    if (Math.hypot(vx, vy) < 0.05) return;
    gust(e.clientX, e.clientY, vx, vy, 84);
  }

  // Scrolling anything marked data-wl-zone="name" (or the page itself, as zone "page")
  // stirs the leaves of the spots with the same data-wl-zone.
  var lastScroll = new WeakMap();
  function onScroll(e) {
    var el = e.target === document ? document.scrollingElement : e.target;
    if (!el || !el.getAttribute) return;
    var zone = el === document.scrollingElement ? 'page' : el.getAttribute('data-wl-zone');
    if (!zone) return;
    var now = performance.now(), top = el.scrollTop, last = lastScroll.get(el);
    lastScroll.set(el, { top: top, t: now });
    if (!last || top === last.top || now - last.t > 400 || !breeze.isOn()) return;
    var v = Math.max(-2, Math.min(2, (top - last.top) / Math.max(16, now - last.t)));
    gust(0, 0, v > 0 ? 0.5 : -0.5, -v, 1e9, zone);
  }

  /* ------------------------------------------------------------------ */
  /* Tilt                                                               */
  /* ------------------------------------------------------------------ */

  // On a phone or tablet the leaves hang a little toward the ground as it turns, and swing when it
  // turns quickly, as long as the breeze is on. The choice is kept as 'on' or 'off'. With none made,
  // tilt is on wherever the browser shares it without asking. Safari on iPhone and iPad asks the
  // person first, and only from a tap, so there tilt waits for setTilt(true) from a tap; the Motion
  // settings in demos/breeze.html have a switch for it. Once it is allowed, later pages ask again
  // quietly, or on the person's first tap if Safari has forgotten. Browsers only share the tilt with
  // pages served over HTTPS.
  var TILT_KEY = 'woodland-breeze-tilt';
  var RAD = Math.PI / 180;
  var Orientation = window.DeviceOrientationEvent;
  var tiltAsks = !!(Orientation && typeof Orientation.requestPermission === 'function');
  var memoryTilt = null;
  var tiltWanted = false, tiltStatus = 'off', tiltListening = false, tiltTapArmed = false;
  var tiltTimer = null, tiltFrameId = 0, tiltKickAt = 0;
  var tiltRaw = null, tiltSmooth = null, tiltLean = { x: 0, y: 0 };

  function readTilt() {
    try {
      var v = window.localStorage.getItem(TILT_KEY);
      return v === 'on' || v === 'off' ? v : memoryTilt;
    } catch (e) {
      return memoryTilt;
    }
  }
  function storeTilt(v) {
    memoryTilt = v;
    try { window.localStorage.setItem(TILT_KEY, v); } catch (e) { /* private mode: keep it for this page */ }
  }
  function tiltPossible() {
    return !!Orientation && window.isSecureContext !== false;
  }

  function setTiltStatus(status) {
    if (status !== tiltStatus) {
      tiltStatus = status;
      if (status !== 'on' && status !== 'waiting') {
        tiltRaw = tiltSmooth = null;
        lean(0, 0);
      }
      breezeChanged();
    }
    return status;
  }

  // Listens, and asks the browser if it has a way to ask. Any reading turns tilt on, whatever the
  // answer said. tapLater: if the browser needs a tap to ask, ask on the person's next tap.
  function startTilt(tapLater) {
    if (!tiltPossible()) return Promise.resolve(setTiltStatus('unavailable'));
    if (!tiltListening) {
      tiltListening = true;
      window.addEventListener('deviceorientation', onOrientation);
    }
    if (!tiltAsks) {
      waitForReading();
      return Promise.resolve(tiltStatus);
    }
    var asked;
    try {
      asked = Orientation.requestPermission();
    } catch (e) {
      asked = Promise.reject(e);
    }
    return Promise.resolve(asked).then(function (answer) {
      if (!tiltWanted || tiltRaw) return tiltStatus;
      if (answer === 'granted') return waitForReading();
      if (answer === 'denied') return setTiltStatus('denied');
      return needTap(tapLater);   // 'prompt': asked without a tap
    }, function () {
      if (!tiltWanted || tiltRaw) return tiltStatus;
      return needTap(tapLater);   // Safari's answer without a tap
    });
  }

  function needTap(tapLater) {
    if (tapLater) armTiltTap();
    return setTiltStatus('ask');
  }

  function armTiltTap() {
    if (tiltTapArmed) return;
    tiltTapArmed = true;
    document.addEventListener('click', function retry() {
      document.removeEventListener('click', retry, true);
      tiltTapArmed = false;
      if (tiltWanted && tiltStatus === 'ask') startTilt(false);
    }, true);
  }

  // A computer without the sensor sends nothing, or one empty reading.
  function waitForReading() {
    if (tiltRaw) return tiltStatus;
    clearTimeout(tiltTimer);
    tiltTimer = setTimeout(function () {
      if (tiltStatus === 'waiting') setTiltStatus('unavailable');
    }, 3000);
    return setTiltStatus('waiting');
  }

  function stopTilt() {
    if (tiltListening) window.removeEventListener('deviceorientation', onOrientation);
    tiltListening = false;
    clearTimeout(tiltTimer);
  }

  function screenAngle() {
    var o = window.screen && window.screen.orientation;
    if (o && typeof o.angle === 'number') return o.angle;
    return typeof window.orientation === 'number' ? window.orientation : 0;
  }

  function onOrientation(e) {
    if (e.beta == null || e.gamma == null) {
      if (tiltStatus === 'waiting') setTiltStatus('unavailable');
      return;
    }
    clearTimeout(tiltTimer);
    // The ground's pull, seen in the plane of the screen: 0, 1 is straight down the page, and its
    // length is how upright the screen stands (0 when it lies flat).
    var b = e.beta * RAD, g = e.gamma * RAD, a = screenAngle() * RAD;
    var x = Math.cos(b) * Math.sin(g), y = Math.sin(b);
    tiltRaw = { x: x * Math.cos(a) + y * Math.sin(a), y: y * Math.cos(a) - x * Math.sin(a) };
    if (tiltStatus !== 'on') setTiltStatus('on');
    if (!tiltFrameId) tiltFrameId = requestAnimationFrame(tiltFrame);
  }

  function tiltFrame(now) {
    tiltFrameId = 0;
    var raw = tiltRaw;
    if (!raw) return;
    var s = tiltSmooth;
    if (!s || now - s.t > 250) s = tiltSmooth = { x: raw.x, y: raw.y, t: now };
    // Follow the readings over about a seventh of a second, so a steady hand doesn't shake the leaves.
    var dt = Math.max(1, now - s.t);
    var k = 1 - Math.exp(-dt / 140);
    var dx = (raw.x - s.x) * k, dy = (raw.y - s.y) * k;
    s.x += dx;
    s.y += dy;
    s.t = now;
    var on = breeze.isOn();
    // A quick turn swings the leaves the way the pull moved across the screen.
    var moved = Math.hypot(dx, dy), speed = moved / dt * 1000;
    if (on && speed > 0.45 && now - tiltKickAt > 220) {
      tiltKickAt = now;
      swing(dx / moved, dy / moved, Math.min(1, 0.2 + (speed - 0.45) * 0.6));
    }
    // And they hang toward the ground, by how far its pull is from straight down the page.
    if (on) lean(s.x, s.y - Math.hypot(s.x, s.y));
    else lean(0, 0);
    if (Math.abs(raw.x - s.x) + Math.abs(raw.y - s.y) > 0.002) tiltFrameId = requestAnimationFrame(tiltFrame);
  }

  // Swings the leaves in view, as a gust would, with the push pointing nx, ny on the screen.
  function swing(nx, ny, strength) {
    var vw = window.innerWidth, vh = window.innerHeight, now = performance.now();
    each(document, '.wl-foliage', function (svg) {
      var r = svg.getBoundingClientRect();
      if (!r.width || r.bottom < 0 || r.top > vh || r.right < 0 || r.left > vw) return;
      var lv = leavesOf(svg);
      lv.list.forEach(function (leaf) {
        if (now - leaf.t < 380 || !shown(leaf.el)) return;
        leaf.t = now;
        push(leaf, lv.flip ? -nx : nx, ny, strength * (0.7 + Math.random() * 0.3), Math.random() * 90);
      });
    });
  }

  // Leans every leaf by the pull x, y away from straight down. Each leaf turns by how much the pull
  // crosses it, so hanging leaves follow the ground and upright ones droop the same way; the
  // stylesheet does the sum (.wl-foliage.wl-tilt .wl-leaf) from --wl-tilt-x/-y and the leaf's own
  // --wl-lx/-ly.
  function lean(x, y, again) {
    x = Math.round(x * 500) / 500;
    y = Math.round(y * 500) / 500;
    if (!again && x === tiltLean.x && y === tiltLean.y) return;
    tiltLean = { x: x, y: y };
    each(document, '.wl-foliage', function (svg) {
      var lv = leavesOf(svg);
      if (!x && !y) {
        svg.classList.remove('wl-tilt');
        return;
      }
      if (!lv.leans) {
        lv.leans = true;
        lv.list.forEach(function (leaf) {
          var size = Math.min(1.35, Math.max(0.75, 46 / leaf.L));
          leaf.el.style.setProperty('--wl-lx', (leaf.ux * size).toFixed(3));
          leaf.el.style.setProperty('--wl-ly', (leaf.uy * size).toFixed(3));
        });
      }
      svg.style.setProperty('--wl-tilt-x', String(lv.flip ? -x : x));
      svg.style.setProperty('--wl-tilt-y', String(y));
      svg.classList.add('wl-tilt');
    });
  }

  function initTilt() {
    var choice = readTilt();
    if (!tiltPossible()) {
      tiltStatus = 'unavailable';
    } else if (choice === 'off') {
      tiltStatus = 'off';
    } else {
      tiltWanted = true;
      tiltStatus = tiltAsks ? 'ask' : 'waiting';
      startTilt(choice === 'on');
    }
  }

  // 'on' (the leaves follow the tilt), 'waiting' (on, before the first reading), 'off', 'ask' (the
  // browser asks first: call setTilt(true) from a tap), 'denied' (the person said no) or
  // 'unavailable' (no sensor, or a page not served over HTTPS).
  breeze.getTilt = function () {
    return tiltStatus;
  };
  // Turns tilt on or off and keeps the choice. On iPhone and iPad call it from a tap, so Safari can
  // ask. Returns a promise of the new state, as getTilt gives it.
  breeze.setTilt = function (on) {
    tiltWanted = !!on;
    if (!on) {
      storeTilt('off');
      stopTilt();
      return Promise.resolve(setTiltStatus('off'));
    }
    return startTilt(false).then(function (status) {
      if (status === 'on' || status === 'waiting') storeTilt('on');
      return status;
    });
  };

  /* ------------------------------------------------------------------ */
  /* Menus                                                              */
  /* ------------------------------------------------------------------ */

  function menuOf(trigger) {
    var id = trigger.getAttribute('aria-controls');
    if (id) return document.getElementById(id);
    var next = trigger.nextElementSibling;
    return next && next.getAttribute('role') === 'menu' ? next : null;
  }
  function itemsOf(menu) {
    return Array.prototype.filter.call(menu.querySelectorAll('[role^="menuitem"]'), function (el) {
      return !el.disabled && el.closest('[role="menu"]') === menu;
    });
  }
  function openTriggers() {
    return Array.prototype.slice.call(document.querySelectorAll('[aria-haspopup="menu"][aria-expanded="true"]'));
  }
  function setOpen(trigger, open) {
    var menu = menuOf(trigger);
    if (!menu) return;
    trigger.setAttribute('aria-expanded', open ? 'true' : 'false');
    trigger.classList.toggle('is-open', open);
    menu.hidden = !open;
    if (open) fitMenu(menu);
    if (!open) {
      each(menu, '.is-active', function (el) { el.classList.remove('is-active'); });
      each(menu, '[aria-haspopup="menu"][aria-expanded="true"]', function (t) { setOpen(t, false); });
    }
  }
  // Keeps an open menu inside the window: it slides in from an edge it would cross.
  function fitMenu(menu) {
    menu.classList.remove('wl-menu--flip', 'wl-menu--inset');
    menu.style.translate = '';
    var vw = document.documentElement.clientWidth, pad = 8, r = menu.getBoundingClientRect();
    if (menu.classList.contains('wl-menu--sub') && r.right > vw - pad) {
      // A submenu that runs off the right opens to the left instead. If neither side has room, it takes
      // the side it misses by less and slides in, or, when that is still a long way, opens under its item.
      var overRight = r.right - (vw - pad);
      menu.classList.add('wl-menu--flip');
      r = menu.getBoundingClientRect();
      var overLeft = pad - r.left;
      if (overLeft > 0 && overRight < overLeft) {
        menu.classList.remove('wl-menu--flip');
        r = menu.getBoundingClientRect();
      }
      if (Math.min(overLeft, overRight) > 48) {
        menu.classList.remove('wl-menu--flip');
        menu.classList.add('wl-menu--inset');
        r = menu.getBoundingClientRect();
      }
    }
    var shift = r.right > vw - pad ? vw - pad - r.right : 0;
    if (r.left + shift < pad) shift = pad - r.left;
    if (shift) menu.style.translate = Math.round(shift) + 'px 0';
  }
  function closeMenus(except) {
    openTriggers().forEach(function (t) {
      if (except && (t === except || menuOf(t).contains(except) || t.contains(except))) return;
      if (except && menuOf(except) && menuOf(except).contains(t)) return;
      setOpen(t, false);
    });
  }
  function openMenu(trigger, focusItem) {
    closeMenus(trigger);
    setOpen(trigger, true);
    var items = itemsOf(menuOf(trigger));
    if (focusItem === 'first' && items[0]) items[0].focus();
    if (focusItem === 'last' && items.length) items[items.length - 1].focus();
  }
  function inSubmenuTrigger(item) {
    return item.getAttribute('aria-haspopup') === 'menu';
  }

  function chooseItem(item) {
    var role = item.getAttribute('role');
    var menu = item.closest('[role="menu"]');
    if (role === 'menuitemcheckbox') {
      item.setAttribute('aria-checked', item.getAttribute('aria-checked') === 'true' ? 'false' : 'true');
    } else if (role === 'menuitemradio') {
      itemsOf(menu).forEach(function (el) {
        if (el.getAttribute('role') === 'menuitemradio') el.setAttribute('aria-checked', el === item ? 'true' : 'false');
      });
    }
    // Find the button that opened the outermost menu, to hand focus back to it.
    var top = menu, trigger = null;
    while (top) {
      trigger = document.querySelector('[aria-controls="' + top.id + '"]') ||
        (top.previousElementSibling && top.previousElementSibling.getAttribute('aria-haspopup') === 'menu' ? top.previousElementSibling : null);
      var outer = trigger && trigger.closest('[role="menu"]');
      if (!outer) break;
      top = outer;
    }
    closeMenus();
    if (trigger) trigger.focus();
    emit(item, 'wl-menu-select', {
      value: item.getAttribute('data-value') || item.textContent.trim(),
      label: (item.querySelector('.wl-menu-label') || item).textContent.trim(),
      menu: top ? (top.getAttribute('aria-label') || '') : '',
      checked: role === 'menuitem' ? undefined : item.getAttribute('aria-checked') === 'true'
    });
  }

  function onMenuClick(e) {
    var trigger = e.target.closest('[aria-haspopup="menu"]');
    if (trigger && !trigger.closest('[role="menu"]')) {
      var open = trigger.getAttribute('aria-expanded') === 'true';
      if (open) setOpen(trigger, false); else openMenu(trigger, e.detail === 0 ? 'first' : null);
      return;
    }
    var item = e.target.closest('[role^="menuitem"]');
    if (item && item.closest('[role="menu"]')) {
      if (item.disabled) return;
      if (inSubmenuTrigger(item)) { openMenu(item, e.detail === 0 ? 'first' : null); return; }
      chooseItem(item);
      return;
    }
    if (!e.target.closest('[role="menu"]')) closeMenus();
  }

  // Pointing at an item highlights it (by focusing it, so mouse and keys share one highlight).
  // Pointing at a submenu item opens its submenu; pointing at a sibling closes it again.
  function onMenuOver(e) {
    var item = e.target.closest('[role^="menuitem"]');
    if (item && item.closest('[role="menu"]') && !item.disabled) {
      if (document.activeElement !== item) item.focus({ preventScroll: true });
      return;
    }
    // Moving across a menu bar while one of its menus is open switches menus.
    var trigger = e.target.closest('[role="menubar"] [aria-haspopup="menu"]');
    if (trigger && trigger.getAttribute('aria-expanded') !== 'true') {
      var bar = trigger.closest('[role="menubar"]');
      var other = openTriggers().filter(function (t) { return bar.contains(t) && !t.closest('[role="menu"]'); })[0];
      if (other) { openMenu(trigger, null); trigger.focus({ preventScroll: true }); }
    }
  }

  function onMenuFocus(e) {
    var item = e.target.closest && e.target.closest('[role^="menuitem"]');
    if (!item) return;
    var menu = item.closest('[role="menu"]');
    if (!menu) return;
    each(menu, '.is-active', function (el) { el.classList.remove('is-active'); });
    itemsOf(menu).forEach(function (el) {
      if (el !== item && inSubmenuTrigger(el) && el.getAttribute('aria-expanded') === 'true') setOpen(el, false);
    });
    if (inSubmenuTrigger(item) && item.getAttribute('aria-expanded') !== 'true') setOpen(item, true);
  }

  function onMenuKey(e) {
    var key = e.key;
    var item = e.target.closest && e.target.closest('[role^="menuitem"]');
    var menu = item && item.closest('[role="menu"]');
    if (key === 'Escape') {
      var open = openTriggers();
      if (!open.length) return;
      e.preventDefault();
      if (menu) {
        var owner = document.querySelector('[aria-controls="' + menu.id + '"]') || menu.previousElementSibling;
        setOpen(owner, false);
        owner.focus();
      } else {
        closeMenus();
      }
      return;
    }
    if (menu) {
      var items = itemsOf(menu);
      var i = items.indexOf(item);
      var next = null;
      if (key === 'ArrowDown') next = items[(i + 1) % items.length];
      else if (key === 'ArrowUp') next = items[(i - 1 + items.length) % items.length];
      else if (key === 'Home') next = items[0];
      else if (key === 'End') next = items[items.length - 1];
      else if (key === 'ArrowRight' && inSubmenuTrigger(item)) { e.preventDefault(); openMenu(item, 'first'); return; }
      else if (key === 'ArrowLeft' && menu.parentNode.closest('[role="menu"]')) {
        e.preventDefault();
        var parentItem = menu.previousElementSibling;
        setOpen(parentItem, false);
        parentItem.focus();
        return;
      } else if ((key === 'ArrowRight' || key === 'ArrowLeft') && moveInMenubar(menu, key === 'ArrowRight' ? 1 : -1)) {
        e.preventDefault();
        return;
      } else if (key === 'Tab') { closeMenus(); return; }
      if (next) { e.preventDefault(); next.focus(); }
      return;
    }
    // On a menu bar title or a menu button.
    var trigger = e.target.closest && e.target.closest('[aria-haspopup="menu"]');
    if (!trigger) return;
    if (key === 'ArrowDown') { e.preventDefault(); openMenu(trigger, 'first'); }
    else if (key === 'ArrowUp') { e.preventDefault(); openMenu(trigger, 'last'); }
    else if ((key === 'ArrowRight' || key === 'ArrowLeft') && trigger.closest('[role="menubar"]')) {
      e.preventDefault();
      var titles = barTitles(trigger.closest('[role="menubar"]'));
      var j = titles.indexOf(trigger);
      var to = titles[(j + (key === 'ArrowRight' ? 1 : -1) + titles.length) % titles.length];
      var wasOpen = trigger.getAttribute('aria-expanded') === 'true';
      focusTitle(titles, to);
      if (wasOpen) openMenu(to, null);
    }
  }

  function barTitles(bar) {
    return Array.prototype.filter.call(bar.querySelectorAll('[aria-haspopup="menu"]'), function (t) {
      return !t.closest('[role="menu"]');
    });
  }
  function focusTitle(titles, to) {
    titles.forEach(function (t) { t.tabIndex = t === to ? 0 : -1; });
    to.focus();
  }
  // Left and Right inside a menu bar's menu move to the neighbouring menu.
  function moveInMenubar(menu, step) {
    var top = menu;
    while (top.parentNode.closest('[role="menu"]')) top = top.parentNode.closest('[role="menu"]');
    var trigger = document.querySelector('[aria-controls="' + top.id + '"]') || top.previousElementSibling;
    var bar = trigger && trigger.closest('[role="menubar"]');
    if (!bar) return false;
    var titles = barTitles(bar);
    var to = titles[(titles.indexOf(trigger) + step + titles.length) % titles.length];
    focusTitle(titles, to);
    openMenu(to, 'first');
    return true;
  }

  // Menus that are open from the start, or still open when the window changes size, fit it too.
  function fitOpenMenus(root) {
    each(root, '[aria-haspopup="menu"][aria-expanded="true"]', function (t) {
      var menu = menuOf(t);
      if (menu && !menu.hidden) fitMenu(menu);
    });
  }

  function initMenubars(root) {
    each(root, '[role="menubar"]', function (bar) {
      if (bar.__wlMenubar) return;
      bar.__wlMenubar = true;
      barTitles(bar).forEach(function (t, i) { t.tabIndex = i === 0 ? 0 : -1; });
    });
  }

  /* ------------------------------------------------------------------ */
  /* Tabs                                                               */
  /* ------------------------------------------------------------------ */

  function tabsOf(list) {
    return Array.prototype.filter.call(list.querySelectorAll('[role="tab"]'), function (t) {
      return t.closest('[role="tablist"]') === list;
    });
  }

  function selectTab(tab, focus, quiet) {
    var list = tab.closest('[role="tablist"]');
    var tabs = tabsOf(list);
    tabs.forEach(function (t, i) {
      var on = t === tab;
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.tabIndex = on ? 0 : -1;
      var panel = document.getElementById(t.getAttribute('aria-controls'));
      if (panel && panel !== document.getElementById(tab.getAttribute('aria-controls'))) panel.hidden = true;
      if (on) {
        list.style.setProperty('--wl-tab-index', i);
        list.style.setProperty('--wl-tab-count', tabs.length);
      }
    });
    var shown = document.getElementById(tab.getAttribute('aria-controls'));
    if (shown) shown.hidden = false;
    revealTab(list, tab);
    alignFolderTab(list);
    if (focus) tab.focus();
    if (!quiet) emit(tab, 'wl-tabchange', { tab: tab, panel: shown });
  }

  // The selected folder tab is cut from the same board as its panel, so its grain
  // has to line up with the panel's: shift its maple to where the panel's sits.
  // Tabs that scroll sideways (folder tabs on a narrow screen) keep the selected one in view.
  function revealTab(list, tab) {
    if (list.scrollWidth <= list.clientWidth + 1) return;
    var left = tab.offsetLeft - 12, right = tab.offsetLeft + tab.offsetWidth + 12;
    if (left < list.scrollLeft) list.scrollLeft = left;
    else if (right > list.scrollLeft + list.clientWidth) list.scrollLeft = right - list.clientWidth;
  }

  function alignFolderTab(list) {
    if (!list.classList.contains('wl-folder-tabs')) return;
    tabsOf(list).forEach(function (t) {
      if (t.getAttribute('aria-selected') !== 'true') { t.style.backgroundPosition = ''; return; }
      var panel = document.getElementById(t.getAttribute('aria-controls'));
      if (!panel) return;
      var a = t.getBoundingClientRect(), b = panel.getBoundingClientRect();
      t.style.backgroundPosition = '0 0, ' + (b.left - a.left) + 'px ' + (b.top - a.top) + 'px';
    });
  }

  function initTabs(root) {
    each(root, '[role="tablist"]', function (list) {
      if (list.__wlTabs) return;
      list.__wlTabs = true;
      var tabs = tabsOf(list);
      var current = tabs.filter(function (t) { return t.getAttribute('aria-selected') === 'true'; })[0] || tabs[0];
      if (current) selectTab(current, false, true);
      // The selected tab's grain follows its panel's, even while the tabs scroll.
      if (list.classList.contains('wl-folder-tabs')) list.addEventListener('scroll', function () { alignFolderTab(list); }, { passive: true });
      list.addEventListener('click', function (e) {
        var tab = e.target.closest('[role="tab"]');
        if (tab && list.contains(tab)) selectTab(tab, false);
      });
      list.addEventListener('keydown', function (e) {
        var k = e.key;
        if (k !== 'ArrowRight' && k !== 'ArrowLeft' && k !== 'Home' && k !== 'End') return;
        var all = tabsOf(list);
        var i = all.indexOf(e.target.closest('[role="tab"]'));
        if (i < 0) return;
        e.preventDefault();
        var n = k === 'ArrowRight' ? (i + 1) % all.length : k === 'ArrowLeft' ? (i - 1 + all.length) % all.length : k === 'Home' ? 0 : all.length - 1;
        selectTab(all[n], true);
      });
    });
  }

  /* ------------------------------------------------------------------ */
  /* Ranges, dismissal, toggles                                          */
  /* ------------------------------------------------------------------ */

  // .wl-range holds the felt groove and the input. Optional data-wl-labels="Easy,Gentle,…"
  // names each step: it becomes the input's aria-valuetext and fills <output for="id">.
  function syncRange(input) {
    var wrap = input.closest('.wl-range');
    var min = parseFloat(input.min || 0), max = parseFloat(input.max || 100), val = parseFloat(input.value);
    if (wrap) wrap.style.setProperty('--wl-range', max > min ? (val - min) / (max - min) : 0);
    var labels = input.getAttribute('data-wl-labels');
    var text = labels ? labels.split(',')[Math.round((val - min) / (parseFloat(input.step) || 1))] : null;
    if (text) input.setAttribute('aria-valuetext', text.trim());
    if (input.id) each(document, 'output[for~="' + input.id + '"]', function (o) { o.value = text ? text.trim() : String(val); });
  }
  function initRanges(root) {
    each(root, '.wl-range input[type="range"]', syncRange);
  }

  function onClick(e) {
    var dismiss = e.target.closest('[data-wl-dismiss]');
    if (dismiss) {
      var sel = dismiss.getAttribute('data-wl-dismiss');
      var target = sel ? dismiss.closest(sel) : dismiss.closest('.wl-alert, .wl-banner-wrap, .wl-toast');
      if (target) {
        target.hidden = true;
        emit(target, 'wl-dismiss', {});
      }
      return;
    }
    var fav = e.target.closest('.wl-fav');
    if (fav) fav.setAttribute('aria-pressed', fav.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
  }

  /* ------------------------------------------------------------------ */
  /* Toasts                                                             */
  /* ------------------------------------------------------------------ */

  var TONES = {
    info: { icon: 'M12 10.5v6.5 M12 7h.01', ink: '#fff6e4' },
    ok: { icon: 'M6.5 12.5l3.5 3.5 7.5-8', ink: '#fff6e4' },
    warn: { icon: 'M12 6.5v7 M12 17.5h.01', ink: '#3a200d' },
    err: { icon: 'M8 8l8 8 M16 8l-8 8', ink: '#fff6e4' }
  };
  var CLOSE = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12 M18 6L6 18"></path></svg>';

  // Woodland.toast(region, { kind: 'info'|'ok'|'warn'|'err', text, action, onAction, duration })
  // region is a .wl-toasts element (role="region" aria-live="polite"). At most three stay;
  // each leaves after `duration` ms (6000 by default, 0 to stay until dismissed).
  Woodland.toast = function (region, options) {
    var o = options || {};
    var tone = TONES[o.kind] || TONES.info;
    var el = document.createElement('div');
    el.className = 'wl-toast wl-walnut';
    el.innerHTML = '<span class="wl-resin wl-resin--sm wl-resin--' + (TONES[o.kind] ? o.kind : 'info') + '" aria-hidden="true">' +
      '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="' + tone.ink + '" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="' + tone.icon + '"></path></svg></span>' +
      '<span class="wl-toast-text"></span>';
    el.querySelector('.wl-toast-text').textContent = o.text || '';
    var close = function () {
      clearTimeout(timer);
      if (el.parentNode) el.parentNode.removeChild(el);
    };
    if (o.action) {
      var act = document.createElement('button');
      act.type = 'button';
      act.className = 'wl-btn wl-btn--sm wl-btn--quiet-light';
      act.textContent = o.action;
      act.addEventListener('click', function () { if (o.onAction) o.onAction(); close(); });
      el.appendChild(act);
    }
    var x = document.createElement('button');
    x.type = 'button';
    x.className = 'wl-close wl-close--light';
    x.setAttribute('aria-label', 'Dismiss notification');
    x.innerHTML = CLOSE;
    x.addEventListener('click', close);
    el.appendChild(x);
    region.appendChild(el);
    var toasts = region.querySelectorAll('.wl-toast');
    for (var i = 0; i < toasts.length - 3; i++) toasts[i].parentNode.removeChild(toasts[i]);
    var duration = o.duration === undefined ? 6000 : o.duration;
    var timer = duration ? setTimeout(close, duration) : null;
    return { element: el, close: close };
  };

  /* ------------------------------------------------------------------ */
  /* Start                                                              */
  /* ------------------------------------------------------------------ */

  Woodland.init = function (root) {
    root = root || document;
    // In the forest, new pieces get their woods first, so their leaves can match them.
    if (Woodland.woods && Woodland.woods.init) Woodland.woods.init(root);
    each(root, '.wl-foliage-spot[data-wl-foliage]', plant);
    initMenubars(root);
    fitOpenMenus(root);
    initTabs(root);
    initRanges(root);
  };

  var started = false;
  function start() {
    if (started) return;
    started = true;
    document.addEventListener('pointermove', onPointerMove, { passive: true });
    document.addEventListener('scroll', onScroll, { capture: true, passive: true });
    document.addEventListener('click', onMenuClick);
    document.addEventListener('click', onClick);
    document.addEventListener('pointerover', onMenuOver);
    document.addEventListener('focusin', onMenuFocus);
    document.addEventListener('keydown', onMenuKey);
    document.addEventListener('input', function (e) {
      if (e.target.matches && e.target.matches('.wl-range input[type="range"]')) syncRange(e.target);
    });
    window.addEventListener('resize', function () { each(document, '.wl-folder-tabs', alignFolderTab); fitOpenMenus(document); });
    document.addEventListener('wl-woodchange', function () { Woodland.foliage.refresh(document); });
    Woodland.init(document);
    scheduleGust(true);
    flutter();
    initTilt();
    // Webfonts change tab widths a little, so line the folder grain up again once they arrive.
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { each(document, '.wl-folder-tabs', alignFolderTab); fitOpenMenus(document); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();

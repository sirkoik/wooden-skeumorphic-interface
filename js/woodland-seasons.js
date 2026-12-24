/*
 * Woodland UI seasons and weather. Plain JavaScript, no dependencies.
 *
 * Load it in <head> without defer, after the stylesheets, so the season is in place before the
 * page first paints (at that point it only sets attributes on <html>; the rest waits for the DOM):
 *   <link rel="stylesheet" href="css/woodland.css">
 *   <link rel="stylesheet" href="css/woodland-seasons.css">
 *   <script src="js/woodland-seasons.js"></script>
 *
 * It sets on <html>:
 *   - data-wl-season: it follows the date, turned around in the southern hemisphere (worked out from the
 *     clock and time zone, or from the location once the person shares it), unless the person
 *     picks one
 *   - data-wl-weather: clear unless the person picks one, or asks for their local weather: then the
 *     browser asks for their location and the weather comes from Open-Meteo (open-meteo.com)
 *   - data-wl-thaw, on a mild winter day: when the weather comes from the person's location and it is
 *     well above freezing and not snowing, the snow has melted
 * While motion is welcome, it draws rain, snow, falling leaves, spring petals, summer motes and
 * drips from wet leaves on two canvases. Windy weather makes the leaves rustle harder through
 * Woodland.breeze (js/woodland.js), when that is on the page.
 *
 * Controls marked data-wl-control="season | weather | effects | local-weather | local-weather-off"
 * are wired up for you; Woodland.seasons is the API.
 */
(function () {
  'use strict';

  var Woodland = window.Woodland = window.Woodland || {};
  var html = document.documentElement;

  var SEASONS = ['spring', 'summer', 'fall', 'winter'];
  var WEATHERS = ['clear', 'wind', 'rain', 'storm', 'snow'];
  var WIND = { clear: 1, wind: 1.9, rain: 1.15, storm: 2.6, snow: 1 };          // for Woodland.breeze
  var STRENGTH = { clear: 0, wind: 0, rain: 0.7, storm: 1, snow: 0.7 };         // how hard it rains or snows
  var KEY = {
    season: 'woodland-season',
    weather: 'woodland-weather',
    local: 'woodland-weather-local',
    report: 'woodland-weather-report',
    effects: 'woodland-weather-effects'
  };
  var FRESH = 30 * 60 * 1000;      // check the local weather again after half an hour
  var USABLE = 6 * 60 * 60 * 1000; // and stop trusting an old report after six hours
  var THAW = 5;                    // °C: in a real winter, warmer than this and not snowing, the snow melts

  function each(root, selector, fn) {
    Array.prototype.forEach.call(root.querySelectorAll(selector), fn);
  }
  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }
  function rand(lo, hi) {
    return lo + Math.random() * (hi - lo);
  }

  /* ------------------------------------------------------------------ */
  /* Saved choices                                                      */
  /* ------------------------------------------------------------------ */

  var memory = {};
  function load(key) {
    try {
      var v = window.localStorage.getItem(key);
      if (v !== null) return v;
    } catch (e) { /* storage blocked: fall back to this page's memory */ }
    return key in memory ? memory[key] : null;
  }
  function save(key, value) {
    memory[key] = value;
    try {
      if (value === null) window.localStorage.removeItem(key);
      else window.localStorage.setItem(key, value);
    } catch (e) { /* storage blocked: keep it for this page */ }
  }

  function seasonChoice() {
    var v = load(KEY.season);
    return SEASONS.indexOf(v) >= 0 ? v : 'auto';
  }
  function weatherChoice() {
    var v = load(KEY.weather);
    return WEATHERS.indexOf(v) >= 0 ? v : 'auto';
  }
  function localOn() {
    return load(KEY.local) === 'on';
  }
  function effectsOn() {
    return load(KEY.effects) !== 'off';
  }
  function report() {
    try {
      var r = JSON.parse(load(KEY.report) || 'null');
      return r && WEATHERS.indexOf(r.weather) >= 0 && typeof r.at === 'number' ? r : null;
    } catch (e) {
      return null;
    }
  }

  /* ------------------------------------------------------------------ */
  /* Which season it is where the person is                             */
  /* ------------------------------------------------------------------ */

  // Time zones south of the equator that do not change their clocks. Zones that do are told
  // apart by the month their clocks go forward.
  var SOUTH = new RegExp('^(Australia|Antarctica)/|^Pacific/(Auckland|Chatham|Fiji|Tongatapu|Noumea|Efate|Apia|Tahiti|' +
    'Rarotonga|Norfolk|Port_Moresby|Guadalcanal|Easter)$|^America/(Argentina/.*|Sao_Paulo|Bahia|Fortaleza|Recife|' +
    'Maceio|Belem|Araguaina|Cuiaba|Campo_Grande|Porto_Velho|Manaus|Rio_Branco|Noronha|Lima|La_Paz|Santiago|' +
    'Punta_Arenas|Asuncion|Montevideo)$|^Africa/(Johannesburg|Maputo|Harare|Lusaka|Windhoek|Gaborone|Maseru|' +
    'Mbabane|Lubumbashi|Blantyre|Dar_es_Salaam|Luanda|Kinshasa)$|^Indian/(Antananarivo|Mauritius|Reunion|Mayotte|' +
    'Comoro)$|^Asia/(Jakarta|Makassar|Jayapura|Dili)$|^Atlantic/(St_Helena|Stanley|South_Georgia)$');

  function hemisphere() {
    var r = localOn() && report();
    if (r && typeof r.latitude === 'number') return { side: r.latitude < 0 ? 'south' : 'north', from: 'location' };
    var y = new Date().getFullYear();
    var jan = new Date(y, 0, 1).getTimezoneOffset(), jul = new Date(y, 6, 1).getTimezoneOffset();
    if (jan !== jul) return { side: jan < jul ? 'south' : 'north', from: 'clock' };
    var zone = '';
    try { zone = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) { /* no Intl */ }
    return { side: SOUTH.test(zone) ? 'south' : 'north', from: 'time zone' };
  }

  // Meteorological seasons: in the north, spring is March to May, summer June to August,
  // fall September to November and winter December to February.
  function seasonOn(date, side) {
    var north = ['winter', 'spring', 'summer', 'fall'][Math.floor(((date.getMonth() + 1) % 12) / 3)];
    return side === 'south' ? SEASONS[(SEASONS.indexOf(north) + 2) % 4] : north;
  }

  /* ------------------------------------------------------------------ */
  /* Local weather                                                      */
  /* ------------------------------------------------------------------ */

  var CODES = {
    0: 'Clear sky', 1: 'Mainly clear', 2: 'Partly cloudy', 3: 'Overcast', 45: 'Fog', 48: 'Freezing fog',
    51: 'Light drizzle', 53: 'Drizzle', 55: 'Heavy drizzle', 56: 'Freezing drizzle', 57: 'Freezing drizzle',
    61: 'Light rain', 63: 'Rain', 65: 'Heavy rain', 66: 'Freezing rain', 67: 'Freezing rain',
    71: 'Light snow', 73: 'Snow', 75: 'Heavy snow', 77: 'Snow grains', 80: 'Light showers', 81: 'Showers',
    82: 'Heavy showers', 85: 'Snow showers', 86: 'Heavy snow showers', 95: 'Thunderstorm',
    96: 'Thunderstorm with hail', 99: 'Thunderstorm with hail'
  };

  // Turns a WMO weather code (as Open-Meteo and most weather services report it) and the wind,
  // in km/h, into one of the kit's weathers.
  function fromWeatherCode(code, wind, gusts) {
    var blowy = (wind || 0) >= 30 || (gusts || 0) >= 50;
    var weather = 'clear', strength = 0;
    if (code >= 95) {
      weather = 'storm';
      strength = 1;
    } else if ((code >= 71 && code <= 77) || code === 85 || code === 86) {
      weather = 'snow';
      strength = { 71: 0.45, 73: 0.7, 75: 1, 77: 0.35, 85: 0.6, 86: 1 }[code] || 0.7;
    } else if ((code >= 51 && code <= 67) || (code >= 80 && code <= 82)) {
      strength = { 51: 0.3, 53: 0.4, 55: 0.5, 56: 0.35, 57: 0.5, 61: 0.5, 63: 0.75, 65: 1, 66: 0.55, 67: 0.85, 80: 0.55, 81: 0.8, 82: 1 }[code] || 0.6;
      weather = blowy && code >= 61 ? 'storm' : 'rain';
    } else if (blowy) {
      weather = 'wind';
    }
    var summary = (CODES[code] || 'Weather') + (blowy && weather !== 'storm' ? ', windy' : '');
    return { weather: weather, strength: strength, summary: summary };
  }

  // The default source: Open-Meteo's free forecast API. It needs no key; its terms ask
  // commercial sites to take a subscription. Swap it with Woodland.seasons.setWeatherSource().
  function openMeteo(place) {
    var url = 'https://api.open-meteo.com/v1/forecast?latitude=' + place.latitude + '&longitude=' + place.longitude +
      '&current=weather_code,temperature_2m,wind_speed_10m,wind_gusts_10m&wind_speed_unit=kmh';
    return fetch(url).then(function (res) {
      if (!res.ok) throw failure('error');
      return res.json();
    }).then(function (data) {
      var c = data && data.current;
      if (!c || typeof c.weather_code !== 'number') throw failure('error');
      var w = fromWeatherCode(c.weather_code, c.wind_speed_10m, c.wind_gusts_10m);
      w.temperature = c.temperature_2m;
      w.wind = c.wind_speed_10m;
      w.source = 'Open-Meteo';
      return w;
    });
  }
  var source = openMeteo;

  function failure(status) {
    var e = new Error('Woodland weather: ' + status);
    e.wlStatus = status;
    return e;
  }

  // 'off' | 'ask' (needs the person to allow their location) | 'checking' | 'ok' | 'denied' |
  // 'unavailable' (no location to be had) | 'error' (the weather source failed)
  var localStatus = 'off';

  function locate() {
    return new Promise(function (resolve, reject) {
      if (!navigator.geolocation) return reject(failure('unavailable'));
      navigator.geolocation.getCurrentPosition(function (p) {
        // About 10 km is plenty for the weather, and shares less.
        resolve({ latitude: Math.round(p.coords.latitude * 10) / 10, longitude: Math.round(p.coords.longitude * 10) / 10 });
      }, function (e) {
        reject(failure(e && e.code === 1 ? 'denied' : 'unavailable'));
      }, { enableHighAccuracy: false, maximumAge: FRESH, timeout: 15000 });
    });
  }

  function permission() {
    if (!navigator.permissions || !navigator.permissions.query) return Promise.resolve('prompt');
    return navigator.permissions.query({ name: 'geolocation' }).then(function (p) { return p.state; }, function () { return 'prompt'; });
  }

  var pending = null;
  // asked: the person just pressed a button, so the browser may show its location prompt.
  // Otherwise the location is read only if they allowed it before.
  function checkWeather(asked) {
    if (!localOn()) return Promise.resolve(null);
    if (pending) return pending;
    pending = (asked ? Promise.resolve('granted') : permission()).then(function (state) {
      if (state !== 'granted') {
        localStatus = state === 'denied' ? 'denied' : 'ask';
        return null;
      }
      localStatus = 'checking';
      apply();
      return locate().then(function (place) {
        return Promise.resolve(source(place)).then(function (w) {
          if (!w || WEATHERS.indexOf(w.weather) < 0) throw failure('error');
          var r = {
            weather: w.weather,
            strength: typeof w.strength === 'number' ? clamp(w.strength, 0, 1) : STRENGTH[w.weather],
            summary: w.summary || '',
            temperature: typeof w.temperature === 'number' ? w.temperature : null,
            wind: typeof w.wind === 'number' ? w.wind : null,
            source: w.source || '',
            latitude: place.latitude,
            longitude: place.longitude,
            at: Date.now()
          };
          if (!localOn()) return null; // turned off while we were asking
          save(KEY.report, JSON.stringify(r));
          localStatus = 'ok';
          return r;
        });
      });
    }).catch(function (e) {
      localStatus = (e && e.wlStatus) || 'error';
      return null;
    }).then(function (r) {
      pending = null;
      apply();
      return r;
    });
    return pending;
  }

  /* ------------------------------------------------------------------ */
  /* Putting it on the page                                             */
  /* ------------------------------------------------------------------ */

  function resolveSeason() {
    var c = seasonChoice();
    return c === 'auto' ? seasonOn(new Date(), hemisphere().side) : c;
  }
  function resolveWeather() {
    var c = weatherChoice();
    if (c !== 'auto') return { weather: c, strength: STRENGTH[c], from: 'choice' };
    var r = localOn() && report();
    if (r && Date.now() - r.at < USABLE) return { weather: r.weather, strength: r.strength, from: 'local' };
    return { weather: 'clear', strength: 0, from: 'default' };
  }
  // Snow lies all winter, unless the person's own weather says it can't: it really is winter
  // where they are, it isn't snowing, and it is well above freezing. A season or weather the
  // person picks is a look they asked for, so it keeps its snow.
  function thawed(season, w) {
    if (season !== 'winter' || w.from !== 'local' || w.weather === 'snow') return false;
    var r = report();
    return !!r && typeof r.temperature === 'number' && r.temperature >= THAW &&
      seasonOn(new Date(), hemisphere().side) === 'winter';
  }

  var LABELS = Woodland.seasonLabels || {
    spring: 'Spring', summer: 'Summer', fall: 'Fall', winter: 'Winter',
    clear: 'Clear', wind: 'Windy', rain: 'Rain', storm: 'Storm', snow: 'Snow'
  };

  var current = {};
  var ready = false;

  function state() {
    var h = hemisphere();
    return {
      season: current.season,
      seasonChoice: seasonChoice(),
      weather: current.weather,
      weatherChoice: weatherChoice(),
      weatherFrom: current.from,       // 'choice' | 'local' | 'default'
      strength: current.strength,
      thaw: current.thaw,              // true when the local weather has melted the winter snow
      hemisphere: h.side,
      hemisphereFrom: h.from,          // 'location' | 'clock' | 'time zone'
      local: { on: localOn(), status: localStatus, report: localOn() ? report() : null },
      effects: effectsOn(),
      falling: sky.running,            // true while rain, snow or leaves are being drawn
      inTheAir: sky.count()            // e.g. { rain: 120, drip: 6 }
    };
  }

  function apply() {
    var season = resolveSeason(), w = resolveWeather(), thaw = thawed(season, w);
    html.setAttribute('data-wl-season', season);
    html.setAttribute('data-wl-weather', w.weather);
    if (thaw) html.setAttribute('data-wl-thaw', '');
    else html.removeAttribute('data-wl-thaw');
    current = { season: season, weather: w.weather, strength: w.strength, from: w.from, thaw: thaw };
    if (!ready) return;
    if (Woodland.breeze && Woodland.breeze.setWind) Woodland.breeze.setWind(WIND[w.weather]);
    sky.update();
    syncControls(document);
    document.dispatchEvent(new CustomEvent('wl-seasonchange', { detail: state() }));
  }

  function syncControls(root) {
    var s = state();
    each(root, '[data-wl-control]', function (el) {
      var kind = el.getAttribute('data-wl-control');
      if (kind === 'season' || kind === 'weather') {
        var value = kind === 'season' ? s.seasonChoice : s.weatherChoice;
        if (el.tagName === 'SELECT') el.value = value;
        else each(el, 'input[type="radio"]', function (r) { r.checked = r.value === value; });
        // Text such as data-wl-auto-label="Automatic ({season})" shows what "auto" means right now.
        each(el, '[data-wl-auto-label]', function (t) {
          t.textContent = t.getAttribute('data-wl-auto-label').replace('{season}', LABELS[s.season]).replace('{weather}', LABELS[s.weather]);
        });
      } else if (kind === 'effects') {
        el.checked = s.effects;
      } else if (kind === 'local-weather') {
        el.disabled = localStatus === 'checking';
      } else if (kind === 'local-weather-off') {
        el.disabled = !s.local.on;
      }
    });
  }

  function onChange(e) {
    var el = e.target, control = el.closest && el.closest('[data-wl-control]');
    if (!control) return;
    var kind = control.getAttribute('data-wl-control');
    if (kind === 'season') seasons.setSeason(el.value);
    else if (kind === 'weather') seasons.setWeather(el.value);
    else if (kind === 'effects') seasons.setEffects(el.checked);
  }
  function onClick(e) {
    var button = e.target.closest && e.target.closest('[data-wl-control="local-weather"], [data-wl-control="local-weather-off"]');
    if (!button) return;
    if (button.getAttribute('data-wl-control') === 'local-weather') seasons.useLocalWeather();
    else seasons.stopLocalWeather();
  }

  /* ------------------------------------------------------------------ */
  /* The sky: rain, snow, leaves, petals, motes and drips               */
  /* ------------------------------------------------------------------ */

  var sky = (function () {
    var api = { running: false, update: update };
    var back, front, bx, fx, w = 0, h = 0, dpr = 1, raf = 0, last = 0, clock = 0;
    var parts = [], drips = [], tips = [], tipsAt = -1e9, dripIn = 0;
    var sprites = {}, leafSprites = {}, treeList = null, treesAt = -1e9;
    var reduce = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;

    function motionWelcome() {
      if (Woodland.breeze && Woodland.breeze.isOn) return Woodland.breeze.isOn();
      return !(reduce && reduce.matches);
    }

    // What should be falling, and how much of it, for the current season, weather and window.
    function plan() {
      var s = current.season, x = current.weather, k = current.strength || 0.7;
      var area = clamp((w * h) / (1280 * 800), 0.45, 1.6), list = {};
      var blowy = x === 'wind' || x === 'storm';
      if (x === 'rain' || x === 'storm') list.rain = Math.round((x === 'storm' ? 190 : 50 + 100 * k) * area);
      if (x === 'snow') list.snow = Math.round((40 + 90 * k) * area);
      if (s === 'fall') list.leaf = Math.round((blowy ? 18 : 10) * area);
      if (s === 'spring' && x !== 'snow') list.petal = Math.round((blowy ? 22 : 14) * area);
      if (s === 'summer' && (x === 'clear' || x === 'wind')) list.mote = Math.round(28 * area);
      return list;
    }
    function drift() {
      // px per second sideways, rising and falling slowly like real wind
      var base = { clear: 10, wind: 80, rain: 22, storm: 170, snow: 16 }[current.weather] || 10;
      return base * (0.75 + 0.25 * Math.sin(clock / 2.3) * Math.sin(clock / 1.7 + 1));
    }

    function canvases() {
      if (back) return;
      back = document.createElement('canvas');
      front = document.createElement('canvas');
      back.className = 'wl-sky wl-sky--back';
      front.className = 'wl-sky wl-sky--front';
      back.setAttribute('aria-hidden', 'true');
      front.setAttribute('aria-hidden', 'true');
      document.body.appendChild(back);
      document.body.appendChild(front);
      bx = back.getContext('2d');
      fx = front.getContext('2d');
    }
    function resize() {
      if (!back) return;
      dpr = Math.min(2, window.devicePixelRatio || 1);
      w = back.clientWidth || window.innerWidth;
      h = back.clientHeight || window.innerHeight;
      [back, front].forEach(function (c) {
        if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) {
          c.width = Math.round(w * dpr);
          c.height = Math.round(h * dpr);
        }
      });
    }
    function wipe() {
      if (!back) return;
      bx.setTransform(1, 0, 0, 1, 0, 0);
      fx.setTransform(1, 0, 0, 1, 0, 0);
      bx.clearRect(0, 0, back.width, back.height);
      fx.clearRect(0, 0, front.width, front.height);
    }

    function update() {
      var list = ready ? plan() : {};
      var on = ready && effectsOn() && motionWelcome() && document.visibilityState !== 'hidden' &&
        Object.keys(list).some(function (k) { return list[k] > 0; });
      if (on) {
        canvases();
        resize();
        list = plan();
        populate(list);
        if (!api.running) {
          api.running = true;
          last = performance.now();
          raf = requestAnimationFrame(frame);
        }
      } else {
        api.running = false;
        if (raf) cancelAnimationFrame(raf);
        raf = 0;
        parts = [];
        drips = [];
        wipe();
      }
    }

    // Keeps what is already falling, adds or drops some to match the plan.
    function populate(list) {
      var have = {};
      parts = parts.filter(function (p) {
        have[p.kind] = (have[p.kind] || 0) + 1;
        return have[p.kind] <= (list[p.kind] || 0);
      });
      Object.keys(list).forEach(function (kind) {
        for (var n = have[kind] || 0; n < list[kind]; n++) parts.push(spawn(kind, true));
      });
    }

    function spawn(kind, anywhere) {
      var p = { kind: kind, front: false, phase: rand(0, 6.28) };
      if (kind === 'rain') {
        p.front = Math.random() < 0.1;
        p.speed = p.front ? rand(1000, 1300) : rand(620, 900);
        p.len = p.front ? rand(24, 38) : rand(12, 24);
        p.alpha = p.front ? rand(0.3, 0.46) : rand(0.2, 0.34);
        p.x = rand(-0.3 * w, w * 1.1);
        p.y = anywhere ? rand(-p.len, h) : rand(-60, -p.len);
      } else if (kind === 'snow') {
        p.front = Math.random() < 0.22;
        p.r = p.front ? rand(2.2, 3.6) : rand(0.7, 1.9);
        p.vy = p.front ? rand(42, 70) : rand(20, 44);
        p.sway = rand(8, 24);
        p.f = rand(0.5, 1.3);
        p.alpha = p.front ? rand(0.7, 0.95) : rand(0.45, 0.8);
        p.x = rand(-40, w + 40);
        p.y = anywhere ? rand(-10, h) : rand(-30, -8);
      } else if (kind === 'leaf' || kind === 'petal') {
        var leaf = kind === 'leaf', here = treesHere();
        p.tree = here[Math.floor(Math.random() * here.length)];
        p.front = Math.random() < 0.35;
        p.size = leaf ? rand(18, 30) * (p.front ? 1.15 : 0.9) : rand(9, 15) * (p.front ? 1.2 : 0.9);
        p.vy = leaf ? rand(36, 66) : rand(18, 36);
        p.sway = leaf ? rand(25, 55) : rand(30, 70);
        p.f = rand(0.6, 1.2);
        p.rot = rand(0, 6.28);
        p.vrot = rand(-1.4, 1.4);
        p.flip = rand(0, 6.28);
        p.vflip = leaf ? rand(1.5, 3) : rand(2, 4);
        p.look = Math.floor(Math.random() * (leaf ? 4 : 2));
        p.x = rand(-40, w + 40);
        p.y = anywhere ? rand(-20, h) : rand(-60, -20);
        if (leaf && !anywhere && Math.random() < 0.45) {
          // Now and then one comes away from a vine on the page.
          refreshTips();
          var from = tips.length ? tips[Math.floor(Math.random() * tips.length)] : null;
          if (from) {
            p.x = from.mx;
            p.y = from.my;
            p.look = from.look;
            p.tree = from.tree;
          }
        }
        shape(p);
      } else if (kind === 'mote') {
        p.front = Math.random() < 0.6;
        p.r = rand(1.1, 2.8);
        p.vx = rand(-9, 9);
        p.vy = rand(-7, 3);
        p.alpha = rand(0.45, 0.95);
        p.f = rand(0.6, 1.8);
        p.x = rand(0, w);
        p.y = rand(0, h * 0.85);
      }
      return p;
    }

    // What falls matches what grows: the tree of the page's wood, or, in the forest or with no
    // wood chosen, the trees growing on the page.
    function treesHere() {
      if (treeList && clock - treesAt < 2) return treeList;
      treesAt = clock;
      var wood = html.getAttribute('data-wl-wood'), list = [];
      if (Woodland.foliage && wood && wood !== 'forest') list.push(Woodland.foliage.treeOf(html));
      else {
        each(document, '.wl-foliage', function (svg) {
          var m = /wl-foliage--(\w+)/.exec(svg.getAttribute('class') || '');
          if (m) list.push(m[1]);
        });
      }
      treeList = list.length ? list : ['vine'];
      return treeList;
    }
    // In the fall pine drops needles, walnut its leaflets and the rest their leaves; in spring cherry
    // and the vine drop petals, maple its spinning keys, pine its pollen, and oak, birch and walnut
    // their catkins.
    var SPRING = { maple: 'samara', pine: 'pollen', oak: 'catkin', birch: 'catkin', walnut: 'catkin' };
    var LEAF_SIZE = { maple: [22, 32], oak: [20, 30], birch: [14, 22], cherry: [16, 26], walnut: [16, 24], vine: [18, 30] };
    function shapeFor(kind, tree) {
      if (kind === 'leaf') return tree === 'pine' ? 'needle' : 'leaf';
      return SPRING[tree] || 'petal';
    }

    // Size and fall to suit what is falling.
    function shape(p) {
      p.shape = shapeFor(p.kind, p.tree);
      var near = p.front ? 1.15 : 0.9;
      if (p.shape === 'leaf') {
        var r = LEAF_SIZE[p.tree] || LEAF_SIZE.vine;
        p.size = rand(r[0], r[1]) * near;
      } else if (p.shape === 'needle') {
        p.size = rand(13, 20) * near;
        p.vy = rand(50, 90);
        p.sway = rand(12, 28);
        p.vrot = rand(2.5, 6) * (Math.random() < 0.5 ? -1 : 1);
      } else if (p.shape === 'samara') {
        // A key spins round its seed like a helicopter and comes down fairly straight.
        p.size = rand(15, 21) * near;
        p.vy = rand(42, 70);
        p.sway = rand(6, 14);
        p.vrot = rand(9, 14) * (Math.random() < 0.5 ? -1 : 1);
        p.vflip = rand(0.3, 0.8);
      } else if (p.shape === 'pollen') {
        p.size = rand(3, 6) * near;
        p.vy = rand(8, 20);
        p.sway = rand(20, 45);
        p.vrot = 0;
      } else if (p.shape === 'catkin') {
        p.size = rand(12, 18) * near;
        p.vy = rand(30, 52);
        p.sway = rand(14, 30);
        p.vrot = rand(-2.2, 2.2);
      }
    }

    // Tips of the hanging leaves in view, where rain gathers and drips.
    function refreshTips() {
      if (clock - tipsAt < 1.5) return;
      tipsAt = clock;
      tips = [];
      each(document, '.wl-foliage', function (svg) {
        var r = svg.getBoundingClientRect();
        if (!r.width || r.bottom < 0 || r.top > h || r.right < 0 || r.left > w) return;
        var vb = svg.viewBox.baseVal, sx = r.width / vb.width, sy = r.height / vb.height;
        var flip = svg.parentNode && svg.parentNode.hasAttribute && svg.parentNode.hasAttribute('data-wl-flip');
        var tree = (/wl-foliage--(\w+)/.exec(svg.getAttribute('class') || '') || [0, 'vine'])[1];
        each(svg, '.wl-leaf:not(.wl-bloom):not(.wl-extra)', function (el) {
          if (!el.getClientRects().length) return;
          var m = el.__wlM || (el.__wlM = el.getAttribute('data-m').split(' ').map(Number));
          var tx = m[0] + m[2] * m[4] / 2, ty = m[1] + m[3] * m[4] / 2;
          var use = el.querySelector('use'), look = 1;
          if (use) look = Number((use.getAttribute('href') || '').slice(-1)) || 0;
          tips.push({
            x: r.left + (flip ? vb.width - tx : tx) * sx,
            y: r.top + ty * sy,
            mx: r.left + (flip ? vb.width - m[0] : m[0]) * sx,
            my: r.top + m[1] * sy,
            hangs: m[3] > 0.3,
            look: look,
            tree: tree
          });
        });
      });
    }

    function frame(t) {
      raf = 0;
      if (!api.running) return;
      var dt = clamp((t - last) / 1000, 0, 0.05);
      last = t;
      clock += dt;
      step(dt);
      draw();
      raf = requestAnimationFrame(frame);
    }

    function step(dt) {
      var wind = drift();
      for (var i = 0; i < parts.length; i++) {
        var p = parts[i];
        if (p.kind === 'rain') {
          var slant = wind * (p.front ? 1.3 : 1) / p.speed;
          p.x += slant * p.speed * dt;
          p.y += p.speed * dt;
          p.slant = slant;
          if (p.y - p.len > h || p.x > w + 80) parts[i] = spawn('rain', false);
        } else if (p.kind === 'snow') {
          p.phase += p.f * dt;
          p.x += (wind * (p.front ? 1.2 : 0.8) + Math.cos(p.phase) * p.sway * p.f) * dt;
          p.y += p.vy * dt;
          if (p.y > h + 10 || p.x > w + 60 || p.x < -60) parts[i] = spawn('snow', false);
        } else if (p.kind === 'leaf' || p.kind === 'petal') {
          p.phase += p.f * dt;
          p.flip += p.vflip * dt;
          p.rot += p.vrot * dt;
          p.x += (wind * 0.9 + Math.cos(p.phase) * p.sway * p.f) * dt;
          p.y += p.vy * (0.7 + 0.3 * Math.abs(Math.sin(p.phase))) * dt;
          if (p.y > h + 30 || p.x > w + 80 || p.x < -80) parts[i] = spawn(p.kind, false);
        } else if (p.kind === 'mote') {
          p.phase += p.f * dt;
          p.x += (p.vx + wind * 0.25) * dt;
          p.y += (p.vy + Math.sin(p.phase * 0.7) * 4) * dt;
          if (p.x < -10) p.x = w + 10; else if (p.x > w + 10) p.x = -10;
          if (p.y < -10) p.y = h * 0.85; else if (p.y > h + 10) p.y = 0;
        }
      }
      // Drips from the leaves while it rains.
      if (current.weather === 'rain' || current.weather === 'storm') {
        refreshTips();
        dripIn -= dt;
        if (dripIn <= 0 && drips.length < 40) {
          var hanging = tips.filter(function (t) { return t.hangs; });
          if (hanging.length) {
            var tip = hanging[Math.floor(Math.random() * hanging.length)];
            drips.push({ x: tip.x, y: tip.y, r: 0, max: rand(1.8, 2.8), age: 0, grow: rand(0.5, 1.2), vy: 0, fell: 0, limit: rand(220, 420) });
          }
          dripIn = rand(0.08, 0.26) / Math.max(0.3, current.strength || 0.7);
        }
      } else {
        drips.length = 0;
      }
      drips = drips.filter(function (d) {
        d.age += dt;
        if (d.age < d.grow) {
          d.r = d.max * Math.sqrt(d.age / d.grow);
          return true;
        }
        d.vy += 1500 * dt;
        d.y += d.vy * dt;
        d.fell += d.vy * dt;
        return d.fell < d.limit && d.y < h + 10;
      });
    }

    function sprite(name, size, paint) {
      if (sprites[name]) return sprites[name];
      var c = document.createElement('canvas');
      c.width = c.height = size;
      paint(c.getContext('2d'), size);
      sprites[name] = c;
      return c;
    }
    function flake(soft) {
      return sprite(soft ? 'flake-soft' : 'flake', 32, function (g, s) {
        var r = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2);
        r.addColorStop(0, 'rgba(255,255,255,1)');
        r.addColorStop(soft ? 0.25 : 0.4, 'rgba(250,252,255,0.9)');
        r.addColorStop(1, 'rgba(235,244,255,0)');
        g.fillStyle = r;
        g.fillRect(0, 0, s, s);
      });
    }
    function glow() {
      return sprite('mote', 32, function (g, s) {
        var r = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2);
        r.addColorStop(0, 'rgba(255,248,214,1)');
        r.addColorStop(0.25, 'rgba(255,226,150,0.55)');
        r.addColorStop(1, 'rgba(255,210,120,0)');
        g.fillStyle = r;
        g.fillRect(0, 0, s, s);
      });
    }
    function petal(look) {
      return sprite('petal' + look, 32, function (g, s) {
        var c = s / 2;
        var r = g.createRadialGradient(c, s * 0.9, 0, c, s * 0.6, s * 0.6);
        r.addColorStop(0, look ? '#d4557b' : '#e6869f');
        r.addColorStop(0.45, look ? '#f0a1ba' : '#f7cad6');
        r.addColorStop(1, look ? '#fde4ec' : '#fffaf6');
        g.fillStyle = r;
        g.strokeStyle = 'rgba(190,110,140,0.6)';
        g.lineWidth = 0.6;
        g.beginPath();
        g.moveTo(c, s * 0.95);
        g.bezierCurveTo(c - s * 0.32, s * 0.7, c - s * 0.34, s * 0.2, c - s * 0.08, s * 0.08);
        g.quadraticCurveTo(c, s * 0.14, c + s * 0.08, s * 0.08);
        g.bezierCurveTo(c + s * 0.34, s * 0.2, c + s * 0.32, s * 0.7, c, s * 0.95);
        g.fill();
        g.stroke();
      });
    }
    // Falling leaves take their shape and colours from the leaves on the page: the colours from
    // --wl-leaf-1-base and so on on a drawing of their tree, the shape from js/woodland-foliage.js.
    function leafSprite(tree, look) {
      var key = tree + look;
      if (leafSprites[key]) return leafSprites[key];
      var src = document.querySelector('.wl-foliage--' + tree) || html;
      var css = getComputedStyle(src);
      function v(name, fallback) {
        return (css.getPropertyValue(name) || '').trim() || fallback;
      }
      var n = look + 1, c = document.createElement('canvas'), s = 48;
      c.width = c.height = s;
      var g = c.getContext('2d');
      var grad = g.createLinearGradient(0, s * 0.95, s * 0.15, s * 0.05);
      grad.addColorStop(0, v('--wl-leaf-' + n + '-base', '#7c3612'));
      grad.addColorStop(0.55, v('--wl-leaf-' + n + '-tip', '#e2802a'));
      grad.addColorStop(1, v('--wl-leaf-' + n + '-tip', '#e2802a'));
      var art = window.WoodlandFoliage && window.WoodlandFoliage.shapes && window.WoodlandFoliage.shapes[tree];
      if (art && window.Path2D) {
        // Drawn as on the vine: stalk at 0,0, tip at 0,-50.
        g.translate(s / 2, s * 0.96);
        g.scale(0.86, 0.86);
        g.lineCap = 'round';
        g.strokeStyle = v('--wl-leaf-stalk', '#6c4a22');
        g.lineWidth = 1.4;
        g.stroke(new Path2D(art.stalk));
        var outline = new Path2D(art.outline);
        g.fillStyle = grad;
        g.setTransform(0.86, 0, 0, 0.86, s / 2, s * 0.96);
        g.fill(outline);
        g.globalAlpha = 0.6;
        g.lineWidth = 0.8;
        g.strokeStyle = v('--wl-leaf-' + n + '-edge', '#4e1f08');
        g.stroke(outline);
        g.globalAlpha = 0.4;
        g.lineWidth = 0.8;
        g.strokeStyle = v('--wl-leaf-vein', '#f8dfa4');
        g.stroke(new Path2D(art.veins));
      } else {
        var L = s * 0.9, W = L * 0.5, x0 = s / 2, y0 = s * 0.95;
        g.beginPath();
        g.moveTo(x0, y0);
        g.bezierCurveTo(x0 + 0.62 * W, y0 - 0.1 * L, x0 + 0.7 * W, y0 - 0.62 * L, x0, y0 - L);
        g.bezierCurveTo(x0 - 0.7 * W, y0 - 0.62 * L, x0 - 0.62 * W, y0 - 0.1 * L, x0, y0);
        g.fillStyle = grad;
        g.fill();
        g.strokeStyle = v('--wl-leaf-' + n + '-edge', '#4e1f08');
        g.globalAlpha = 0.6;
        g.lineWidth = 0.8;
        g.stroke();
        g.globalAlpha = 0.45;
        g.strokeStyle = v('--wl-leaf-vein', '#f8dfa4');
        g.lineWidth = 1;
        g.beginPath();
        g.moveTo(x0, y0);
        g.quadraticCurveTo(x0 + 0.08 * W, y0 - 0.5 * L, x0, y0 - 0.94 * L);
        g.stroke();
      }
      leafSprites[key] = c;
      return c;
    }
    // Two old pine needles, still joined at their sheath, gone brown.
    function needle() {
      return sprite('needle', 32, function (g, s) {
        g.lineCap = 'round';
        g.strokeStyle = '#a8743c';
        g.lineWidth = 1.3;
        g.beginPath();
        g.moveTo(s / 2, s * 0.92);
        g.quadraticCurveTo(s * 0.44, s * 0.5, s * 0.36, s * 0.06);
        g.moveTo(s / 2, s * 0.92);
        g.quadraticCurveTo(s * 0.54, s * 0.5, s * 0.6, s * 0.05);
        g.stroke();
        g.strokeStyle = '#6a4220';
        g.lineWidth = 2;
        g.beginPath();
        g.moveTo(s / 2, s * 0.96);
        g.lineTo(s / 2, s * 0.86);
        g.stroke();
      });
    }
    // A maple key, its wing reddening as it ripens.
    function samara() {
      return sprite('samara', 32, function (g, s) {
        if (!window.Path2D) return;
        g.translate(s * 0.3, s * 0.08);
        g.scale(1.05, 1.05);
        var wing = g.createLinearGradient(0, 0, 10, 24);
        wing.addColorStop(0, '#b4683e');
        wing.addColorStop(1, '#e8bc84');
        g.fillStyle = wing;
        g.strokeStyle = '#7a3e22';
        g.lineWidth = 0.6;
        var p = new Path2D('M-1.2 6.4C-1.4 12 0 18.6 3.4 23.4C5.6 26.2 9.8 25.6 10.2 21.6C10.4 16.4 7 10.6 2.6 5.4Z');
        g.fill(p);
        g.stroke(p);
        g.beginPath();
        g.ellipse(0.5, 4.2, 3, 3.9, 0, 0, Math.PI * 2);
        g.fillStyle = '#a4522e';
        g.fill();
        g.stroke();
      });
    }
    function pollen() {
      return sprite('pollen', 16, function (g, s) {
        var r = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2);
        r.addColorStop(0, 'rgba(255,232,130,1)');
        r.addColorStop(0.45, 'rgba(240,196,70,0.7)');
        r.addColorStop(1, 'rgba(230,180,50,0)');
        g.fillStyle = r;
        g.fillRect(0, 0, s, s);
      });
    }
    // A spent catkin: a short string of beads, yellow-green for oak, buff for birch, and thick and
    // green for walnut.
    var CATKINS = { oak: ['#b8b04a', '#7a7428', 1.9], birch: ['#c4a24e', '#6a5420', 2.4], walnut: ['#8e9c42', '#4e5a20', 2.9] };
    function catkin(tree) {
      return sprite('catkin-' + tree, 32, function (g, s) {
        var look = CATKINS[tree] || CATKINS.oak;
        g.fillStyle = look[0];
        g.strokeStyle = look[1];
        g.lineWidth = 0.6;
        for (var k = 0; k < 10; k++) {
          var t = k / 9, x = s / 2 + Math.sin(t * 3) * s * 0.08, y = s * 0.08 + t * s * 0.84;
          g.beginPath();
          g.arc(x, y, look[2] * (1 - t * 0.3), 0, Math.PI * 2);
          g.fill();
          g.stroke();
        }
      });
    }
    function look(p) {
      if (p.shape === 'leaf') return leafSprite(p.tree, p.look);
      if (p.shape === 'needle') return needle();
      if (p.shape === 'samara') return samara();
      if (p.shape === 'pollen') return pollen();
      if (p.shape === 'catkin') return catkin(p.tree);
      return petal(p.look);
    }

    function draw() {
      bx.setTransform(dpr, 0, 0, dpr, 0, 0);
      fx.setTransform(dpr, 0, 0, dpr, 0, 0);
      bx.clearRect(0, 0, w, h);
      fx.clearRect(0, 0, w, h);
      var i, p, g;
      // Rain first, as thin streaks.
      bx.lineCap = fx.lineCap = 'round';
      for (i = 0; i < parts.length; i++) {
        p = parts[i];
        if (p.kind !== 'rain') continue;
        g = p.front ? fx : bx;
        g.globalAlpha = p.alpha;
        g.strokeStyle = '#dbe7f1';
        g.lineWidth = p.front ? 1.6 : 1.1;
        g.beginPath();
        g.moveTo(p.x, p.y);
        var s = p.slant || 0, n = Math.hypot(s, 1);
        g.lineTo(p.x - (s / n) * p.len, p.y - p.len / n);
        g.stroke();
      }
      for (i = 0; i < parts.length; i++) {
        p = parts[i];
        g = p.front ? fx : bx;
        if (p.kind === 'snow') {
          g.globalAlpha = p.alpha;
          var f = flake(p.front);
          g.drawImage(f, p.x - p.r * 2, p.y - p.r * 2, p.r * 4, p.r * 4);
        } else if (p.kind === 'mote') {
          g.globalAlpha = p.alpha * (0.35 + 0.65 * (0.5 + 0.5 * Math.sin(p.phase * 2.3)));
          g.drawImage(glow(), p.x - p.r * 3, p.y - p.r * 3, p.r * 6, p.r * 6);
        } else if (p.kind === 'leaf' || p.kind === 'petal') {
          var img = look(p);
          var turn = p.shape === 'pollen' ? 1 : Math.cos(p.flip);
          g.globalAlpha = p.shape === 'pollen' ? 0.8 : p.kind === 'leaf' ? 0.96 : 0.92;
          g.save();
          g.translate(p.x, p.y);
          g.rotate(p.rot);
          g.scale(Math.abs(turn) < 0.12 ? (turn < 0 ? -0.12 : 0.12) : turn, 1);
          g.drawImage(img, -p.size / 2, -p.size / 2, p.size, p.size);
          g.restore();
        }
      }
      // Drips: a bead swells at a leaf tip, lets go and falls.
      fx.globalAlpha = 1;
      for (i = 0; i < drips.length; i++) {
        var d = drips[i], stretch = 1 + Math.min(1.8, d.vy / 500);
        fx.beginPath();
        fx.ellipse(d.x, d.y + d.r * (d.vy ? stretch : 0.9), d.r, d.r * stretch, 0, 0, Math.PI * 2);
        fx.fillStyle = 'rgba(214,232,242,0.72)';
        fx.fill();
        fx.lineWidth = 0.7;
        fx.strokeStyle = 'rgba(30,50,62,0.55)';
        fx.stroke();
        fx.beginPath();
        fx.arc(d.x - d.r * 0.35, d.y + d.r * (d.vy ? stretch : 0.9) - d.r * 0.35, Math.max(0.4, d.r * 0.32), 0, Math.PI * 2);
        fx.fillStyle = 'rgba(255,255,255,0.9)';
        fx.fill();
      }
      bx.globalAlpha = fx.globalAlpha = 1;
    }

    // How many of each are in the air right now, e.g. { rain: 120, drip: 6 }.
    api.count = function () {
      var c = {};
      parts.forEach(function (p) { c[p.kind] = (c[p.kind] || 0) + 1; });
      if (drips.length) c.drip = drips.length;
      return c;
    };
    api.resize = function () {
      if (api.running) {
        resize();
        populate(plan());
        tipsAt = -1e9;
      }
    };
    api.reset = function () {
      leafSprites = {};
      tipsAt = -1e9;
      treeList = null;
      // What is falling takes the new trees as it comes round again.
      parts.forEach(function (p) {
        if (p.kind === 'leaf' || p.kind === 'petal') {
          var here = treesHere();
          p.tree = here[Math.floor(Math.random() * here.length)];
          var size = p.size;
          shape(p);
          if (p.shape === 'leaf' || p.shape === 'petal') p.size = size;
        }
      });
    };
    return api;
  })();

  /* ------------------------------------------------------------------ */
  /* The API                                                            */
  /* ------------------------------------------------------------------ */

  var seasons = Woodland.seasons = {
    // The season and weather on the page right now, and what they come from.
    state: state,
    getSeason: function () { return current.season; },
    getWeather: function () { return current.weather; },
    // 'auto' or a season; 'auto' follows the date.
    getSeasonChoice: seasonChoice,
    setSeason: function (choice) {
      if (choice !== 'auto' && SEASONS.indexOf(choice) < 0) throw new Error('Woodland season must be auto, spring, summer, fall or winter');
      save(KEY.season, choice === 'auto' ? null : choice);
      sky.reset();
      apply();
    },
    // 'auto' or a weather; 'auto' is the local weather if the person shares it, otherwise clear.
    getWeatherChoice: weatherChoice,
    setWeather: function (choice) {
      if (choice !== 'auto' && WEATHERS.indexOf(choice) < 0) throw new Error('Woodland weather must be auto, clear, wind, rain, storm or snow');
      save(KEY.weather, choice === 'auto' ? null : choice);
      sky.reset();
      apply();
      if (choice === 'auto' && localOn() && localStatus !== 'ok') checkWeather(false);
    },
    // Asks the browser for the person's location (it shows its own prompt) and fetches their
    // weather. Call it from a click. Resolves to the weather report, or null if it failed;
    // state().local.status says why.
    useLocalWeather: function () {
      save(KEY.local, 'on');
      save(KEY.weather, null);
      return checkWeather(true);
    },
    // Forgets the location and the last report.
    stopLocalWeather: function () {
      save(KEY.local, null);
      save(KEY.report, null);
      localStatus = 'off';
      apply();
    },
    // Rain, snow, leaves and petals: on unless the person turns them off. They only fall while
    // motion is welcome (see Woodland.breeze).
    getEffects: effectsOn,
    setEffects: function (on) {
      save(KEY.effects, on ? null : 'off');
      apply();
    },
    // Use another weather service: fn({ latitude, longitude }) returns (a promise of)
    // { weather: 'clear'|'wind'|'rain'|'storm'|'snow', strength: 0-1, summary, temperature (°C), wind (km/h), source }.
    setWeatherSource: function (fn) {
      source = typeof fn === 'function' ? fn : openMeteo;
    },
    // Turns a WMO weather code and wind speeds in km/h into { weather, strength, summary },
    // for weather sources that report WMO codes.
    fromWeatherCode: fromWeatherCode,
    // Wires up data-wl-control elements added after the page loaded.
    init: function (root) {
      syncControls(root || document);
    }
  };

  // Set the season right away, before the page paints.
  if (localOn()) localStatus = report() ? 'ok' : 'ask';
  apply();

  function start() {
    if (ready) return;
    ready = true;
    document.addEventListener('change', onChange);
    document.addEventListener('click', onClick);
    document.addEventListener('wl-breezechange', function () { sky.update(); });
    // A new wood grows new trees, and what falls follows them once their leaves are drawn.
    document.addEventListener('wl-woodchange', function () { setTimeout(sky.reset, 0); });
    document.addEventListener('visibilitychange', function () { sky.update(); });
    window.addEventListener('resize', sky.resize);
    // Also changes on another page of the same site.
    window.addEventListener('storage', function (e) {
      if (!e.key || e.key.indexOf('woodland-') === 0) { sky.reset(); apply(); }
    });
    apply();
    var r = report();
    if (localOn() && (!r || Date.now() - r.at > FRESH)) checkWeather(false);
    // Every quarter of an hour: the date may have moved on, and the weather may have changed.
    setInterval(function () {
      var rep = report();
      if (localOn() && (!rep || Date.now() - rep.at > FRESH)) checkWeather(false);
      else apply();
    }, 15 * 60 * 1000);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();

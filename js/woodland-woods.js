/*
 * Woodland UI woods. Plain JavaScript, no dependencies.
 *
 * Load it in <head> without defer, after the stylesheets, so the wood is in place before the page
 * first paints:
 *   <link rel="stylesheet" href="css/woodland.css">
 *   <script src="js/woodland-woods.js"></script>
 *
 * css/woodland.css does the drawing: data-wl-wood on any element picks the panel and trim woods
 * for everything inside it, and data-wl-trim picks the trim alone. This script
 *   - keeps the person's choice (in localStorage) and puts it on <html>: walnut, maple, oak, pine,
 *     birch or cherry, or "forest", where every piece (frame, card, board, tabs...) is cut from its
 *     own pair of woods
 *   - wires up controls marked data-wl-control="wood": a <select>, or radios inside a fieldset
 * js/woodland.js grows each wood's own tree in the leaves; in the forest, leaves on a piece match it,
 * and leaves that grow outside any piece get a tree of their own (data-wl-tree).
 * Woodland.woods is the API.
 */
(function () {
  'use strict';

  var Woodland = window.Woodland = window.Woodland || {};
  var html = document.documentElement;

  var WOODS = ['walnut', 'maple', 'oak', 'pine', 'birch', 'cherry'];
  var CHOICES = WOODS.concat('forest');
  var KEY = 'woodland-wood';
  var LABELS = { walnut: 'Walnut', maple: 'Maple', oak: 'Oak', pine: 'Pine', birch: 'Birch', cherry: 'Cherry', forest: 'Forest' };
  // What each wood is called on a panel and as trim.
  var NAMES = {
    panel: { walnut: 'maple', maple: 'maple', oak: 'white oak', pine: 'pine', birch: 'birch', cherry: 'cherry' },
    trim: { walnut: 'walnut', maple: 'flame maple', oak: 'fumed oak', pine: 'aged pine', birch: 'stained birch', cherry: 'aged cherry' }
  };
  // The pieces that each get their own woods in the forest mix. Everything inside a piece is cut
  // from the same pair, so a dialog's buttons match its frame and panel.
  var PIECES = '.wl-frame, .wl-card, .wl-board, .wl-note, .wl-banner, .wl-toast, .wl-folder, .wl-segmented, .wl-menubar';
  // Two cycles of different lengths, so neighbouring pieces differ and the pairs keep changing.
  var FOREST_PANELS = ['oak', 'cherry', 'maple', 'pine', 'birch'];
  var FOREST_TRIMS = ['walnut', 'oak', 'cherry', 'pine', 'maple', 'birch'];
  // Leaves that grow outside any piece get a tree of their own, from a list that starts at a
  // different place on each page. A forest has vines too: the kit's own.
  var SPOTS = '.wl-foliage-spot';
  var FOREST_TREES = ['maple', 'pine', 'cherry', 'vine', 'oak', 'birch', 'walnut'];
  var treeStart = (function () {
    var h = 0, path = location.pathname || '';
    for (var i = 0; i < path.length; i++) h = (h * 31 + path.charCodeAt(i)) % 9973;
    return h;
  })();

  var memory = {};
  function load() {
    try { return window.localStorage.getItem(KEY); } catch (e) { return memory[KEY] || null; }
  }
  function save(value) {
    try {
      if (value === null) window.localStorage.removeItem(KEY);
      else window.localStorage.setItem(KEY, value);
    } catch (e) { memory[KEY] = value; }
  }

  // The page's own wood, if its <html> names one, is the default; otherwise walnut.
  var pageDefault = CHOICES.indexOf(html.getAttribute('data-wl-wood')) >= 0 ? html.getAttribute('data-wl-wood') : 'walnut';
  function choice() {
    var c = load();
    return CHOICES.indexOf(c) >= 0 ? c : pageDefault;
  }

  /* ------------------------------------------------------------------ */
  /* The forest mix                                                     */
  /* ------------------------------------------------------------------ */

  var count = 0, trees = 0;
  function mixIn(el) {
    // Skip pieces already mixed, and pieces the page pinned to a wood of its own.
    if (el.hasAttribute('data-wl-forest') || el.hasAttribute('data-wl-wood') || el.hasAttribute('data-wl-trim')) return;
    el.setAttribute('data-wl-forest', '');
    el.setAttribute('data-wl-wood', FOREST_PANELS[count % FOREST_PANELS.length]);
    el.setAttribute('data-wl-trim', FOREST_TRIMS[count % FOREST_TRIMS.length]);
    count++;
  }
  function loose(spot) {
    for (var n = spot.parentElement; n && n !== html; n = n.parentElement) {
      if (n.hasAttribute('data-wl-wood') || n.hasAttribute('data-wl-tree') || n.matches(PIECES)) return false;
    }
    return true;
  }
  function mixSpot(spot) {
    if (spot.hasAttribute('data-wl-forest') || spot.hasAttribute('data-wl-tree') || spot.hasAttribute('data-wl-wood') || !loose(spot)) return;
    spot.setAttribute('data-wl-forest', '');
    spot.setAttribute('data-wl-tree', FOREST_TREES[(treeStart + trees++) % FOREST_TREES.length]);
  }
  // root: an element, or a shadow root or other fragment.
  function mix(root) {
    var element = root.nodeType === 1;
    if (!element && root.nodeType !== 11) return;
    if (element && root.matches(PIECES)) mixIn(root);
    var list = root.querySelectorAll(PIECES);
    for (var i = 0; i < list.length; i++) mixIn(list[i]);
    if (element && root.matches(SPOTS)) mixSpot(root);
    list = root.querySelectorAll(SPOTS);
    for (i = 0; i < list.length; i++) mixSpot(list[i]);
  }
  function unmix() {
    var list = document.querySelectorAll('[data-wl-forest]');
    for (var i = 0; i < list.length; i++) {
      list[i].removeAttribute('data-wl-forest');
      list[i].removeAttribute('data-wl-wood');
      list[i].removeAttribute('data-wl-trim');
      list[i].removeAttribute('data-wl-tree');
    }
    count = 0;
    trees = 0;
  }

  // The wood under an element: the nearest data-wl-wood picks the panel; the nearest
  // data-wl-trim, or data-wl-wood without one, picks the trim. (CSS shows the same names in
  // elements marked data-wl-wood-name; this is for scripts.)
  function woodOf(el, kind) {
    for (var n = el; n && n.nodeType === 1; n = n.parentElement) {
      var trim = n.getAttribute('data-wl-trim'), wood = n.getAttribute('data-wl-wood');
      if (kind === 'trim' && WOODS.indexOf(trim) >= 0) return trim;
      if (WOODS.indexOf(wood) >= 0) return wood;
    }
    return 'walnut';
  }
  function nameOf(el, kind) {
    return NAMES[kind === 'trim' ? 'trim' : 'panel'][woodOf(el, kind === 'trim' ? 'trim' : 'panel')];
  }

  /* ------------------------------------------------------------------ */
  /* Applying a choice                                                  */
  /* ------------------------------------------------------------------ */

  var current = null;
  function apply() {
    var c = choice();
    var changed = c !== current;
    current = c;
    html.setAttribute('data-wl-wood', c);
    if (changed) {
      unmix();
      if (c === 'forest' && document.body) mix(document.body);
    }
    if (document.body) syncControls(document);
    if (changed) document.dispatchEvent(new CustomEvent('wl-woodchange', { detail: { wood: c } }));
  }

  function syncControls(root) {
    var list = root.querySelectorAll('[data-wl-control="wood"]');
    for (var i = 0; i < list.length; i++) {
      var el = list[i];
      if (el.tagName === 'SELECT') el.value = current;
      else {
        var radios = el.querySelectorAll('input[type="radio"]');
        for (var j = 0; j < radios.length; j++) radios[j].checked = radios[j].value === current;
      }
    }
  }

  // In the forest, pieces get their woods as they arrive, before they are painted: while the page
  // is being read, and later (toasts, content loaded on demand).
  var observer = new MutationObserver(function (records) {
    if (current !== 'forest') return;
    for (var i = 0; i < records.length; i++) {
      var added = records[i].addedNodes;
      for (var j = 0; j < added.length; j++) {
        mix(added[j]);
        // Leaves drawn before their piece got its woods grow its tree now.
        if (added[j].nodeType === 1 && window.Woodland && Woodland.foliage) Woodland.foliage.refresh(added[j]);
      }
    }
  });

  /* ------------------------------------------------------------------ */
  /* The API                                                            */
  /* ------------------------------------------------------------------ */

  Woodland.woods = {
    WOODS: WOODS.slice(),
    // 'walnut' | 'maple' | 'oak' | 'pine' | 'birch' | 'cherry' | 'forest'
    get: function () { return current; },
    // Pass null to go back to the page's own wood.
    set: function (wood) {
      if (wood !== null && CHOICES.indexOf(wood) < 0) throw new Error('Woodland wood must be walnut, maple, oak, pine, birch, cherry or forest');
      save(wood);
      apply();
    },
    label: function (wood) { return LABELS[wood]; },
    // The name of the panel or trim wood an element sits on, e.g. nameOf(button, 'trim') → 'aged cherry'.
    nameOf: nameOf,
    // Mixes in and wires up content in a shadow root or added some other way the page's observer
    // cannot see.
    init: function (root) {
      root = root || document;
      if (current === 'forest') mix(root === document ? document.body : root);
      syncControls(root);
    }
  };

  // The wood goes on <html> right away; the rest once there is a body to work on.
  apply();
  observer.observe(html, { childList: true, subtree: true });

  function start() {
    if (current === 'forest') mix(document.body);
    syncControls(document);
    document.addEventListener('change', function (e) {
      var control = e.target.closest && e.target.closest('[data-wl-control="wood"]');
      if (control && CHOICES.indexOf(e.target.value) >= 0) Woodland.woods.set(e.target.value);
    });
    // Another tab chose a wood.
    window.addEventListener('storage', function (e) { if (e.key === KEY) apply(); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();

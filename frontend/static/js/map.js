/* ==========================================================================
   Interactive campus map - vector SVG floor plan drawn from /api/map
   - buildings are clickable (asks Mitra for directions)
   - a route from the entrance is drawn with a glowing, marching line and a
     "walker" dot that travels the path
   ========================================================================== */
(function () {
  'use strict';
  const NS = 'http://www.w3.org/2000/svg';
  const el = (tag, attrs = {}, parent) => {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  };

  const CampusMap = {
    data: null, lang: 'en', root: null, svg: null, bldGroup: null, routeGroup: null, onSelect: null, raf: 0,

    async init(container, onSelect) {
      this.root = container; this.onSelect = onSelect;
      try {
        this.data = await (await fetch('/api/map')).json();
      } catch (e) { container.textContent = 'Map unavailable'; return; }
      this.draw();
    },

    draw() {
      const d = this.data; if (!d) return;
      this.root.innerHTML = '';
      const [, , W, H] = d.viewBox;
      const svg = this.svg = el('svg', { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: 'xMidYMid meet' }, this.root);

      const defs = el('defs', {}, svg);
      const g = el('linearGradient', { id: 'routeGrad', x1: 0, y1: 0, x2: 1, y2: 1 }, defs);
      el('stop', { offset: 0, 'stop-color': '#7df9ff' }, g); el('stop', { offset: 1, 'stop-color': '#c4b5fd' }, g);

      el('rect', { class: 'ground', x: 14, y: 14, width: W - 28, height: H - 28, rx: 26 }, svg);

      // decorative trees
      [[30, 30], [970, 30], [30, 590], [970, 590], [470, 300], [530, 300], [470, 460], [545, 505], [455, 505], [20, 200], [980, 200], [20, 400], [980, 400]].forEach(([x, y]) =>
        el('circle', { class: 'tree', cx: x, cy: y, r: 9 + ((x + y) % 5) }, svg));

      // walkways
      const nodes = Object.fromEntries(d.nodes.map(n => [n.id, n]));
      const paths = el('g', {}, svg);
      d.edges.forEach(e => {
        const a = nodes[e.a], b = nodes[e.b];
        el('line', { class: 'path-base', x1: a.x, y1: a.y, x2: b.x, y2: b.y }, paths);
      });
      d.edges.forEach(e => {
        const a = nodes[e.a], b = nodes[e.b];
        el('line', { class: 'path-dash', x1: a.x, y1: a.y, x2: b.x, y2: b.y }, paths);
      });

      // buildings
      this.bldGroup = el('g', {}, svg);
      d.locations.forEach(l => {
        const gb = el('g', { class: `bld ${l.kind}`, 'data-id': l.id }, this.bldGroup);
        el('rect', { class: 'body', x: l.x, y: l.y, width: l.w, height: l.h, rx: l.kind === 'sports' ? 40 : 14 }, gb);
        if (l.kind === 'sports') {      // running track
          el('rect', { x: l.x + 18, y: l.y + 18, width: l.w - 36, height: l.h - 36, rx: 30, fill: 'none',
                       stroke: 'rgba(74,222,128,.5)', 'stroke-width': 2, 'stroke-dasharray': '5 5' }, gb);
        }
        const t = el('text', { x: l.x + l.w / 2, y: l.y + l.h / 2 + 5 }, gb);
        gb.appendChild(t);
        t.dataset.loc = l.id;
        gb.addEventListener('click', () => this.onSelect && this.onSelect(l.id));
      });
      this.routeGroup = el('g', {}, svg);

      // "you are here"
      const you = el('g', { class: 'you' }, svg);
      const e = nodes['E'];
      el('circle', { class: 'pulse', cx: e.x, cy: e.y - 4, r: 14 }, you);
      el('circle', { cx: e.x, cy: e.y - 4, r: 7, fill: '#ff7aa8', stroke: '#fff', 'stroke-width': 2.5 }, you);

      this.setLang(this.lang);
    },

    setLang(lang) {
      this.lang = lang;
      if (!this.data) return;
      const byId = Object.fromEntries(this.data.locations.map(l => [l.id, l]));
      this.bldGroup.querySelectorAll('text').forEach(t => {
        const l = byId[t.dataset.loc];
        const name = l['name_' + lang] || l.name_en;
        const max = Math.floor(l.w / 11.8);
        t.textContent = name;
        t.style.fontSize = name.length > max ? Math.max(12, 21 * max / name.length) + 'px' : '';
        if (l.kind === 'gate') { t.setAttribute('x', l.x + l.w + 10); t.setAttribute('y', 585 + 6); t.style.textAnchor = 'start'; t.style.fill = '#ffb3cd'; }
      });
    },

    clear() {
      cancelAnimationFrame(this.raf);
      if (!this.svg) return;
      this.routeGroup.innerHTML = '';
      this.root.classList.remove('has-target');
      this.bldGroup.querySelectorAll('.hot').forEach(n => n.classList.remove('hot'));
    },

    showRoute(route) {
      this.clear();
      if (!this.svg || !route) return;
      const target = this.bldGroup.querySelector(`[data-id="${route.target}"]`);
      this.root.classList.add('has-target');
      if (target) target.classList.add('hot');
      if (route.points.length < 2) return;

      const dAttr = route.points.map((p, i) => (i ? 'L' : 'M') + p[0] + ' ' + p[1]).join(' ');
      el('path', { class: 'route-glow', d: dAttr }, this.routeGroup);
      const line = el('path', { class: 'route-line', d: dAttr }, this.routeGroup);

      // travelling walker
      const len = line.getTotalLength();
      const walker = el('g', { class: 'walker' }, this.routeGroup);
      el('circle', { r: 9, fill: '#7df9ff', stroke: '#fff', 'stroke-width': 3 }, walker);
      el('circle', { r: 3, fill: '#04122b' }, walker);
      const t0 = performance.now(), dur = Math.max(2200, len * 7);
      const step = (now) => {
        const p = ((now - t0) % (dur + 900)) / dur;
        const k = Math.min(1, p);
        const pt = line.getPointAtLength(len * (1 - Math.pow(1 - k, 2)));
        walker.setAttribute('transform', `translate(${pt.x} ${pt.y})`);
        walker.style.opacity = p > 1 ? Math.max(0, 1 - (p - 1) / 0.35) : 1;
        this.raf = requestAnimationFrame(step);
      };
      this.raf = requestAnimationFrame(step);
    },
  };
  window.CampusMap = CampusMap;
})();

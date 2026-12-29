(function () {
  const SVG_NS = 'http://www.w3.org/2000/svg';

  // Shared MAP calibration matching hazard-reporting.html and live-feed.html
  const MAP = {
    left: 0.0245,
    top: 0.087,
    width: 0.945,
    height: 0.925,
  };

  const STATUS_COLORS = {
    critical: '#E63946',
    rising: '#D97706',
    stable: '#2EC4B6',
  };

  const VIEW_W = 200; // matches 2:1 .night-map aspect ratio so circles stay round
  const VIEW_H = 100;

  let cachedHotspots = [];
  let cachedQuakes = [];
  let expandedClusters = new Set();
  let highlightedName = null;

  function project(lat, lng) {
    return {
      x: (MAP.left + ((lng + 180) / 360) * MAP.width) * VIEW_W,
      y: (MAP.top + ((90 - lat) / 180) * MAP.height) * VIEW_H,
    };
  }

  function degDistance(a, b) {
    const dLat = a.lat - b.lat;
    const dLng = a.lng - b.lng;
    return Math.hypot(dLat, dLng);
  }

  function makeSvg(tag, attrs = {}) {
    const el = document.createElementNS(SVG_NS, tag);
    Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, String(v)));
    return el;
  }

  function buildClusters(hotspots) {
    const used = new Set();
    const groups = [];

    for (let i = 0; i < hotspots.length; i += 1) {
      if (used.has(i)) continue;
      const seed = hotspots[i];
      const members = [seed];
      used.add(i);

      for (let j = i + 1; j < hotspots.length; j += 1) {
        if (used.has(j)) continue;
        if (degDistance(seed, hotspots[j]) <= 12) {
          members.push(hotspots[j]);
          used.add(j);
        }
      }

      const criticalCount = members.filter((m) => m.status === 'critical').length;
      const shouldCluster = members.length >= 3 || (members.length === 2 && criticalCount === 2);
      const key = members.map((m) => m.name).sort().join('|');

      if (shouldCluster && !expandedClusters.has(key)) {
        const total = members.reduce((s, m) => s + Number(m.count || 0), 0);
        const avgLat = members.reduce((s, m) => s + Number(m.lat), 0) / members.length;
        const avgLng = members.reduce((s, m) => s + Number(m.lng), 0) / members.length;
        groups.push({ isCluster: true, key, members, total, lat: avgLat, lng: avgLng });
      } else {
        members.forEach((m) => groups.push({ isCluster: false, item: m }));
      }
    }
    return groups;
  }

  function render() {
    const svg = document.getElementById('hotspot-svg');
    if (!svg) return;
    svg.setAttribute('viewBox', `0 0 ${VIEW_W} ${VIEW_H}`);
    svg.innerHTML = '';

    if (!cachedHotspots.length && !cachedQuakes.length) return;

    // 1. Arcs from earthquakes to nearest critical hotspot within 60 degrees
    const criticals = cachedHotspots.filter((h) => h.status === 'critical');
    const arcLayer = makeSvg('g');
    cachedQuakes.forEach((q) => {
      let nearest = null;
      let bestDist = Infinity;
      criticals.forEach((c) => {
        const d = degDistance(q, c);
        if (d < bestDist) {
          bestDist = d;
          nearest = c;
        }
      });
      if (!nearest || bestDist > 60) return;

      const p1 = project(Number(q.lat), Number(q.lng));
      const p2 = project(Number(nearest.lat), Number(nearest.lng));
      const dist = Math.hypot(p2.x - p1.x, p2.y - p1.y);
      const cx = (p1.x + p2.x) / 2;
      const cy = Math.max(2, (p1.y + p2.y) / 2 - dist * 0.25);
      const dPath = `M ${p1.x.toFixed(2)} ${p1.y.toFixed(2)} Q ${cx.toFixed(2)} ${cy.toFixed(2)} ${p2.x.toFixed(2)} ${p2.y.toFixed(2)}`;

      arcLayer.appendChild(makeSvg('path', {
        d: dPath,
        stroke: '#E63946',
        'stroke-opacity': '0.5',
        'stroke-width': '0.35',
        class: 'night-arc',
      }));
      arcLayer.appendChild(makeSvg('path', {
        d: dPath,
        stroke: '#FF9DA4',
        'stroke-opacity': '0.78',
        'stroke-width': '0.12',
        class: 'night-arc',
      }));
    });
    svg.appendChild(arcLayer);

    // 2. Earthquake markers
    cachedQuakes.forEach((q) => {
      const p = project(Number(q.lat), Number(q.lng));
      const dot = makeSvg('circle', {
        cx: p.x.toFixed(2),
        cy: p.y.toFixed(2),
        r: '0.85',
        fill: '#C3C6D5',
        stroke: '#FFFFFF',
        'stroke-width': '0.15',
      });
      dot.appendChild(Object.assign(document.createElementNS(SVG_NS, 'title'), {
        textContent: `${q.title} (earthquake)`,
      }));
      svg.appendChild(dot);
    });

    // 3. Hotspots and clusters
    buildClusters(cachedHotspots).forEach((entry) => {
      if (entry.isCluster) {
        const p = project(entry.lat, entry.lng);
        const r = 3 + entry.total / 15;
        const g = makeSvg('g', { style: 'cursor:pointer;' });
        g.appendChild(makeSvg('circle', {
          cx: p.x.toFixed(2),
          cy: p.y.toFixed(2),
          r: (r * 1.4).toFixed(2),
          fill: '#2EC4B6',
          class: 'night-marker-glow',
        }));
        const bubble = makeSvg('circle', {
          cx: p.x.toFixed(2),
          cy: p.y.toFixed(2),
          r: r.toFixed(2),
          fill: '#031427',
          stroke: '#2EC4B6',
          'stroke-width': '0.45',
        });
        bubble.appendChild(Object.assign(document.createElementNS(SVG_NS, 'title'), {
          textContent: `Cluster: ${entry.members.length} hotspots (${entry.total} reports). Click to expand.`,
        }));
        g.appendChild(bubble);
        const label = makeSvg('text', {
          x: p.x.toFixed(2),
          y: p.y.toFixed(2),
          class: 'night-cluster-text',
        });
        label.textContent = String(entry.total);
        g.appendChild(label);
        g.addEventListener('click', () => {
          expandedClusters.add(entry.key);
          render();
        });
        svg.appendChild(g);
        return;
      }

      const h = entry.item;
      const p = project(Number(h.lat), Number(h.lng));
      const count = Number(h.count || 0);
      const r = 1.2 + (Math.min(count, 30) / 30) * 1.8;
      const color = STATUS_COLORS[h.status] || '#2EC4B6';

      svg.appendChild(makeSvg('circle', {
        cx: p.x.toFixed(2),
        cy: p.y.toFixed(2),
        r: (r * 2.2).toFixed(2),
        fill: color,
        class: 'night-marker-glow',
      }));

      if (h.status === 'critical') {
        svg.appendChild(makeSvg('circle', {
          cx: p.x.toFixed(2),
          cy: p.y.toFixed(2),
          r: (r * 1.7).toFixed(2),
          stroke: color,
          class: 'night-marker-ring',
        }));
      }

      if (highlightedName && h.name === highlightedName) {
        svg.appendChild(makeSvg('circle', {
          cx: p.x.toFixed(2),
          cy: p.y.toFixed(2),
          r: (r * 1.9).toFixed(2),
          class: 'night-marker-once',
        }));
      }

      const dot = makeSvg('circle', {
        cx: p.x.toFixed(2),
        cy: p.y.toFixed(2),
        r: r.toFixed(2),
        fill: color,
        stroke: '#FFFFFF',
        'stroke-width': '0.15',
      });
      dot.appendChild(Object.assign(document.createElementNS(SVG_NS, 'title'), {
        textContent: `${h.name} — ${count} reports (${h.status})`,
      }));
      svg.appendChild(dot);
    });
  }

  async function refresh(days = 30) {
    try {
      const [hotspotsRes, liveRes] = await Promise.all([
        fetch(`/api/analytics/hotspots?days=${encodeURIComponent(days)}`),
        fetch('/api/live/events?source='),
      ]);
      cachedHotspots = hotspotsRes.ok ? await hotspotsRes.json() : [];
      const livePayload = liveRes.ok ? await liveRes.json() : { events: [] };
      const allEvents = Array.isArray(livePayload.events) ? livePayload.events : [];
      cachedQuakes = allEvents.filter((e) => e.event_type === 'earthquake');
    } catch {
      cachedHotspots = [];
      cachedQuakes = [];
    }
    expandedClusters.clear();
    render();
  }

  window.NightHotspotMap = {
    refresh,
    highlight(name) {
      highlightedName = name;
      // Ensure highlighted hotspot is visible if currently collapsed in a cluster
      cachedHotspots.forEach((h) => {
        if (h.name === name) {
          expandedClusters = new Set([...expandedClusters]);
        }
      });
      render();
      setTimeout(() => {
        if (highlightedName === name) {
          highlightedName = null;
          render();
        }
      }, 1400);
    },
  };
})();

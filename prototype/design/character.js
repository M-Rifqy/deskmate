// Character design, hand-placed curves per pose. Ground is y = 0, up is negative, the cat faces right.
(function () {
  const INK = "#000", WHITE = "#fff";
  // smooth closed shape through points
  function blob(c, pts) {
    const n = pts.length, k = 0.17; c.beginPath(); c.moveTo(...pts[0]);
    for (let i = 0; i < n; i++) {
      const a = pts[(i + n - 1) % n], b = pts[i], d = pts[(i + 1) % n], e = pts[(i + 2) % n];
      c.bezierCurveTo(b[0] + (d[0] - a[0]) * k, b[1] + (d[1] - a[1]) * k, d[0] - (e[0] - b[0]) * k, d[1] - (e[1] - b[1]) * k, d[0], d[1]);
    }
    c.closePath(); c.fillStyle = INK; c.fill();
  }
  // tapered tube along a curve; pts are [x, y, radius]. gap > 0 cuts a thin gap into whatever is behind it
  function tube(c, pts, gap) {
    const s = [], n = pts.length, at = i => pts[Math.max(0, Math.min(n - 1, i))];
    for (let i = 0; i < n - 1; i++) for (let j = 0; j < 14; j++) {
      const t = j / 14, [a, b, d, e] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
      s.push([0, 1, 2].map(m => 0.5 * (2 * b[m] + (d[m] - a[m]) * t + (2 * a[m] - 5 * b[m] + 4 * d[m] - e[m]) * t * t + (3 * b[m] - a[m] - 3 * d[m] + e[m]) * t * t * t)));
    }
    s.push(pts[n - 1]);
    const fill = g => {
      const L = [], R = []; let ang = 0;
      s.forEach((p, i) => {
        const q = s[Math.min(i + 1, s.length - 1)], o = s[Math.max(i - 1, 0)]; ang = Math.atan2(q[1] - o[1], q[0] - o[0]);
        const nx = -Math.sin(ang) * (p[2] + g), ny = Math.cos(ang) * (p[2] + g); L.push([p[0] + nx, p[1] + ny]); R.push([p[0] - nx, p[1] - ny]);
      });
      const e = s[s.length - 1], f = s[0], a0 = Math.atan2(s[1][1] - f[1], s[1][0] - f[0]);
      c.beginPath(); L.forEach(p => c.lineTo(...p)); c.arc(e[0], e[1], e[2] + g, ang + Math.PI / 2, ang - Math.PI / 2, true);
      R.reverse().forEach(p => c.lineTo(...p)); c.arc(f[0], f[1], f[2] + g, a0 - Math.PI / 2, a0 + Math.PI / 2, true); c.closePath(); c.fill();
    };
    if (gap) {
      const from = pts.crease === undefined ? 0.55 : pts.crease; c.globalCompositeOperation = "destination-out";
      s.forEach((q, i) => { const u = (i / (s.length - 1) - from) / 0.25; if (u > 0) { c.beginPath(); c.arc(q[0], q[1], q[2] + gap * Math.min(1, u), 0, 7); c.fill(); } });
      c.globalCompositeOperation = "source-over";
    }
    c.fillStyle = INK; fill(0);
  }
  function ear(c, x, y, rot, w, h, inner) {
    const shape = (w, h, r) => { c.beginPath(); c.moveTo(-w, 14); c.bezierCurveTo(-w * 1.02, -h * 0.3, -w * 0.5, -h * 0.78, -r, -h + r * 0.7);
      c.quadraticCurveTo(0, -h - r * 0.55, r, -h + r * 0.8); c.bezierCurveTo(w * 0.62, -h * 0.72, w * 1.05, -h * 0.28, w, 14); c.closePath(); c.fill(); };
    c.save(); c.translate(x, y); c.rotate(rot); w *= 1.12; h *= 0.84; c.fillStyle = INK; shape(w, h, 8);
    const m = Math.abs(inner || 0);
    if (m > 0.1) { c.translate(inner * w * 0.14, -h * 0.1); c.fillStyle = WHITE; shape(w * 0.42 * m, h * 0.58 * m, 3 * m); }
    c.restore();
  }
  // big soft head: a squashed round shape, fuller at the cheeks; bump pushes the muzzle side out a little
  const skull = bump => Array.from({ length: 20 }, (_, i) => {
    const a = i / 20 * Math.PI * 2, cs = Math.cos(a), sn = Math.sin(a), pw = (v, e) => Math.sign(v) * Math.abs(v) ** e;
    const m = bump * Math.exp(-(((a - 0.3 + Math.PI) % (Math.PI * 2) - Math.PI) ** 2) / 0.12);
    return [pw(cs, 0.9) * (65 + sn * 3) + m, pw(sn, 0.94) * 51];
  });
  const HEADS = { front: skull(0), quarter: skull(1.5), side: skull(2) };
  // o: x, y, rot, view, ears [near, far] extra rotation, earH, eye, pupil, look [x, y], sx, sy
  function head(c, o) {
    const e = o.ears || [0, 0], H = o.earH || 1, E = o.eye || 1, P = o.pupil || 1, L = o.look || [0, 0];
    c.save(); c.translate(o.x, o.y); c.rotate(o.rot || 0); c.scale((o.sx || 1) * 1.1, (o.sy || 1) * 1.1);
    if (o.view === "side") { ear(c, 20, -34, 0.3 + e[1], 19, 54 * H); ear(c, -14, -30, -0.12 + e[0], 26, 64 * H, 1); }
    else if (o.view === "quarter") { ear(c, 34, -32, 0.34 + e[1], 19, 57 * H, 1); ear(c, -33, -26, -0.42 + e[0], 27, 66 * H, 1); }
    else { ear(c, 37, -26, 0.42 + e[1], 26, 64 * H, o.view === "back" ? 0 : -1); ear(c, -37, -26, -0.42 + e[0], 26, 64 * H, o.view === "back" ? 0 : 1); }
    blob(c, HEADS[o.view] || HEADS.front);
    const eye = (x, y, rx, ry, rot) => {
      c.save(); c.translate(x, y); c.rotate(rot); c.fillStyle = WHITE; c.beginPath(); c.ellipse(0, 0, rx * E, ry * E, 0, 0, 7); c.fill();
      c.fillStyle = INK; c.beginPath(); c.ellipse(L[0] * rx * 0.22, L[1] * ry * 0.18, rx * 0.72 * P, ry * 0.76 * P, 0, 0, 7); c.fill(); c.restore();
    };
    if (o.view === "front") { eye(-26, 5, 21, 26, 0.09); eye(26, 5, 21, 26, -0.09); }
    if (o.view === "quarter") { eye(0, 5, 21.5, 26.5, 0.07); eye(43, 3, 15, 24, -0.05); }
    if (o.view === "side") eye(34, 3, 17.5, 25.5, -0.04);
    c.restore();
  }
  const lines = (c, list, w) => { c.strokeStyle = INK; c.lineCap = "round"; c.lineWidth = w || 5; for (const l of list) { c.beginPath(); c.moveTo(l[0], l[1]); c.lineTo(l[2], l[3]); c.stroke(); } };

  // tail as an open hook: base (x, y), side = which way it goes, s = size, a = swing
  const tail = (c, x, y, side, s, a, gap) => {
    c.save(); c.translate(x, y); c.rotate(a || 0); c.scale(side * (s || 1), s || 1);
    const p = [[0, 0, 11], [22, 12, 11.5], [48, 14, 12], [72, 2, 12.3], [85, -20, 12.6], [83, -44, 13], [68, -58, 13.3], [52, -58, 13.5]]; p.crease = 0.04;
    tube(c, p, gap); c.restore();
  };
  const POSES = {
    front(c) {
      tail(c, 24, -26, 1, 0.92);
      tube(c, [[-26, -30, 14], [-31, -11, 11.5]]); tube(c, [[26, -30, 14], [31, -11, 11.5]]);
      blob(c, [[0, -92], [24, -84], [32, -58], [37, -32], [24, -16], [0, -13], [-24, -16], [-37, -32], [-32, -58], [-24, -84]]);
      tube(c, [[-15, -52, 12], [-16, -28, 12.5], [-16, -12, 13.5]], 2.2); tube(c, [[15, -52, 12], [16, -28, 12.5], [16, -12, 13.5]], 2.2);
      head(c, { x: 0, y: -130, rot: -0.05, view: "front", ears: [0.03, 0.1] });
    },
    quarter(c) {
      tail(c, -32, -36, -1, 0.98, 0.1);
      tube(c, [[-14, -34, 12], [-12, -16, 11]]); tube(c, [[34, -40, 12], [39, -14, 12]]);
      blob(c, [[18, -92], [38, -78], [42, -52], [28, -28], [0, -18], [-28, -18], [-46, -32], [-42, -54], [-20, -72]]);
      tube(c, [[-32, -38, 17], [-35, -22, 14], [-31, -12, 13.5]], 2.2); tube(c, [[14, -56, 13], [15, -30, 12.5], [18, -12, 13.5]], 2.2);
      head(c, { x: 14, y: -130, rot: 0.06, view: "quarter", look: [0.4, 0] });
    },
    side(c) {
      tail(c, -46, -50, -1, 0.95, 0.3);
      tube(c, [[-28, -38, 13], [-24, -12, 11.5]]); tube(c, [[34, -44, 13], [40, -12, 11.5]]);
      blob(c, [[34, -86], [48, -64], [40, -40], [16, -26], [-20, -23], [-50, -28], [-62, -48], [-50, -68], [-22, -72], [8, -78]]);
      tube(c, [[-44, -46, 19], [-50, -26, 14], [-44, -12, 13.5]], 2.2); tube(c, [[18, -54, 14], [17, -30, 12.5], [22, -12, 13.5]], 2.2);
      head(c, { x: 34, y: -124, rot: 0.02, view: "side", look: [0.4, 0] });
    },
    back(c) {
      head(c, { x: 0, y: -130, rot: 0.05, view: "back" });
      tube(c, [[-22, -30, 15], [-27, -12, 13]]); tube(c, [[22, -30, 15], [27, -12, 13]]);
      blob(c, [[0, -92], [25, -84], [35, -58], [41, -32], [28, -13], [0, -9], [-28, -13], [-41, -32], [-35, -58], [-25, -84]]);
      tail(c, 6, -40, 1, 0.92, 0.12, 2.4);
    },
    sit(c) {
      tail(c, 28, -24, 1, 0.98);
      blob(c, [[0, -96], [23, -88], [33, -62], [45, -34], [44, -12], [22, -4], [-22, -4], [-44, -12], [-45, -34], [-33, -62], [-23, -88]]);
      tube(c, [[-34, -11, 12], [-24, -10, 12.5]], 0); tube(c, [[34, -11, 12], [24, -10, 12.5]], 0);
      tube(c, [[-11, -58, 11], [-12, -30, 11], [-13, -11, 12.5]], 2.2); tube(c, [[11, -58, 11], [12, -30, 11], [13, -11, 12.5]], 2.2);
      head(c, { x: -4, y: -134, rot: -0.2, view: "front", ears: [0.06, 0.24], look: [0.7, -0.6] });
    },
    walk(c) {
      tail(c, -44, -54, -1, 0.98, 0.5);
      tube(c, [[-32, -42, 14], [-20, -26, 12.5], [-16, -12, 12.5]]); tube(c, [[32, -48, 13], [26, -26, 12], [18, -12, 12]]);
      blob(c, [[36, -90], [49, -68], [42, -44], [16, -30], [-20, -27], [-48, -33], [-60, -52], [-48, -72], [-20, -76], [10, -82]]);
      tube(c, [[-44, -48, 19], [-58, -28, 14], [-66, -12, 13.5]], 2.2); tube(c, [[24, -56, 14.5], [42, -38, 13], [60, -26, 14]], 2.2);
      head(c, { x: 34, y: -130, rot: -0.09, view: "side", ears: [-0.08, 0], look: [0.5, -0.3] });
    },
    run(c) {
      c.save(); c.translate(-8, -16);
      tail(c, -58, -60, -1, 1, 0.08);
      tube(c, [[-50, -46, 14], [-78, -32, 12.5], [-104, -30, 12.5]]); tube(c, [[50, -46, 13], [78, -34, 12], [104, -40, 12.5]]);
      blob(c, [[54, -82], [64, -60], [52, -38], [18, -30], [-26, -33], [-60, -38], [-72, -56], [-58, -74], [-22, -76], [18, -80]]);
      tube(c, [[-54, -50, 19], [-80, -22, 14], [-108, -10, 13.5]], 2.2); tube(c, [[40, -50, 14.5], [66, -22, 13], [92, -14, 14]], 2.2);
      head(c, { x: 62, y: -104, rot: 0.14, view: "side", ears: [-0.62, -0.5], look: [0.9, 0], sx: 1.05, sy: 0.96 });
      c.restore(); lines(c, [[-168, -46, -148, -46], [-178, -24, -146, -24], [-146, -2, -106, -2]]);
    },
    jump(c) {
      c.save(); c.translate(-4, -46); c.rotate(-0.34);
      tail(c, -52, -50, -1, 1, 0.3);
      tube(c, [[-44, -42, 14], [-62, -18, 12.5], [-60, 6, 12.5]]); tube(c, [[48, -60, 13], [86, -60, 12], [122, -72, 13.5]]);
      blob(c, [[46, -92], [59, -70], [50, -46], [18, -32], [-22, -28], [-54, -32], [-67, -51], [-54, -70], [-22, -74], [14, -84]]);
      tube(c, [[-52, -44, 19], [-80, -24, 14], [-96, -2, 13.5]], 2.2); tube(c, [[34, -54, 14.5], [64, -34, 13], [92, -34, 14.5]], 2.2);
      c.restore();
      head(c, { x: 8, y: -178, rot: -0.12, view: "quarter", ears: [-0.12, 0.12], earH: 1.12, eye: 1.12, pupil: 0.82, look: [0.4, -0.5], sx: 0.98, sy: 1.04 });
      lines(c, [[-62, -4, -78, 8], [-36, 0, -44, 14], [-8, -2, -4, 12]]);
    },
  };
  window.Character = { POSES, head, blob, tube, ear, skull };
})();

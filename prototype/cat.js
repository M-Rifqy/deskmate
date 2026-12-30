// Animated rig for the approved design (design/character.js). Every pose is a flat list of numbers,
// so any pose can melt into any other; the per-frame motion is layered on top in draw().
(function () {
  const { blob, tube, ear, skull } = window.Character, INK = "#000", WHITE = "#fff";
  const HOOK = [[0, 0, 11], [22, 12, 11.5], [48, 14, 12], [72, 2, 12.3], [85, -20, 12.6], [83, -44, 13], [68, -58, 13.3], [52, -58, 13.5]];
  const hook = (x, y, side, s, a) => HOOK.map(([px, py, r]) => {
    const X = px * side * s, Y = py * s; return [x + X * Math.cos(a) - Y * Math.sin(a), y + X * Math.sin(a) + Y * Math.cos(a), r * s];
  });
  // head seen from each side: near ear, far ear [x, y, rot, w, h, inner], near eye, far eye [x, y, rx, ry, rot], muzzle bump
  const VIEW = {
    front: [-37, -26, -0.42, 26, 64, 1, 37, -26, 0.42, 26, 64, -1, -26, 5, 21, 26, 0.09, 26, 5, 21, 26, -0.09, 0],
    quarter: [-33, -26, -0.42, 27, 66, 1, 34, -32, 0.34, 19, 57, 1, 0, 5, 21.5, 26.5, 0.07, 43, 3, 15, 24, -0.05, 1.5],
    side: [-14, -30, -0.12, 26, 64, 1, 20, -34, 0.3, 19, 54, 0, 34, 3, 17.5, 25.5, -0.04, 62, 3, 0, 22, 0, 2],
    back: [-37, -26, -0.42, 26, 64, 0, 37, -26, 0.42, 26, 64, 0, 62, 3, 0, 22, 0, 62, 3, 0, 22, 0, 0],
  };
  // offsets into the flat list
  const BODY = 0, HF = 20, FF = 29, HN = 38, FN = 47, TAIL = 56, GROUP = 80, HEAD = 83, VW = 93;
  // legs: hf/ff = far (or right) hind and front, hn/fn = near (or left); g = [x, y, rot] of the body group
  // h = head [x, y, rot, sx, sy, near ear rot, far ear rot, ear height, eye size, pupil size]
  // under = legs drawn behind the body, top = drawn after the head
  const make = o => ({
    n: [...o.body.flat(), ...o.hf.flat(), ...o.ff.flat(), ...o.hn.flat(), ...o.fn.flat(), ...o.tail.flat(), ...(o.g || [0, 0, 0]),
        ...o.h.concat([0, 0, 0, 1, 1, 0, 0, 1, 1, 1].slice(o.h.length)), ...VIEW[o.view]],
    under: o.under || ["hf", "ff"], top: o.top || [], tailTop: o.tailTop || false, back: o.view === "back",
  });
  const D = {};
  D.front = { view: "front", under: ["hf", "hn"],
    body: [[0, -92], [24, -84], [32, -58], [37, -32], [24, -16], [0, -13], [-24, -16], [-37, -32], [-32, -58], [-24, -84]],
    hf: [[26, -30, 14], [28, -20, 12.5], [31, -11, 11.5]], hn: [[-26, -30, 14], [-28, -20, 12.5], [-31, -11, 11.5]],
    ff: [[15, -52, 12], [16, -28, 12.5], [16, -12, 13.5]], fn: [[-15, -52, 12], [-16, -28, 12.5], [-16, -12, 13.5]],
    tail: hook(24, -26, 1, 0.92, 0), h: [0, -130, -0.05, 1, 1, 0.03, 0.1] };
  D.quarter = { view: "quarter",
    body: [[18, -92], [38, -78], [42, -52], [28, -28], [0, -18], [-28, -18], [-46, -32], [-42, -54], [-20, -72], [0, -86]],
    hf: [[-14, -34, 12], [-13, -24, 11.5], [-12, -16, 11]], ff: [[34, -40, 12], [37, -26, 12], [39, -14, 12]],
    hn: [[-32, -38, 17], [-35, -22, 14], [-31, -12, 13.5]], fn: [[14, -56, 13], [15, -30, 12.5], [18, -12, 13.5]],
    tail: hook(-32, -36, -1, 0.98, 0.1), h: [14, -130, 0.06] };
  D.side = { view: "side",
    body: [[34, -86], [48, -64], [40, -40], [16, -26], [-20, -23], [-50, -28], [-62, -48], [-50, -68], [-22, -72], [8, -78]],
    hf: [[-28, -38, 13], [-26, -24, 12], [-24, -12, 11.5]], ff: [[34, -44, 13], [37, -28, 12], [40, -12, 11.5]],
    hn: [[-44, -46, 19], [-50, -26, 14], [-44, -12, 13.5]], fn: [[18, -54, 14], [17, -30, 12.5], [22, -12, 13.5]],
    tail: hook(-46, -50, -1, 0.95, 0.3), h: [34, -124, 0.02] };
  D.back = { view: "back", under: ["hf", "hn", "ff", "fn"], tailTop: true,
    body: [[0, -92], [25, -84], [35, -58], [41, -32], [28, -13], [0, -9], [-28, -13], [-41, -32], [-35, -58], [-25, -84]],
    hf: [[22, -30, 15], [25, -20, 14], [27, -12, 13]], hn: [[-22, -30, 15], [-25, -20, 14], [-27, -12, 13]],
    ff: [[14, -40, 12], [15, -26, 12], [16, -16, 12]], fn: [[-14, -40, 12], [-15, -26, 12], [-16, -16, 12]],
    tail: hook(6, -40, 1, 0.92, 0.12), h: [0, -130, 0.05] };
  D.sit = { view: "front", under: ["hf", "hn"],
    body: [[0, -96], [23, -88], [33, -62], [45, -34], [42, -10], [0, -4], [-42, -10], [-45, -34], [-33, -62], [-23, -88]],
    hf: [[34, -12, 12], [29, -11, 12], [24, -10, 12.5]], hn: [[-34, -12, 12], [-29, -11, 12], [-24, -10, 12.5]],
    ff: [[11, -58, 11], [12, -30, 11], [13, -11, 12.5]], fn: [[-11, -58, 11], [-12, -30, 11], [-13, -11, 12.5]],
    tail: hook(28, -24, 1, 0.98, 0), h: [0, -134, -0.05, 1, 1, 0.06, 0.14] };
  D.sitTurn = { ...D.sit, view: "quarter", tail: hook(-28, -24, -1, 0.98, 0), h: [8, -134, 0.1] };
  D.walk = { view: "side",
    body: [[36, -90], [49, -68], [42, -44], [16, -30], [-20, -27], [-48, -33], [-60, -52], [-48, -72], [-20, -76], [10, -82]],
    hf: [[-28, -42, 14], [-28, -26, 12.5], [-26, -12, 12.5]], ff: [[32, -48, 13], [34, -28, 12], [36, -12, 12]],
    hn: [[-42, -48, 19], [-48, -28, 14], [-46, -12, 13.5]], fn: [[22, -56, 14.5], [24, -32, 13], [24, -12, 14]],
    tail: hook(-44, -54, -1, 0.98, 0.5), h: [34, -130, -0.09, 1, 1, -0.08] };
  D.run = { view: "side", g: [-8, -16, 0],
    body: [[54, -82], [64, -60], [52, -38], [18, -30], [-26, -33], [-60, -38], [-72, -56], [-58, -74], [-22, -76], [18, -80]],
    hf: [[-50, -46, 14], [-78, -32, 12.5], [-104, -30, 12.5]], ff: [[50, -46, 13], [78, -34, 12], [104, -40, 12.5]],
    hn: [[-54, -50, 19], [-80, -22, 14], [-108, -10, 13.5]], fn: [[40, -50, 14.5], [66, -22, 13], [92, -14, 14]],
    tail: hook(-58, -60, -1, 1, 0.08), h: [54, -120, 0.14, 1.05, 0.96, -0.62, -0.5] };
  D.gather = { view: "side",
    body: [[34, -92], [46, -70], [40, -48], [14, -42], [-14, -42], [-38, -38], [-50, -56], [-42, -80], [-14, -96], [12, -98]],
    hf: [[-28, -46, 14], [-8, -32, 12.5], [18, -20, 12.5]], ff: [[30, -50, 13], [22, -32, 12], [4, -16, 12.5]],
    hn: [[-34, -52, 19], [-22, -30, 14], [4, -14, 13.5]], fn: [[24, -54, 14.5], [8, -34, 13], [-14, -20, 14]],
    tail: hook(-42, -62, -1, 1, 0.45), h: [42, -128, 0.04, 0.97, 1.03, -0.4, -0.3] };
  D.jump = { view: "quarter", g: [-4, -46, -0.34],
    body: [[46, -92], [59, -70], [50, -46], [18, -32], [-22, -28], [-54, -32], [-67, -51], [-54, -70], [-22, -74], [14, -84]],
    hf: [[-44, -42, 14], [-62, -18, 12.5], [-60, 6, 12.5]], ff: [[48, -60, 13], [86, -60, 12], [122, -72, 13.5]],
    hn: [[-52, -44, 19], [-80, -24, 14], [-96, -2, 13.5]], fn: [[34, -54, 14.5], [64, -34, 13], [92, -34, 14.5]],
    tail: hook(-52, -50, -1, 1, 0.3), h: [8, -178, -0.12, 0.98, 1.04, -0.12, 0.12, 1.12, 1.12, 0.82] };
  D.crouch = { view: "side",
    body: [[36, -58], [50, -42], [44, -22], [18, -14], [-20, -14], [-50, -20], [-66, -44], [-54, -66], [-24, -62], [8, -56]],
    hf: [[-32, -34, 14], [-24, -20, 12.5], [-16, -12, 12]], ff: [[38, -30, 13], [52, -18, 12], [66, -11, 12]],
    hn: [[-46, -40, 19], [-52, -22, 15], [-40, -12, 13.5]], fn: [[24, -34, 14], [38, -20, 13], [54, -12, 13.5]],
    tail: hook(-52, -48, -1, 0.95, 0.35), h: [44, -84, 0.08, 1.04, 0.95, -0.3, -0.2, 0.95, 1.06, 1.1] };
  D.startled = { ...D.quarter, 
    body: [[18, -98], [38, -84], [42, -56], [28, -32], [0, -24], [-28, -26], [-46, -40], [-42, -62], [-20, -80], [0, -92]],
    hf: [[-14, -38, 12], [4, -22, 11.5], [16, -6, 12]], ff: [[34, -56, 12], [56, -46, 12], [74, -40, 13]],
    hn: [[-32, -42, 17], [-50, -26, 14], [-60, -8, 13.5]], fn: [[14, -56, 13], [8, -34, 12.5], [-8, -16, 13.5]],
    tail: hook(-34, -48, -1, 1, 0.95), h: [14, -142, -0.1, 0.96, 1.07, 0.08, -0.08, 1.25, 1.18, 0.55] };
  D.sleep = { view: "quarter", under: ["hf", "ff", "hn", "fn"], tailTop: "all",
    body: [[-14, -86], [22, -76], [46, -46], [42, -12], [10, -2], [-28, -1], [-66, -7], [-86, -34], [-76, -64], [-48, -82]],
    hf: [[-20, -24, 12], [-14, -16, 12], [-8, -13, 12]], ff: [[20, -26, 12], [30, -18, 12], [38, -14, 12]],
    hn: [[-46, -30, 18], [-46, -22, 16], [-40, -18, 14]], fn: [[14, -26, 12], [26, -16, 12], [40, -13, 12]],
    tail: [[-78, -40, 11], [-94, -24, 11.5], [-82, -9, 12], [-56, -6, 12.2], [-28, -7, 12.6], [0, -9, 13], [26, -12, 13.4], [48, -18, 13.5]],
    h: [40, -62, 0.14, 1.02, 0.95, -0.12, 0.1, 0.9] };
  D.hug = { ...D.sit, top: ["ff", "fn"],
    ff: [[24, -66, 11], [76, -104, 12], [58, -168, 13.5]], fn: [[-24, -66, 11], [-76, -104, 12], [-58, -168, 13.5]],
    h: [0, -124, 0, 1.03, 0.94, -0.4, 0.4, 0.8] };
  D.wave = { ...D.sit, top: ["ff"],
    ff: [[20, -66, 12], [66, -80, 12], [98, -122, 14]], h: [-6, -134, -0.16, 1, 1, 0.05, 0.12] };
  const POSES = {}; for (const k in D) POSES[k] = make(D[k]);

  const mix = (a, b, t) => ({ ...(t > 0.5 ? b : a), n: a.n.map((v, i) => v + (b.n[i] - v) * t) });
  // move `p` towards `target`; layering flags switch at once
  const ease = (p, target, t) => ({ ...target, n: p.n.map((v, i) => v + (target.n[i] - v) * t) });

  /* s: { pose, dir -1..1, squash, rot, lift, look, eyes, blink, wag, t, breathe, tilt, twitch,
          gait: { phase, step, up, frontal }, wave } */
  function draw(c, s) {
    const p = s.pose, n = p.n.slice(), br = s.breathe || 0, q = s.squash || 0, dir = s.dir === undefined ? 1 : s.dir;
    const G = s.gait;
    let bob = 0, sway = 0;
    if (G) {
      bob = -Math.abs(Math.sin(G.phase)) * G.up * 0.42; sway = G.frontal ? Math.sin(G.phase) * 5 : 0;
      for (const [o, ph] of [[HF, 0], [FF, Math.PI], [HN, Math.PI], [FN, 0]]) {
        const a = G.phase + ph, dx = G.frontal ? 0 : Math.sin(a) * G.step, up = Math.max(0, Math.cos(a)) * G.up;
        n[o + 6] += dx; n[o + 7] -= up; n[o + 3] += dx * 0.45; n[o + 4] -= up * 0.55;
      }
    }
    for (let i = 0; i < 20; i += 2) { const k = Math.min(1, -n[i + 1] / 80); n[i] += sway * k + Math.sign(n[i]) * br * 0.5; n[i + 1] += (bob - br) * k; }
    if (s.wave !== undefined) { const w = Math.sin(s.wave * 13); n[FF + 6] += w * 11; n[FF + 7] -= Math.abs(w) * 7; n[FF + 3] += w * 3; }
    if (s.wiggle) for (const i of [8, 10, 12, 14, 16]) n[i] += s.wiggle;

    const leg = (o, gap) => tube(c, [0, 3, 6].map(k => [n[o + k], n[o + k + 1], n[o + k + 2]]), gap);
    const at = { hf: HF, ff: FF, hn: HN, fn: FN }, names = ["hf", "ff", "hn", "fn"];
    const tail = gap => {
      const bx = n[TAIL], by = n[TAIL + 1] + bob * 0.5, pts = [];
      for (let i = 0; i < 8; i++) {                                   // the swing grows towards the tip
        const x = n[TAIL + i * 3] - n[TAIL], y = n[TAIL + i * 3 + 1] - n[TAIL + 1], a = (s.wag || 0) * (0.3 + (i / 7) * 0.9);
        pts.push([bx + x * Math.cos(a) - y * Math.sin(a), by + x * Math.sin(a) + y * Math.cos(a), n[TAIL + i * 3 + 2]]);
      }
      pts.crease = 0.04; tube(c, pts, gap);
    };
    const body = () => { const b = []; for (let i = 0; i < 20; i += 2) b.push([n[i], n[i + 1]]); blob(c, b); };
    const group = f => { c.save(); c.translate(n[GROUP], n[GROUP + 1]); c.rotate(n[GROUP + 2]); f(); c.restore(); };
    const face = () => head(c, s, n, sway * 1.5, bob * 1.25 - br * 1.4);

    c.save(); c.translate(0, -(s.lift || 0));
    const flat = Math.abs(dir) < 0.5 ? 0.5 * (dir < 0 ? -1 : 1) : dir;
    c.scale(flat * (1 - q * 0.75), 1 + q); c.rotate(s.rot || 0);
    if (p.back) face();
    group(() => {
      if (!p.tailTop) tail(0);
      for (const k of names) if (p.under.includes(k)) leg(at[k], 0);
      body();
      for (const k of names) if (!p.under.includes(k) && !p.top.includes(k)) leg(at[k], 2.2);
      if (p.tailTop === true) tail(2.4);
    });
    if (!p.back) face();
    group(() => { for (const k of p.top) leg(at[k], 2.4); if (p.tailTop === "all") tail(2.6); });
    c.restore();
  }

  function head(c, s, n, dx, dy) {
    const [x, y, rot, sx, sy, r1, r2, eh, es, ps] = n.slice(HEAD, HEAD + 10), v = n.slice(VW), tw = s.twitch || 0;
    c.save(); c.translate(x + dx, y + dy); c.rotate(rot + (s.tilt || 0)); c.scale(sx * 1.1, sy * 1.1);
    ear(c, v[6], v[7], v[8] + r2 + tw, v[9], v[10] * eh, v[11]);
    ear(c, v[0], v[1], v[2] + r1, v[3], v[4] * eh, v[5]);
    blob(c, skull(v[22]));
    eye(c, s, v.slice(12, 17), es, ps, -1); eye(c, s, v.slice(17, 22), es, ps, 1);
    c.restore();
  }

  function eye(c, s, [x, y, rx, ry, rot], es, ps, side) {
    if (rx < 3) return;
    const kind = s.eyes || "open", L = s.look || { x: 0, y: 0 };
    c.save(); c.translate(x, y); c.rotate(rot); c.strokeStyle = WHITE; c.lineWidth = 5; c.lineCap = c.lineJoin = "round"; c.beginPath();
    if (kind === "closed") { c.moveTo(-rx * 0.8, 1); c.quadraticCurveTo(0, 15, rx * 0.8, 1); c.stroke(); }
    else if (kind === "happy") { c.moveTo(-rx * 0.8, 7); c.quadraticCurveTo(0, -17, rx * 0.8, 7); c.stroke(); }
    else if (kind === "squeeze") { c.moveTo(side * rx * 0.7, -11); c.lineTo(-side * rx * 0.6, 0); c.lineTo(side * rx * 0.7, 11); c.stroke(); }
    else if (kind === "dizzy") {
      c.lineWidth = 3.4; for (let a = 0; a < 15; a += 0.3) c.lineTo(Math.cos(a + (s.t || 0) * 9) * a * 1.3 * rx / 21, Math.sin(a + (s.t || 0) * 9) * a * 1.3); c.stroke();
    } else {
      c.scale(1, Math.max(0.07, 1 - (s.blink || 0)));
      c.fillStyle = WHITE; c.ellipse(0, 0, rx * es, ry * es, 0, 0, 7); c.fill();
      if (kind !== "blank") { c.clip(); c.fillStyle = INK; c.beginPath(); c.ellipse(L.x * rx * 0.25, L.y * ry * 0.21, rx * 0.72 * ps, ry * 0.76 * ps, 0, 0, 7); c.fill(); }
    }
    c.restore();
  }

  window.Cat = { draw, POSES, mix, ease, INK };
})();

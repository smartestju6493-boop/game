/* 절차적 픽셀 몬스터 생성기 (desktop-monster의 sprites.py를 브라우저용으로 옮긴 것)
   line = {seed, el, sec} 하나가 유년기부터 궁극체·유령까지 같은 색과 성격을 가진 진화 라인이 된다. */
(function (root) {
  const ELEMENTS = ["flame", "machine", "beast", "bloom", "sage", "shadow"];
  const EL_KO = { flame: "화염", machine: "기계", beast: "야수", bloom: "꽃", sage: "현자", shadow: "그림자" };
  const EL_COLOR = { flame: "#ff7a2f", machine: "#4fb3ff", beast: "#c9893f", bloom: "#ff7fbf", sage: "#b58cff", shadow: "#8a5a9e" };
  const STAGES = ["baby", "child", "adult", "perfect", "ultimate", "ghost"];
  const STAGE_KO = { baby: "유년기", child: "성장기", adult: "성숙기", perfect: "완전체", ultimate: "궁극체", ghost: "유령" };
  const BODY = { baby: [10, 9], child: [13, 13], adult: [16, 17], perfect: [18, 20], ultimate: [21, 23], ghost: [16, 17] };
  const PLAN_W = {
    baby: { blob: 8, floater: 2 }, child: { blob: 3, biped: 4, quad: 2, floater: 1 },
    adult: { blob: 1, biped: 5, quad: 3, floater: 2 }, perfect: { biped: 5, quad: 3, floater: 2 },
    ultimate: { biped: 6, quad: 2, floater: 2 }, ghost: { floater: 1 },
  };
  const WING = { flame: 0.5, machine: 0.4, beast: 0.25, bloom: 0.5, sage: 0.7, shadow: 0.75 };
  const FEAT_SCALE = { baby: 0.6, child: 0.8, adult: 1.0, perfect: 1.2, ultimate: 1.4, ghost: 1.0 };
  const SYL = {
    flame: "파 블 레 이 화 볼 히 카 엔 버".split(" "), machine: "메 카 기 가 봇 트 론 디 셀 넷".split(" "),
    beast: "가 루 우 타 쿠 바 르 몽 고 렉".split(" "), bloom: "로 즈 피 나 플 라 릴 리 체 아".split(" "),
    sage: "세 이 오 라 미 엘 소 룬 시 테".split(" "), shadow: "데 빌 쿠 스 네 크 바 즈 녹 아".split(" "),
  };
  const PREFIX = { perfect: ["", "", "그레이트", "하이"], ultimate: ["메가", "네오", "아크", "그랜드", ""] };
  const T = Math.trunc;

  function rng(seed) {
    let a = (seed >>> 0) || 1;
    const r = () => {
      a |= 0; a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
    return {
      random: r,
      uniform: (lo, hi) => lo + (hi - lo) * r(),
      choice: (arr) => arr[Math.floor(r() * arr.length)],
      int: (n) => Math.floor(r() * n),
      weighted: (w, x) => {
        const keys = Object.keys(w), tot = keys.reduce((s, k) => s + w[k], 0);
        let v = (x === undefined ? r() : x) * tot;
        for (const k of keys) { if ((v -= w[k]) < 0) return k; }
        return keys[keys.length - 1];
      },
    };
  }

  function hsv(h, s, v, a = 255) {
    h = ((h % 360) + 360) % 360 / 60; s = Math.max(0, Math.min(1, s)); v = Math.max(0, Math.min(1, v));
    const i = Math.floor(h), f = h - i, p = v * (1 - s), q = v * (1 - s * f), t = v * (1 - s * (1 - f));
    const [r, g, b] = [[v, t, p], [q, v, p], [p, v, t], [p, q, v], [t, p, v], [v, p, q]][i % 6];
    return [Math.round(r * 255), Math.round(g * 255), Math.round(b * 255), a];
  }

  function palette(R, el) {
    let h, s, v, acc, glow;
    if (el === "flame") { h = R.uniform(-5, 28); s = R.uniform(0.7, 0.9); v = R.uniform(0.85, 1); acc = hsv(R.uniform(40, 55), 0.8, 1); glow = hsv(50, 0.6, 1); }
    else if (el === "machine") { h = R.uniform(190, 230); s = R.uniform(0.15, 0.45); v = R.uniform(0.7, 0.88); acc = hsv(R.choice([0, 45, 200, 280]), 0.75, 0.95); glow = hsv(R.choice([180, 150, 320]), 0.8, 1); }
    else if (el === "beast") { h = R.choice([R.uniform(18, 42), R.uniform(85, 130), R.uniform(200, 220)]); s = R.uniform(0.45, 0.75); v = R.uniform(0.62, 0.86); acc = hsv(R.uniform(30, 50), 0.25, 0.97); glow = hsv(h + 180, 0.6, 0.9); }
    else if (el === "bloom") { h = R.choice([R.uniform(300, 350), R.uniform(40, 60), R.uniform(170, 200)]); s = R.uniform(0.3, 0.55); v = R.uniform(0.92, 1); acc = hsv(h + R.choice([-40, 40, 180]), 0.55, 1); glow = hsv(50, 0.75, 1); }
    else if (el === "sage") { h = R.choice([R.uniform(245, 290), R.uniform(35, 50), R.uniform(160, 185)]); s = R.uniform(0.3, 0.6); v = R.uniform(0.75, 0.95); acc = hsv(R.uniform(40, 52), 0.7, 1); glow = hsv(R.choice([170, 130, 300]), 0.7, 1); }
    else { h = R.uniform(255, 310); s = R.uniform(0.35, 0.6); v = R.uniform(0.3, 0.48); acc = hsv(h + R.uniform(-20, 20), 0.6, 0.65); glow = hsv(R.choice([350, 120, 280]), 0.9, 1); }
    return {
      B: hsv(h, s, v), H: hsv(h - 5, s * 0.65, Math.min(1, v * 1.15 + 0.05)), S: hsv(h + 8, Math.min(1, s * 1.15 + 0.05), v * 0.7),
      L: hsv(h + 10, s * 0.3, Math.min(1, v * 1.05 + 0.12)), O: hsv(h + 10, Math.min(1, s * 0.8 + 0.2), Math.max(0.12, v * 0.28)),
      A: acc, A2: hsv(110, 0.6, 0.75), E: [255, 255, 255, 255], P: [24, 22, 34, 255], R: [255, 50, 70, 255],
      M: [70, 24, 36, 255], T: [250, 248, 238, 255], F1: [255, 120, 30, 255], F2: [255, 225, 70, 255], G: glow,
      X: ["sage", "beast", "bloom"].includes(el) ? hsv(45, 0.18, 0.95) : hsv(h + 20, s, v * 0.42),
      W: hsv(h + 15, s * 0.8, v * 0.8),
    };
  }

  // 유령: 같은 몬스터의 혼. 형태는 그대로, 색만 창백하게
  function ghostPalette(p) {
    const pale = (c, k = 0.75) => [0, 1, 2].map((i) => Math.round(c[i] * (1 - k) + [222, 236, 255][i] * k)).concat(255);
    const out = {};
    for (const r in p) out[r] = pale(p[r]);
    Object.assign(out, { O: [92, 112, 168, 255], P: [92, 112, 168, 255], R: [92, 112, 168, 255], M: [120, 140, 190, 255],
      S: [176, 196, 232, 255], H: [250, 252, 255, 255], G: [255, 240, 160, 255] });
    return out;
  }

  // genome에서 변하지 않는 설계값. 난수를 단계와 상관없이 같은 순서로 뽑아서 한 라인의 색·눈·무늬가 맞춰진다
  function design(g, S) {
    const R = rng(g.seed), stage = g.stage, el = g.element, k = S / 32;
    const d = { stage, el, sec: g.secondary, S, k, ghost: stage === "ghost" };
    d.palette = palette(R, el);
    d.noiseSeed = R.int(1 << 30); d.featSeed = R.int(1 << 30);
    d.p = el === "machine" ? R.uniform(3, 4.5) : R.uniform(1.8, 2.6);
    d.noise = el === "shadow" ? 0.32 : R.uniform(0.08, 0.2);
    d.eye = R.choice(["dot", "big", "big", "angry"]);
    d.mouth = R.choice(["line", "smile", "fang", "none"]);
    const visor = R.random(), wing = R.random();
    d.wingSpan = R.uniform(0.9, 1.3); d.headW = R.uniform(0.4, 0.52); d.headH = R.uniform(0.25, 0.32);
    d.tailSide = R.choice([-1, 1]);
    d.pattern = R.choice(["none", "none", "stripes", "spots", "belly"]);
    const dw = R.choice([-1, 0, 0, 1]), dh = R.choice([-1, 0, 0, 1]);
    d.plan = R.weighted(PLAN_W[stage]);
    d.visor = el === "machine" && visor < 0.4 && stage !== "baby";
    d.wings = (stage === "perfect" || stage === "ultimate") && wing < WING[el];
    if (stage === "baby") { d.pattern = "belly"; if (d.eye === "angry") d.eye = "big"; if (d.mouth === "fang") d.mouth = "line"; }
    if (d.ghost) { d.pattern = "none"; d.noise *= 0.5; }
    const [bw, bh] = BODY[stage];
    d.bw = Math.max(5, Math.round((bw + dw) * k)); d.bh = Math.max(5, Math.round((bh + dh) * k));
    if (d.ghost) d.palette = ghostPalette(d.palette);
    return d;
  }

  function Grid(S) {
    const c = Array.from({ length: S }, () => new Array(S).fill(null));
    const g = {
      c, S,
      get: (x, y) => (x >= 0 && x < S && y >= 0 && y < S ? c[y][x] : null),
      set(x, y, r, onlyEmpty) {
        x = T(x); y = T(y);
        if (x >= 0 && x < S && y >= 0 && y < S && !(onlyEmpty && c[y][x] !== null)) c[y][x] = r;
      },
      sym(x, y, r, onlyEmpty) { g.set(x, y, r, onlyEmpty); g.set(S - 1 - T(x), y, r, onlyEmpty); },
      filled: (x, y) => g.get(x, y) !== null,
      ellipse(cx, cy, rx, ry, r, p = 2, onlyEmpty) {
        for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
          const dx = Math.abs(x + 0.5 - cx) / Math.max(rx, 0.5), dy = Math.abs(y + 0.5 - cy) / Math.max(ry, 0.5);
          if (dx ** p + dy ** p <= 1) g.set(x, y, r, onlyEmpty);
        }
      },
      polygon(pts, r) {
        for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
          const px = x + 0.5, py = y + 0.5; let inside = false;
          for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
            const [xi, yi] = pts[i], [xj, yj] = pts[j];
            if ((yi > py) !== (yj > py) && px < ((xj - xi) * (py - yi)) / (yj - yi || 1e-9) + xi) inside = !inside;
          }
          if (inside) g.set(x, y, r);
        }
      },
    };
    return g;
  }

  function build(genome, opt = {}) {
    const S = opt.S || 32, blink = !!opt.blink, step = opt.step || 0, flick = opt.flick || 0;
    const d = design(genome, S), g = Grid(S), CX = S / 2, ground = S - 2;
    const { bw, bh, plan, stage, el, k } = d, F = rng(d.featSeed);
    const parts = {};
    let legs = [], legTop = ground;

    if (plan === "blob") {
      const cy = ground + 1 - bh / 2;
      parts.head = [CX, cy - bh * 0.05, bw / 2, bh / 2]; parts.torso = [CX, cy, bw / 2, bh / 2];
      g.ellipse(CX, cy, bw / 2, bh / 2, "B", d.p);
      if (stage !== "baby") legs = [[CX - bw * 0.22, Math.max(1, Math.round(2 * k))], [CX + bw * 0.22, Math.max(1, Math.round(2 * k))]];
    } else if (plan === "floater") {
      const cy = ground + 1 - bh * 0.62, rx = bw * 0.46, ry = bh * 0.36;
      parts.head = [CX, cy - ry * 0.1, rx, ry]; parts.torso = [CX, cy, rx, ry];
      g.ellipse(CX, cy, rx, ry, "B", d.p);
      const nTail = F.choice([1, 2, 3]);
      for (let t = 0; t < nTail; t++) {
        const off = nTail % 2 === 1 && t === 0 ? 0 : T((t + 1) / 2) * rx * 0.45 * (t % 2 ? 1 : -1);
        const top = cy + ry * 0.6, len = ground - top - 1;
        for (let i = 0; i < T(len); i++) {
          const w = Math.max(0.6, rx * 0.35 * (1 - i / Math.max(1, len)));
          const sway = i > len * 0.5 ? ((T(i / 2) + flick) % 2 ? 1 : 0) : 0;
          for (let x = 0; x < S; x++) if (Math.abs(x + 0.5 - (CX + off + sway)) <= w) g.set(x, top + i, "B");
        }
      }
    } else {
      const quad = plan === "quad";
      const legH = Math.max(Math.round(2 * k) || 1, Math.round(bh * (quad ? 0.18 : 0.24)));
      const trx = quad ? bw * 0.5 : bw * F.uniform(0.3, 0.38), tr = bh * (quad ? 0.24 : 0.22);
      const tcy = ground + 1 - legH - tr;
      parts.torso = [CX, tcy, trx, tr];
      let hrx = bw * d.headW; const hry = bh * d.headH;
      if (quad) hrx *= 0.85;
      const hcy = tcy - tr - hry * 0.45;
      parts.head = [CX, hcy, hrx, hry];
      if (!quad && stage !== "baby")
        for (const sg of [-1, 1]) g.ellipse(CX + sg * trx * 0.95, tcy - tr * 0.1, Math.max(1, bw * 0.09), tr * 0.75, "B", 2);
      g.ellipse(CX, tcy, trx, tr, "B", d.p);
      g.ellipse(CX, hcy, hrx, hry, "B", d.p);
      const lw = Math.max(Math.max(1, Math.round(2 * k)), Math.round(bw * (quad ? 0.13 : 0.16)));
      legs = quad ? [-0.72, -0.25, 0.25, 0.72].map((f) => [CX + trx * f, lw]) : [[CX - trx * 0.5, lw], [CX + trx * 0.5, lw]];
      legTop = T(tcy + tr * 0.5);
    }

    if (d.wings) {
      const [, tcy, trx, tr] = parts.torso;
      const span = Math.min(12 * k, bw * 0.55 * d.wingSpan), sx = trx * 0.6, sy = tcy - tr * 0.6, flap = flick ? 1.5 * k : 0;
      for (const sg of [-1, 1]) {
        g.polygon([[CX + sg * sx, sy], [CX + sg * (sx + span), sy - span * 0.85 - flap], [CX + sg * (sx + span * 1.15), sy - span * 0.2 - flap],
          [CX + sg * (sx + span * 0.55), sy + span * 0.35], [CX + sg * sx, sy + tr * 0.8]], "W");
        for (let i = 0; i < T(span); i++) {
          const t = i / Math.max(1, span);
          g.set(CX + sg * (sx + span * t) - (sg > 0 ? 1 : 0), sy - span * 0.85 * t - flap * t, "X");
        }
      }
    }

    if (el === "beast" && plan !== "floater") {
      const [, tcy, trx, tr] = parts.torso, side = d.tailSide;
      let x = CX + side * (trx + 0.5), y = tcy + tr * 0.3;
      const len = Math.max(2, Math.round((3 + STAGES.indexOf(stage)) * k));
      for (let i = 0; i < len; i++) {
        g.set(x, y, "B", true); g.set(x, y - 1, "B", true); x += side;
        if (i % 2 === 1 || i > len * 0.6) y -= 1;
      }
      g.set(x, y, "A", true); g.set(x, y - 1, "A", true);
    }

    for (const [lx, lw] of legs) {
      const lifted = (step === 1 && lx < CX) || (step === 2 && lx > CX), bottom = ground - (lifted ? 1 : 0), x0 = Math.round(lx - lw / 2);
      for (let y = legTop; y <= bottom; y++) for (let x = x0; x < x0 + lw; x++) g.set(x, y, "B");
      if (el === "beast" || (el === "shadow" && stage !== "baby")) { g.set(x0, bottom, "T"); g.set(x0 + lw - 1, bottom, "T"); }
    }

    // 대칭 노이즈
    const N = rng(d.noiseSeed), flips = [];
    for (let y = 0; y < S; y++) for (let x = 0; x < S / 2; x++) {
      const cur = g.filled(x, y);
      const nb = [[1, 0], [-1, 0], [0, 1], [0, -1]].reduce((s, [a, b]) => s + (g.filled(x + a, y + b) ? 1 : 0), 0);
      const edge = (cur && nb < 4) || (!cur && nb >= 2), r = N.random();
      if (edge && y < ground - 1 && r < d.noise) flips.push([x, y, !cur]);
    }
    for (const [x, y, on] of flips) {
      if (on) g.sym(x, y, "B", true);
      else if (g.get(x, y) === "B") { g.set(x, y, null); g.set(S - 1 - x, y, null); }
    }

    // 무늬
    const [, tcy, trx, tr] = parts.torso;
    if (d.pattern === "belly" || plan === "biped" || plan === "quad") {
      const cells = [];
      for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
        const dx = Math.abs(x + 0.5 - CX) / Math.max(1, trx * 0.55), dy = Math.abs(y + 0.5 - (tcy + tr * 0.15)) / Math.max(1, tr * 0.7);
        if (dx * dx + dy * dy <= 1 && g.get(x, y) === "B") cells.push([x, y]);
      }
      for (const [x, y] of cells) g.set(x, y, "L");
    }
    if (d.pattern === "stripes") {
      for (let y = 0; y < S; y += 3) for (let x = 0; x < S; x++) if (g.get(x, y) === "B" && Math.abs(x + 0.5 - CX) > trx * 0.4) g.set(x, y, "A");
    } else if (d.pattern === "spots") {
      const P = rng(d.featSeed + 7);
      for (let i = 0; i < 4 + T(bw / 3); i++) { const x = P.int(S / 2), y = P.int(S); if (g.get(x, y) === "B") g.sym(x, y, "A"); }
    }

    features(g, el, d, F, parts, flick, true);
    if (d.sec && d.sec !== el && ["adult", "perfect", "ultimate"].includes(stage)) features(g, d.sec, d, rng(d.featSeed + 99), parts, flick, false);

    // 명암 (빛은 왼쪽 위)
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      if (g.c[y][x] !== "B") continue;
      if (!g.filled(x, y - 1) || !g.filled(x - 1, y)) g.c[y][x] = "H";
      else if (!g.filled(x, y + 1) || !g.filled(x + 1, y) || !g.filled(x + 1, y + 1)) g.c[y][x] = "S";
    }

    // 눈·입
    const [, hcy, hrx, hry] = parts.head;
    const big = stage !== "baby" && S >= 24, closed = blink || d.ghost;
    const eyeDx = Math.max(1.5, hrx * (plan !== "blob" ? 0.42 : 0.38));
    const ey = plan !== "blob" ? T(hcy - hry * 0.15) : T(hcy - hry * 0.25);
    const pupil = el === "shadow" ? "R" : "P";
    if (d.visor && !d.ghost) {
      for (let x = T(CX - eyeDx - 1.5); x < T(CX + eyeDx + 1.5); x++)
        if (g.filled(x, ey)) { g.set(x, ey, blink ? "S" : "G"); g.set(x, ey - 1, "O"); g.set(x, ey + 1, "O"); }
    } else {
      for (const sg of [-1, 1]) {
        const ex = big ? T(CX + sg * eyeDx - (sg > 0 ? 1 : 0)) : T(CX + sg * eyeDx);
        if (closed) { for (let i = 0; i < (big ? 2 : 1); i++) g.set(ex + i, ey + (big ? 1 : 0), "O"); continue; }
        if (!big || d.eye === "dot") { g.set(ex, ey, pupil); if (big) g.set(ex, ey + 1, pupil); continue; }
        g.set(ex, ey, pupil); g.set(ex + 1, ey, pupil); g.set(ex, ey + 1, pupil); g.set(ex + 1, ey + 1, pupil);
        const inner = sg < 0 ? ex + 1 : ex, outer = sg < 0 ? ex : ex + 1;
        if (d.eye === "angry") g.set(inner, ey - 1, "O");
        g.set(outer, ey, "E");
      }
    }
    const c0 = S / 2 - 1, c1 = S / 2, my = ey + (big ? 3 : 2);
    if (d.mouth !== "none" && g.filled(c0, my) && g.filled(c1, my)) {
      if (d.mouth === "smile" && big) { g.set(c0 - 1, my - 1, "M"); g.set(c1 + 1, my - 1, "M"); }
      g.set(c0, my, "M"); g.set(c1, my, "M");
      if (big && (d.mouth === "fang" || el === "beast" || el === "shadow") && !d.ghost) {
        g.set(c0 - 1, my, "M"); g.set(c1 + 1, my, "M"); g.set(c0 - 1, my + 1, "T"); g.set(c1 + 1, my + 1, "T");
      }
    }

    // 유령 고리
    if (d.ghost) {
      let top = S; for (let y = 0; y < S && top === S; y++) for (let x = 0; x < S; x++) if (g.filled(x, y)) { top = y; break; }
      const hy = Math.max(1, top - Math.max(2, Math.round(2 * k)));
      const rr = Math.max(2, hrx * 0.6);
      for (let x = 0; x < S; x++) { const dx = Math.abs(x + 0.5 - CX) / rr; if (dx <= 1) g.set(x, dx > 0.55 ? hy : hy - 1, "G"); }
    }

    // 외곽선
    const out = [];
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      if (g.c[y][x] !== null) continue;
      if ([[1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => { const n = g.get(x + a, y + b); return n !== null && n !== "O"; })) out.push([x, y]);
    }
    for (const [x, y] of out) g.c[y][x] = "O";
    return { grid: g.c, palette: d.palette, plan, S };
  }

  function features(g, el, d, R, parts, flick, major) {
    const { stage, S, k } = d, CX = S / 2;
    const [, hcy, hrx, hry] = parts.head, [, tcy, trx, tr] = parts.torso, top = hcy - hry;
    let sc = FEAT_SCALE[stage] * k; if (!major) sc *= 0.6;
    const topAt = (x) => { for (let y = 0; y < S; y++) if (g.filled(T(x), y)) return y; return T(top); };

    if (el === "flame") {
      const half = Math.max(1, T(hrx * (major ? 0.6 : 0.35)));
      for (let i = -half; i < half; i++) {
        const x = T(CX + i), base = topAt(x), center = 1 - Math.abs(i + 0.5) / (half + 0.5);
        let h = T((1.5 + 4.5 * center) * sc + R.random() * 1.5);
        if (h > 2) h += (((i + flick) % 2) + 2) % 2 === 0 ? 1 : -1;
        for (let j = 1; j <= Math.max(1, h); j++) g.set(x, base - j, j > h * 0.55 ? "F2" : "F1");
      }
      if (major && (stage === "perfect" || stage === "ultimate"))
        for (const sg of [-1, 1]) { const x = T(CX + sg * trx * 0.85), b = T(tcy - tr); for (let j = 1; j < 3 + flick; j++) g.set(x, b - j, j > 1 ? "F2" : "F1"); }
    } else if (el === "machine") {
      const n = !major || stage === "baby" || stage === "child" ? 1 : 2;
      for (let j = 0; j < n; j++) {
        const off = n === 1 ? 0 : hrx * 0.5 * (j ? 1 : -1);
        const x = n === 2 ? T(CX + off - (off > 0 ? 0 : 1)) : T(CX - 1), base = topAt(x);
        const len = Math.max(1, T(2 + 3 * sc)), lean = n === 1 ? 0 : off > 0 ? 1 : -1;
        for (let i = 1; i <= len; i++) g.set(x + (i > T(len / 2) ? lean : 0), base - i, "X");
        const tip = x + (len > 1 ? lean : 0);
        g.set(tip, base - len - 1, "G"); if (n === 1 && major) g.set(tip + 1, base - len - 1, "G");
      }
      if (major && stage !== "baby" && S >= 24) for (const dy of [0, 1]) for (const dx of [-1, 0]) g.set(T(CX) + dx, T(tcy) + dy, "G");
    } else if (el === "beast") {
      const ex = hrx * (major ? 0.62 : 0.5), h = Math.max(1, T(2 + 2.5 * sc));
      for (const sg of [-1, 1]) {
        const cx = CX + sg * ex, base = topAt(cx);
        for (let i = 0; i < h; i++) {
          const w = Math.max(0.5, (h - i) * 0.45);
          for (let x = 0; x < S; x++) { const a = Math.abs(x + 0.5 - cx); if (a <= w) g.set(x, base - i + 1, a < w - 1 && i < h - 1 ? "A" : "B"); }
        }
      }
    } else if (el === "bloom") {
      const n = major && (stage === "perfect" || stage === "ultimate") ? 5 : major ? 3 : 1, spread = hrx * 0.75;
      for (let i = 0; i < n; i++) {
        const t = n === 1 ? 0.5 : i / (n - 1), x = n > 1 ? CX + (t - 0.5) * 2 * spread : CX + hrx * 0.6;
        const base = topAt(x), r = Math.max(1, 1.2 * sc), cy = base - r * 0.6 - (i === T(n / 2) && n > 1 ? 1 : 0);
        g.ellipse(x, cy, r + 0.3, r, "A"); g.set(x, cy, "F2");
      }
      if (major && stage !== "baby") for (const sg of [-1, 1]) g.ellipse(CX + sg * (trx + 1), tcy - tr * 0.2, 1.4 * sc + 0.4, 0.9, "A2", 2, true);
    } else if (el === "sage") {
      if (major && (stage === "perfect" || stage === "ultimate")) {
        const hy = top - 3 * sc;
        for (let x = 0; x < S; x++) { const dx = Math.abs((x + 0.5 - CX) / (hrx * 0.8)); if (dx >= 0.55 && dx <= 1) g.set(x, hy, "F2"); else if (dx < 0.55) g.set(x, hy - 1, "F2"); }
      }
      const h = Math.max(1, T(1 + 3 * sc));
      for (const sg of [-1, 1]) {
        const x = CX + sg * hrx * 0.55, base = topAt(x) + 1;
        for (let i = 0; i < h; i++) { g.set(x + sg * T(i / 2), base - i - 1, "X"); if (i < T(h / 2)) g.set(x + sg * T(i / 2) - sg, base - i - 1, "X"); }
      }
      g.set(S / 2 - 1, T(hcy - hry * 0.6), "G"); g.set(S / 2, T(hcy - hry * 0.6), "G");
    } else if (el === "shadow") {
      const n = major ? 3 : 2;
      for (let i = 0; i < n; i++) {
        const t = i / (n - 1), x = CX + (t - 0.5) * hrx * 1.2, base = topAt(x);
        const h = Math.max(1, T(2 + 2 * sc) - (i === 0 || i === n - 1 ? 1 : 0));
        for (let j = 0; j < h; j++) { g.set(x, base - j - 1, "X"); if (j === 0) g.set(x - 1, base - 1, "X"); }
      }
      if (major && stage !== "baby") for (const sg of [-1, 1]) { const x = CX + sg * (trx + 0.5), y = tcy - tr; for (let j = 0; j < T(1 + 2 * sc); j++) g.set(x + sg * j, y - j, "X"); }
    }
  }

  // ---------------------------------------------------------------- 색 줄이기
  const GB = [[15, 56, 15], [48, 98, 48], [139, 172, 15], [155, 188, 15]];
  const LCD = { ink: [34, 42, 30], paper: [199, 208, 166] };
  const lum = (c) => (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255;

  // 팔레트(역할 → 색)를 k색으로 줄인다. 가중치는 라인 전체에서 각 역할이 차지한 픽셀 수
  function quantize(pal, counts, k) {
    const roles = Object.keys(pal).filter((r) => counts[r]);
    const pts = roles.map((r) => ({ r, c: pal[r].slice(0, 3), w: counts[r] }));
    if (pts.length <= k) return pal;
    const d2 = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;
    const sorted = pts.slice().sort((a, b) => b.w - a.w);
    const cents = [sorted[0].c.slice()];
    while (cents.length < k) {
      let best = null, bd = -1;
      for (const p of pts) { const dd = Math.min(...cents.map((c) => d2(c, p.c))) * Math.sqrt(p.w); if (dd > bd) { bd = dd; best = p; } }
      cents.push(best.c.slice());
    }
    let asg = [];
    for (let it = 0; it < 12; it++) {
      asg = pts.map((p) => { let bi = 0; cents.forEach((c, i) => { if (d2(c, p.c) < d2(cents[bi], p.c)) bi = i; }); return bi; });
      cents.forEach((c, i) => {
        let w = 0; const s = [0, 0, 0];
        pts.forEach((p, j) => { if (asg[j] === i) { w += p.w; for (let q = 0; q < 3; q++) s[q] += p.c[q] * p.w; } });
        if (w) cents[i] = s.map((v) => Math.round(v / w));
      });
    }
    const out = { ...pal };
    pts.forEach((p, j) => { out[p.r] = cents[asg[j]].concat(255); });
    return out;
  }

  // 게임보이 4단: 역할별로 단을 정하고, 무늬·장식은 몸통보다 밝은지 어두운지로 고른다
  function gbPalette(pal) {
    const out = {}, body = lum(pal.B);
    const fixed = { O: 0, P: 0, R: 0, M: 0, S: 1, W: 1, B: 2, H: 3, L: 3, E: 3, T: 3 };
    for (const r in pal) {
      const lv = r in fixed ? fixed[r] : lum(pal[r]) > body + 0.08 ? 3 : lum(pal[r]) < body - 0.08 ? 1 : 2;
      out[r] = GB[lv].concat(255);
    }
    return out;
  }

  const LCD_INK = new Set(["O", "P", "R", "M", "X", "F1", "G"]), LCD_DITHER = new Set(["A", "F2", "W", "A2"]);
  function lcdColor(role, x, y) {
    if (LCD_INK.has(role)) return LCD.ink;
    if (LCD_DITHER.has(role)) return (x + y) % 2 ? LCD.ink : LCD.paper;
    return LCD.paper;
  }

  // grid + 모드 -> RGBA 바이트 (S*S*4)
  function pixels(sprite, mode, linePal) {
    const { grid, S } = sprite, pal = linePal || sprite.palette, out = new Uint8ClampedArray(S * S * 4);
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      const r = grid[y][x]; if (r === null) continue;
      const c = mode === "lcd" ? lcdColor(r, x, y) : pal[r] || [255, 0, 255];
      const i = (y * S + x) * 4; out[i] = c[0]; out[i + 1] = c[1]; out[i + 2] = c[2]; out[i + 3] = 255;
    }
    return out;
  }

  // 라인 하나에 쓸 모드별 팔레트 (단계마다 색이 달라지지 않도록 라인 전체 픽셀 수로 한 번에 줄인다)
  function linePalette(line, mode, S) {
    if (mode === "full" || mode === "lcd") return { main: null, ghost: null };
    const counts = {}, gcounts = {};
    let mainPal, ghostPal;
    for (const st of STAGES) {
      const sp = build(genomeOf(line, st), { S });
      const tgt = st === "ghost" ? gcounts : counts;
      if (st === "ghost") ghostPal = sp.palette; else mainPal = sp.palette;
      for (const row of sp.grid) for (const r of row) if (r) tgt[r] = (tgt[r] || 0) + 1;
    }
    if (mode === "gb") return { main: gbPalette(mainPal), ghost: gbPalette(ghostPal) };
    const kk = { q16: 16, q8: 8, q4: 4 }[mode];
    return { main: quantize(mainPal, counts, kk), ghost: quantize(ghostPal, gcounts, kk) };
  }

  function genomeOf(line, stage) {
    return { seed: line.seed, stage, element: line.el, secondary: ["adult", "perfect", "ultimate"].includes(stage) ? line.sec : null };
  }

  function nameFor(line, stage) {
    const R = rng(line.seed * 7 + STAGES.indexOf(stage) * 131 + 3);
    if (stage === "ghost") return "";
    const n = stage === "baby" ? 1 : stage === "child" ? R.choice([1, 2, 2]) : R.choice([2, 2, 3]);
    const pre = R.choice(PREFIX[stage] || [""]);
    let core = ""; for (let i = 0; i < (pre ? Math.min(n, 2) : n); i++) core += R.choice(SYL[line.el]);
    return pre + core + "몬";
  }

  function makeLine(seed, el) {
    const R = rng(seed * 31 + 17);
    el = el && el !== "random" ? el : R.choice(ELEMENTS);
    const others = ELEMENTS.filter((e) => e !== el);
    const sec = R.random() < 0.6 ? R.choice(others) : null;
    const attr = el === "shadow" ? "바이러스" : el === "machine" ? R.choice(["데이터", "데이터", "프리"]) : ["bloom", "sage"].includes(el) ? R.choice(["백신", "백신", "데이터"]) : R.choice(["백신", "데이터", "프리"]);
    const line = { seed: seed >>> 0, el, sec, attr };
    line.names = Object.fromEntries(STAGES.map((s) => [s, nameFor(line, s)]));
    line.names.ghost = line.names.ultimate.replace(/몬$/, "") + "의 혼";
    return line;
  }

  root.MonGen = { ELEMENTS, EL_KO, EL_COLOR, STAGES, STAGE_KO, build, pixels, linePalette, genomeOf, makeLine, rng };
  if (typeof module !== "undefined") module.exports = root.MonGen;
})(typeof self !== "undefined" ? self : globalThis);

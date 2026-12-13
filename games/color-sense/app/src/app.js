import '@fontsource/black-han-sans/index.css';
import { Capacitor, registerPlugin } from '@capacitor/core';
import { Share } from '@capacitor/share';
import { Clipboard } from '@capacitor/clipboard';
import { App } from '@capacitor/app';
import { StatusBar, Style } from '@capacitor/status-bar';
import { createRank } from './rank.js';
import { SHARE_URL, firebaseConfig } from './config.js';

const DirectShare = registerPlugin('DirectShare');
const native = Capacitor.isNativePlatform();
const $ = s => document.querySelector(s);
const R = (a, b) => a + Math.random() * (b - a);
const wrap = h => ((h % 360) + 360) % 360;
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));

/* ---------- 색 계산 ---------- */
function hsl2rgb(h, s, l) {
  h = wrap(h); s /= 100; l /= 100;
  const a = s * Math.min(l, 1 - l);
  const f = n => { const k = (n + h / 30) % 12; return l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)); };
  return [f(0) * 255, f(8) * 255, f(4) * 255];
}
const css = c => { const [r, g, b] = hsl2rgb(c.h, c.s, c.l).map(Math.round); return `rgb(${r},${g},${b})`; };
function lab(c) {
  const [r, g, b] = hsl2rgb(c.h, c.s, c.l).map(v => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  const x = (r * 0.4124 + g * 0.3576 + b * 0.1805) / 0.95047, y = r * 0.2126 + g * 0.7152 + b * 0.0722, z = (r * 0.0193 + g * 0.1192 + b * 0.9505) / 1.08883;
  const f = t => t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116;
  const fx = f(x), fy = f(y), fz = f(z);
  return [116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)];
}
// CIEDE2000
function de00(A, B) {
  const [L1, a1, b1] = A, [L2, a2, b2] = B, rad = Math.PI / 180;
  const Cm = (Math.hypot(a1, b1) + Math.hypot(a2, b2)) / 2;
  const G = 0.5 * (1 - Math.sqrt(Cm ** 7 / (Cm ** 7 + 25 ** 7)));
  const a1p = a1 * (1 + G), a2p = a2 * (1 + G), C1 = Math.hypot(a1p, b1), C2 = Math.hypot(a2p, b2);
  const hp = (x, y) => { if (x === 0 && y === 0) return 0; const h = Math.atan2(y, x) / rad; return h < 0 ? h + 360 : h; };
  const h1 = hp(a1p, b1), h2 = hp(a2p, b2);
  const dL = L2 - L1, dC = C2 - C1; let dh = 0;
  if (C1 * C2 !== 0) { dh = h2 - h1; if (dh > 180) dh -= 360; else if (dh < -180) dh += 360; }
  const dH = 2 * Math.sqrt(C1 * C2) * Math.sin(dh * rad / 2);
  const Lm = (L1 + L2) / 2, Cp = (C1 + C2) / 2; let hm = h1 + h2;
  if (C1 * C2 !== 0) hm = Math.abs(h1 - h2) > 180 ? (h1 + h2 < 360 ? (h1 + h2 + 360) / 2 : (h1 + h2 - 360) / 2) : (h1 + h2) / 2;
  const T = 1 - 0.17 * Math.cos((hm - 30) * rad) + 0.24 * Math.cos(2 * hm * rad) + 0.32 * Math.cos((3 * hm + 6) * rad) - 0.2 * Math.cos((4 * hm - 63) * rad);
  const dTh = 30 * Math.exp(-(((hm - 275) / 25) ** 2));
  const RC = 2 * Math.sqrt(Cp ** 7 / (Cp ** 7 + 25 ** 7));
  const SL = 1 + 0.015 * ((Lm - 50) ** 2) / Math.sqrt(20 + (Lm - 50) ** 2), SC = 1 + 0.045 * Cp, SH = 1 + 0.015 * Cp * T;
  const RT = -Math.sin(2 * dTh * rad) * RC;
  return Math.sqrt((dL / SL) ** 2 + (dC / SC) ** 2 + (dH / SH) ** 2 + RT * (dC / SC) * (dH / SH));
}
const scoreOf = d => Math.round(100 / (1 + (d / 8) ** 1.6));
const inkOn = c => lab(c)[0] > 62 ? '#151517' : '#fff';

/* ---------- 등급 ---------- */
const TIERS = [
  [93, '인간 분광기', '측정기 수준의 색 기억력이에요. 색을 숫자처럼 붙잡아 두는, 정말 드문 눈입니다.'],
  [85, '매의 눈', '디자이너도 감탄할 정확도. 채도와 밝기의 미세한 톤 차이까지 기억해 냅니다.'],
  [75, '컬러리스트', '색조·밝기·채도를 안정적으로 기억해요. 색 보정을 믿고 맡길 만한 감각입니다.'],
  [62, '감각파', '큰 방향은 정확히 잡지만, 비슷한 톤 사이의 미묘한 차이에서 살짝 흔들려요.'],
  [48, '평범한 눈', '대부분의 사람과 비슷한 수준이에요. 한 판 더 하면 확 달라질지도 몰라요.'],
  [30, '흐릿한 기억', '색이 사라지는 순간 기억도 함께 날아가는 타입. 3초 동안 색 이름을 붙여 보세요.'],
  [0, '자유로운 영혼', '색은 맞히는 게 아니라 느끼는 것이라는 철학의 소유자예요.'],
];
const tierOf = s => TIERS.find(t => s >= t[0]);
const deWord = d => d < 2 ? '나란히 놓아도 전문가만 구분할 차이' : d < 3.5 ? '나란히 두면 겨우 알아챌 차이' : d < 6 ? '눈에 띄지만 같은 계열의 차이' : d < 12 ? '확실히 다른 톤' : '다른 색에 가까운 차이';
const verdictOf = s => s >= 90 ? '완벽에 가까워요' : s >= 75 ? '아주 좋아요' : s >= 55 ? '괜찮아요' : s >= 35 ? '조금 아깝네요' : '꽤 멀었어요';
const sq = s => s >= 85 ? '🟩' : s >= 65 ? '🟨' : s >= 45 ? '🟧' : '🟥';

/* ---------- 기기 저장 ---------- */
const store = {
  get(k, d) { try { const v = localStorage.getItem('acg.' + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem('acg.' + k, JSON.stringify(v)); } catch (e) {} },
};
const nick = $('#nick');
let defName = store.get('defName', null);
if (!defName) { defName = '플레이어' + Math.floor(R(1000, 9999)); store.set('defName', defName); }
nick.value = store.get('name', defName);
nick.addEventListener('input', () => store.set('name', nick.value));
nick.addEventListener('keydown', e => { if (e.key === 'Enter') nick.blur(); });
const getName = () => (nick.value.trim() || defName).slice(0, 12);
const bests = store.get('best', {});
function renderBests() {
  document.querySelectorAll('[data-best]').forEach(el => {
    const b = bests[el.dataset.best];
    el.textContent = b != null ? '최고 ' + b.toFixed(1) + '점' : '기록 없음';
  });
}
renderBests();

/* ---------- 화면 ---------- */
let screen = 'home';
const show = id => { screen = id; for (const s of ['home', 'game', 'result']) $('#' + s).hidden = s !== id; window.scrollTo(0, 0); };
let toastT;
function toast(msg) { const t = $('#toast'); t.textContent = msg; t.hidden = false; clearTimeout(toastT); toastT = setTimeout(() => t.hidden = true, 2600); }

/* ---------- 라운드 ---------- */
const AX = { h: { span: 56, min: -1e9, max: 1e9 }, s: { span: 50, min: 8, max: 100 }, l: { span: 40, min: 12, max: 90 } };
const PAIRS = [['h', 'l'], ['h', 's'], ['h', 'l'], ['s', 'l'], ['h', 's']];
function makeRound() {
  const t = { h: R(0, 360), s: R(42, 88), l: R(34, 70) };
  const pair = [...PAIRS[Math.floor(Math.random() * PAIRS.length)]];
  if (Math.random() < 0.5) pair.reverse();
  const axes = pair.map(k => {
    const A = AX[k];
    let lo = t[k] - R(0.15, 0.85) * A.span;
    lo = Math.max(A.min, Math.min(A.max - A.span, lo));
    return { k, lo, span: A.span, flip: Math.random() < 0.5 };
  });
  const pos = axes.map(a => { const p = (t[a.k] - a.lo) / a.span; return a.flip ? 1 - p : p; });
  return { t, axes, pos };
}
function colorAt(rd, fx, fy) {
  const c = { h: rd.t.h, s: rd.t.s, l: rd.t.l };
  [fx, fy].forEach((f, i) => { const a = rd.axes[i]; c[a.k] = a.lo + a.span * (a.flip ? 1 - f : f); });
  return c;
}

/* ---------- 진행 ---------- */
let mode = 5, rounds = [], rd = null, phase = '', pick = null, token = 0;
const cv = $('#cv'), stage = $('#stage');
function draw() {
  if (!rd) return;
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const W = Math.max(2, Math.round(cv.clientWidth * dpr)), H = Math.max(2, Math.round(cv.clientHeight * dpr));
  cv.width = W; cv.height = H;
  const ctx = cv.getContext('2d'), img = ctx.createImageData(W, H), d = img.data;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const c = colorAt(rd, x / (W - 1), y / (H - 1));
    const [r, g, b] = hsl2rgb(c.h, c.s, c.l);
    const o = (y * W + x) * 4; d[o] = r; d[o + 1] = g; d[o + 2] = b; d[o + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
}
const stageRO = new ResizeObserver(() => { if (phase === 'pick' || phase === 'reveal') draw(); });
stageRO.observe(cv);

function start(m) {
  mode = m; rounds = []; token++;
  $('#dots').innerHTML = Array.from({ length: m }, () => '<i></i>').join('');
  show('game'); nextRound();
}
function setRunTot() {
  if (!rounds.length) { $('#runTot').textContent = ''; return; }
  $('#runTot').textContent = '평균 ' + (rounds.reduce((a, r) => a + r.sc, 0) / rounds.length).toFixed(1) + '점';
}
function nextRound() {
  const my = ++token;
  rd = makeRound(); pick = null; phase = 'memo';
  const n = rounds.length + 1;
  $('#rdLabel').innerHTML = n + ' <small>/ ' + mode + '</small>';
  document.querySelectorAll('#dots i').forEach((d, i) => d.classList.toggle('on', i < n));
  setRunTot();
  cv.getContext('2d').clearRect(0, 0, cv.width, cv.height);
  ['#mkAns', '#mkPick', '#lineSvg', '#mask', '#reveal'].forEach(s => $(s).hidden = true);
  $('#pickRow').hidden = false; $('#confirm').disabled = true;
  $('#pickSw').style.background = ''; $('#pickHint').textContent = '스펙트럼을 누르고 끌어서 위치를 맞추세요';
  const memo = $('#memo'); memo.hidden = false; memo.style.background = css(rd.t); memo.style.color = inkOn(rd.t);
  const T = 3000, t0 = performance.now(), bar = $('#timerBar'), sec = $('#memoSec');
  const tick = now => {
    if (my !== token) return;
    const left = Math.max(0, T - (now - t0));
    bar.style.transform = 'scaleX(' + (left / T) + ')'; sec.textContent = Math.ceil(left / 1000) || '';
    if (left > 0) requestAnimationFrame(tick);
    else {
      memo.hidden = true; $('#mask').hidden = false;
      setTimeout(() => { if (my !== token) return; $('#mask').hidden = true; phase = 'pick'; draw(); }, 550);
    }
  };
  requestAnimationFrame(tick);
}
function place(el, fx, fy) { el.style.left = (fx * 100) + '%'; el.style.top = (fy * 100) + '%'; el.hidden = false; }
let dragging = false;
function setPick(e) {
  const r = cv.getBoundingClientRect();
  const fx = clamp((e.clientX - r.left) / r.width), fy = clamp((e.clientY - r.top) / r.height);
  pick = { fx, fy, c: colorAt(rd, fx, fy) };
  place($('#mkPick'), fx, fy);
  $('#pickSw').style.background = css(pick.c);
  $('#pickHint').textContent = '손을 떼고 결정하거나, 다시 눌러 옮기세요';
  $('#confirm').disabled = false;
}
stage.addEventListener('pointerdown', e => { if (phase === 'reveal') { advance(); return; } if (phase !== 'pick') return; dragging = true; try { stage.setPointerCapture(e.pointerId); } catch (_) {} setPick(e); });
stage.addEventListener('pointermove', e => { if (dragging && phase === 'pick') setPick(e); });
const endDrag = () => dragging = false;
stage.addEventListener('pointerup', endDrag); stage.addEventListener('pointercancel', endDrag);

function confirmPick() {
  if (phase !== 'pick' || !pick) return;
  phase = 'reveal';
  const de = de00(lab(rd.t), lab(pick.c)), sc = scoreOf(de);
  const dh = ((pick.c.h - rd.t.h + 540) % 360) - 180;
  rounds.push({ t: rd.t, p: pick.c, de, sc, axes: rd.axes.map(a => a.k), dh, ds: pick.c.s - rd.t.s, dl: pick.c.l - rd.t.l });
  const [ax, ay] = rd.pos;
  place($('#mkAns'), ax, ay);
  const ln = $('#ln');
  ln.setAttribute('x1', ax * 100); ln.setAttribute('y1', ay * 100); ln.setAttribute('x2', pick.fx * 100); ln.setAttribute('y2', pick.fy * 100);
  $('#lineSvg').hidden = false;
  const sa = $('#swAns'), sm = $('#swMine');
  sa.style.background = css(rd.t); sa.style.color = inkOn(rd.t);
  sm.style.background = css(pick.c); sm.style.color = inkOn(pick.c);
  $('#rScore').textContent = sc; $('#rDe').textContent = 'ΔE ' + de.toFixed(1);
  const v = $('#rVerdict'); v.textContent = verdictOf(sc) + ' ';
  const sp = document.createElement('span'); sp.textContent = '· ' + deWord(de); v.appendChild(sp);
  $('#autoTxt').textContent = (rounds.length < mode ? '다음 색으로 넘어가요' : '결과를 보여드릴게요') + ' · 화면을 누르면 바로';
  $('#pickRow').hidden = true; $('#reveal').hidden = false;
  const bar = $('#autoBar'); bar.style.animation = 'none'; void bar.offsetWidth; bar.style.animation = '';
  clearTimeout(autoT); autoT = setTimeout(advance, AUTO_MS);
  setRunTot();
}
// 정답을 잠깐 보여준 뒤 자동으로 다음 문제(마지막이면 결과)로
const AUTO_MS = 1400;
let autoT;
function advance() {
  if (phase !== 'reveal') return;
  clearTimeout(autoT);
  rounds.length < mode ? nextRound() : finish();
}
$('#confirm').addEventListener('click', confirmPick);
$('#reveal').addEventListener('click', advance);
const goHome = () => { token++; phase = ''; clearTimeout(autoT); show('home'); };
$('#quit').addEventListener('click', goHome);
document.querySelectorAll('.mode[data-m]').forEach(b => b.addEventListener('click', () => start(+b.dataset.m)));

/* ---------- 결과 ---------- */
let lastShare = '', resMode = 5;
function finish() {
  phase = 'done'; token++;
  const avg = Math.round(rounds.reduce((a, r) => a + r.sc, 0) / rounds.length * 10) / 10;
  const avgDe = rounds.reduce((a, r) => a + r.de, 0) / rounds.length;
  const t = tierOf(avg);
  $('#resMode').textContent = mode + '판 모드';
  $('#resNum').innerHTML = avg.toFixed(1) + '<small>점</small>';
  $('#resTier').textContent = t[1]; $('#resDesc').textContent = t[2];
  $('#resMeter').style.left = avg + '%';
  const tiles = $('#tiles');
  tiles.innerHTML = rounds.map(r => `<div style="background:linear-gradient(135deg,${css(r.t)} 50%,${css(r.p)} 50%)"><span>${r.sc}</span></div>`).join('');

  const avgOf = (k, f) => { const rs = rounds.filter(r => r.axes.includes(k)); return rs.length ? rs.reduce((a, r) => a + f(r), 0) / rs.length : null; };
  const mL = avgOf('l', r => r.dl), mS = avgOf('s', r => r.ds), mH = avgOf('h', r => Math.abs(r.dh));
  const facts = [['평균 오차', 'ΔE ' + avgDe.toFixed(1) + ' · ' + deWord(avgDe)]];
  if (mH != null) facts.push(['색조', mH < 4 ? '색조 기억이 아주 정확해요 (평균 ' + mH.toFixed(1) + '° 차이)' : mH < 10 ? '색조는 평균 ' + mH.toFixed(1) + '° 정도 빗나갔어요' : '색조가 자주 흔들렸어요 (평균 ' + mH.toFixed(0) + '° 차이)']);
  if (mL != null) facts.push(['밝기', mL > 4 ? '실제보다 밝게 기억하는 경향이 있어요 (+' + mL.toFixed(0) + '%)' : mL < -4 ? '실제보다 어둡게 기억하는 경향이 있어요 (' + mL.toFixed(0) + '%)' : '밝기 기억은 정확한 편이에요']);
  if (mS != null) facts.push(['채도', mS > 5 ? '실제보다 선명하게 기억하는 경향이 있어요 (+' + mS.toFixed(0) + '%)' : mS < -5 ? '실제보다 탁하게 기억하는 경향이 있어요 (' + mS.toFixed(0) + '%)' : '채도 기억은 정확한 편이에요']);
  if (rounds.length > 1) { const b = rounds.reduce((a, r) => r.sc > a.sc ? r : a); facts.push(['베스트 판', b.sc + '점 · ΔE ' + b.de.toFixed(1)]); }
  const ul = $('#facts'); ul.textContent = '';
  facts.forEach(([k, v]) => { const li = document.createElement('li'); const b = document.createElement('b'); b.textContent = k; const s = document.createElement('span'); s.textContent = v; li.append(b, s); ul.appendChild(li); });

  lastShare = '🎨 절대색감 챌린지 · ' + mode + '판\n' + avg.toFixed(1) + '점 「' + t[1] + '」\n' + rounds.map(r => sq(r.sc)).join('') +
    '\n평균 색 오차 ΔE ' + avgDe.toFixed(1) + '\n너도 도전해 봐!' + (SHARE_URL ? '\n' + SHARE_URL : '');

  const prev = bests[mode];
  const isBest = prev == null || avg > prev;
  if (isBest) { bests[mode] = avg; bestAt[mode] = Date.now(); store.set('best', bests); store.set('bestAt', bestAt); renderBests(); }
  resMode = mode;
  $('#myRec').textContent = isBest && prev != null ? '최고 기록 경신! 내 ' + mode + '판 최고 ' + avg.toFixed(1) + '점' : '내 ' + mode + '판 최고 기록 ' + bests[mode].toFixed(1) + '점';
  $('#resLoad').textContent = mode + '판 TOP 3 확인하기';
  $('#resRank').hidden = true; $('#resRank').textContent = ''; $('#cmpTop').textContent = '';
  show('result');
  syncUpload(isBest);
}
$('#again').addEventListener('click', () => start(mode));
$('#toHome').addEventListener('click', goHome);

/* ---------- 공유 ---------- */
async function copyText(text) {
  try { if (native) { await Clipboard.write({ string: text }); return true; } await navigator.clipboard.writeText(text); return true; } catch (e) { return false; }
}
async function shareSheet() {
  if (native) { try { await Share.share({ title: '절대색감 결과', text: lastShare, dialogTitle: '결과 공유하기' }); } catch (e) {} return; }
  if (navigator.share) { try { await navigator.share({ text: lastShare }); return; } catch (e) { if (e && e.name === 'AbortError') return; } }
  toast(await copyText(lastShare) ? '결과를 복사했어요' : '복사하지 못했어요');
}
$('#shKakao').addEventListener('click', async () => {
  if (native) {
    try { const r = await DirectShare.kakao({ text: lastShare }); if (r && r.ok) return; toast('카카오톡이 없어서 공유 창을 열어요'); } catch (e) {}
  }
  shareSheet();
});
$('#shSms').addEventListener('click', async () => {
  if (native) { try { const r = await DirectShare.sms({ text: lastShare }); if (r && r.ok) return; } catch (e) {} }
  shareSheet();
});
$('#shMore').addEventListener('click', shareSheet);

/* ---------- 랭킹 ---------- */
// 내 기록은 이 폰(localStorage)에 저장. 서버에는 최고 기록을 깼을 때만 올리고, 랭킹은 버튼을 눌렀을 때만 1~3위를 읽어 온다.
const rank = createRank();
const bestAt = store.get('bestAt', {});
let homeTab = 5;
const topCache = {}; // 모드별 마지막으로 불러온 1~3위

function myRecord() {
  const r = { name: getName() };
  for (const m of [1, 5, 10]) if (typeof bests[m] === 'number') { r['b' + m] = bests[m]; r['d' + m] = bestAt[m] || Date.now(); }
  return r;
}
// 최고 기록 경신, 닉네임 변경, 지난번 실패분이 있을 때만 업로드
async function syncUpload(isBest) {
  if (!rank.enabled) return;
  const rec = myRecord();
  if (!('b1' in rec || 'b5' in rec || 'b10' in rec)) return;
  if (!isBest && !store.get('pending', false) && store.get('upName', null) === rec.name) return;
  try {
    await rank.upload(rec);
    store.set('pending', false); store.set('upName', rec.name);
    for (const m of [1, 5, 10]) topCache[m] = null; // 순위가 바뀌었을 수 있으니 다음엔 새로 읽기
  } catch (e) {
    store.set('pending', true);
    if (screen === 'result') $('#cmpTop').textContent = '인터넷 연결이 없어 랭킹 등록은 다음 판에 다시 시도할게요.';
  }
}
function msgRow(el, t) { const li = document.createElement('li'); li.className = 'msg'; const sp = document.createElement('span'); sp.className = 'empty'; sp.textContent = t; li.appendChild(sp); el.appendChild(li); }
const MEDAL = ['🥇', '🥈', '🥉'];
function drawTop(el, m, list) {
  el.textContent = '';
  if (!list.length) { msgRow(el, '아직 ' + m + '판 기록이 없어요. 첫 번째 주인공이 되어 보세요!'); return; }
  const k = 'b' + m, me = rank.uid();
  list.forEach((r, i) => {
    const li = document.createElement('li'); li.classList.add('top'); if (r.id === me) li.classList.add('me');
    const a = document.createElement('span'); a.className = 'n'; a.textContent = MEDAL[i];
    const w = document.createElement('span'); w.className = 'who'; w.textContent = String(r.name || '익명').slice(0, 12) + (r.id === me ? ' (나)' : '');
    const sm = document.createElement('small'); sm.textContent = tierOf(Number(r[k]) || 0)[1]; w.appendChild(sm);
    const s = document.createElement('span'); s.className = 'sc'; s.textContent = Number(r[k]).toFixed(1);
    li.append(a, w, s); el.appendChild(li);
  });
}
async function loadTop(m, el, btn) {
  if (!rank.enabled) { el.hidden = false; el.textContent = ''; msgRow(el, '랭킹 서버가 연결되지 않았어요.'); return null; }
  btn.disabled = true; const label = btn.textContent; btn.textContent = '불러오는 중…';
  try {
    const list = await rank.top(m);
    topCache[m] = { list, at: new Date() };
    el.hidden = false; drawTop(el, m, list);
    return list;
  } catch (e) {
    el.hidden = false; el.textContent = ''; msgRow(el, '랭킹을 불러오지 못했어요. 인터넷 연결을 확인해 주세요.');
    return null;
  } finally { btn.disabled = false; btn.textContent = label; }
}
const hhmm = d => String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
function renderHomeRank() {
  const el = $('#homeRank'), c = topCache[homeTab];
  if (c) { drawTop(el, homeTab, c.list); $('#homeAt').textContent = hhmm(c.at) + ' 기준'; $('#homeLoad').textContent = '새로고침'; }
  else { el.textContent = ''; msgRow(el, '새로고침을 누르면 ' + homeTab + '판 1~3위를 불러와요.'); $('#homeAt').textContent = ''; $('#homeLoad').textContent = '불러오기'; }
}
$('#homeLoad').addEventListener('click', async () => { if (await loadTop(homeTab, $('#homeRank'), $('#homeLoad'))) renderHomeRank(); });
$('#homeTabs').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  homeTab = +b.dataset.t;
  document.querySelectorAll('#homeTabs button').forEach(x => x.setAttribute('aria-selected', x === b));
  renderHomeRank();
});
$('#resLoad').addEventListener('click', async () => {
  const m = resMode, list = await loadTop(m, $('#resRank'), $('#resLoad'));
  if (!list) return;
  $('#resLoad').textContent = m + '판 TOP 3 새로고침';
  const mine = bests[m], me = rank.uid();
  const third = list.length >= 3 ? Number(list[2]['b' + m]) : null;
  $('#cmpTop').textContent = list.some(r => r.id === me) ? 'TOP 3 안에 들었어요!'
    : third == null || mine > third ? '내 기록이 TOP 3 수준이에요. 등록되는 대로 순위에 반영돼요.'
    : '3위까지 ' + Math.max(0.1, third - mine).toFixed(1) + '점 남았어요.';
  if (homeTab === m) renderHomeRank();
});
renderHomeRank();
nick.addEventListener('change', () => syncUpload(false));

/* ---------- 안드로이드 ---------- */
if (native) {
  App.addListener('backButton', () => { if (screen === 'home') App.exitApp(); else goHome(); });
  const dark = window.matchMedia('(prefers-color-scheme: dark)');
  const setBar = () => StatusBar.setStyle({ style: dark.matches ? Style.Dark : Style.Light }).catch(() => {});
  setBar(); dark.addEventListener('change', setBar);
}

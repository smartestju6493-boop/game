#!/usr/bin/env node
/* 몬스터 찍어내기(index.html)와 같은 생성기로 라인 그림을 PNG 파일로 바로 찍어낸다.

   node make_pack.js <출력폴더> [--mode full|q16|q8|q4|gb|lcd] [--size 16|24|32] [--scale 3] 이름:시드:속성 ...

   예) node make_pack.js ../../desktop/assets --scale 3 ember:1234:flame
   → ember_baby.png, ember_teen.png, ember_adult.png, ember_elder.png, ember_ghost.png 와 monster_pack.json
*/
const fs = require("fs");
const path = require("path");
const zlib = require("zlib");
const G = require("./gen.js");

// 펫 게임의 파일 이름 ← 생성기 단계
const PACK = [["baby", "baby"], ["teen", "child"], ["adult", "adult"], ["elder", "perfect"], ["ghost", "ghost"]];

const crcT = Array.from({ length: 256 }, (_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
const crc32 = (buf) => { let c = 0xffffffff; for (const b of buf) c = crcT[(c ^ b) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const td = Buffer.concat([Buffer.from(type, "ascii"), data]);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td));
  return Buffer.concat([len, td, crc]);
}
function png(rgba, w, h) {
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 6; // 8bit RGBA
  const raw = Buffer.alloc((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) { raw[y * (w * 4 + 1)] = 0; Buffer.from(rgba.buffer, rgba.byteOffset + y * w * 4, w * 4).copy(raw, y * (w * 4 + 1) + 1); }
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ihdr), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]);
}
function upscale(px, S, k) {
  const W = S * k, out = new Uint8Array(W * W * 4);
  for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
    const s = ((T(y / k)) * S + T(x / k)) * 4, d = (y * W + x) * 4;
    out[d] = px[s]; out[d + 1] = px[s + 1]; out[d + 2] = px[s + 2]; out[d + 3] = px[s + 3];
  }
  return out;
}
const T = Math.trunc;

function main(argv) {
  const opt = { mode: "full", size: 32, scale: 3 }, specs = [];
  let out = null;
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) opt[a.slice(2)] = isNaN(+argv[i + 1]) ? argv[++i] : +argv[++i];
    else if (!out) out = a;
    else specs.push(a);
  }
  if (!out || !specs.length) { console.error("사용법: node make_pack.js <출력폴더> [--mode full] [--size 32] [--scale 3] 이름:시드:속성 ..."); process.exit(1); }
  fs.mkdirSync(out, { recursive: true });
  const meta = { 만든_곳: "monster-forge/make_pack.js", 색: opt.mode, 크기: opt.size, 배율: opt.scale, 라인: [] };
  for (const spec of specs) {
    const [name, seed, el] = spec.split(":");
    const line = G.makeLine(+seed, el), lp = G.linePalette(line, opt.mode, opt.size), names = {};
    for (const [key, stage] of PACK) {
      const sp = G.build(G.genomeOf(line, stage), { S: opt.size });
      const px = G.pixels(sp, opt.mode, stage === "ghost" ? lp.ghost : lp.main);
      fs.writeFileSync(path.join(out, `${name}_${key}.png`), png(upscale(px, opt.size, opt.scale), opt.size * opt.scale, opt.size * opt.scale));
      names[key] = line.names[stage];
    }
    meta.라인.push({ 파일_이름: name, 시드: line.seed, 속성: line.el, 흔적_속성: line.sec, 성향: line.attr, 이름: names });
    console.log(name, line.el, JSON.stringify(names));
  }
  fs.writeFileSync(path.join(out, "monster_pack.json"), JSON.stringify(meta, null, 2) + "\n");
}

if (require.main === module) main(process.argv.slice(2));
module.exports = { png, upscale };

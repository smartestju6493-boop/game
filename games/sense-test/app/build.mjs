// 웹 코드(src/) → www/app.js 번들. 사용: npm run build
import * as esbuild from 'esbuild';
import { existsSync, copyFileSync } from 'node:fs';

if (!existsSync('src/config.js')) {
  copyFileSync('src/config.example.js', 'src/config.js');
  console.warn('⚠ src/config.js 가 없어 예시 파일로 만들었습니다. 랭킹을 쓰려면 Firebase 설정값을 넣으세요.');
}

await esbuild.build({
  entryPoints: ['src/app.js'], bundle: true, minify: true, format: 'iife', target: ['chrome90'],
  outdir: 'www', entryNames: 'app', assetNames: 'fonts/[name]',
  loader: { '.woff2': 'file', '.woff': 'file' }, legalComments: 'none',
});
console.log('✓ www/app.js 빌드 완료');

# 절대색감 (color-sense)

3초 동안 본 색을 기억했다가, 그 색 주변의 연속 스펙트럼에서 같은 색을 찾아 누르는 색 기억 게임입니다.

## 게임 방식

1. 화면 가득 목표 색이 **3초** 나타났다 사라집니다. 이어서 0.55초 회색 화면이 나와 잔상을 지웁니다.
2. 목표 색 주변의 연속 스펙트럼(2D)이 나옵니다. 축은 HSL 중 두 개가 판마다 무작위로 정해집니다 (색조 폭 56°, 채도 폭 50%, 밝기 폭 40%). 정답 위치와 축 방향도 무작위입니다.
3. 기억한 색의 위치를 누르고(끌어서 조정) **이 색으로 결정**을 누르면, 정답 위치와 점수를 1.4초 보여주고 자동으로 다음 문제로 넘어갑니다. 화면을 누르면 바로 넘어갑니다.
4. 모드: **1판 / 5판 / 10판**. 모드 점수는 판별 점수의 평균이라 모드끼리 비교할 수 있습니다.

## 점수 계산

화면 위 거리가 아니라 **색 차이**로 채점합니다.

- 정답 색과 고른 색의 차이를 **CIEDE2000 (ΔE 2000)** 으로 계산
- 점수 = `100 / (1 + (ΔE / 8)^1.6)` → ΔE 0 = 100점, 1 = 97, 3 = 83, 5 = 68, 10 = 41, 20 = 19
- 결과 화면에서 밝기·채도를 실제보다 밝게/선명하게 기억하는 경향, 색조 평균 오차를 분석해 보여줍니다.

| 평균 점수 | 등급 |
|---|---|
| 93 이상 | 인간 분광기 |
| 85 이상 | 매의 눈 |
| 75 이상 | 컬러리스트 |
| 62 이상 | 감각파 |
| 48 이상 | 평범한 눈 |
| 30 이상 | 흐릿한 기억 |
| 그 아래 | 자유로운 영혼 |

## 랭킹과 기록

- **내 기록**: 폰 안(localStorage)에만 저장합니다. 모드별 최고 점수.
- **랭킹 서버**: Firebase 익명 로그인(폰마다 ID 하나) + Firestore `scores/{uid}` 문서 하나
  - 문서 모양: `{ name, b1, b5, b10, d1, d5, d10 }` (b = 모드별 최고 점수, d = 기록 시각)
  - **올리기**: 최고 기록을 깼을 때, 닉네임을 바꿨을 때, 지난번에 실패한 게 있을 때만 (쓰기 1건)
  - **보기**: 홈의 '불러오기/새로고침', 결과 화면의 'TOP 3 확인하기' 버튼을 누를 때만 해당 모드 1~3위를 읽음 (읽기 3건)
- 보안 규칙: [`firebase/firestore.rules`](firebase/firestore.rules) — 누구나 읽기, 쓰기는 본인 문서만, 키·점수 범위·닉네임 길이 검사

## 공유

- **카카오톡**: 안드로이드 앱에서 카카오톡 공유 화면을 바로 엽니다 (자체 플러그인 `DirectSharePlugin.java`). 카톡이 없으면 일반 공유 창.
- **문자**: 결과 문구가 입력된 채로 문자 앱을 엽니다.
- **다른 앱**: 안드로이드 공유 창.
- 공유 문구 예: `🎨 절대색감 챌린지 · 5판 / 87.2점 「매의 눈」 / 🟩🟩🟨🟩🟧 / 평균 색 오차 ΔE 3.1`

## 폴더

| 경로 | 내용 |
|---|---|
| `web/index.html` | claude.ai 아티팩트로 올린 웹 버전. 파일 하나로 완결. 랭킹은 claude.ai 저장소(`claude.use("db")`)를 써서 claude.ai 안에서만 동작 |
| `app/src/app.js` | 게임 로직 (색 계산·채점·화면 전환·공유·뒤로가기) |
| `app/src/rank.js` | Firebase 랭킹 (익명 로그인, TOP 3 읽기, 기록 올리기) |
| `app/src/config.example.js` | Firebase 설정 틀. `config.js`로 복사해서 사용 |
| `app/www/index.html` | 앱 화면 HTML·CSS |
| `app/assets/` | 아이콘·스플래시 원본 (`npm run icons`로 안드로이드 리소스 생성) |
| `app/android/` | 안드로이드 프로젝트. 서명 설정은 `keystore.properties`가 있을 때만 적용 |

## 안드로이드 앱 빌드

```bash
cd games/color-sense/app
npm ci

# 1) Firebase 설정 (랭킹을 쓰려면)
cp src/config.example.js src/config.js   # 값 채우기

# 2) 서명 키 (보관해 둔 파일을 넣기)
cp <보관한 곳>/colorsense-release.jks android/app/
cp android/keystore.properties.example android/keystore.properties   # 비밀번호 채우기

# 3) 빌드
npm run apk
# 결과: android/app/build/outputs/apk/release/app-release.apk
```

- 업데이트할 때는 `android/app/build.gradle`의 `versionCode`를 1 올리고 `versionName`을 바꿉니다.
- 서명 키가 없으면 서명 안 된 APK가 나옵니다. 기존 설치본 위에 덮어 설치하려면 반드시 같은 키로 서명해야 합니다.

## 정보

- 앱 ID: `kr.colorsense.absolute` · 앱 이름: 절대색감
- Capacitor 8 · esbuild · Firebase JS SDK 13 · 최소 안드로이드 7.0 (minSdk 24), targetSdk 36

## 버전 기록

| 버전 | versionCode | 내용 |
|---|---|---|
| 1.0 | 1 | 첫 빌드 (랭킹 없음) |
| 1.1 | 2 | Firebase 랭킹 연결 |
| 1.2 | 3 | '결정' 후 자동으로 다음 문제 ('다음' 버튼 없앰) |
| 1.3 | 4 | 랭킹을 버튼으로 불러오는 TOP 3 방식으로, 내 기록은 폰에만 표시. 1판 결과 타일 크기 수정 |

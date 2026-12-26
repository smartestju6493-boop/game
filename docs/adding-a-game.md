# 새 게임 추가하기

새 게임을 이 저장소에 넣을 때의 순서입니다. 절대색감(`games/color-sense`)을 본보기로 삼으세요.

## 1. 폴더 만들기

```
games/<게임ID>/
├── README.md        게임 규칙, 점수, 버전 기록, 빌드 방법
├── web/index.html   웹 버전 (있으면)
├── app/             안드로이드 앱 (있으면)
├── desktop/         데스크톱 앱 (있으면, 예: Python + PySide6)
├── screenshots/     README 그림 (있으면)
└── firebase/        랭킹을 쓰면 보안 규칙
```

- `<게임ID>`는 영문 소문자와 하이픈만 씁니다. 예: `word-chain`, `reaction-time`
- 앱이 필요 없는 게임이면 `web/`만 있어도 됩니다.
- 데스크톱 게임은 `desktop/`에 코드와 `requirements.txt`를 두고, 실행 중 생기는 상태·로그 파일은 `*_state.json`, `*_log.txt` 이름을 쓰면 루트 `.gitignore`가 막아 줍니다. 본보기는 `games/desktop-monster`입니다.

## 2. 안드로이드 앱 뼈대

가장 쉬운 방법은 `games/color-sense/app`을 복사해서 시작하는 것입니다.

1. `app/` 폴더를 통째로 복사하고 `src/app.js`, `www/index.html`을 새 게임으로 바꿉니다.
2. `capacitor.config.json`의 `appId`, `appName`을 바꿉니다. 앱 ID는 `kr.colorsense.<게임>` 형식으로 하고, 한 번 정하면 바꾸지 않습니다.
3. `android/` 안의 패키지 이름도 앱 ID에 맞게 바꿔야 해서, 복사한 `android/` 폴더를 지우고 `npx cap add android`로 새로 만드는 편이 깔끔합니다. 카카오톡·문자 바로 보내기가 필요하면 `DirectSharePlugin.java`를 옮기고 `MainActivity`에 `registerPlugin(DirectSharePlugin.class)`를 추가합니다.
4. 아이콘 원본을 `assets/`에 넣고 `npm run icons`를 실행합니다.
5. **서명 키는 게임마다 새로 만듭니다.** 만든 키는 저장소에 올리지 말고 따로 보관합니다.

```bash
keytool -genkeypair -keystore android/app/<게임>-release.jks -alias <게임> \
  -keyalg RSA -keysize 2048 -validity 10000
```

## 3. 랭킹 (Firebase)

- 지금 쓰는 Firebase 프로젝트를 같이 씁니다. 설정값(`config.js`)도 같은 값을 그대로 쓰면 됩니다.
- 게임마다 컬렉션 이름을 따로 씁니다: `<게임ID>_scores` (예: `word-chain_scores`)
- `firebase/firestore.rules`에 새 컬렉션 규칙을 추가하고, Firebase 콘솔의 규칙에도 **모든 게임의 규칙을 합쳐서** 게시합니다. 콘솔에는 규칙 파일이 하나뿐이라, 한 게임 규칙만 붙여넣으면 다른 게임 랭킹이 막힙니다. 지금까지 합친 최신 규칙은 `games/sense-test/firebase/firestore.rules`에 있으니, 여기에 새 게임 규칙을 더해서 쓰세요.
- 읽기를 아끼려면 절대색감처럼 버튼을 누를 때만 상위 몇 명을 읽고, 실시간 구독은 쓰지 않습니다.

## 4. 목록에 올리기

루트 `README.md`의 **게임 목록** 표에 한 줄 추가합니다.

## 나중에 여러 게임을 앱 하나로 합치려면

각 게임의 화면·로직이 `app/src`와 `app/www`에 모여 있으므로, 나중에 "게임 모음" 앱 하나를 만들어 메뉴에서 게임을 고르게 할 수 있습니다. 그때는 게임별 `src/app.js`를 화면 하나를 그리는 모듈로 바꿔서 불러오면 됩니다. 랭킹 컬렉션을 게임별로 나눠 두면 합칠 때 데이터를 옮길 필요가 없습니다.

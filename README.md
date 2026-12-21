# 게임 모음

직접 만든 작은 게임들을 한 저장소에 모아 둡니다. 게임마다 `games/` 아래에 폴더 하나씩 두고, 웹·안드로이드·데스크톱 중 해당하는 버전을 함께 넣습니다.

## 게임 목록

| 게임 | 폴더 | 한 줄 소개 | 웹 | 안드로이드 | 데스크톱 | 랭킹 |
|---|---|---|---|---|---|---|
| 절대색감 | [`games/color-sense`](games/color-sense) | 3초 본 색을 비슷한 색 스펙트럼에서 찾아내는 색 기억 게임 | ✅ claude.ai 아티팩트 | ✅ v1.3 | — | Firebase TOP 3 |
| 바탕화면 몬스터 | [`games/desktop-monster`](games/desktop-monster) | 휴지통에 버린 파일과 CPU 열기를 먹고 랜덤 진화하며 작업표시줄 위를 돌아다니는 몬스터 | — | — | ✅ Windows v0.1 | — |
| 내 손안 친구 | [`games/pocket-friend`](games/pocket-friend) | 알에서 깨어난 몬스터를 먹이고 놀아주고 재우며 키우는 다마고치식 육성 게임. 세 갈래 진화 루트, 미니게임, 상점 | — | — | ✅ v1.0 | — |

## 폴더 구조

```
.
├── README.md                  ← 지금 이 파일 (게임 목록·공통 규칙)
├── docs/
│   └── adding-a-game.md       ← 새 게임을 추가하는 순서
└── games/
    ├── color-sense/           ← 게임 하나 = 폴더 하나 (영문 소문자-하이픈)
    │   ├── README.md          ← 게임 규칙, 점수 계산, 버전 기록, 빌드 방법
    │   ├── web/index.html     ← 웹 버전 (파일 하나로 완결)
    │   ├── app/               ← 안드로이드 앱 (Capacitor)
    │   │   ├── src/           ← 게임 코드 (app.js, rank.js, config.example.js)
    │   │   ├── www/           ← 화면 HTML (app.js는 빌드로 생성)
    │   │   ├── assets/        ← 아이콘·스플래시 원본 그림
    │   │   └── android/       ← 안드로이드 네이티브 프로젝트
    │   └── firebase/
    │       └── firestore.rules ← 랭킹 서버 보안 규칙
    ├── desktop-monster/       ← 데스크톱 게임
    │   ├── README.md
    │   ├── desktop/           ← Windows 데스크톱 버전 (Python + PySide6)
    │   │   ├── *.py           ← 실행·센서·진화·스프라이트·화면 코드
    │   │   ├── requirements.txt
    │   │   └── tests/
    │   └── screenshots/       ← README 그림
    └── pocket-friend/         ← 데스크톱 육성 게임
        ├── README.md
        ├── desktop/           ← PySide6 앱 + assets/ 몬스터 그림
        ├── tools/monster-forge/ ← 몬스터 그림 생성기 (브라우저·명령줄)
        └── screenshots/
```

## 공통 규칙

- **게임 폴더 이름**: 영문 소문자와 하이픈 (`color-sense`, `word-chain` …). 게임의 한국어 이름은 README에 씁니다.
- **앱 ID**: `kr.colorsense.<게임>` 형식. 한 번 정하면 바꾸지 않습니다(바꾸면 다른 앱이 됩니다).
- **비밀 값은 올리지 않습니다.** 이 저장소는 공개 저장소예요. `.gitignore`가 아래 파일을 막아 둡니다.
  - 앱 서명 키 `*.jks`, `keystore.properties` → 따로 안전하게 보관 (잃어버리면 업데이트 설치가 안 됨)
  - Firebase 설정 `src/config.js` → 저장소에는 `config.example.js`만 있음
- **랭킹 서버**: Firebase 프로젝트 하나를 여러 게임이 같이 씁니다. 게임마다 Firestore 컬렉션을 따로 둡니다 (`<게임ID>_scores`). 절대색감만 처음 만든 이름인 `scores`를 그대로 씁니다.
- **무료 한도**: Firebase 무료(Spark) 플랜은 하루 읽기 5만·쓰기 2만 건까지이고, 넘으면 그날만 멈출 뿐 자동으로 유료가 되지 않습니다. 랭킹은 버튼을 눌렀을 때만 불러오는 방식으로 만들어 읽기를 아낍니다.

## 빌드 준비물 (공통)

- 웹·안드로이드: Node.js 22 이상, JDK 21, Android SDK (platform 36, build-tools 35)
- 데스크톱(Python): Python 3.10 이상, 게임 폴더의 `desktop/requirements.txt`
- 게임별 빌드·실행 방법은 각 게임 폴더의 README를 보세요.

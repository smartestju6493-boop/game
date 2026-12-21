# 내 손안 친구 (pocket-friend)

알에서 깨어난 몬스터를 먹이고, 놀아주고, 씻기고, 재우며 키우는 다마고치식 육성 게임입니다. 세 갈래 진화 루트 중 하나를 골라 유년기부터 노년기까지 키우고, 수명이 다하거나 건강을 잃으면 유령이 됩니다. PySide6 데스크톱 앱이고 한국어·영어·일본어를 지원합니다.

![세 루트의 성인기·노년기 몬스터와 유령](screenshots/routes.png)

## 게임 방식

- 5초마다 시간이 흐르고, 30초가 나이 1살입니다.
- 깨어 있는 동안 5초마다 배고픔 −2, 행복도 −1.5, 에너지 −1이 됩니다.
- 재우면 5초마다 에너지 +8, 배고픔 −1이 되고, 에너지가 다 차면 스스로 깹니다.
- 5초마다 8% 확률로 똥을 쌉니다. 더러우면 병에 걸릴 확률이 10%, 배고픔이 10 이하면 8% 더해집니다.
- **건강이 깎이는 경우**: 배고픔 0이면 −6, 더러우면 −3, 아프면 −4(행복도도 −2). 건강이 0이 되면 유령이 됩니다.
- **나이에 따라 진화합니다**: 알 → 30초에 유년기 → 90초에 청소년기 → 210초에 성인기 → 450초에 노년기 → 800초에 수명이 다해 유령.
- 코인 50개로 시작하고, 놀아주기 미니게임으로 법니다.

## 행동과 상점

| 버튼 | 효과 | 가격 |
|---|---|---|
| 먹이주기 → 초밥 | 배고픔 +40, 행복도 +5 | 15코인 |
| 먹이주기 → 쿠키 | 배고픔 +10, 행복도 +25 | 5코인 |
| 놀아주기 | 움직이는 커서를 가운데 칸에서 멈추는 타이밍 게임. 에너지 15 이상 필요, 한 판에 에너지 −15. 성공 시 15코인과 행복도 +20, 실패 시 행복도 +5 | — |
| 청소하기 | 똥 치우기, 행복도 +10 | — |
| 재우기 / 깨우기 | 잠든 동안 에너지 회복 | — |
| 상점 → 장난감 공 | 행복도 +30, 에너지 −10 | 10코인 |
| 상점 → 종합 감기약 | 건강 +50, 병 치료 | 20코인 |
| 상점 → 생명의 물약 | 유령을 유년기로 부활 | 40코인 |

![먹이 선택 창과 설정 화면](screenshots/feed-and-settings.png)

## 진화 루트

설정(⚙)에서 루트와 언어를 바꿀 수 있습니다. 루트를 바꿔도 단계와 나이는 그대로입니다.

| 루트 | 유년기 | 청소년기 | 성인기 | 노년기 | 유령 |
|---|---|---|---|---|---|
| 불꽃 | <img src="desktop/assets/flame_baby.png" width="96" alt="불씨몬"><br>불씨몬 | <img src="desktop/assets/flame_teen.png" width="96" alt="볼블몬"><br>볼블몬 | <img src="desktop/assets/flame_adult.png" width="96" alt="레볼몬"><br>레볼몬 | <img src="desktop/assets/flame_elder.png" width="96" alt="그랜드파레몬"><br>그랜드파레몬 | <img src="desktop/assets/flame_ghost.png" width="96" alt="파레몬의 혼"><br>파레몬의 혼 |
| 야수 | <img src="desktop/assets/beast_baby.png" width="96" alt="가몬"><br>가몬 | <img src="desktop/assets/beast_teen.png" width="96" alt="바우몬"><br>바우몬 | <img src="desktop/assets/beast_adult.png" width="96" alt="쿠렉몬"><br>쿠렉몬 | <img src="desktop/assets/beast_elder.png" width="96" alt="그랜드렉우몬"><br>그랜드렉우몬 | <img src="desktop/assets/beast_ghost.png" width="96" alt="렉우몬의 혼"><br>렉우몬의 혼 |
| 꽃 | <img src="desktop/assets/bloom_baby.png" width="96" alt="라몬"><br>라몬 | <img src="desktop/assets/bloom_teen.png" width="96" alt="피나몬"><br>피나몬 | <img src="desktop/assets/bloom_adult.png" width="96" alt="즈리라몬"><br>즈리라몬 | <img src="desktop/assets/bloom_elder.png" width="96" alt="그랜드즈나몬"><br>그랜드즈나몬 | <img src="desktop/assets/bloom_ghost.png" width="96" alt="즈나몬의 혼"><br>즈나몬의 혼 |

이름은 `desktop/localization.py`에 3개 언어로 들어 있습니다. 알은 그림 파일 없이 코드로 그립니다.

## 몬스터 그림

그림은 모두 `tools/monster-forge`의 절차적 픽셀 몬스터 생성기로 찍어냈습니다. 외부 이미지는 쓰지 않습니다.

- **골라서 바꾸기**: `tools/monster-forge/index.html`을 브라우저로 엽니다.
  1. 속성, 색 수, 크기를 고르고 몬스터를 뽑습니다. 색 수는 제한 없음부터 1비트 흑백 LCD까지 고를 수 있습니다.
  2. 세 라인을 슬롯에 넣고 **ZIP으로 찍어내기**를 누릅니다.
  3. ZIP을 `desktop/` 폴더에 풀면 `assets/` 그림이 바뀝니다. 슬롯 이름은 루트 이름(`flame`, `beast`, `bloom`)과 같아야 합니다.
- **지금 그림을 다시 만들기** (Node.js 18 이상):

  ```bash
  cd games/pocket-friend
  node tools/monster-forge/make_pack.js desktop/assets --scale 3 flame:1485:flame beast:1207:beast bloom:1330:bloom
  ```

  `이름:시드:속성`이 같으면 언제나 같은 그림이 나옵니다. 함께 생기는 `monster_pack.json`의 이름은 생성기가 지어준 후보일 뿐이고, 게임은 `localization.py`의 이름을 씁니다.

![몬스터 찍어내기 화면](screenshots/monster-forge.png)

## 실행

Python 3.10 이상이 필요합니다.

```bash
cd games/pocket-friend/desktop
pip install -r requirements.txt
python main.py
```

Windows에서는 `Run_PocketFriend.vbs`를 더블클릭하면 콘솔 창 없이 실행됩니다.

- 진행 상황은 `desktop/tamagotchi_state.json`에 저장되며, 저장소에는 올라가지 않습니다(`.gitignore`).
- 예전 버전의 저장 파일도 루트 이름만 새 이름으로 바뀌어 그대로 이어집니다.

## 폴더

| 경로 | 내용 |
|---|---|
| `desktop/main.py` | 실행 진입점. 5초마다 게임 시간을 진행 |
| `desktop/game.py` | 상태, 능력치 변화, 진화, 행동, 저장 |
| `desktop/ui.py` | 폰 모양 화면, 몬스터 그리기와 애니메이션, 먹이·상점·설정 창 |
| `desktop/minigame.py` | 놀아주기 타이밍 미니게임 |
| `desktop/localization.py` | 한국어·영어·일본어 문구와 몬스터 이름 |
| `desktop/assets/` | 루트별 몬스터 그림 (`루트_단계.png`, 96×96) |
| `desktop/Run_PocketFriend.vbs` | Windows에서 콘솔 없이 실행 |
| `tools/monster-forge/` | 몬스터 그림 생성기: 브라우저용 `index.html` + `gen.js`, 명령줄용 `make_pack.js` |
| `screenshots/` | README 그림 |

## 정보

- Python 3.10+ · PySide6 6.5+
- 몬스터 생성기는 `games/desktop-monster`의 `sprites.py`를 브라우저용 JavaScript로 옮긴 것입니다.

## 버전 기록

| 버전 | 내용 |
|---|---|
| 1.0 | 첫 공개: 세 갈래 진화 루트, 타이밍 미니게임, 상점, 한국어·영어·일본어, 직접 생성한 몬스터 그림 |

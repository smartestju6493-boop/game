"""랜덤 몬스터 견본 이미지를 만든다 (화면 없이 실행 가능).

    python tests/render_preview.py [시드1 시드2 ...]

결과: ../screenshots/monsters.png
행 = 속성(화염/기계/야수/꽃/현자/그림자), 열 = 알 → 유년기 → 성장기 → 성숙기 → 완전체 → 궁극체
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter  # noqa: E402

import sprites  # noqa: E402
from creature import ELEMENTS  # noqa: E402

SC = 3
STAGES = ["baby", "child", "adult", "perfect", "ultimate"]


def main(seeds):
    app = QGuiApplication([])
    cols = len(STAGES) * len(seeds) + 1
    cell = 32 * SC + 6
    out = QImage(cols * cell, len(ELEMENTS) * cell, QImage.Format.Format_ARGB32)
    out.fill(QColor(58, 110, 165))
    p = QPainter(out)
    for r, el in enumerate(ELEMENTS):
        egg = sprites.egg_set(el, r, 0.8)["idle"][0]
        p.drawImage(3, r * cell + 3, egg.scaled(32 * SC, 32 * SC))
        c = 1
        for st in STAGES:
            for sd in seeds:
                prev = ELEMENTS[(r + sd) % 6]
                img = sprites.still_image({"seed": sd * 1000 + r * 37 + c, "stage": st, "element": el,
                                           "secondary": prev})
                p.drawImage(c * cell + 3, r * cell + 3, img.scaled(32 * SC, 32 * SC))
                c += 1
    p.end()
    path = os.path.join(HERE, "..", "..", "screenshots", "monsters.png")
    out.save(os.path.normpath(path))
    print("saved", os.path.normpath(path))
    app.quit()


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]] or [1, 2])

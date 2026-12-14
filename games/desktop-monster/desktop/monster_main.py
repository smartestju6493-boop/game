"""
바탕화면 몬스터 - 실행 파일

python monster_main.py            (콘솔 창이 같이 뜸)
pythonw monster_main.py           (조용히 실행, Run_DesktopMonster.vbs가 이걸 쓴다)

환경변수 DESKTOP_MONSTER_RECYCLE_ROOT=<폴더> 를 주면 실제 휴지통 대신 그 폴더를 휴지통처럼 감시한다 (테스트용).
"""
import os
import queue
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from PySide6.QtCore import QLockFile
from PySide6.QtWidgets import QApplication

from creature import Creature
from pet_window import PetWindow, log
from sensors import SensorThread


def main():
    sys.excepthook = lambda *exc: log("".join(traceback.format_exception(*exc)))
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    lock = QLockFile(os.path.join(tempfile.gettempdir(), "desktop_monster.lock"))
    if not lock.tryLock(100):
        return 0  # 이미 실행 중

    creature = Creature(os.path.join(HERE, "monster_state.json"))
    q = queue.Queue()
    root = os.environ.get("DESKTOP_MONSTER_RECYCLE_ROOT")
    sensor = SensorThread(q, [root] if root else None)
    sensor.start()

    pet = PetWindow(creature, q, on_quit=sensor.stop)
    pet.show()
    rc = app.exec()
    sensor.stop()
    creature.save()
    lock.unlock()
    return rc


if __name__ == "__main__":
    sys.exit(main())

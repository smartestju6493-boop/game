"""사용 패턴별로 며칠 동안 어떻게 진화하는지 시뮬레이션 (밸런스 조정용).

    python tests/simulate_growth.py

하루 8시간 사용, 2초 간격으로 CPU 샘플과 파일 삭제를 흉내 낸다.
출력: (사용 시간[h], 단계, 속성, 이름)
"""
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from creature import Creature  # noqa: E402

PROFILES = {
    "게이머": dict(cpu=lambda r: r.uniform(0.5, 0.9), ram=0.6, del_rate=0.0005, cats={"video": 1, "junk": 2}),
    "개발자": dict(cpu=lambda r: r.uniform(0.05, 0.3), ram=0.8, del_rate=0.002, cats={"code": 5, "junk": 1, "doc": 1}),
    "디자이너": dict(cpu=lambda r: r.uniform(0.1, 0.4), ram=0.6, del_rate=0.002, cats={"image": 6, "doc": 1}),
    "가끔 켜는 사람": dict(cpu=lambda r: 0.05, ram=0.4, del_rate=0.0001, cats={"other": 1}),
}


def simulate(profile, days=10, seed=0):
    rng = random.Random(seed)
    c = Creature(os.path.join(tempfile.mkdtemp(), "state.json"))
    log = []
    for step in range(int(days * 8 * 3600 / 2)):
        c.absorb_stats(profile["cpu"](rng), profile["ram"], 10, 2)
        if rng.random() < profile["del_rate"]:
            cat = rng.choices(list(profile["cats"]), weights=list(profile["cats"].values()))[0]
            items = [{"category": cat, "size": int(rng.expovariate(1 / 3e6)), "count": 1}
                     for _ in range(rng.randint(1, 6))]
            c.feed(cat, items)
        while c.ready_to_evolve():
            c.evolve(rng)
            log.append((round(step * 2 / 3600, 1), c.stage_ko, c.element, c.name))
    return log


if __name__ == "__main__":
    for name, p in PROFILES.items():
        for s in range(2):
            print(f"{name} #{s}:", simulate(p, seed=s))

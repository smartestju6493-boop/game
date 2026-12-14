"""휴지통 $I 파일 파싱과 감시 로직 테스트 (Windows가 아니어도 돌아갑니다).

    python tests/test_sensors.py      또는      python -m pytest tests
"""
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sensors  # noqa: E402


def make_i(folder, suffix, original, size, version=2):
    """Windows가 휴지통에 만드는 $I 메타데이터 파일을 흉내 낸다."""
    data = version.to_bytes(8, "little") + size.to_bytes(8, "little") + (133000000000000000).to_bytes(8, "little")
    enc = original.encode("utf-16-le")
    if version == 2:
        data += (len(original) + 1).to_bytes(4, "little") + enc + b"\x00\x00"
    else:
        data += (enc + b"\x00" * 520)[:520]
    with open(os.path.join(folder, "$I" + suffix), "wb") as f:
        f.write(data)


def test_parse_v1_v2():
    root = tempfile.mkdtemp()
    try:
        make_i(root, "AAA.png", r"C:\Users\me\Pictures\cat.png", 2_500_000, version=2)
        make_i(root, "BBB.pdf", r"C:\Users\me\문서\보고서.pdf", 12_000_000, version=1)
        assert sensors.parse_i_file(os.path.join(root, "$IAAA.png")) == (r"C:\Users\me\Pictures\cat.png", 2_500_000)
        assert sensors.parse_i_file(os.path.join(root, "$IBBB.pdf")) == (r"C:\Users\me\문서\보고서.pdf", 12_000_000)
    finally:
        shutil.rmtree(root)


def test_watcher_baseline_and_new_items():
    root = tempfile.mkdtemp()
    try:
        make_i(root, "OLD.png", r"C:\Users\me\Pictures\old.png", 1000)
        w = sensors.RecycleBinWatcher([root])
        base = w.baseline()
        assert [i["category"] for i in base] == ["image"]

        make_i(root, "NEW1.py", r"C:\code\old_script.py", 4000)
        make_i(root, "NEW2.pdf", r"C:\Users\me\보고서_최종.pdf", 12_000_000, version=1)
        # 폴더째 버린 경우: $R 폴더 안의 파일 종류를 센다
        os.makedirs(os.path.join(root, "$RDIR"))
        for i in range(30):
            with open(os.path.join(root, "$RDIR", f"track{i}.mp3"), "wb") as f:
                f.write(b"x" * 1000)
        make_i(root, "DIR", r"C:\Users\me\Music\앨범", 0)

        assert w.poll() == []  # 처음 보인 항목은 한 박자 늦게 읽는다
        items = w.poll()
        cats = sorted(i["category"] for i in items)
        assert cats == ["audio", "code", "doc"], cats
        album = next(i for i in items if i["category"] == "audio")
        assert album["is_folder"] and album["count"] == 30 and album["name"] == "앨범"
        assert w.poll() == []
    finally:
        shutil.rmtree(root)


def test_classify_and_points():
    assert sensors.classify("a.PNG") == "image"
    assert sensors.classify("setup.exe") == "junk"
    assert sensors.classify("noext") == "other"
    small = sensors.item_points({"size": 10_000})
    big = sensors.item_points({"size": 500 * 1024 * 1024})
    assert 4 <= small < big < 40
    many = [{"size": 1_000_000}] * 50
    assert sensors.group_points(many) < 50 * sensors.item_points(many[0]) / 3  # 수확 체감


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)

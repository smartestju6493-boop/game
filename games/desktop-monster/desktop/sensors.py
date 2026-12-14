"""
sensors.py - 컴퓨터에서 '먹이'를 감지하는 모듈

1) 휴지통 감시: Windows의 C:\\$Recycle.Bin\\<내 SID>\\ 폴더에 새로 생기는 $I 메타데이터
   파일을 읽어서 "방금 버린 파일"의 원래 이름, 크기, 종류를 알아낸다.
   (파일은 읽기만 한다. 휴지통을 비우거나 지우지 않는다.)
2) 시스템 상태: CPU 사용률, 메모리 사용률, 사용자 유휴 시간(마우스/키보드 입력 없던 시간).

GUI 스레드를 막지 않도록 SensorThread가 백그라운드에서 돌고, 결과를 queue에 넣는다.
"""
import math
import ntpath
import os
import subprocess
import sys
import threading
import time

IS_WIN = sys.platform == "win32"

# ---------------------------------------------------------------------------
# 파일 분류
# ---------------------------------------------------------------------------
CATEGORY_EXT = {
    "image": "png jpg jpeg gif webp bmp tif tiff psd ai svg heic raw cr2 nef ico clip kra xcf",
    "video": "mp4 mkv avi mov wmv flv webm m4v ts mpg mpeg",
    "audio": "mp3 wav flac aac ogg m4a wma mid midi opus",
    "code": ("py pyc ipynb js mjs ts tsx jsx java class c cpp cc h hpp cs go rs rb php html htm css scss "
             "json xml yaml yml toml ini cfg conf sql sh bat cmd ps1 lua kt swift dart vue r m db sqlite"),
    "doc": "pdf doc docx hwp hwpx xls xlsx csv ppt pptx txt md rtf odt ods odp epub key pages",
    "junk": ("zip rar 7z tar gz bz2 xz exe msi dll sys iso img tmp temp log bak old cache dmp crdownload "
             "part apk dmg bin dat lnk torrent"),
}
EXT_TO_CATEGORY = {}
for _cat, _exts in CATEGORY_EXT.items():
    for _e in _exts.split():
        EXT_TO_CATEGORY["." + _e] = _cat

# 파일 종류 -> 몬스터 속성
CATEGORY_ELEMENT = {
    "image": "bloom",
    "video": "beast",
    "audio": "beast",
    "code": "machine",
    "doc": "sage",
    "junk": "shadow",
    "other": "shadow",
    "folder": "shadow",
}

CATEGORY_LABEL = {
    "image": "이미지",
    "video": "영상",
    "audio": "음악",
    "code": "코드·데이터",
    "doc": "문서",
    "junk": "잡동사니",
    "other": "정체불명",
}


def classify(filename):
    ext = os.path.splitext(filename)[1].lower()
    return EXT_TO_CATEGORY.get(ext, "other")


def item_points(item):
    """버린 항목 하나가 주는 경험치. 크기와 파일 개수에 로그로 비례."""
    mb = max(0, item.get("size", 0)) / (1024 * 1024)
    n = max(1, item.get("count", 1))
    return 4.0 + 3.0 * math.log2(1.0 + mb) + 2.0 * math.log2(n)


def group_points(items):
    """한 번에 많이 버리면 수확 체감: 큰 것부터 1, 1/√2, 1/√3 ... 가중치."""
    pts = sorted((item_points(i) for i in items), reverse=True)
    return sum(p / math.sqrt(k + 1) for k, p in enumerate(pts))


# ---------------------------------------------------------------------------
# 휴지통 ($I 파일) 파싱
# ---------------------------------------------------------------------------
def parse_i_file(path):
    """
    $I 파일 형식
      v1 (Vista/7):  [8B version=1][8B size][8B FILETIME][520B UTF-16 경로]
      v2 (Win10+):   [8B version=2][8B size][8B FILETIME][4B 글자수][UTF-16 경로]
    반환: (원래경로, 크기) 또는 None
    """
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return None
    if len(data) < 24:
        return None
    version = int.from_bytes(data[0:8], "little")
    size = int.from_bytes(data[8:16], "little")
    try:
        if version == 2 and len(data) >= 28:
            n = int.from_bytes(data[24:28], "little")
            name = data[28:28 + n * 2].decode("utf-16-le", errors="ignore")
        elif version == 1:
            name = data[24:24 + 520].decode("utf-16-le", errors="ignore")
        else:
            return None
    except Exception:
        return None
    name = name.split("\x00")[0]
    return name, size


def _scan_folder(path, limit=3000):
    """휴지통에 들어간 폴더 안의 파일 종류를 센다 (최대 limit개)."""
    breakdown = {}
    total = 0
    count = 0
    for dirpath, _dirs, files in os.walk(path):
        for fn in files:
            cat = classify(fn)
            breakdown[cat] = breakdown.get(cat, 0) + 1
            try:
                total += os.path.getsize(os.path.join(dirpath, fn))
            except OSError:
                pass
            count += 1
            if count >= limit:
                return breakdown, total, count
    return breakdown, total, count


def _current_sid():
    try:
        out = subprocess.run(
            ["whoami", "/user", "/fo", "csv", "/nh"],
            capture_output=True, timeout=5,
            creationflags=0x08000000,  # CREATE_NO_WINDOW: 콘솔창 깜빡임 방지
        )
        text = out.stdout.decode("ascii", errors="ignore")
        sid = text.strip().split(",")[-1].strip().strip('"')
        if sid.startswith("S-1-"):
            return sid
    except Exception:
        pass
    return None


def _fixed_drives():
    import ctypes
    drives = []
    mask = ctypes.windll.kernel32.GetLogicalDrives()
    for i in range(26):
        if mask & (1 << i):
            letter = chr(ord("A") + i)
            if ctypes.windll.kernel32.GetDriveTypeW(f"{letter}:\\") == 3:  # DRIVE_FIXED
                drives.append(letter)
    return drives


class RecycleBinWatcher:
    def __init__(self, roots=None):
        self._fixed_roots = roots
        self._roots = []
        self._roots_checked = 0.0
        self._sid = None
        self.seen = set()
        self.pending = set()
        self.just_emptied = False

    def roots(self):
        if self._fixed_roots is not None:
            return self._fixed_roots
        if time.time() - self._roots_checked < 60 and self._roots:
            return self._roots
        self._roots_checked = time.time()
        roots = []
        if IS_WIN:
            if self._sid is None:
                self._sid = _current_sid() or ""
            for d in _fixed_drives():
                base = f"{d}:\\$Recycle.Bin"
                if self._sid:
                    p = os.path.join(base, self._sid)
                    if os.path.isdir(p):
                        roots.append(p)
                else:  # SID를 못 얻었으면 접근 가능한 하위 폴더를 전부 시도
                    try:
                        for e in os.scandir(base):
                            if e.is_dir():
                                try:
                                    os.listdir(e.path)
                                    roots.append(e.path)
                                except OSError:
                                    pass
                    except OSError:
                        pass
        self._roots = roots
        return roots

    def _list_i_files(self):
        found = set()
        for root in self.roots():
            try:
                for e in os.scandir(root):
                    if e.name.upper().startswith("$I"):
                        found.add(e.path)
            except OSError:
                continue
        return found

    def _describe(self, i_path, scan_limit=3000):
        parsed = parse_i_file(i_path)
        if not parsed:
            return None
        original, size = parsed
        name = ntpath.basename(original.rstrip("\\/")) or original
        folder, base = os.path.split(i_path)
        r_path = os.path.join(folder, "$R" + base[2:])
        item = {"id": base, "name": name, "size": size, "count": 1, "category": classify(name)}
        if os.path.isdir(r_path):
            breakdown, total, count = _scan_folder(r_path, scan_limit)
            item["count"] = max(1, count)
            item["size"] = size or total
            item["breakdown"] = breakdown
            item["is_folder"] = True
            item["category"] = max(breakdown, key=breakdown.get) if breakdown else "other"
        return item

    def baseline(self):
        """처음 실행할 때 이미 휴지통에 있던 항목들 (먹이로 치지 않고 '태교'로만 쓴다)."""
        current = self._list_i_files()
        self.seen = set(current)
        items = []
        for p in list(current)[:500]:
            d = self._describe(p, scan_limit=200)
            if d:
                items.append(d)
        return items

    def poll(self):
        """새로 버려진 항목 목록. $I가 생긴 직후엔 $R 이동이 덜 끝났을 수 있어 한 박자 늦게 읽는다."""
        current = self._list_i_files()
        self.just_emptied = len(self.seen) >= 3 and not current
        ready = [p for p in self.pending if p in current]
        self.pending = {p for p in current if p not in self.seen and p not in self.pending}
        self.seen = current
        items = []
        for p in ready:
            d = self._describe(p)
            if d:
                items.append(d)
        return items


# ---------------------------------------------------------------------------
# CPU / RAM / 유휴 시간
# ---------------------------------------------------------------------------
class SystemStats:
    def __init__(self):
        self._prev = None
        if IS_WIN:
            import ctypes
            from ctypes import wintypes

            class FILETIME(ctypes.Structure):
                _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.DWORD)]

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            class LASTINPUTINFO(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]

            class MONITORINFO(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                            ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

            # 64비트에서 핸들이 잘리지 않도록 타입을 명시한다
            u = ctypes.WinDLL("user32", use_last_error=True)
            u.GetForegroundWindow.restype = wintypes.HWND
            u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
            u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
            u.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
            u.MonitorFromWindow.restype = wintypes.HMONITOR
            u.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MONITORINFO)]

            self._ct = ctypes
            self._wt = wintypes
            self._u = u
            self._FILETIME = FILETIME
            self._MEM = MEMORYSTATUSEX
            self._LII = LASTINPUTINFO
            self._MONINFO = MONITORINFO

    # --- CPU ---
    def _cpu_times(self):
        if IS_WIN:
            ct = self._ct
            idle, kern, user = self._FILETIME(), self._FILETIME(), self._FILETIME()
            ct.windll.kernel32.GetSystemTimes(ct.byref(idle), ct.byref(kern), ct.byref(user))
            f = lambda t: (t.hi << 32) | t.lo
            # kernel 시간에는 idle 시간이 포함되어 있다
            return f(idle), f(kern) + f(user)
        try:
            with open("/proc/stat") as fh:
                vals = [int(v) for v in fh.readline().split()[1:]]
            idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
            return idle, sum(vals)
        except Exception:
            return None

    def cpu(self):
        t = self._cpu_times()
        if t is None:
            return 0.0
        prev, self._prev = self._prev, t
        if prev is None:
            return 0.0
        d_idle, d_total = t[0] - prev[0], t[1] - prev[1]
        if d_total <= 0:
            return 0.0
        return max(0.0, min(1.0, 1.0 - d_idle / d_total))

    def ram(self):
        if IS_WIN:
            m = self._MEM()
            m.dwLength = self._ct.sizeof(m)
            self._ct.windll.kernel32.GlobalMemoryStatusEx(self._ct.byref(m))
            return m.dwMemoryLoad / 100.0
        try:
            info = {}
            with open("/proc/meminfo") as fh:
                for line in fh:
                    k, v = line.split(":")
                    info[k] = int(v.split()[0])
            return 1.0 - info["MemAvailable"] / info["MemTotal"]
        except Exception:
            return 0.0

    def fullscreen_app(self):
        """맨 앞 창이 모니터 전체를 덮고 있으면(게임, 전체화면 영상) True."""
        if not IS_WIN:
            return False
        ct, u = self._ct, self._u
        hwnd = u.GetForegroundWindow()
        if not hwnd:
            return False
        buf = ct.create_unicode_buffer(64)
        u.GetClassNameW(hwnd, buf, 64)
        if buf.value in ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
            return False
        rect = self._wt.RECT()
        if not u.GetWindowRect(hwnd, ct.byref(rect)):
            return False
        mon = u.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
        mi = self._MONINFO()
        mi.cbSize = ct.sizeof(mi)
        if not mon or not u.GetMonitorInfoW(mon, ct.byref(mi)):
            return False
        m = mi.rcMonitor
        return rect.left <= m.left and rect.top <= m.top and rect.right >= m.right and rect.bottom >= m.bottom

    def idle_seconds(self):
        if IS_WIN:
            lii = self._LII()
            lii.cbSize = self._ct.sizeof(lii)
            if not self._ct.windll.user32.GetLastInputInfo(self._ct.byref(lii)):
                return 0.0
            now = self._ct.windll.kernel32.GetTickCount()
            return ((now - lii.dwTime) & 0xFFFFFFFF) / 1000.0
        return 0.0


# ---------------------------------------------------------------------------
# 백그라운드 스레드
# ---------------------------------------------------------------------------
class SensorThread(threading.Thread):
    """
    queue에 넣는 메시지
      ("stats",    {"cpu", "ram", "idle", "dt"})
      ("baseline", [item, ...])     # 첫 실행 시 이미 휴지통에 있던 것
      ("food",     [item, ...])     # 새로 버려진 것
      ("emptied",  None)            # 휴지통을 비웠다
      ("error",    "메시지")
    """

    def __init__(self, out_queue, recycle_roots=None, stats_interval=2.0, recycle_interval=3.0):
        super().__init__(daemon=True)
        self.q = out_queue
        self.stats = SystemStats()
        self.watcher = RecycleBinWatcher(recycle_roots)
        self.stats_interval = stats_interval
        self.recycle_interval = recycle_interval
        self._stop = threading.Event()
        self._errors = set()

    def stop(self):
        self._stop.set()

    def _err(self, where, e):
        key = (where, type(e).__name__)
        if key not in self._errors:
            self._errors.add(key)
            self.q.put(("error", f"{where}: {type(e).__name__}: {e}"))

    def run(self):
        try:
            self.q.put(("baseline", self.watcher.baseline()))
        except Exception as e:
            self._err("recycle-baseline", e)
        self.stats.cpu()  # 첫 샘플은 기준점
        last_stats = last_bin = time.time()
        while not self._stop.wait(0.5):
            now = time.time()
            if now - last_stats >= self.stats_interval:
                dt, last_stats = now - last_stats, now
                try:
                    self.q.put(("stats", {
                        "cpu": self.stats.cpu(),
                        "ram": self.stats.ram(),
                        "idle": self.stats.idle_seconds(),
                        "fullscreen": self.stats.fullscreen_app(),
                        "dt": dt,
                    }))
                except Exception as e:
                    self._err("stats", e)
            if now - last_bin >= self.recycle_interval:
                last_bin = now
                try:
                    items = self.watcher.poll()
                    if items:
                        self.q.put(("food", items))
                    if self.watcher.just_emptied:
                        self.q.put(("emptied", None))
                except Exception as e:
                    self._err("recycle", e)

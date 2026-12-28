import time
import psutil
from typing import Dict, Any, List
from processes.classifier import classify_process, is_protected_process, stem

class SystemMonitor:
    def __init__(self):
        self.ncpu = psutil.cpu_count() or 1
        self._users: Dict[Tuple[int, float], str] = {}
        self._first = True
        psutil.cpu_percent(None)
        for p in psutil.process_iter():
            try:
                p.cpu_percent(None)
            except psutil.Error:
                pass

    def sample(self) -> Dict[str, Any]:
        if self._first:
            time.sleep(0.2)
            self._first = False

        vm = psutil.virtual_memory()
        sw = psutil.swap_memory()

        try:
            dio = psutil.disk_io_counters()
        except Exception:
            dio = None

        try:
            nio = psutil.net_io_counters()
        except Exception:
            nio = None

        procs = []
        live = set()

        attrs = ["pid", "ppid", "name", "memory_info", "cpu_percent", "num_threads", "status", "create_time", "io_counters", "exe"]

        for p in psutil.process_iter(attrs, ad_value=None):
            try:
                i = p.info
                mi = i.get("memory_info")
                name = i.get("name") or f"PID {i['pid']}"
                ram = (mi.rss if mi else 0) / (1024 * 1024)
                pid = i["pid"]
                create_time = i.get("create_time") or 0
                key = (pid, create_time)
                live.add(key)

                if key not in self._users:
                    try:
                        self._users[key] = (p.username() or "").split("\\")[-1]
                    except (psutil.Error, Exception):
                        self._users[key] = "-"

                exe_path = ""
                try:
                    exe_path = p.exe() or ""
                except (psutil.Error, Exception):
                    pass

                io = i.get("io_counters")
                cat, safety, rec = classify_process(name, ram, exe_path)

                procs.append({
                    "pid": pid,
                    "ppid": i.get("ppid") or 0,
                    "name": name,
                    "ram_mb": ram,
                    "vms_mb": (mi.vms if mi else 0) / (1024 * 1024),
                    "cpu_pct": min((i.get("cpu_percent") or 0.0) / self.ncpu, 100.0),
                    "threads": i.get("num_threads") or 0,
                    "user": self._users.get(key, "-"),
                    "status": i.get("status") or "?",
                    "create_time": create_time,
                    "io_read_mb": (io.read_bytes if io else 0) / (1024 * 1024),
                    "io_write_mb": (io.write_bytes if io else 0) / (1024 * 1024),
                    "category": cat,
                    "safety": safety,
                    "recommendation": rec,
                    "exe_path": exe_path
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        # Clean stale users
        for k in list(self._users.keys()):
            if k not in live:
                del self._users[k]

        return {
            "t": time.time(),
            "cpu": psutil.cpu_percent(None),
            "ram": vm.percent,
            "ram_used": vm.used / (1024 * 1024),
            "ram_total": vm.total / (1024 * 1024),
            "ram_avail": vm.available / (1024 * 1024),
            "swap": sw.percent,
            "disk": (dio.read_bytes / (1024 * 1024), dio.write_bytes / (1024 * 1024)) if dio else (0, 0),
            "net": (nio.bytes_sent / (1024 * 1024), nio.bytes_recv / (1024 * 1024)) if nio else (0, 0),
            "procs": procs
        }

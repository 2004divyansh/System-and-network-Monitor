"""
monitor.py – System resource data collection using psutil
"""

import psutil
import platform
import socket
from datetime import datetime


class SystemMonitor:
    def __init__(self):
        self._prev_net = psutil.net_io_counters()
        self._prev_time = datetime.now()

    # ─────────────────────────────────────────
    # Live snapshot
    # ─────────────────────────────────────────
    def collect(self) -> dict:
        now = datetime.now()

        # CPU
        cpu_pct       = psutil.cpu_percent(interval=0.5)
        cpu_cores     = psutil.cpu_count(logical=True)
        freq          = psutil.cpu_freq()
        cpu_freq_mhz  = freq.current if freq else 0.0

        # RAM
        ram           = psutil.virtual_memory()
        ram_pct       = ram.percent
        ram_total_gb  = ram.total  / (1024**3)
        ram_used_gb   = ram.used   / (1024**3)
        ram_free_gb   = ram.available / (1024**3)

        # Disk  (primary partition)
        disk          = psutil.disk_usage("/")
        disk_pct      = disk.percent
        disk_total_gb = disk.total / (1024**3)
        disk_used_gb  = disk.used  / (1024**3)
        disk_free_gb  = disk.free  / (1024**3)

        # Network (delta since last call)
        curr_net      = psutil.net_io_counters()
        elapsed       = max((now - self._prev_time).total_seconds(), 0.5)

        bytes_sent    = curr_net.bytes_sent    - self._prev_net.bytes_sent
        bytes_recv    = curr_net.bytes_recv    - self._prev_net.bytes_recv
        net_upload_mb  = (bytes_sent / elapsed) / (1024**2)
        net_download_mb= (bytes_recv / elapsed) / (1024**2)

        self._prev_net  = curr_net
        self._prev_time = now

        return {
            "timestamp":        now.strftime("%Y-%m-%d %H:%M:%S"),
            "hostname":         socket.gethostname(),
            "os":               platform.system() + " " + platform.release(),
            # CPU
            "cpu_pct":          round(cpu_pct, 2),
            "cpu_cores":        cpu_cores,
            "cpu_freq_mhz":     round(cpu_freq_mhz, 1),
            # RAM
            "ram_pct":          round(ram_pct, 2),
            "ram_total_gb":     round(ram_total_gb, 2),
            "ram_used_gb":      round(ram_used_gb, 2),
            "ram_free_gb":      round(ram_free_gb, 2),
            # Disk
            "disk_pct":         round(disk_pct, 2),
            "disk_total_gb":    round(disk_total_gb, 2),
            "disk_used_gb":     round(disk_used_gb, 2),
            "disk_free_gb":     round(disk_free_gb, 2),
            # Network
            "net_upload_mb":    round(net_upload_mb,   4),
            "net_download_mb":  round(net_download_mb, 4),
        }

    # ─────────────────────────────────────────
    # Top processes
    # ─────────────────────────────────────────
    def top_processes(self, n: int = 10) -> list[dict]:
        procs = []
        for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "status"]):
            try:
                info = p.info
                procs.append({
                    "PID":    info["pid"],
                    "Name":   info["name"],
                    "CPU %":  round(info["cpu_percent"] or 0, 2),
                    "RAM %":  round(info["memory_percent"] or 0, 2),
                    "Status": info["status"],
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return sorted(procs, key=lambda x: x["CPU %"], reverse=True)[:n]

    # ─────────────────────────────────────────
    # Static system info
    # ─────────────────────────────────────────
    def system_info(self) -> dict:
        uname = platform.uname()
        boot  = datetime.fromtimestamp(psutil.boot_time())
        return {
            "Hostname":        uname.node,
            "OS":              f"{uname.system} {uname.release}",
            "Architecture":    uname.machine,
            "Processor":       uname.processor or platform.processor(),
            "Python version":  platform.python_version(),
            "CPU physical cores": psutil.cpu_count(logical=False),
            "CPU logical cores":  psutil.cpu_count(logical=True),
            "Total RAM (GB)":  round(psutil.virtual_memory().total / 1024**3, 2),
            "Boot time":       boot.strftime("%Y-%m-%d %H:%M:%S"),
        }

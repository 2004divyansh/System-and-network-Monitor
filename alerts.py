"""
alerts.py – Threshold-based alert generation
"""

from datetime import datetime


class AlertManager:
    def __init__(self):
        self.thresholds = {
            "cpu":    80,
            "ram":    80,
            "disk":   85,
            "net_mb":  10,
        }
        # prevent alert spam: track last alert time per key
        self._last_alert: dict[str, datetime] = {}
        self._cooldown_seconds = 60   # one alert per metric per minute

    def set_thresholds(self, cpu, ram, disk, net_mb):
        self.thresholds.update({"cpu": cpu, "ram": ram, "disk": disk, "net_mb": net_mb})

    def _cooldown_ok(self, key: str) -> bool:
        last = self._last_alert.get(key)
        if last is None:
            return True
        return (datetime.now() - last).total_seconds() >= self._cooldown_seconds

    def check(self, data: dict) -> list[str]:
        messages = []
        checks = [
            ("cpu",  data["cpu_pct"],          self.thresholds["cpu"],    "CPU usage"),
            ("ram",  data["ram_pct"],           self.thresholds["ram"],    "RAM usage"),
            ("disk", data["disk_pct"],          self.thresholds["disk"],   "Disk usage"),
            ("net",  data["net_upload_mb"],     self.thresholds["net_mb"], "Network upload"),
        ]
        for key, val, thresh, label in checks:
            if val >= thresh:
                msg = f"{label} is HIGH: {val:.1f}% (threshold: {thresh}%)"
                if self._cooldown_ok(key):
                    messages.append(msg)
                    self._last_alert[key] = datetime.now()
                    # Log to DB lazily (avoid circular import; app.py logs it)
        return messages

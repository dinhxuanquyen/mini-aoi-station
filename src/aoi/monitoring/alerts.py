"""Cảnh báo khi tỷ lệ bảng có khung lỗi tăng bất thường, theo cách của biểu đồ kiểm soát (p-chart).

Mỗi giờ so với mức bình thường của các giờ trước đó:
    giới hạn = p + sigma * sqrt(p * (1 - p) / n)
p là tỷ lệ bình thường, n là số bảng trong giờ đang xét. Giờ có ít bảng thì giới hạn rộng ra,
vì 2 trên 4 bảng lỗi có thể chỉ là ngẫu nhiên, còn 50 trên 100 thì không.
"""

from dataclasses import dataclass
from math import sqrt


@dataclass(frozen=True)
class AlertConfig:
    baseline_hours: int = 24
    min_baseline_boards: int = 20
    min_boards: int = 5
    sigma: float = 3.0


@dataclass(frozen=True)
class HourCount:
    hour: str  # ví dụ 2027-01-04T06
    boards: int
    flagged: int  # số bảng có ít nhất một khung lỗi


@dataclass(frozen=True)
class HourCheck:
    hour: str
    boards: int
    flagged: int
    rate: float
    baseline: float | None  # None: chưa đủ dữ liệu để biết mức bình thường
    limit: float | None
    alert: bool


def check_hours(hours: list[HourCount], cfg: AlertConfig | None = None) -> list[HourCheck]:
    """Xét lần lượt từng giờ theo thứ tự thời gian. Giờ đã báo động không được tính vào mức bình thường."""
    cfg = cfg or AlertConfig()
    checks: list[HourCheck] = []
    normal: list[HourCount] = []
    for hour in sorted(hours, key=lambda h: h.hour):
        if hour.boards == 0:
            continue
        recent = normal[-cfg.baseline_hours :]
        seen = sum(h.boards for h in recent)
        rate = hour.flagged / hour.boards
        baseline = limit = None
        alert = False
        if seen and seen >= cfg.min_baseline_boards:
            baseline = sum(h.flagged for h in recent) / seen
            # Cộng 1 bảng lỗi và 1 bảng tốt, để khi chưa từng có lỗi thì giới hạn không bằng 0.
            p = (sum(h.flagged for h in recent) + 1) / (seen + 2)
            limit = min(1.0, p + cfg.sigma * sqrt(p * (1 - p) / hour.boards))
            alert = hour.boards >= cfg.min_boards and rate > limit
        checks.append(HourCheck(hour.hour, hour.boards, hour.flagged, rate, baseline, limit, alert))
        if not alert:
            normal.append(hour)
    return checks

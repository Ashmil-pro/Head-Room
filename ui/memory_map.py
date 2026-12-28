from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont

class MemoryMapWidget(QWidget):
    """
    Visual Memory Map bar showing proportional RAM usage blocks by application/process.
    Hovering or clicking highlights process details.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(64)
        self.blocks = [] # List of dicts: name, ram_mb, pct, color, pid
        self.hovered_index = -1
        self.setMouseTracking(True)

    def set_data(self, procs: list, total_ram_mb: float):
        # Aggregate by name or take top RAM consumers
        sorted_procs = sorted(procs, key=lambda x: -x.get("ram_mb", 0))

        blocks = []
        accumulated_pct = 0.0

        # Color palette generator
        colors = ["#89b4fa", "#a6e3a1", "#f9e2af", "#fab387", "#f38ba8", "#cba6f7", "#94e2d5"]

        other_ram = 0.0
        for i, p in enumerate(sorted_procs):
            ram = p.get("ram_mb", 0)
            pct = (ram / total_ram_mb) * 100 if total_ram_mb > 0 else 0
            if i < 6 and pct >= 1.0:
                blocks.append({
                    "name": p.get("name"),
                    "ram_mb": ram,
                    "pct": pct,
                    "color": colors[i % len(colors)],
                    "pid": p.get("pid")
                })
            else:
                other_ram += ram

        if other_ram > 0:
            other_pct = (other_ram / total_ram_mb) * 100 if total_ram_mb > 0 else 0
            blocks.append({
                "name": "Other Processes",
                "ram_mb": other_ram,
                "pct": other_pct,
                "color": "#6c7086",
                "pid": 0
            })

        self.blocks = blocks
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()

        # Draw background bar container
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#252537"))
        painter.drawRoundedRect(0, 12, w, h - 24, 6, 6)

        if not self.blocks:
            painter.setPen(QColor("#a6adc8"))
            painter.setFont(QFont("Segoe UI", 9))
            painter.drawText(QRectF(0, 0, w, h), Qt.AlignCenter, "Loading Memory Map...")
            return

        current_x = 0.0
        bar_w = w - 4
        bar_h = h - 28
        start_x = 2
        start_y = 14

        for i, b in enumerate(self.blocks):
            pct = max(b["pct"], 0.5) # Minimum width for visibility
            segment_w = (pct / 100.0) * bar_w

            rect = QRectF(start_x + current_x, start_y, segment_w, bar_h)
            color = QColor(b["color"])

            if i == self.hovered_index:
                color = color.lighter(115)

            painter.setBrush(QBrush(color))
            painter.drawRect(rect)

            current_x += segment_w
            if current_x >= bar_w:
                break

    def mouseMoveEvent(self, event):
        w = self.width() - 4
        x = event.pos().x() - 2
        if w <= 0:
            return

        current_x = 0.0
        found = -1
        for i, b in enumerate(self.blocks):
            pct = max(b["pct"], 0.5)
            segment_w = (pct / 100.0) * w
            if current_x <= x <= current_x + segment_w:
                found = i
                break
            current_x += segment_w

        if found != self.hovered_index:
            self.hovered_index = found
            self.update()

    def leaveEvent(self, event):
        self.hovered_index = -1
        self.update()

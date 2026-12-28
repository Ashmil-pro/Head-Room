import sys
import time
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QComboBox, QTreeWidget, QTreeWidgetItem,
    QSplitter, QStatusBar, QMessageBox, QMenu, QTabWidget, QFrame
)
from PySide6.QtCore import Qt, QTimer, Slot
from PySide6.QtGui import QColor, QFont, QKeySequence, QShortcut

from monitor.system_monitor import SystemMonitor
from processes.memory_booster import trim_working_sets
from processes.classifier import is_protected_process, stem
from database.history_db import HistoryDatabase
from ai.assistant import ClaudeAssistant
from ui.memory_map import MemoryMapWidget

# Color Scheme Definitions (Catppuccin Mocha / Clean Modern Dark)
C = {
    "sidebar": "#11111b", "bg": "#181825", "card": "#1e1e2e", "card2": "#252537",
    "border": "#313244", "hover": "#2a2a3d", "select": "#34364d",
    "fg": "#cdd6f4", "sub": "#a6adc8", "muted": "#6c7086",
    "blue": "#89b4fa", "green": "#a6e3a1", "yellow": "#f9e2af", "orange": "#fab387",
    "red": "#f38ba8", "mauve": "#cba6f7", "teal": "#94e2d5", "dark": "#11111b",
}

def fmt_mb(mb: float) -> str:
    return f"{mb / 1024:.1f} GB" if mb >= 1024 else f"{mb:,.0f} MB"

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Task Manager Pro — AI & Memory Map")
        self.resize(1400, 880)
        self.setMinimumSize(1150, 720)

        self.monitor = SystemMonitor()
        self.db = HistoryDatabase()
        self.ai = ClaudeAssistant()

        self.auto_refresh = True
        self.interval = 3000 # ms
        self.snapshot = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_metrics)

        self.setup_stylesheet()
        self.build_ui()

        self.timer.start(self.interval)
        self.refresh_metrics()

    def setup_stylesheet(self):
        self.setStyleSheet(f"""
            QMainWindow {{ background-color: {C['bg']}; }}
            QWidget {{ background-color: {C['bg']}; color: {C['fg']}; font-family: 'Segoe UI', sans-serif; font-size: 10pt; }}
            QFrame#card {{ background-color: {C['card']}; border: 1px solid {C['border']}; border-radius: 8px; }}
            QPushButton {{ background-color: {C['card2']}; color: {C['fg']}; border: 1px solid {C['border']}; border-radius: 6px; padding: 6px 14px; font-weight: 600; }}
            QPushButton:hover {{ background-color: {C['hover']}; border-color: {C['blue']}; }}
            QPushButton#primary {{ background-color: {C['blue']}; color: {C['dark']}; }}
            QPushButton#primary:hover {{ background-color: #a6c8ff; }}
            QPushButton#danger {{ background-color: #3b2029; color: {C['red']}; border: 1px solid #5c2b38; }}
            QPushButton#danger:hover {{ background-color: #4d2633; }}
            QLineEdit {{ background-color: {C['card2']}; color: {C['fg']}; border: 1px solid {C['border']}; border-radius: 6px; padding: 6px; }}
            QComboBox {{ background-color: {C['card2']}; color: {C['fg']}; border: 1px solid {C['border']}; border-radius: 6px; padding: 6px; }}
            QTreeWidget {{ background-color: {C['card']}; alternate-background-color: {C['card2']}; border: 1px solid {C['border']}; border-radius: 8px; outline: none; }}
            QHeaderView::section {{ background-color: {C['card2']}; color: {C['sub']}; padding: 8px; border: none; font-weight: bold; font-size: 9pt; }}
            QStatusBar {{ background-color: {C['sidebar']}; color: {C['sub']}; }}
        """)

    def build_ui(self):
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Left Sidebar Navigation
        sidebar = QWidget()
        sidebar.setFixedWidth(220)
        sidebar.setStyleSheet(f"background-color: {C['sidebar']};")
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(16, 24, 16, 24)

        title_lbl = QLabel("Task Manager")
        title_lbl.setStyleSheet(f"font-size: 18pt; font-weight: bold; color: {C['fg']}; background: transparent;")
        sub_lbl = QLabel("Pro Optimizer")
        sub_lbl.setStyleSheet(f"font-size: 14pt; font-weight: bold; color: {C['blue']}; background: transparent; margin-bottom: 20px;")
        side_layout.addWidget(title_lbl)
        side_layout.addWidget(sub_lbl)

        self.nav_buttons = {}
        for key, name in [("dash", "Dashboard"), ("procs", "Processes"), ("ai", "AI Assistant"), ("hist", "History")]:
            btn = QPushButton(name)
            btn.setStyleSheet(f"text-align: left; background: transparent; border: none; color: {C['sub']}; font-size: 11pt; padding: 10px; border-radius: 6px;")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda checked=False, k=key: self.switch_page(k))
            side_layout.addWidget(btn)
            self.nav_buttons[key] = btn

        side_layout.addStretch()

        boost_btn = QPushButton("Smart RAM Boost")
        boost_btn.setObjectName("primary")
        boost_btn.clicked.connect(self.act_boost)
        side_layout.addWidget(boost_btn)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        # Main Stacked Area
        self.content_stack = QTabWidget()
        self.content_stack.setTabBarAutoHide(True)
        self.content_stack.setStyleSheet("QTabWidget::pane { border: 0; }")

        self.dash_page = self.build_dash_page()
        self.procs_page = self.build_procs_page()
        self.ai_page = self.build_ai_page()
        self.hist_page = self.build_hist_page()

        self.content_stack.addTab(self.dash_page, "dash")
        self.content_stack.addTab(self.procs_page, "procs")
        self.content_stack.addTab(self.ai_page, "ai")
        self.content_stack.addTab(self.hist_page, "hist")

        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.content_stack)

        self.switch_page("dash")

    def switch_page(self, key: str):
        mapping = {"dash": 0, "procs": 1, "ai": 2, "hist": 3}
        self.content_stack.setCurrentIndex(mapping.get(key, 0))
        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.setStyleSheet(f"text-align: left; background-color: {C['card']}; border: none; color: {C['fg']}; font-size: 11pt; font-weight: bold; padding: 10px; border-radius: 6px;")
            else:
                btn.setStyleSheet(f"text-align: left; background: transparent; border: none; color: {C['sub']}; font-size: 11pt; padding: 10px; border-radius: 6px;")

    def build_dash_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)

        header = QLabel("System Dashboard & Memory Map")
        header.setStyleSheet(f"font-size: 16pt; font-weight: bold; color: {C['fg']};")
        layout.addWidget(header)

        # Memory Map Section
        map_card = QFrame()
        map_card.setObjectName("card")
        map_layout = QVBoxLayout(map_card)
        map_layout.addWidget(QLabel("RAM Memory Map (Proportional Usage)"))
        self.memory_map = MemoryMapWidget()
        map_layout.addWidget(self.memory_map)
        layout.addWidget(map_card)

        layout.addStretch()
        return page

    def build_procs_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)

        header_layout = QHBoxLayout()
        header = QLabel("Active Processes")
        header.setStyleSheet(f"font-size: 16pt; font-weight: bold; color: {C['fg']};")
        header_layout.addWidget(header)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search name, PID or user...")
        self.search_input.setFixedWidth(300)
        self.search_input.textChanged.connect(self.filter_processes)
        header_layout.addWidget(self.search_input)
        layout.addLayout(header_layout)

        # Actions bar
        actions_layout = QHBoxLayout()
        end_btn = QPushButton("End Process")
        end_btn.setObjectName("danger")
        end_btn.clicked.connect(self.act_end_process)
        actions_layout.addWidget(end_btn)
        actions_layout.addStretch()
        layout.addLayout(actions_layout)

        # Process Table
        self.proc_tree = QTreeWidget()
        self.proc_tree.setHeaderLabels(["PID", "Process Name", "Memory", "CPU %", "Threads", "User", "Category", "Safety Advice"])
        self.proc_tree.setColumnWidth(0, 70)
        self.proc_tree.setColumnWidth(1, 220)
        self.proc_tree.setColumnWidth(2, 100)
        self.proc_tree.setColumnWidth(3, 80)
        self.proc_tree.setColumnWidth(4, 80)
        self.proc_tree.setColumnWidth(5, 100)
        self.proc_tree.setColumnWidth(6, 130)
        layout.addWidget(self.proc_tree)

        return page

    def build_ai_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        header = QLabel("AI System Assistant (Claude)")
        header.setStyleSheet(f"font-size: 16pt; font-weight: bold; color: {C['fg']};")
        layout.addWidget(header)

        analyze_btn = QPushButton("Analyze System Health with AI")
        analyze_btn.setObjectName("primary")
        analyze_btn.clicked.connect(self.run_ai_analysis)
        layout.addWidget(analyze_btn)

        self.ai_output = QLabel("Click the button above to run an AI health check.")
        self.ai_output.setWordWrap(True)
        self.ai_output.setStyleSheet(f"background-color: {C['card']}; padding: 16px; border-radius: 8px; border: 1px solid {C['border']};")
        layout.addWidget(self.ai_output)
        layout.addStretch()
        return page

    def build_hist_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        header = QLabel("Resource History")
        header.setStyleSheet(f"font-size: 16pt; font-weight: bold; color: {C['fg']};")
        layout.addWidget(header)
        layout.addWidget(QLabel("Historical metrics logging active."))
        layout.addStretch()
        return page

    @Slot()
    def refresh_metrics(self):
        try:
            self.snapshot = self.monitor.sample()
            self.db.log_snapshot(self.snapshot)

            # Update memory map
            total_ram = self.snapshot["ram_total"]
            procs = self.snapshot["procs"]
            self.memory_map.set_data(procs, total_ram)

            # Update process table
            self.populate_process_table(procs)
            self.status_bar.showMessage(f"Updated at {time.strftime('%H:%M:%S')} | Total Processes: {len(procs)}")
        except Exception as e:
            self.status_bar.showMessage(f"Error during refresh: {e}")

    def populate_process_table(self, procs):
        self.proc_tree.clear()
        search_query = self.search_input.text().strip().lower()

        for p in procs:
            name = p.get("name", "")
            pid = str(p.get("pid", ""))
            user = p.get("user", "")

            if search_query and search_query not in name.lower() and search_query != pid and search_query not in user.lower():
                continue

            item = QTreeWidgetItem([
                pid,
                name,
                f"{p.get('ram_mb', 0):,.0f} MB",
                f"{p.get('cpu_pct', 0):.1f}%",
                str(p.get('threads', 0)),
                user,
                p.get('category', ''),
                p.get('safety', '')
            ])
            self.proc_tree.addTopLevelItem(item)

    def filter_processes(self, text):
        if self.snapshot:
            self.populate_process_table(self.snapshot["procs"])

    def act_boost(self):
        try:
            n, gained = trim_working_sets()
            QMessageBox.information(self, "Smart RAM Boost", f"Successfully trimmed {n} processes.\nFreed up ~{fmt_mb(gained)} RAM.")
            self.refresh_metrics()
        except Exception as e:
            QMessageBox.warning(self, "RAM Boost Error", str(e))

    def act_end_process(self):
        selected_items = self.proc_tree.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Selection Required", "Please select one or more processes to end.")
            return

        pids = [int(item.text(0)) for item in selected_items]
        names = [item.text(1) for item in selected_items]

        # Check protection
        for pid, name in zip(pids, names):
            if is_protected_process(name, pid):
                QMessageBox.critical(self, "Protected Process", f"'{name}' (PID {pid}) is a protected system component and cannot be ended.")
                return

        names_str = ", ".join(names[:5]) + (f" and {len(names)-5} more" if len(names) > 5 else "")
        confirm = QMessageBox.question(
            self,
            "Confirm End Process",
            f"Are you sure you want to end {len(pids)} process(es)?\n\n{names_str}\n\nUnsaved work in these applications will be lost.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if confirm == QMessageBox.Yes:
            ended = 0
            for pid in pids:
                try:
                    psutil.Process(pid).terminate()
                    ended += 1
                except Exception:
                    pass
            self.refresh_metrics()
            self.status_bar.showMessage(f"Ended {ended} process(es).")

    def run_ai_analysis(self):
        if self.snapshot:
            self.ai_output.setText("Analyzing system snapshot with Claude AI...")
            QApplication.processEvents()
            result = self.ai.analyze_system(self.snapshot)
            self.ai_output.setText(result)

def main():
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()

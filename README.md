# Task Manager App

A feature-rich Windows Task Manager alternative built with Python, PySide6, and psutil. Provides deeper system insights, safety analysis, and AI assistance.

![Catppuccin Mocha Dark Theme](https://img.shields.io/badge/Theme-Catppuccin%20Mocha-black?style=flat-square&color=%23181825)
![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-blue?logo=python)
![PySide6](https://img.shields.io/badge/GUI-PySide6-blue?logo=python)
![Windows](https://img.shields.io/badge/Windows-Optimized-blue?logo=windows)

## Features

### 📊 System Monitoring
- Real-time CPU, RAM, Disk, and Network metrics
- GPU monitoring via GPUtil/nVML
- Hardware temperature monitoring via LibreHardwareMonitor (pythonnet)

### 🏷️ Process Safety Engine
- Multi-factor safety labeling: process name + executable path + digital signature
- Three safety levels:
  - **System Critical** - Protected Windows processes (PID ≤ 4, explorer, lsass, winlogon, etc.)
  - **Unknown** - Unrecognized processes or unsigned executables (never marked "Safe to Close")
  - **Safe to Close** - User apps with valid Microsoft or trusted publisher signatures

### 🚀 Smart RAM Boost
- Trims working sets using Windows `EmptyWorkingSet` API
- Skips system-critical processes automatically
- Reports MB gained and processes affected

### 🗺️ Memory Map Visualization
- Proportional RAM bar chart showing memory usage per process
- Top 6 processes + "Other Processes" aggregated
- Hover detection and live updates

### 💬 AI Assistant (Claude Integration)
- System analysis via Claude 3.5 Sonnet
- Privacy-first: PII redaction before sending
- Redacts usernames, user paths, machine names

### 📜 SQLite History
- Persistent system metric snapshots
- Configurable retention (24h, 7d, 30d views)
- Alert history for resource spikes

## Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd Project_TASKMANAGER

# Create virtual environment (recommended)
python -m venv venv
.\venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Optional: For hardware monitoring
# Download LibreHardwareMonitorLib.dll from GitHub releases
# Place in assets/lhm/ directory
```

## Requirements

| Package | Purpose |
|---------|---------|
| PySide6 >= 6.6.0 | GUI framework |
| psutil >= 5.9.0 | System metrics |
| pythonnet >= 3.0.3 | .NET interop (LibreHardwareMonitor) |
| pywin32 >= 306 | Windows API access |
| GPUtil >= 1.4.0 | GPU monitoring |
| pyqtgraph >= 0.13.3 | Charts & graphs |
| anthropic >= 0.18.0 | Claude API |
| reportlab >= 4.1.0 | PDF reports |
| jinja2 >= 3.1.3 | Report templating |
| markdown >= 3.5.2 | AI output rendering |

## Usage

```powershell
# Run the application
python main.py

# Set API key for AI features (optional)
$env:ANTHROPIC_API_KEY="your-key-here"
```

### Sidebar Navigation

- **Dashboard** - System overview with memory map
- **Processes** - Full process list with safety labels, search/filter
- **AI Assistant** - Analyze system health with Claude
- **History** - View historical metrics and alerts

## Architecture

```
Project_TASKMANAGER/
├── main.py                    # Entry point, UI coordination
├── ai/
│   ├── assistant.py          # Claude API integration
│   └── privacy.py            # PII redaction filter
├── database/
│   └── history_db.py         # SQLite operations
├── monitor/
│   └── system_monitor.py     # psutil metrics collection
├── processes/
│   ├── classifier.py         # Safety labeling logic
│   ├── safety.py             # Digital signature verification
│   └── memory_booster.py     # RAM trim functionality
└── ui/
    └── memory_map.py         # RAM visualization widget
```

## Digital Signature Verification

The safety engine uses Windows `wintrust.dll` to verify executable signatures:

```python
# Multi-factor check in classifier.py:
1. Process name in known list (exact match)
2. Executable path in system directories (System32, syswow64)
3. Digital signature validity via WinVerifyTrust
```

## Privacy & AI

The AI assistant applies strict PII redaction before sending data:

```python
# Replaced with placeholders:
USERNAME      → [USERNAME]
C:\Users\...  → [USER_PATH]
machine_name  → [COMPUTER_NAME]
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

MIT License

---

🤖 Generated with [Claude Code](https://claude.com/claude-code)
# 🖥️ Windows System & Network Activity Monitoring MIS

**Student:** Divyansh Dubey | **Reg No:** 231070001  
**Program:** B.Tech T.Y. Computer Engineering  
**Course:** Management Information Systems Lab  

---

## 📋 Project Overview

A fully functional Management Information System that monitors:
- **CPU** usage, frequency, and core count in real-time
- **RAM** usage (used / free / total)
- **Disk** space and usage percentage
- **Network** upload & download speed
- **Top Processes** by CPU consumption

Features:
- 📊 Live graphical dashboard with gauges and trend charts
- 🔔 Configurable alerts with cooldown mechanism
- 🗃️ SQLite data logging with historical queries
- 📋 PDF & CSV report generation with summary stats
- ⚙️  Settings panel with system info and DB management

---

## 🚀 Quick Start

### 1. Install Python (3.10+)
Download from https://www.python.org/downloads/

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the application
```bash
streamlit run app.py
```

The dashboard opens automatically at `http://localhost:8501`

---

## 📁 File Structure

```
mis_monitoring/
├── app.py           # Main Streamlit dashboard (UI + page routing)
├── monitor.py       # System data collection (psutil)
├── database.py      # SQLite persistence layer
├── alerts.py        # Threshold-based alert engine
├── reports.py       # PDF & CSV report generator
├── requirements.txt # Python dependencies
└── README.md        # This file
```

---

## 🛠️ Technology Stack

| Component       | Technology              |
|----------------|------------------------|
| Language        | Python 3.10+           |
| Dashboard UI    | Streamlit              |
| System Metrics  | psutil                 |
| Charts          | Plotly                 |
| Database        | SQLite (built-in)      |
| PDF Reports     | ReportLab              |
| CSV Export      | pandas                 |

---

## 🧩 Architecture (DFD Level 1)

```
[IT Admin] → [Streamlit UI]
                   ↓
           [monitor.py] ← psutil ← [System Hardware]
                   ↓
           [database.py] → SQLite DB
                   ↓
           [alerts.py] → Alert Messages
                   ↓
           [reports.py] → PDF / CSV Files
```

---

## ⚙️ Configuration

All alert thresholds are configurable from the **sidebar** at runtime:
- CPU threshold (default 80%)
- RAM threshold (default 80%)
- Disk threshold (default 85%)
- Network upload threshold (default 10 MB/s)

Data is auto-refreshed every 2–30 seconds (selectable).

---

## 📌 Notes

- Tested on Windows 10/11 and Linux
- No internet connection required (fully local)
- Database auto-created on first run at `mis_monitoring.db`
- Old data can be pruned from Settings page

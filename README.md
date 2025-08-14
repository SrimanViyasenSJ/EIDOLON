# EIDOLON C3 – Adaptive Deception Platform

EIDOLON C3 is an **AI-driven cyber deception platform** that lures attackers into a safe, controlled environment, logs their actions, and learns from their behavior.

## Features
- **Multi-port Honeypot** – SSH, HTTP, FTP, MySQL, Redis, RDP, SMB, and more.
- **AI Attacker Profiling** – Detects skill level and adapts responses.
- **Fake Filesystem & Honeytokens** – Realistic decoy data to trigger alerts.
- **Threat Intelligence Integration** – Blocks known malicious IPs automatically.
- **Attack Path Visualization** – Creates MITRE ATT&CK-based maps.
- **Real-Time Dashboard** – View live sessions, alerts, and attacker geo-location.

## Requirements
- Python 3.9+
- Flask, Flask-SocketIO, Graphviz, Cryptography, Fake-UserAgent, Requests, GeoIP2
- GeoLite2 Country & City databases from MaxMind

## Installation
```bash
pip install flask flask-socketio graphviz cryptography fake-useragent requests geoip2

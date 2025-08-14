import socket
import threading
import ssl
import os
import sys
import time
import logging
import hashlib
import json
from datetime import datetime
from cryptography.fernet import Fernet
import random
import binascii
import subprocess
from uuid import uuid4
import requests
import ipaddress
import geoip2.database
import re
from fake_useragent import UserAgent
import secrets
import tempfile
import hmac
import base64
from threading import Lock
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import copy
import webbrowser
import textwrap
import html

try:
    from flask import Flask, jsonify, render_template_string, send_from_directory
    from flask_socketio import SocketIO
except ImportError:
    print("[!] CRITICAL: UI dependencies not found. Please install them:")
    print("      pip install flask flask-socketio")
    sys.exit(1)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EIDOLON C3 | Predictive AI Dashboard</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.7.5/socket.io.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/js/all.min.js"></script>
    <style>
        :root {
            --bg-dark: #111827; --bg-medium: #1F2937; --bg-light: #374151;
            --border-color: #4B5563; --text-primary: #F9FAFB; --text-secondary: #D1D5DB;
            --accent-blue: #3B82F6; --accent-red: #EF4444; --accent-amber: #F59E0B; --accent-green: #22C55E;
            --accent-purple: #8B5CF6;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
        }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
        body {
            background: linear-gradient(180deg, var(--bg-dark) 0%, #0c121e 100%);
            color: var(--text-primary); margin: 0; display: flex; height: 100vh; overflow: hidden;
        }
        ::-webkit-scrollbar { width: 8px; }
        ::-webkit-scrollbar-track { background: var(--bg-light); }
        ::-webkit-scrollbar-thumb { background: var(--border-color); border-radius: 4px; }
        ::-webkit-scrollbar-thumb:hover { background: #556173; }
        #sidebar {
            width: 280px; background-color: var(--bg-medium); padding: 1.5rem; display: flex;
            flex-direction: column; border-right: 1px solid var(--border-color); flex-shrink: 0;
            transition: width 0.3s ease;
        }
        #sidebar-header { text-align: center; margin-bottom: 2rem; }
        #sidebar-header h1 { font-size: 1.8rem; margin: 0; color: var(--accent-blue); letter-spacing: 1px; font-weight: 700; }
        #sidebar-header p { margin: 0.25rem 0 0; color: var(--text-secondary); font-size: 0.8rem; }
        .stat-card {
            background-color: var(--bg-light); padding: 1rem; border-radius: 0.5rem; margin-bottom: 1rem;
            box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -2px rgba(0,0,0,0.1);
            transition: transform 0.2s ease-in-out, box-shadow 0.2s ease-in-out;
        }
        .stat-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 10px 15px -3px rgba(0,0,0,0.1), 0 4px 6px -2px rgba(0,0,0,0.1);
        }
        .stat-card-title { font-size: 0.8rem; color: var(--text-secondary); margin: 0 0 0.5rem; text-transform: uppercase; }
        .stat-card-value { font-size: 1.75rem; font-weight: 600; margin: 0; }
        #kpi-active-sessions { color: var(--accent-green); }
        #kpi-ips-blocked { color: var(--accent-amber); }
        #kpi-critical-alerts { color: var(--accent-red); }
        #main-content { flex-grow: 1; padding: 1.5rem; overflow-y: auto; display: flex; flex-direction: column; gap: 1.5rem; }
        .card {
            background-color: var(--bg-medium); border: 1px solid var(--border-color); border-radius: 0.5rem; padding: 1.5rem; display: flex; flex-direction: column;
            animation: fadeIn 0.5s ease-in-out;
            box-shadow: 0 4px 8px rgba(0,0,0,0.15);
        }
        .card-title {
            margin: 0 0 1rem; font-size: 1.25rem; color: var(--accent-blue); border-bottom: 1px solid var(--border-color); padding-bottom: 0.75rem; font-weight: 600;
        }
        .log-container { flex-grow: 1; overflow-y: auto; min-height: 200px; }
        #session-list-card { flex-grow: 1; display: flex; flex-direction: column; }
        #session-list-card .log-container { max-height: calc(100vh - 450px); }
        .log-entry { display: flex; align-items: center; padding: 0.5rem; border-bottom: 1px solid var(--bg-light); font-size: 0.85rem; transition: background-color 0.2s; }
        .log-entry:hover { background-color: var(--bg-light); }
        .log-icon { width: 30px; text-align: center; }
        .log-type { font-weight: 600; width: 140px; }
        .log-message { flex-grow: 1; color: var(--text-secondary); }
        .log-message b { color: var(--text-primary); font-weight: 600; }
        .log-type-CONNECT { color: var(--accent-green); }
        .log-type-SSH_COMMAND { color: #A5B4FC; }
        .log-type-SSH_LOGIN_ATTEMPT { color: var(--accent-amber); }
        .log-type-PREDICTIVE_ALERT { color: var(--accent-purple); }
        .log-type-VISUALIZATION_SAVED { color: var(--accent-blue); }
        .log-type-FIREWALL_BLOCK, .log-type-HONEYTOKEN_TRIGGERED, .log-type-EXFILTRATION_ATTEMPT { color: var(--accent-red); font-weight: bold; }
        #session-detail-view { display: none; animation: fadeIn 0.5s ease-in-out; }
        #session-detail-grid { display: grid; grid-template-columns: repeat(2, 1fr) 1.5fr; gap: 1rem; margin-bottom: 1rem; }
        #terminal-view { background-color: #000; border: 1px solid var(--border-color); padding: 1rem; font-family: 'SF Mono', 'Fira Code', 'Consolas', monospace; white-space: pre-wrap; word-wrap: break-word; flex-grow: 1; overflow-y: auto; font-size: 0.9rem; border-radius: 0.5rem; min-height: 250px; }
        #terminal-view .prompt { color: var(--accent-green); }
        #terminal-view .output { color: var(--text-primary); }
        #attack-map-container { text-align: center; }
        #attack-map-container p { color: var(--text-secondary); }
        #attack-map-container img { max-width: 100%; border-radius: 0.5rem; border: 1px solid var(--border-color); }
        .modal-overlay { position: fixed; top: 0; left: 0; width: 100%; height: 100%;
            background: rgba(0,0,0,0.8); display: flex; justify-content: center; align-items: center;
            z-index: 1000; visibility: hidden; opacity: 0; transition: visibility 0s 0.3s, opacity 0.3s;
        }
        .modal-overlay.visible { visibility: visible; opacity: 1; transition: opacity 0.3s; }
        .modal-content {
            background: var(--bg-medium); border: 2px solid var(--accent-red); padding: 30px;
            border-radius: 10px; text-align: center; max-width: 500px; color: var(--text-primary);
            box-shadow: 0 0 25px rgba(239, 68, 68, 0.5);
        }
        .modal-title { color: var(--accent-red); font-size: 2em; margin-bottom: 15px; }
        .modal-button {
            background-color: var(--accent-red); color: var(--text-primary); border: none;
            padding: 10px 20px; border-radius: 5px; cursor: pointer; margin-top: 20px;
        }
        #predictive-analysis-card { border-left: 4px solid var(--accent-purple); }
        .prediction-item { display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem; font-size: 0.9rem; }
        .prediction-tactic { color: var(--text-primary); }
        .prediction-bar-container { flex-grow: 1; background-color: var(--bg-light); border-radius: 4px; margin: 0 1rem; }
        .prediction-bar { background-color: var(--accent-purple); height: 10px; border-radius: 4px; transition: width 0.5s ease-in-out; }
        .prediction-score { font-weight: 600; color: var(--accent-purple); }
        .back-button {
            margin-top: auto; padding: 0.75rem; font-size: 1rem; font-weight: 600; width: 100%;
            background-color: var(--accent-blue); color: var(--text-primary); border: none;
            border-radius: 0.5rem; cursor: pointer; display: flex; align-items: center;
            justify-content: center; gap: 0.5rem; transition: background-color 0.2s; z-index: 10;
        }
        .back-button:hover:not(:disabled) { background-color: #2563EB; }
        .back-button:disabled {
            background-color: var(--bg-light); color: var(--text-secondary); cursor: not-allowed; opacity: 0.5;
        }
        @media (max-width: 1200px) {
            #session-detail-grid { grid-template-columns: 1fr 1fr; }
            #predictive-analysis-card { grid-column: 1 / -1; }
        }
        @media (max-width: 768px) {
            #sidebar { width: 220px; padding: 1rem; }
            #sidebar-header h1 { font-size: 1.5rem; }
            .stat-card-value { font-size: 1.5rem; }
            #session-detail-grid { grid-template-columns: 1fr; }
            #main-content { padding: 1rem; }
        }
    </style>
</head>
<body>
    <aside id="sidebar">
        <div id="sidebar-header">
            <h1>EIDOLON C3</h1>
            <p>Predictive Deception Suite</p>
        </div>
        <div class="stat-card">
            <h3 class="stat-card-title">ACTIVE SESSIONS</h3>
            <p class="stat-card-value" id="kpi-active-sessions">0</p>
        </div>
        <div class="stat-card">
            <h3 class="stat-card-title">BLOCKED IPs</h3>
            <p class="stat-card-value" id="kpi-ips-blocked">0</p>
        </div>
        <div class="stat-card">
            <h3 class="stat-card-title">CRITICAL ALERTS</h3>
            <p class="stat-card-value" id="kpi-critical-alerts">0</p>
        </div>
        <div class="stat-card" id="session-list-card">
             <h3 class="stat-card-title">SESSION LIST</h3>
             <div class="log-container" id="session-container"></div>
        </div>
        <button id="back-to-dashboard-btn" class="back-button" disabled>
            <i class="fa-solid fa-arrow-left"></i> Back to Dashboard
        </button>
    </aside>

    <main id="main-content">
        <div id="main-dashboard-view">
            <div class="card" style="height: calc(100vh - 3rem);">
                <h2 class="card-title"><i class="fa-solid fa-globe-americas"></i> Live Event Feed</h2>
                <div class="log-container" id="log-container"></div>
            </div>
        </div>

        <div id="session-detail-view">
            <div id="session-detail-grid">
                <div class="stat-card">
                    <h3 class="stat-card-title">ATTACKER IP</h3>
                    <p class="stat-card-value" id="detail-ip">N/A</p>
                </div>
                <div class="stat-card">
                    <h3 class="stat-card-title">GEO-LOCATION</h3>
                    <p class="stat-card-value" id="detail-geo" style="font-size: 1.2rem;">N/A</p>
                </div>
                 <div class="stat-card" id="predictive-analysis-card">
                    <h3 class="stat-card-title"><i class="fa-solid fa-brain"></i> PREDICTIVE ANALYSIS</h3>
                    <div id="predictive-analysis-content"><p style="font-size:0.9rem; color:var(--text-secondary);">Awaiting attacker activity...</p></div>
                </div>
            </div>
             <div class="card">
                <h2 class="card-title"><i class="fa-solid fa-terminal"></i> Interactive Session Log</h2>
                <div id="terminal-view"></div>
            </div>
             <div class="card" style="margin-top: 1.5rem;">
                <h2 class="card-title"><i class="fa-solid fa-project-diagram"></i> Attack Path & TTPs</h2>
                <div id="attack-map-container"><p>Attack map will be displayed here when the session ends.</p></div>
            </div>
        </div>
    </main>

    <div class="modal-overlay" id="critical-alert-modal">
        <div class="modal-content">
            <h1 class="modal-title">🚨 CRITICAL ALERT 🚨</h1>
            <p id="modal-message"></p>
            <button class="modal-button" onclick="document.getElementById('critical-alert-modal').classList.remove('visible')">DISMISS</button>
        </div>
    </div>

    <script>
        const socket = io();
        
        const logContainer = document.getElementById('log-container');
        const sessionContainer = document.getElementById('session-container');
        const mainDashboardView = document.getElementById('main-dashboard-view');
        const sessionDetailView = document.getElementById('session-detail-view');
        const terminalView = document.getElementById('terminal-view');
        const attackMapContainer = document.getElementById('attack-map-container');
        const modal = document.getElementById('critical-alert-modal');
        const modalMessage = document.getElementById('modal-message');
        const predictiveAnalysisContent = document.getElementById('predictive-analysis-content');
        const backToDashboardBtn = document.getElementById('back-to-dashboard-btn');

        let sessions = {};
        let selectedSessionId = null;
        let stats = { ips_blocked: 0, critical_alerts: 0 };

        backToDashboardBtn.onclick = goBackToDashboard;

        socket.on('connect', () => {
            console.log('Connected to EIDOLON C3 backend.');
            socket.emit('request_full_state');
        });

        socket.on('full_state', (data) => {
            sessions = data.sessions || {};
            stats = data.stats || { ips_blocked: 0, critical_alerts: 0 };
            updateSessions();
            updateStats();
        });

        const iconMap = {
            'CONNECT': 'fa-solid fa-plug', 'SSH_LOGIN_ATTEMPT': 'fa-solid fa-key',
            'SSH_COMMAND': 'fa-solid fa-terminal', 'FIREWALL_BLOCK': 'fa-solid fa-shield-halved',
            'HONEYTOKEN_TRIGGERED': 'fa-solid fa-bell', 'SESSION_END': 'fa-solid fa-plug-circle-xmark',
            'EXFILTRATION_ATTEMPT': 'fa-solid fa-cloud-arrow-down', 'PREDICTIVE_ALERT': 'fa-solid fa-brain',
            'VISUALIZATION_SAVED': 'fa-solid fa-map-location-dot',
            'DEFAULT': 'fa-solid fa-circle-info'
        };

        socket.on('event', (event) => {
            let message;
            
            if (event.type === 'PREDICTIVE_ALERT' && event.details && event.details.predictions) {
                const predictionsText = event.details.predictions
                    .map(p => `${p.tactic} (${(p.score * 100).toFixed(0)}%)`)
                    .join(', ');
                message = `AI predicts next moves for <b>${event.ip}</b>: ${predictionsText}`;
            } else {
                message = typeof event.message === 'string' 
                    ? event.message.replace(/</g, "&lt;").replace(/>/g, "&gt;") 
                    : JSON.stringify(event.details);
            }
            
            const entry = document.createElement('div');
            entry.className = 'log-entry';
            const icon = iconMap[event.type] || iconMap['DEFAULT'];
            entry.innerHTML = `<div class="log-icon"><i class="${icon} log-type-${event.type}"></i></div><div class="log-type log-type-${event.type}">${event.type}</div><div class="log-message">${message}</div>`;
            logContainer.prepend(entry);
            if (logContainer.children.length > 200) logContainer.lastChild.remove();

            if (event.session_id) {
                if (!sessions[event.session_id]) {
                     sessions[event.session_id] = { id: event.session_id, ip: event.ip, port: event.port, history: [], status: 'active', location: 'Unknown', mapReady: false };
                }
                const session = sessions[event.session_id];
                session.history.push(event);

                if (event.type === 'CONNECT' && event.message.includes('Location:')) {
                    session.location = event.message.split('Location: ')[1].replace(')', '').trim();
                }
                if (event.type === 'SESSION_END') {
                    session.status = 'ended';
                    session.mapReady = false; // Reset map status
                }
                if (event.type === 'VISUALIZATION_SAVED') {
                    session.mapReady = true;
                }
                if (event.type === 'FIREWALL_BLOCK') stats.ips_blocked++;
                if(event.is_critical) stats.critical_alerts++;
                
                updateSessions();
                if (selectedSessionId && selectedSessionId === event.session_id) {
                    updateSessionDetailView(selectedSessionId);
                }
            }
            updateStats();
        });

        socket.on('critical_alert', (data) => {
            modalMessage.innerHTML = `<strong>${data.message}</strong><br><br>Attacker IP: ${data.ip}<br>Location: ${data.location || 'Unknown'}`;
            modal.classList.add('visible');
            stats.critical_alerts++;
            updateStats();
        });

        function updateStats() {
            document.getElementById('kpi-active-sessions').innerText = Object.values(sessions).filter(s => s.status === 'active').length;
            document.getElementById('kpi-ips-blocked').innerText = stats.ips_blocked;
            document.getElementById('kpi-critical-alerts').innerText = stats.critical_alerts;
        }

        function updateSessions() {
            sessionContainer.innerHTML = '';
            const sortedSessions = Object.values(sessions).sort((a, b) => (a.status === b.status) ? (new Date(b.history[0]?.timestamp) - new Date(a.history[0]?.timestamp)) : a.status === 'active' ? -1 : 1);
            
            sortedSessions.forEach(session => {
                const item = document.createElement('div');
                item.className = 'log-entry';
                item.style.cursor = 'pointer';
                if (session.id === selectedSessionId) item.style.backgroundColor = 'var(--accent-blue)';
                
                const statusIcon = session.status === 'active' ? 'fa-solid fa-circle-play' : 'fa-solid fa-circle-stop';
                const statusColor = session.status === 'active' ? 'var(--accent-green)' : 'var(--accent-amber)';

                item.innerHTML = `<div class="log-icon" style="color:${statusColor}"><i class="${statusIcon}"></i></div><div class="log-message">${session.ip}:${session.port}</div>`;
                item.onclick = () => selectSession(session.id);
                sessionContainer.prepend(item);
            });
            updateStats();
        }

        function selectSession(sessionId) {
            selectedSessionId = sessionId;
            backToDashboardBtn.disabled = false;
            updateSessions();
            mainDashboardView.style.display = 'none';
            sessionDetailView.style.display = 'block';
            updateSessionDetailView(sessionId);
        }

        function goBackToDashboard() {
            selectedSessionId = null;
            backToDashboardBtn.disabled = true;
            sessionDetailView.style.display = 'none';
            mainDashboardView.style.display = 'block';
            updateSessions();
        }

        function updateSessionDetailView(sessionId) {
            const session = sessions[sessionId];
            if (!session) return;

            document.getElementById('detail-ip').innerText = session.ip;
            document.getElementById('detail-geo').innerText = session.location;
            
            terminalView.innerHTML = '';
            let latestPredictions = null;
            session.history.forEach(event => {
                if(event.type === 'SSH_COMMAND') {
                    const command = event.details.command.replace(/</g, "&lt;").replace(/>/g, "&gt;");
                    const response = event.details.response.replace(/</g, "&lt;").replace(/>/g, "&gt;");
                    terminalView.innerHTML += `<span class="prompt">root@decoy-server:~# </span><span class="output">${command}</span>\\n${response}`;
                }
                if (event.type === 'PREDICTIVE_ALERT') {
                    latestPredictions = event.details.predictions;
                }
            });
            terminalView.scrollTop = terminalView.scrollHeight;
            
            if (latestPredictions) {
                updatePredictiveAnalysis(latestPredictions);
            } else {
                predictiveAnalysisContent.innerHTML = `<p style="font-size:0.9rem; color:var(--text-secondary);">Awaiting attacker activity...</p>`;
            }
            
            if (session.status === 'ended') {
                if (session.mapReady) {
                    const imgPath = `attack_maps/attack_path_${session.id}.svg`;
                    attackMapContainer.innerHTML = `<img src="/${imgPath}?t=${new Date().getTime()}" alt="Attack Path Map" onerror="this.parentElement.innerHTML='<p>Error: Attack map image could not be displayed.</p>'">`;
                } else {
                    attackMapContainer.innerHTML = `<p><i class="fa-solid fa-spinner fa-spin"></i> Generating attack map...</p>`;
                }
            } else {
                 attackMapContainer.innerHTML = `<p>Attack map will be generated when the session ends.</p>`;
            }
        }
        
        function updatePredictiveAnalysis(predictions) {
            if (!predictions || predictions.length === 0) return;
            predictiveAnalysisContent.innerHTML = '';
            predictions.forEach(p => {
                const item = document.createElement('div');
                item.className = 'prediction-item';
                const percentage = (p.score * 100).toFixed(1);
                item.innerHTML = `<span class="prediction-tactic">${p.tactic}</span><div class="prediction-bar-container"><div class="prediction-bar" style="width: ${percentage}%;"></div></div><span class="prediction-score">${percentage}%</span>`;
                predictiveAnalysisContent.appendChild(item);
            });
        }
    </script>
</body>
</html>
"""

VERSION = "EIDOLON-C3-13.7-PRO-INPUT-FIX"
DEPLOYMENT_ID = str(uuid4())
HONEYPOT_PORTS = [22, 80, 443, 21, 502, 3306, 6379, 3389, 445, 139, 5985]
DYNAMIC_PORT_RANGE = (8000, 8100)
MAX_CONNECTIONS = 1000
ATTACK_MAP_DIR = "attack_maps"

THREAT_FEEDS = [
    "https://rules.emergingthreats.net/blockrules/compromised-ips.txt",
    "https://feodotracker.abuse.ch/downloads/ipblocklist.txt",
    "https://www.spamhaus.org/drop/drop.txt"
]
GEOIP_DATABASE = "GeoLite2-Country.mmdb"
GEOIP_CITY_DATABASE = "GeoLite2-City.mmdb"

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")
honeypot_instance = None 
stats = {"ips_blocked": 0, "critical_alerts": 0}
stats_lock = Lock()

def get_full_state():
    sessions_data = {}
    if honeypot_instance and hasattr(honeypot_instance, 'active_sessions'):
        sessions_copy = copy.deepcopy(honeypot_instance.active_sessions)
        for sid, session in sessions_copy.items():
             sessions_data[sid] = {
                 'id': session.get('id'), 'ip': session.get('ip'), 'port': session.get('port'),
                 'history': session.get('history', []), 'status': session.get('status', 'ended'),
                 'location': session.get('location', 'Unknown'),
                 'mapReady': session.get('mapReady', False)
             }
    with stats_lock:
        stats_data = copy.deepcopy(stats)
    return {'sessions': sessions_data, 'stats': stats_data}

@socketio.on('connect')
def handle_connect():
    print("[UI] New client connected. Sending full state.")
    socketio.emit('full_state', get_full_state())

@socketio.on('request_full_state')
def handle_request_full_state():
    socketio.emit('full_state', get_full_state())

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/attack_maps/<path:filename>')
def serve_attack_map(filename):
    return send_from_directory(ATTACK_MAP_DIR, filename)


def send_event_to_ui(event_type, message, session_id=None, ip=None, port=None, details=None, is_critical=False):
    payload = {
        'type': event_type, 'message': message, 'timestamp': datetime.now().isoformat(),
        'session_id': session_id, 'ip': ip, 'port': port,
        'details': details, 'is_critical': is_critical
    }
    socketio.emit('event', payload)

def send_critical_alert_to_ui(message, ip, location=None):
    socketio.emit('critical_alert', {'message': message, 'ip': ip, 'location': location})

class PredictiveThreatModeler:
    def __init__(self):
        self.tactic_keywords = {
            'Reconnaissance': ['nmap', 'whois', 'dig', 'host'],
            'Discovery': ['ls', 'dir', 'find', 'netstat', 'ps', 'uname', 'systeminfo', 'ipconfig', 'ifconfig', 'ip a', 'df', 'free', 'pwd', 'hostname'],
            'Credential Access': ['cat /etc/shadow', 'mimikatz', 'passwords.txt', 'id_rsa', 'credentials', '.ssh'],
            'Lateral Movement': ['ssh', 'psexec', 'net use', 'smbclient'],
            'Exfiltration': ['scp', 'sftp', 'aws s3 cp', 'curl -T', 'wget --post-file'],
            'Defense Evasion': ['history -c', 'rm /var/log', 'setfacl', 'chmod', 'unset HISTFILE'],
            'Execution': ['./', 'sh', 'bash', 'powershell.exe', 'cmd.exe', 'python', 'perl'],
        }
        self.tactic_names = list(self.tactic_keywords.keys())

    def predict_next_tactic(self, command_history):
        if not command_history: return []
        scores = {tactic: 0 for tactic in self.tactic_names}
        for command in command_history[-5:]:
            for tactic, keywords in self.tactic_keywords.items():
                if any(kw in command.lower() for kw in keywords):
                    scores[tactic] += 1
        for tactic in self.tactic_names: scores[tactic] += random.uniform(0, 0.5)
        total_score = sum(scores.values())
        if total_score == 0: return []
        probabilities = {tactic: score / total_score for tactic, score in scores.items()}
        sorted_predictions = sorted(probabilities.items(), key=lambda item: item[1], reverse=True)
        return [{"tactic": tactic, "score": score} for tactic, score in sorted_predictions[:3]]

class AttackPathVisualizer:
    def generate_attack_map(self, session_id, command_history, ip):
        if not command_history:
            print("[VISUALIZER] No commands to visualize.")
            return

        NODE_WIDTH, NODE_HEIGHT = 220, 70
        H_SPACING, V_SPACING = 80, 40
        SVG_PADDING = 40

        start_time = datetime.fromisoformat(command_history[0]['timestamp'])
        nodes = [{'label': f'Attacker IP: {ip}', 'timestamp': start_time, 'color': 'red'}]
        for cmd_data in command_history:
            nodes.append({
                'label': cmd_data.get('details', {}).get('command', ''),
                'timestamp': datetime.fromisoformat(cmd_data.get('timestamp')),
                'color': 'blue'
            })
        nodes.append({'label': 'Session End', 'timestamp': datetime.now(), 'color': 'grey'})
        
        SVG_WIDTH = len(nodes) * (NODE_WIDTH + H_SPACING) - H_SPACING + (2 * SVG_PADDING)
        SVG_HEIGHT = 2 * NODE_HEIGHT + 2 * V_SPACING + SVG_PADDING

        svg_elements = [
            f'<svg width="{SVG_WIDTH}" height="{SVG_HEIGHT}" xmlns="http://www.w3.org/2000/svg">',
            '<defs>',
            '<style>',
            '.bg {{ fill: #1F2937; }}',
            '.box {{ stroke: #4B5563; stroke-width: 1.5; }}',
            '.cmd-text {{ font: 14px "SF Mono", "Fira Code", monospace; fill: #F9FAFB; }}',
            '.time-text {{ font: 11px "Segoe UI", sans-serif; fill: #D1D5DB; }}',
            '.edge {{ stroke: #F9FAFB; stroke-width: 2; fill: none; }}',
            '</style>',
            '<linearGradient id="grad-blue" x1="0%" y1="0%" x2="0%" y2="100%"><stop offset="0%" stop-color="#3b82f6" /><stop offset="100%" stop-color="#2563eb" /></linearGradient>',
            '<linearGradient id="grad-red" x1="0%" y1="0%" x2="0%" y2="100%"><stop offset="0%" stop-color="#ef4444" /><stop offset="100%" stop-color="#dc2626" /></linearGradient>',
            '<linearGradient id="grad-grey" x1="0%" y1="0%" x2="0%" y2="100%"><stop offset="0%" stop-color="#4b5563" /><stop offset="100%" stop-color="#374151" /></linearGradient>',
            '<marker id="arrowhead" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#F9FAFB" /></marker>',
            '</defs>',
            f'<rect width="100%" height="100%" class="bg"/>'
        ]
        
        last_node_coords = None
        y_top = V_SPACING + SVG_PADDING
        y_bottom = y_top + NODE_HEIGHT + V_SPACING

        for i, node in enumerate(nodes):
            current_x = SVG_PADDING + i * (NODE_WIDTH + H_SPACING) + (NODE_WIDTH / 2)
            current_y = y_top if i % 2 == 0 else y_bottom

            if last_node_coords:
                lx, ly = last_node_coords
                path_d = f"M {lx},{ly} C {lx + H_SPACING/2},{ly} {current_x - H_SPACING/2},{current_y} {current_x},{current_y}"
                svg_elements.append(f'<path d="{path_d}" class="edge" marker-end="url(#arrowhead)"/>')

            fill_map = {'red': 'url(#grad-red)', 'grey': 'url(#grad-grey)', 'blue': 'url(#grad-blue)'}
            fill = fill_map.get(node['color'], 'url(#grad-blue)')
            
            svg_elements.append(f'<rect x="{current_x - NODE_WIDTH/2}" y="{current_y - NODE_HEIGHT/2}" width="{NODE_WIDTH}" height="{NODE_HEIGHT}" rx="8" fill="{fill}" class="box"/>')

            wrapped_label = textwrap.wrap(node['label'], width=25)
            for j, line in enumerate(wrapped_label[:2]):
                safe_line = html.escape(line)
                dy = j * 16 - (len(wrapped_label[:2])-1) * 8
                svg_elements.append(f'<text x="{current_x}" y="{current_y + dy}" text-anchor="middle" class="cmd-text">{safe_line}</text>')

            time_str = node['timestamp'].strftime('%H:%M:%S.%f')[:-3]
            svg_elements.append(f'<text x="{current_x}" y="{current_y + NODE_HEIGHT/2 - 10}" text-anchor="middle" class="time-text">{time_str}</text>')
            
            last_node_coords = (current_x, current_y)
        
        svg_elements.append('</svg>')
        
        output_filename = os.path.join(ATTACK_MAP_DIR, f'attack_path_{session_id}.svg')
        try:
            with open(output_filename, "w", encoding="utf-8") as f:
                f.write("\n".join(svg_elements))
            message = f"Attack path map for session {session_id} saved."
            print(f"🗺️  [VISUALIZER] {message}")
            send_event_to_ui("VISUALIZATION_SAVED", message, session_id=session_id, ip=ip)
        except Exception as e:
            print(f"[VISUALIZER ERROR] Could not generate SVG attack map: {e}")

class RevolutionaryDeceptionSuite:
    def __init__(self):
        print("[INFO] Revolutionary Deception Suite Initialized.")
        self.visualizer = AttackPathVisualizer()
        self.predictive_modeler = PredictiveThreatModeler()

class CyberArmorPro:
    @staticmethod
    def generate_fake_banner(port):
        banners = {22: f"SSH-2.0-OpenSSH_{random.choice(['7.9', '8.4', '8.9'])}p1 Ubuntu-3ubuntu0.{random.randint(1,3)}\r\n",80: "HTTP/1.1 200 OK\r\nServer: nginx/1.25.1\r\n\r\n",443: "HTTP/1.1 200 OK\r\nServer: Apache/2.4.57\r\n\r\n",21: "220 FTP Server Ready\r\n",3306: "\x4a\x00\x00\x00\x0a" + f"8.0.{random.randint(20,35)}\x00",6379: "+PONG\r\n"}
        return banners.get(port, "")

    @staticmethod
    def generate_fake_filesystem():
        return {"/etc/passwd": "root:x:0:0:root:/root:/bin/bash\nadmin:x:1000:1000::/home/admin:/bin/bash\n"}

    @staticmethod
    def generate_fake_response(command, session_state):
        if not command: return ""
        parts = command.strip().split()
        base_cmd = parts[0]
        args = parts[1:]
        if base_cmd == "id": return "uid=0(root) gid=0(root) groups=0(root)\n"
        elif base_cmd == "hostname": return "decoy-server\n"
        elif base_cmd == "pwd": return session_state.cwd + "\n"
        elif base_cmd == "uname": return "Linux decoy-server 5.15.0-76-generic x86_64 GNU/Linux\n"
        elif base_cmd == "ls" and not args: return "bin boot dev etc home lib root sbin tmp usr var\n"
        elif base_cmd == "whoami": return "root\n"
        elif base_cmd == "cat" and len(parts) > 1:
            return session_state.filesystem.get(parts[1], f"cat: {parts[1]}: No such file or directory\n")

        elif base_cmd == "ls" and "-la" in args:
            return ("total 40\n"
                    "drwxr-xr-x 1 root root 4096 Aug 10 14:05 .\n"
                    "drwxr-xr-x 1 root root 4096 Aug 10 14:00 ..\n"
                    "-rw-r--r-- 1 root root 220 Aug 10 14:05 .bash_logout\n"
                    "-rw-r--r-- 1 root root 3771 Aug 10 14:05 .bashrc\n"
                    "-rw-r--r-- 1 root root 807 Aug 10 14:05 .profile\n"
                    "-rw------- 1 root root 1234 Aug 14 01:10 .secret_data\n")
        
        elif base_cmd == "cd":
            if session_state:
                target_dir = args[0] if args else "/root"
                if target_dir == "..":
                    session_state.cwd = os.path.dirname(session_state.cwd)
                elif target_dir.startswith("/"):
                    session_state.cwd = target_dir
                else:
                    session_state.cwd = os.path.join(session_state.cwd, target_dir)
            return ""

        elif base_cmd == "df" and "-h" in args:
            return ("Filesystem      Size  Used Avail Use% Mounted on\n"
                    "udev            3.9G     0  3.9G   0% /dev\n"
                    "/dev/sda1        50G   20G   28G  42% /\n"
                    "tmpfs           790M  1.4M  789M   1% /run\n")

        elif base_cmd == "du" and "-sh" in args:
            return "4.2G    .\n"

        elif base_cmd in ["touch", "mkdir", "cp", "mv", "rm", "chmod", "chown"]:
            return ""

        elif base_cmd == "find":
            return ("./.bashrc\n"
                    "./.profile\n"
                    "./.secret_data\n")

        elif base_cmd == "head":
            return ("root:x:0:0:root:/root:/bin/bash\n"
                    "daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin\n"
                    "bin:x:2:2:bin:/bin:/usr/sbin/nologin\n"
                    "sys:x:3:3:sys:/dev:/usr/sbin/nologin\n")
        
        elif base_cmd == "tail":
            return ("systemd-timesync:x:102:103:systemd Time Synchronization,,,:/run/systemd:/usr/sbin/nologin\n"
                    "systemd-network:x:103:104:systemd Network Management,,,:/run/systemd:/usr/sbin/nologin\n"
                    "admin:x:1000:1000:Admin User,,,:/home/admin:/bin/bash\n")
        
        elif base_cmd == "grep":
            return "root:x:0:0:root:/root:/bin/bash\n"

        elif base_cmd == "which":
            if args:
                return f"/usr/bin/{args[0]}\n"
            return ""
        
        elif base_cmd == "uname" and "-a" in args:
            return "Linux decoy-server 5.15.0-76-generic #83-Ubuntu SMP Tue Aug 12 18:42:25 UTC 2025 x86_64 x86_64 x86_64 GNU/Linux\n"
        
        elif base_cmd == "uptime":
            up_days = (datetime.now() - datetime(2025, 8, 12, 14, 0)).days
            up_time = datetime.now().strftime("%H:%M")
            return f" {datetime.now().strftime('%H:%M:%S')} up {up_days} days, {up_time},  1 user,  load average: 0.01, 0.02, 0.00\n"

        elif base_cmd == "free" and "-h" in args:
            return ("               total        used        free      shared  buff/cache   available\n"
                    "Mem:           7.8Gi       1.5Gi       5.4Gi        12Mi       980Mi       6.1Gi\n"
                    "Swap:          2.0Gi          0B       2.0Gi\n")

        elif base_cmd == "date":
            return datetime.now().strftime("%a %b %d %H:%M:%S IST %Y") + "\n"
        
        elif base_cmd == "history":
            if session_state and session_state.command_log:
                return "\n".join([f" {i+1}  {cmd}" for i, cmd in enumerate(session_state.command_log)]) + "\n"
            return ""

        elif base_cmd == "lscpu":
            return ("Architecture:          x86_64\n"
                    "CPU op-mode(s):        32-bit, 64-bit\n"
                    "Byte Order:            Little Endian\n"
                    "CPU(s):                4\n"
                    "On-line CPU(s) list: 0-3\n"
                    "Vendor ID:             GenuineIntel\n"
                    "Model name:            Intel(R) Core(TM) i7-10750H CPU @ 2.60GHz\n")
        
        elif base_cmd == "dmesg":
            return ("[    0.000000] Linux version 5.15.0-76-generic\n"
                    "[    0.000001] Command line: BOOT_IMAGE=/boot/vmlinuz-5.15.0-76-generic root=UUID=... ro quiet splash\n"
                    "[    9.814512] systemd[1]: Started Docker Application Container Engine.\n")
        
        elif base_cmd == "env":
            return ("SHELL=/bin/bash\n"
                    "PWD=/root\n"
                    "LOGNAME=root\n"
                    "HOME=/root\n"
                    "USER=root\n")

        elif base_cmd == "ps" and ("aux" in args or "-ef" in args):
            return ("USER         PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND\n"
                    "root           1  0.0  0.1  77708  9380 ?        Ss   Aug12   0:02 /sbin/init\n"
                    "root         821  0.0  0.1 106368  8212 ?        Ssl  Aug12   0:15 /usr/lib/snapd/snapd\n"
                    f"root        {random.randint(5000, 6000)}  0.1  0.5 891320 35400 ?        Ssl  {datetime.now().strftime('%H:%M')}   0:09 sshd: root@pts/0\n")
        
        elif base_cmd == "top":
            return f"top - {datetime.now().strftime('%H:%M:%S')} up 2 days, 11:32,  1 user,  load average: 0.01, 0.02, 0.00\nTasks: 123 total,   1 running, 122 sleeping,   0 stopped,   0 zombie\n"

        elif base_cmd == "kill":
            return ""

        elif base_cmd == "systemctl" and "status" in args:
            return ("● sshd.service - OpenSSH server daemon\n"
                    "     Loaded: loaded (/lib/systemd/system/sshd.service; enabled; vendor preset: enabled)\n"
                    f"     Active: active (running) since Tue 2025-08-12 14:00:00 IST; 2 days ago\n")
        
        elif base_cmd == "ifconfig" or base_cmd == "ip":
            return ("eth0: flags=4163<UP,BROADCAST,RUNNING,MULTICAST>  mtu 1500\n"
                    "        inet 10.0.2.15  netmask 255.255.255.0  broadcast 10.0.2.255\n"
                    "        ether 08:00:27:2a:1b:7c  txqueuelen 1000  (Ethernet)\n"
                    "lo: flags=73<UP,LOOPBACK,RUNNING>  mtu 65536\n"
                    "        inet 127.0.0.1  netmask 255.0.0.0\n")

        elif base_cmd == "netstat" and "-tulpn" in args:
            return ("Active Internet connections (only servers)\n"
                    "Proto Recv-Q Send-Q Local Address           Foreign Address         State       PID/Program name\n"
                    "tcp        0      0 0.0.0.0:22              0.0.0.0:* LISTEN      987/sshd\n"
                    "tcp        0      0 127.0.0.1:6379          0.0.0.0:* LISTEN      745/redis-server\n"
                    "tcp6       0      0 :::80                   :::* LISTEN      1024/nginx\n")

        elif base_cmd == "ping":
            return ("PING 8.8.8.8 (8.8.8.8) 56(84) bytes of data.\n"
                    "64 bytes from 8.8.8.8: icmp_seq=1 ttl=118 time=1.55 ms\n"
                    "64 bytes from 8.8.8.8: icmp_seq=2 ttl=118 time=1.60 ms\n")

        elif base_cmd == "wget":
            return (f"--{datetime.now().strftime('%H:%M:%S')}--  https://example.com/file.zip\n"
                    "Resolving example.com... 93.184.216.34\n"
                    "Connecting to example.com|93.184.216.34|:443... connected.\n"
                    "HTTP request sent, awaiting response... 200 OK\n"
                    "Length: 12345678 (12M) [application/zip]\n"
                    "Saving to: 'file.zip'\n"
                    "file.zip                100%[===================>]  11.77M  --.-KB/s    in 0.1s\n")
        
        elif base_cmd == "curl":
            return "<html><head><title>Example Domain</title></head><body><h1>Example Domain</h1></body></html>\n"

        elif base_cmd in ["nslookup", "dig"]:
            return (";; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 12345\n"
                    ";; QUESTION SECTION:\n"
                    ";google.com.                     IN  A\n"
                    ";; ANSWER SECTION:\n"
                    "google.com.              299 IN  A   142.250.196.110\n")
        
        elif base_cmd == "route" and "-n" in args:
             return ("Kernel IP routing table\n"
                     "Destination     Gateway         Genmask         Flags Metric Ref    Use Iface\n"
                     "0.0.0.0         10.0.2.2        0.0.0.0         UG    100    0        0 eth0\n"
                     "10.0.2.0        0.0.0.0         255.255.255.0   U     100    0        0 eth0\n")

        elif base_cmd == "iptables" and "-L" in args:
             return ("Chain INPUT (policy ACCEPT)\n"
                     "target     prot opt source               destination\n"
                     "ACCEPT     tcp  --  anywhere             anywhere             tcp dpt:ssh\n"
                     "ACCEPT     tcp  --  anywhere             anywhere             tcp dpt:http\n")

        elif base_cmd in ["w", "who"]:
            return f" {datetime.now().strftime('%H:%M:%S')} up 2 days, 11:32,  1 user,  load average: 0.01, 0.02, 0.00\n" \
                   "USER     TTY      FROM             LOGIN@   IDLE   JCPU   PCPU WHAT\n" \
                   f"root     pts/0    {random.choice(['192.168.1.101', '10.10.5.2', '172.16.3.14'])}    {datetime.now().strftime('%H:%M')}    0.00s  0.01s  0.00s w\n"
        
        elif base_cmd == "last":
            return (f"root     pts/0        {random.choice(['192.168.1.101', '10.10.5.2', '172.16.3.14'])}    {datetime.now().strftime('%a %b %d %H:%M')}   still logged in\n"
                    "reboot   system boot  5.15.0-76-generic  Tue Aug 12 14:00 - 01:38 (2+11:38)\n")
        
        elif base_cmd in ["tar", "zip", "unzip", "gzip", "gunzip"]:
            return "Simulating archive operation...\n"
        
        elif base_cmd == "clear":
            return "\x1b[2J\x1b[H" 

        elif base_cmd == "sudo":
            return "sudo: a password is required\n"
        
        elif base_cmd == "crontab" and "-l" in args:
            return "# m h  dom mon dow   command\n" \
                   "*/5 * * * * /usr/bin/local_backup.sh\n"
        
        elif base_cmd == "sestatus":
            return "SELinux status:                   disabled\n"
        
        elif base_cmd == "service":
            return "Usage: /sbin/service <service> <command>\n"
        
        elif base_cmd == "ssh":
            return "usage: ssh [-1246AaCfGgKkMNnqsTtVvXxYy] [-b bind_address] [-c cipher_spec]\n"
        
        elif base_cmd == "scp":
            return "usage: scp [-12346BCpqrv] [-c cipher] [-F ssh_config] [-i identity_file]\n"
        
        elif base_cmd == "python" or base_cmd == "python3":
            return "Python 3.10.12 (main, Jun 11 2023, 05:26:28) [GCC 11.4.0] on linux\n" \
                   "Type \"help\", \"copyright\", \"credits\" or \"license\" for more information.\n>>> "
        
        elif base_cmd == "perl":
            return "This is perl 5, version 34, subversion 0 (v5.34.0) built for x86_64-linux-gnu-thread-multi\n"
        
        elif base_cmd == "gcc":
            return "gcc: fatal error: no input files\ncompilation terminated.\n"
        
        elif base_cmd == "g++":
            return "g++: fatal error: no input files\ncompilation terminated.\n"
        
        elif base_cmd == "make":
            return "make: *** No targets specified and no makefile found.  Stop.\n"
        
        elif base_cmd == "docker":
            return ("CONTAINER ID   IMAGE          COMMAND                   CREATED       STATUS       PORTS     NAMES\n"
                    "a1b2c3d4e5f6   nginx:latest   \"/docker-entrypoint.…\"   2 weeks ago   Up 2 weeks   80/tcp    web-server\n")

        elif base_cmd == "git":
            return ("usage: git [--version] [--help] [-C <path>] [-c <name>=<value>]\n"
                    "           [--exec-path[=<path>]] [--html-path] [--man-path] [--info-path]\n"
                    "           [-p | --paginate | -P | --no-pager] [--no-replace-objects] [--bare]\n"
                    "           [--git-dir=<path>] [--work-tree=<path>] [--namespace=<name>]\n"
                    "           <command> [<args>]\n")
        return f"bash: {base_cmd}: command not found\n"

class ThreatIntelligence:
    def __init__(self):
        self.blocked_ips = set()
        self.geoip_city_reader = None
        self.load_threat_feeds()
        self.load_geoip_database()
        
    def load_threat_feeds(self):
        for feed in THREAT_FEEDS:
            try:
                response = requests.get(feed, timeout=10)
                for ip in re.findall(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', response.text, re.MULTILINE):
                    self.blocked_ips.add(ip)
            except Exception as e: print(f"[!] Failed to load threat feed {feed}: {e}")
            
    def load_geoip_database(self):
        if os.path.exists(GEOIP_CITY_DATABASE):
            try: self.geoip_city_reader = geoip2.database.Reader(GEOIP_CITY_DATABASE)
            except Exception as e: print(f"[!] Failed to load GeoIP City database: {e}")

    def get_city_location(self, ip):
        if not self.geoip_city_reader: return "Unknown"
        try:
            response = self.geoip_city_reader.city(ip)
            return f"{response.city.name or 'N/A'}, {response.country.iso_code or 'N/A'}"
        except geoip2.errors.AddressNotFoundError: return "Local/Private IP"
        except Exception: return "Unknown"
        
    def is_ip_blocked(self, ip):
        return ip in self.blocked_ips

class SessionState:
    def __init__(self):
        self.filesystem = CyberArmorPro.generate_fake_filesystem()
        self.cwd = "/root"
        self.command_log = []

class EidolonSSHServer:
    def __init__(self, threat_intel, enhancements):
        self.threat_intel = threat_intel
        self.enhancements = enhancements
        self.host = "0.0.0.0"
        self.ports = HONEYPOT_PORTS
        self.active_sessions = {}
        logging.basicConfig(filename="honeypot.log", level=logging.INFO, format='%(asctime)s|%(message)s')

    def start(self):
        print(f"[+] Starting {VERSION} (ID: {DEPLOYMENT_ID})")
        print(f"[*] Loaded {len(self.threat_intel.blocked_ips)} blocked IPs from threat intelligence.")
        for port in self.ports + list(range(DYNAMIC_PORT_RANGE[0], DYNAMIC_PORT_RANGE[1] + 1)):
            threading.Thread(target=self.listen_on_port, args=(port,), daemon=True).start()

    def listen_on_port(self, port):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind((self.host, port))
                sock.listen(MAX_CONNECTIONS)
                print(f"[*] Listening on port {port}")
                while True:
                    client, addr = sock.accept()
                    if self.threat_intel.is_ip_blocked(addr[0]):
                        client.close()
                        continue
                    session_id = str(uuid4())
                    self.active_sessions[session_id] = {'id': session_id, 'ip': addr[0], 'port': port, 'history': [], 'status': 'active', 'mapReady': False}
                    threading.Thread(target=self.handle_connection, args=(client, addr, port, session_id), daemon=True).start()
        except OSError as e:
            if "permission denied" in str(e).lower():
                 print(f"[!] ERROR on port {port}: Permission denied. Run as root/admin for ports < 1024.")
            else: print(f"[!] Failed to bind to port {port}: {e}")

    def _log_and_alert(self, event_type, ip, port, session_id, details="", is_critical=False):
        log_details = details if isinstance(details, str) else json.dumps(details)
        print(f"[{event_type}] IP:{ip}:{port} | {log_details}")
        logging.info(f"{event_type}|{ip}|{port}|{log_details}")
        if is_critical:
            with stats_lock: stats['critical_alerts'] += 1
        
        if session := self.active_sessions.get(session_id):
            message = details.get('command', details.get('message', details)) if isinstance(details, dict) else details
            event_payload = {'type': event_type, 'details': details, 'timestamp': datetime.now().isoformat()}
            session['history'].append(event_payload)
            send_event_to_ui(event_type, message, session_id, ip, port, details, is_critical)

    def end_session(self, session_id):
        if (session := self.active_sessions.get(session_id)) and session['status'] != 'ended':
            session['status'] = 'ended'
            session['mapReady'] = False
            self._log_and_alert("SESSION_END", session['ip'], session['port'], session_id, "Session terminated.")
            
            if history := session.get('history'):
                print(f"[ANALYSIS] Session {session_id} for {session['ip']} ended. Generating attack map.")
                command_history = [item for item in history if item.get('type') == 'SSH_COMMAND']
                threading.Thread(target=self.enhancements['visualizer'].generate_attack_map, 
                                 args=(session_id, command_history, session['ip']), 
                                 daemon=True).start()

    def handle_connection(self, client, addr, port, session_id):
        ip, _ = addr
        if not (session := self.active_sessions.get(session_id)): return
        try:
            session['location'] = self.threat_intel.get_city_location(ip)
            self._log_and_alert("CONNECT", ip, port, session_id, f"New connection (Location: {session['location']})")
            
            if banner := CyberArmorPro.generate_fake_banner(port): client.sendall(banner.encode())
            
            if port == 22: self.ssh_emulation(client, ip, session_id)
            else: self.generic_service_emulation(client, port, ip, session_id)
        except (ConnectionResetError, BrokenPipeError): pass
        except Exception as e:
            print(f"[ERROR] Unhandled exception in connection handler for {ip}:{port}: {e}")
        finally:
            self.end_session(session_id)
            client.close()

    def ssh_emulation(self, client, ip, session_id):
        session_state = SessionState()
        predictive_model = self.enhancements['predictive_modeler']
        client.settimeout(300) # 5 minute timeout for inactivity
        
        try:
            # *** FIX IMPLEMENTED HERE ***
            client.sendall(b"login as: ")
            username_raw = client.recv(1024).decode(errors='ignore').strip()
            username = username_raw[:20]  # Limit to 20 characters

            client.sendall(b"password: ")
            password_raw = client.recv(1024).decode(errors='ignore').strip()
            password = password_raw[:20]  # Limit to 20 characters
            # *** END OF FIX ***

            if not username and not password: # Attacker may have just connected and disconnected
                return

            self._log_and_alert("SSH_LOGIN_ATTEMPT", ip, 22, session_id, f"User: {username} Pass: {password}", is_critical=True)
            send_critical_alert_to_ui("Attacker gained shell access.", ip, self.active_sessions[session_id].get('location'))
            client.sendall(b"\nWelcome to Ubuntu 22.04.3 LTS (GNU/Linux 5.15.0-76-generic x86_64)\n\nroot@decoy-server:~# ")
            
            buffer = ""
            while True:
                if not (data := client.recv(1024)): break
                buffer += data.decode('utf-8', errors='ignore')
                if '\n' in buffer or '\r' in buffer:
                    command = buffer.strip()
                    buffer = ""
                    if command.lower() in ['exit', 'logout']:
                        break
                    if not command:
                        client.sendall(b"root@decoy-server:~# ")
                        continue
                    
                    session_state.command_log.append(command)
                    if predictions := predictive_model.predict_next_tactic(session_state.command_log):
                        self._log_and_alert("PREDICTIVE_ALERT", ip, 22, session_id, details={'predictions': predictions})
                    
                    response = CyberArmorPro.generate_fake_response(command, session_state)
                    self._log_and_alert("SSH_COMMAND", ip, 22, session_id, {'command': command, 'response': response})
                    client.sendall(response.encode())
                    client.sendall(b"root@decoy-server:~# ")
        except (ConnectionResetError, BrokenPipeError, socket.timeout):
            pass # These are expected ways for a session to end
        except Exception as e:
            print(f"[ERROR] Exception in SSH emulation for {ip}: {e}")


    def generic_service_emulation(self, client, port, ip, session_id):
        client.settimeout(60)
        while True:
            try:
                if not (data := client.recv(1024)): break
                self._log_and_alert(f"GENERIC_INTERACTION", ip, port, session_id, data.decode(errors='ignore').strip())
            except (ConnectionResetError, BrokenPipeError, socket.timeout): break

def enhance_honeypot():
    return {'visualizer': AttackPathVisualizer(), 'predictive_modeler': PredictiveThreatModeler()}

def check_geoip_databases():
    if not os.path.exists(GEOIP_CITY_DATABASE):
        print("\n[!] WARNING: GeoIP Databases Missing")
        print("="*60)
        print(f"Geolocation requires '{GEOIP_CITY_DATABASE}'.")
        print("Download from MaxMind and place in the script's directory.")
        print("➡️  Honeypot will run, but all locations will be 'Unknown'.")
        print("="*60 + "\n")

if __name__ == "__main__":
    try:
        check_geoip_databases()
        if not os.path.exists(ATTACK_MAP_DIR): os.makedirs(ATTACK_MAP_DIR)

        web_thread = threading.Thread(target=lambda: socketio.run(app, host='0.0.0.0', port=5000, allow_unsafe_werkzeug=True, log_output=False), daemon=True)
        web_thread.start()
        print("[+] EIDOLON C3 Dashboard starting on http://localhost:5000")
        
        threading.Timer(2, lambda: webbrowser.open_new_tab("http://localhost:5000")).start()

        threat_intel = ThreatIntelligence()
        enhancements = enhance_honeypot()
        
        honeypot_instance = EidolonSSHServer(threat_intel, enhancements)
        honeypot_instance.start()
        
        while True: time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n[!] Shutdown initiated...")
        if honeypot_instance:
            for session_id in list(honeypot_instance.active_sessions.keys()):
                honeypot_instance.end_session(session_id)
        sys.exit(0)
    except Exception as e:
        import traceback
        print(f"[!] CRITICAL ERROR: {e}")
        traceback.print_exc()
        sys.exit(1)
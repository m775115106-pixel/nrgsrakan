# ==================================================
# ONI Bot Manager - الإصدار الاحترافي الكامل
# Pro v5.0 - ملف واحد شامل
# المطور: ONI | واتساب: 775115106
# ==================================================
import os
import base64
import subprocess
import tempfile
import zipfile
import time
import json
import shutil
import threading
import re
import sys
import platform
from pathlib import Path
from datetime import datetime
from flask import Flask, request, jsonify, Response

app = Flask(__name__)

# ============ الإعدادات العامة ============
WORK_DIR = Path(tempfile.gettempdir()) / "oni-bots"
WORK_DIR.mkdir(exist_ok=True)

UPLOAD_DIR = WORK_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

LOGS_DIR = WORK_DIR / "logs"
LOGS_DIR.mkdir(exist_ok=True)

CONFIG_FILE = WORK_DIR / "config.json"

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
ALLOWED_EXTENSIONS = ['.py', '.js', '.php', '.zip', '.json', '.txt', '.sh']
SUPPORTED_RUNTIMES = ['.py', '.js', '.php']

bots = {}
bots_lock = threading.Lock()

# ============ دوال مساعدة ============

def get_timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def get_arabic_time():
    return datetime.now().strftime("%I:%M:%S %p")

def safe_filename(name):
    name = re.sub(r'[^\w\.\-\u0600-\u06FF]', '_', name)
    return name[:100]

def log_to_file(bot_id, message):
    try:
        log_file = LOGS_DIR / f"{bot_id}.log"
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(f"[{get_timestamp()}] {message}\n")
    except Exception:
        pass

def read_recent_logs(bot_id, limit=50):
    try:
        log_file = LOGS_DIR / f"{bot_id}.log"
        if not log_file.exists():
            return []
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        return lines[-limit:]
    except Exception:
        return []

def detect_runtime(file_path):
    ext = Path(file_path).suffix.lower()
    runtime_map = {
        '.py': ['python3', str(file_path)],
        '.js': ['node', str(file_path)],
        '.php': ['php', str(file_path)],
    }
    return runtime_map.get(ext)

def check_runtime_available(cmd):
    try:
        result = subprocess.run([cmd, '--version'], capture_output=True, timeout=5)
        return result.returncode == 0
    except Exception:
        return False

def read_process_output(proc, bot_id, stream_type):
    try:
        for line in iter(proc.stdout.readline, ''):
            if not line:
                break
            line = line.rstrip()
            if line:
                log_to_file(bot_id, f"[{stream_type}] {line}")
    except Exception:
        pass

def cleanup_old_files(max_age_hours=24):
    try:
        now = time.time()
        for item in UPLOAD_DIR.iterdir():
            if item.is_file():
                age = now - item.stat().st_mtime
                if age > max_age_hours * 3600:
                    try:
                        item.unlink()
                    except Exception:
                        pass
    except Exception:
        pass

def save_config(config):
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def load_config():
    try:
        if CONFIG_FILE.exists():
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception:
        pass
    return {}

def get_system_info():
    try:
        return {
            'platform': platform.system(),
            'python': platform.python_version(),
            'cpu_count': os.cpu_count(),
            'work_dir': str(WORK_DIR),
            'time': get_timestamp(),
        }
    except Exception:
        return {}

# ============ HTML PAGE ============
HTML_PAGE = r'''<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ONI Bot Manager - Pro v5.0</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
:root{
  --bg1:#050914;--bg2:#0b1224;--card:#0f1830;--card2:#131e3a;--line:#1e2f5c;
  --neon1:#00e5ff;--neon2:#7c4dff;--neon3:#00ffa3;--neon4:#ff2e63;
  --txt:#eaf2ff;--muted:#8ea3c4;
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{
  margin:0;padding:14px;font-family:'Segoe UI',Tahoma,sans-serif;color:var(--txt);
  background:
    radial-gradient(circle at 15% 0%,rgba(0,229,255,.16),transparent 45%),
    radial-gradient(circle at 85% 10%,rgba(124,77,255,.18),transparent 45%),
    radial-gradient(circle at 50% 100%,rgba(0,255,163,.12),transparent 50%),
    linear-gradient(180deg,var(--bg1),var(--bg2));
  min-height:100vh;padding-bottom:90px;
}
.hero{
  position:relative;text-align:center;padding:22px 14px 18px;border-radius:22px;
  background:linear-gradient(145deg,rgba(0,229,255,.08),rgba(124,77,255,.10));
  border:1px solid rgba(0,229,255,.25);
  box-shadow:0 0 30px rgba(0,229,255,.12);
  overflow:hidden;margin-bottom:18px;
}
.hero::before{
  content:"";position:absolute;inset:-2px;
  background:conic-gradient(from 0deg,transparent,#00e5ff,transparent 30%,#7c4dff,transparent 65%,#00ffa3,transparent);
  animation:spin 8s linear infinite;opacity:.35;filter:blur(14px);z-index:0;
}
@keyframes spin{to{transform:rotate(360deg)}}
.hero>*{position:relative;z-index:1}
.avatar{
  width:96px;height:96px;border-radius:50%;object-fit:cover;
  border:3px solid #00e5ff;
  box-shadow:0 0 25px rgba(0,229,255,.7);
  animation:pulse 2.4s ease-in-out infinite;
}
@keyframes pulse{
  0%,100%{box-shadow:0 0 20px rgba(0,229,255,.6)}
  50%{box-shadow:0 0 38px rgba(0,229,255,.95)}
}
.hero h1{
  margin:12px 0 4px;font-size:23px;font-weight:800;
  background:linear-gradient(90deg,#00e5ff,#7c4dff,#00ffa3);
  -webkit-background-clip:text;background-clip:text;color:transparent;
}
.hero p{margin:0;font-size:12.5px;color:var(--muted)}
.badge{
  display:inline-block;margin-top:10px;padding:5px 14px;border-radius:999px;
  font-size:11px;font-weight:700;
  background:linear-gradient(90deg,rgba(0,229,255,.18),rgba(0,255,163,.18));
  border:1px solid rgba(0,255,163,.45);color:#00ffa3;
}
.card{
  background:linear-gradient(160deg,var(--card),var(--card2));
  border:1px solid var(--line);border-radius:18px;
  padding:16px;margin-bottom:14px;
  box-shadow:0 8px 24px rgba(0,0,0,.35);
}
.sec-title{
  display:flex;align-items:center;gap:8px;
  font-size:14.5px;font-weight:800;margin-bottom:14px;color:#fff;
}
.sec-title .dot{
  width:9px;height:9px;border-radius:50%;
  background:linear-gradient(90deg,#00e5ff,#00ffa3);
  box-shadow:0 0 10px #00e5ff;
}
.sec-title .num{
  margin-right:auto;font-size:11px;color:var(--muted);
  background:rgba(0,229,255,.1);padding:3px 10px;border-radius:999px;
  border:1px solid rgba(0,229,255,.25);
}
.upload{
  border:2px dashed rgba(0,229,255,.55);border-radius:14px;
  padding:24px 14px;text-align:center;cursor:pointer;
  transition:.3s;background:rgba(0,229,255,.04);
}
.upload:hover{background:rgba(0,229,255,.12);border-color:#00e5ff}
.upload .ico{font-size:34px;display:block;margin-bottom:8px}
.upload .t{font-size:14px;font-weight:700;color:#fff}
.upload .s{font-size:11.5px;color:var(--muted);margin-top:4px}
.file-pill{
  margin-top:12px;padding:10px 14px;border-radius:12px;
  background:rgba(0,255,163,.1);border:1px solid rgba(0,255,163,.4);
  color:#00ffa3;font-size:12.5px;display:none;
  align-items:center;gap:8px;word-break:break-all;
}
.file-pill.show{display:flex}
.field{margin-bottom:11px}
.field label{
  display:block;font-size:11.5px;color:var(--muted);
  margin-bottom:5px;font-weight:600;
}
.field input{
  width:100%;padding:12px 14px;border-radius:11px;
  border:1px solid var(--line);background:#0a1223;color:#fff;
  font-size:13.5px;outline:none;font-family:inherit;
}
.field input:focus{
  border-color:#00e5ff;
  box-shadow:0 0 0 3px rgba(0,229,255,.15);
}
.btn{
  width:100%;padding:13px;border:none;border-radius:12px;
  font-size:14px;font-weight:800;cursor:pointer;color:#fff;font-family:inherit;
  background:linear-gradient(90deg,#0052d4,#4364f7,#6fb1fc);
  box-shadow:0 6px 18px rgba(67,100,247,.4);
  transition:.25s;margin-top:10px;
  display:flex;align-items:center;justify-content:center;gap:8px;
}
.btn:active{transform:scale(.97)}
.btn.green{background:linear-gradient(90deg,#00b894,#00ffa3);color:#04231a}
.btn.red{background:linear-gradient(90deg,#c9184a,#ff2e63)}
.btn.purple{background:linear-gradient(90deg,#5b2eff,#7c4dff,#b388ff)}
.btn.ghost{background:transparent;border:1.5px solid var(--line);color:var(--muted);box-shadow:none}
.btn:disabled{opacity:.5;cursor:not-allowed}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.grid2 .btn{margin-top:0}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:9px;margin-bottom:14px}
.stat{
  background:linear-gradient(160deg,var(--card),var(--card2));
  border:1px solid var(--line);border-radius:14px;
  padding:12px 8px;text-align:center;
}
.stat .v{font-size:19px;font-weight:900}
.stat .k{font-size:10.5px;color:var(--muted);margin-top:3px}
.stat.s1 .v{color:#00e5ff}
.stat.s2 .v{color:#00ffa3}
.stat.s3 .v{color:#7c4dff}
.console{
  background:#050a15;border:1px solid var(--line);
  border-radius:12px;padding:12px;height:180px;overflow-y:auto;
  font-family:'Courier New',monospace;font-size:11.5px;
  line-height:1.7;color:#00ffa3;
}
.console .err{color:#ff2e63}
.console .info{color:#00e5ff}
.console .warn{color:#ffb703}
.console::-webkit-scrollbar{width:5px}
.console::-webkit-scrollbar-thumb{background:#1e2f5c;border-radius:10px}
.switch-row{
  display:flex;align-items:center;justify-content:space-between;
  padding:11px 0;border-bottom:1px solid rgba(30,47,92,.5);
}
.switch-row:last-child{border-bottom:none}
.switch-row .lbl{font-size:13px;font-weight:600}
.switch{position:relative;width:46px;height:26px;flex-shrink:0}
.switch input{opacity:0;width:0;height:0}
.slider{
  position:absolute;inset:0;cursor:pointer;border-radius:99px;
  background:#1a2744;transition:.3s;border:1px solid var(--line);
}
.slider::before{
  content:"";position:absolute;height:18px;width:18px;
  left:3px;top:3px;background:#8ea3c4;border-radius:50%;
  transition:.3s;
}
.switch input:checked + .slider{
  background:linear-gradient(90deg,#00b894,#00ffa3);
  border-color:#00ffa3;
  box-shadow:0 0 14px rgba(0,255,163,.5);
}
.switch input:checked + .slider::before{
  transform:translateX(20px);background:#04231a;
}
.fab{
  position:fixed;bottom:18px;left:18px;z-index:99;
  width:58px;height:58px;border-radius:50%;
  background:linear-gradient(135deg,#25d366,#128c7e);
  display:flex;align-items:center;justify-content:center;
  box-shadow:0 8px 24px rgba(37,211,102,.55);
  animation:float 3s ease-in-out infinite;
  text-decoration:none;
}
@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}
.fab svg{width:30px;height:30px;fill:#fff}
.dev-bar{
  text-align:center;padding:16px 10px 6px;
  font-size:12px;color:var(--muted);
}
.dev-bar a{color:#00e5ff;text-decoration:none;font-weight:700}
.toast{
  position:fixed;top:16px;left:50%;transform:translateX(-50%) translateY(-120px);
  background:linear-gradient(90deg,#0052d4,#4364f7);
  color:#fff;padding:12px 22px;border-radius:12px;
  font-size:13px;font-weight:700;z-index:200;
  box-shadow:0 8px 24px rgba(0,0,0,.4);
  transition:.35s cubic-bezier(.34,1.56,.64,1);
  max-width:90%;text-align:center;
}
.toast.show{transform:translateX(-50%) translateY(0)}
.toast.ok{background:linear-gradient(90deg,#00b894,#00ffa3);color:#04231a}
.toast.err{background:linear-gradient(90deg,#c9184a,#ff2e63)}
</style>
</head>
<body>

<div class="hero">
  <img class="avatar" src="https://i.ibb.co/6bc4ba9c.jpg" alt="ONI">
  <h1>ONI Bot Manager</h1>
  <p>لوحة التحكم الاحترافية لإدارة بوتات تيليجرام</p>
  <div class="badge">⚡ نسخة Pro v5.0</div>
</div>

<div class="stats">
  <div class="stat s1"><div class="v" id="stFiles">0</div><div class="k">الملفات</div></div>
  <div class="stat s2"><div class="v" id="stStatus">جاهز</div><div class="k">الحالة</div></div>
  <div class="stat s3"><div class="v" id="stTime">0s</div><div class="k">التشغيل</div></div>
</div>

<div class="card">
  <div class="sec-title"><span class="dot"></span> رفع ملف البوت <span class="num">الخطوة ١</span></div>
  <div class="upload" onclick="document.getElementById('fileInput').click()">
    <span class="ico">📦</span>
    <div class="t">اضغط لاختيار ملف المشروع</div>
    <div class="s">zip · py · js · php · json</div>
    <input type="file" id="fileInput" style="display:none" onchange="handleFile(this)">
  </div>
  <div class="file-pill" id="filePill"><span>✅</span><span id="filePillText"></span></div>
  <div class="grid2" style="margin-top:12px">
    <button class="btn purple" id="btnScan" onclick="scanFile()" disabled>🔍 فحص</button>
    <button class="btn ghost" id="btnPreview" onclick="previewFile()" disabled>👁️ مشاهدة</button>
  </div>
</div>

<div class="card">
  <div class="sec-title"><span class="dot"></span> بيانات البوت <span class="num">الخطوة ٢</span></div>
  <div class="field"><label>اسم البوت</label><input id="botName" placeholder="ONI Bot"></div>
  <div class="field"><label>اسم المطور</label><input id="devName" placeholder="اسمك"></div>
  <div class="field"><label>يوزر المطور</label><input id="devUser" placeholder="@username"></div>
  <div class="field"><label>آيدي المطور</label><input id="devId" placeholder="123456789" inputmode="numeric"></div>
  <div class="field"><label>قنوات الاشتراك</label><input id="channels" placeholder="@ch1 -1001234567"></div>
  <button class="btn ghost" onclick="previewChanges()">🔎 معاينة التغييرات</button>
</div>

<div class="card">
  <div class="sec-title"><span class="dot"></span> التحكم بالبوت <span class="num">الخطوة ٣</span></div>
  <div class="grid2">
    <button class="btn green" id="btnStart" onclick="startBot()" disabled>▶️ تشغيل</button>
    <button class="btn red" id="btnStop" onclick="stopBot()" disabled>⏹️ إيقاف</button>
  </div>
  <button class="btn purple" id="btnRestart" onclick="restartBot()" disabled style="margin-top:10px">🔄 إعادة تشغيل</button>
  <div class="switch-row" style="margin-top:8px">
    <span class="lbl">🚀 تشغيل تلقائي بعد الرفع</span>
    <label class="switch"><input type="checkbox" id="autoStart" checked><span class="slider"></span></label>
  </div>
  <div class="switch-row">
    <span class="lbl">🛡️ الحماية من التوقف</span>
    <label class="switch"><input type="checkbox" id="autoHeal" checked><span class="slider"></span></label>
  </div>
  <div class="switch-row">
    <span class="lbl">📡 استضافة جاهزة (Always On)</span>
    <label class="switch"><input type="checkbox" id="hosting" checked><span class="slider"></span></label>
  </div>
</div>

<div class="card">
  <div class="sec-title"><span class="dot"></span> سجل مباشر <span class="num">LIVE</span></div>
  <div class="console" id="console"><div class="info">[ONI] النظام جاهز... في انتظار رفع الملف</div></div>
  <button class="btn ghost" onclick="clearConsole()" style="margin-top:10px">🧹 مسح السجل</button>
</div>

<div class="dev-bar">
  تطوير <a href="https://wa.me/775115106" target="_blank">المطور ONI</a> • 
  <a href="https://wa.me/775115106" target="_blank">📱 واتساب: 775115106</a>
</div>

<a class="fab" href="https://wa.me/775115106" target="_blank" title="تواصل عبر واتساب">
<svg viewBox="0 0 24 24"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/></svg>
</a>

<div class="toast" id="toast"></div>

<script>
const API = window.location.origin;
Telegram.WebApp.ready();
Telegram.WebApp.expand();

const $ = id => document.getElementById(id);
let currentFile = null;
let currentFileBase64 = null;
let currentBotId = null;
let timerInt = null;
let startTime = 0;

function toast(msg, type){
  const t = $('toast'); t.textContent = msg;
  t.className = 'toast show ' + (type || '');
  clearTimeout(t._tm);
  t._tm = setTimeout(() => t.className = 'toast ' + (type || ''), 2600);
}

function log(msg, cls){
  const c = $('console');
  const d = document.createElement('div');
  d.className = cls || 'info';
  d.textContent = '[' + new Date().toLocaleTimeString('ar') + '] ' + msg;
  c.appendChild(d);
  c.scrollTop = c.scrollHeight;
}

function clearConsole(){
  $('console').innerHTML = '<div class="info">[ONI] تم مسح السجل</div>';
}

function handleFile(input){
  if (!input.files.length) return;
  currentFile = input.files[0];
  $('filePillText').textContent = currentFile.name + ' • ' + (currentFile.size / 1024).toFixed(1) + ' KB';
  $('filePill').classList.add('show');
  $('stFiles').textContent = '1';
  $('btnScan').disabled = false;
  $('btnPreview').disabled = false;
  $('btnStart').disabled = false;

  const reader = new FileReader();
  reader.onload = e => {
    currentFileBase64 = e.target.result.split(',')[1];
    log('✅ تم تحميل الملف: ' + currentFile.name, 'info');
    if ($('autoStart').checked) {
      setTimeout(() => startBot(), 900);
    }
  };
  reader.readAsDataURL(currentFile);
  toast('✅ الملف جاهز', 'ok');
}

async function scanFile(){
  if (!currentFileBase64) { toast('⚠️ ارفع ملف أولاً', 'err'); return; }
  toast('🔍 جاري الفحص...');
  log('🔍 فحص الملف...', 'warn');
  try {
    const res = await fetch(API + '/api/scan', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        fileName: currentFile.name,
        fileContent: currentFileBase64
      })
    });
    const data = await res.json();
    log('📊 الحجم: ' + data.size, 'info');
    log('🧩 النوع: ' + data.extension, 'info');
    Object.entries(data.checks).forEach(p => log(p[0] + ': ' + p[1], 'info'));
    toast(data.ok ? '✅ الفحص سليم' : '⚠️ يوجد تحذير', data.ok ? 'ok' : 'err');
  } catch(e){
    log('❌ فشل الاتصال: ' + e.message, 'err');
    toast('❌ فشل الاتصال', 'err');
  }
}

function previewFile(){
  if (!currentFile) { toast('⚠️ ارفع ملف', 'err'); return; }
  if (currentFile.size < 50000) {
    const reader = new FileReader();
    reader.onload = e => {
      log('📄 المحتوى: ' + e.target.result.substring(0, 300).replace(/\n/g, ' '), 'info');
    };
    reader.readAsText(currentFile);
  } else {
    log('⚠️ الملف كبير - المعاينة غير متاحة', 'warn');
  }
  toast('👁️ المعاينة');
}

function previewChanges(){
  const data = {
    botName: $('botName').value || '—',
    devName: $('devName').value || '—',
    devUser: $('devUser').value || '—',
    devId: $('devId').value || '—',
    channels: $('channels').value || '—'
  };
  log('═════ معاينة التغييرات ═════', 'info');
  log('اسم البوت: ' + data.botName, 'info');
  log('اسم المطور: ' + data.devName, 'info');
  log('يوزر المطور: ' + data.devUser, 'info');
  log('آيدي المطور: ' + data.devId, 'info');
  log('القنوات: ' + data.channels, 'info');
  toast('🔎 تم عرض التغييرات');
}

async function startBot(){
  if (!currentFileBase64) { toast('⚠️ ارفع ملف أولاً', 'err'); return; }
  $('btnStart').disabled = true;
  toast('🚀 جاري التشغيل...');
  log('🚀 إرسال الملف للسيرفر...', 'info');

  const config = {
    BOT_NAME: $('botName').value || 'ONI Bot',
    DEV_NAME: $('devName').value || 'ONI',
    DEV_USER: $('devUser').value || '',
    DEV_ID: $('devId').value || '',
    CHANNELS: $('channels').value || ''
  };

  try {
    const res = await fetch(API + '/api/start', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        fileName: currentFile.name,
        fileContent: currentFileBase64,
        config: config
      })
    });
    const data = await res.json();
    if (!data.ok) throw new Error(data.error || 'فشل');

    currentBotId = data.botId;
    $('stStatus').textContent = 'يعمل';
    $('stStatus').style.color = '#00ffa3';
    log('✔️ البوت يعمل! PID: ' + data.pid, 'info');
    toast('▶️ البوت شغال الآن!', 'ok');

    $('btnStop').disabled = false;
    $('btnRestart').disabled = false;

    startTime = Date.now();
    clearInterval(timerInt);
    timerInt = setInterval(() => {
      $('stTime').textContent = Math.floor((Date.now() - startTime) / 1000) + 's';
    }, 1000);
  } catch(e){
    log('❌ ' + e.message, 'err');
    toast('❌ فشل التشغيل', 'err');
    $('btnStart').disabled = false;
  }
}

async function stopBot(){
  if (!currentBotId) { toast('لا يوجد بوت شغال'); return; }
  try {
    await fetch(API + '/api/stop', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ botId: currentBotId })
    });
    currentBotId = null;
    clearInterval(timerInt);
    $('stStatus').textContent = 'متوقف';
    $('stStatus').style.color = '#ff2e63';
    $('stTime').textContent = '0s';
    $('btnStart').disabled = false;
    $('btnStop').disabled = true;
    $('btnRestart').disabled = true;
    log('⏹️ تم إيقاف البوت', 'err');
    toast('⏹️ تم الإيقاف', 'err');
  } catch(e){
    log('❌ ' + e.message, 'err');
  }
}

async function restartBot(){
  if (!currentBotId) { toast('لا يوجد بوت شغال'); return; }
  log('🔄 إعادة تشغيل...', 'warn');
  try {
    await fetch(API + '/api/restart', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ botId: currentBotId })
    });
    startTime = Date.now();
    log('✔️ تم إعادة التشغيل', 'info');
    toast('🔄 تم إعادة التشغيل', 'ok');
  } catch(e){
    log('❌ ' + e.message, 'err');
  }
}

setInterval(async () => {
  if (currentBotId) {
    try {
      const res = await fetch(API + '/api/status');
      const data = await res.json();
      const bot = data.bots.find(b => b.botId === currentBotId);
      if (!bot || !bot.running) {
        log('⚠️ البوت توقف تلقائياً', 'warn');
        toast('⚠️ البوت توقف', 'err');
        currentBotId = null;
        $('stStatus').textContent = 'متوقف';
        $('stStatus').style.color = '#ff2e63';
        $('btnStart').disabled = false;
        $('btnStop').disabled = true;
        $('btnRestart').disabled = true;
      }
    } catch(e) {}
  }
}, 10000);
</script>
</body>
</html>'''

# ============ API Routes ============

@app.route('/')
def index():
    return Response(HTML_PAGE, mimetype='text/html')

@app.route('/api/scan', methods=['POST'])
def scan():
    try:
        data = request.get_json()
        file_name = data.get('fileName')
        file_content = data.get('fileContent')
        if not file_name or not file_content:
            return jsonify({'ok': False, 'error': 'ملف مفقود'}), 400
        raw = base64.b64decode(file_content)
        size_kb = f"{len(raw)/1024:.2f}"
        ext = os.path.splitext(file_name)[1].lower()
        ext_ok = ext in ALLOWED_EXTENSIONS
        size_ok = len(raw) < MAX_FILE_SIZE
        safe_ok = b'rm -rf /' not in raw
        checks = {
            'الحجم': '✅ سليم' if size_ok else '❌ كبير جداً',
            'النوع': '✅ مدعوم' if ext_ok else '❌ غير مدعوم',
            'الأمان': '✅ نظيف' if safe_ok else '⚠️ مشبوه'
        }
        return jsonify({
            'ok': size_ok and ext_ok and safe_ok,
            'fileName': file_name,
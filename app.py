# ONI Bot Manager - نسخة كاملة مختصرة
# المطور: ONI | واتساب: 775115106
import os, base64, subprocess, tempfile, zipfile, time
from pathlib import Path
from flask import Flask, request, jsonify, Response

app = Flask(__name__)
WORK_DIR = Path(tempfile.gettempdir()) / "oni-bots"
WORK_DIR.mkdir(exist_ok=True)
bots = {}

HTML = r'''<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ONI Bot Manager</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
body{margin:0;padding:14px;font-family:Tahoma;color:#fff;min-height:100vh;
background:linear-gradient(180deg,#050914,#0b1224)}
.hero{text-align:center;padding:20px;border-radius:20px;margin-bottom:16px;
background:linear-gradient(145deg,rgba(0,229,255,.1),rgba(124,77,255,.1));
border:1px solid rgba(0,229,255,.3)}
.hero h1{margin:8px 0;background:linear-gradient(90deg,#00e5ff,#7c4dff,#00ffa3);
-webkit-background-clip:text;color:transparent;font-size:22px}
.card{background:#0f1830;border:1px solid #1e2f5c;border-radius:16px;
padding:16px;margin-bottom:12px}
.sec{color:#00e5ff;font-weight:800;margin-bottom:12px;font-size:14px}
.upload{border:2px dashed #00e5ff;border-radius:12px;padding:20px;
text-align:center;cursor:pointer;background:rgba(0,229,255,.05)}
input[type=text]{width:100%;padding:11px;margin:6px 0;border-radius:10px;
border:1px solid #1e2f5c;background:#0a1223;color:#fff;box-sizing:border-box}
.btn{width:100%;padding:12px;border:none;border-radius:10px;font-weight:800;
cursor:pointer;color:#fff;margin-top:8px;font-size:14px;
background:linear-gradient(90deg,#0052d4,#4364f7)}
.btn.green{background:linear-gradient(90deg,#00b894,#00ffa3);color:#04231a}
.btn.red{background:linear-gradient(90deg,#c9184a,#ff2e63)}
.btn.purple{background:linear-gradient(90deg,#5b2eff,#7c4dff)}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.console{background:#050a15;border:1px solid #1e2f5c;border-radius:10px;
padding:10px;height:140px;overflow-y:auto;font-family:monospace;
font-size:11px;color:#00ffa3;line-height:1.6}
.fab{position:fixed;bottom:18px;left:18px;width:56px;height:56px;
border-radius:50%;background:linear-gradient(135deg,#25d366,#128c7e);
display:flex;align-items:center;justify-content:center;
text-decoration:none;box-shadow:0 6px 20px rgba(37,211,102,.5);font-size:24px}
.dev{text-align:center;padding:12px;font-size:12px;color:#8ea3c4}
.dev a{color:#00e5ff;text-decoration:none;font-weight:700}
</style></head><body>

<div class="hero">
  <h1>ONI Bot Manager</h1>
  <p style="color:#8ea3c4;font-size:12px">لوحة التحكم الاحترافية</p>
</div>

<div class="card">
  <div class="sec">📦 الخطوة ١ - رفع الملف</div>
  <div class="upload" onclick="document.getElementById('f').click()">
    <div style="font-size:32px">📁</div>
    <div>اضغط لاختيار ملف البوت</div>
    <div style="font-size:11px;color:#8ea3c4">zip · py · js · php</div>
    <input type="file" id="f" style="display:none" onchange="pick(this)">
  </div>
  <div id="fname" style="color:#00ffa3;font-size:12px;margin-top:8px"></div>
  <div class="grid" style="margin-top:8px">
    <button class="btn purple" id="bScan" onclick="scan()" disabled>🔍 فحص</button>
    <button class="btn" id="bPrev" onclick="prev()" disabled>👁️ مشاهدة</button>
  </div>
</div>

<div class="card">
  <div class="sec">📝 الخطوة ٢ - البيانات</div>
  <input type="text" id="botName" placeholder="اسم البوت">
  <input type="text" id="devName" placeholder="اسم المطور">
  <input type="text" id="devUser" placeholder="يوزر المطور @user">
  <input type="text" id="devId" placeholder="آيدي المطور">
  <input type="text" id="channels" placeholder="قنوات الاشتراك">
</div>

<div class="card">
  <div class="sec">⚙️ الخطوة ٣ - التحكم</div>
  <div class="grid">
    <button class="btn green" id="bStart" onclick="start()" disabled>▶️ تشغيل</button>
    <button class="btn red" id="bStop" onclick="stop()" disabled>⏹️ إيقاف</button>
  </div>
  <button class="btn purple" id="bRest" onclick="restart()" disabled style="margin-top:8px">🔄 إعادة تشغيل</button>
</div>

<div class="card">
  <div class="sec">📊 السجل المباشر</div>
  <div class="console" id="log"><div style="color:#00e5ff">[ONI] النظام جاهز</div></div>
</div>

<div class="dev">
  تطوير <a href="https://wa.me/775115106">المطور ONI</a> • 
  <a href="https://wa.me/775115106">📱 775115106</a>
</div>

<a class="fab" href="https://wa.me/775115106" target="_blank">💬</a>

<script>
const API=location.origin;
let file=null,b64=null,botId=null;
const $=id=>document.getElementById(id);
function log(m,c){const d=document.createElement('div');d.style.color=c||'#00ffa3';
d.textContent='['+new Date().toLocaleTimeString('ar')+'] '+m;
$('log').appendChild(d);$('log').scrollTop=$('log').scrollHeight;}
function pick(i){if(!i.files.length)return;file=i.files[0];
$('fname').textContent='✅ '+file.name+' ('+(file.size/1024).toFixed(1)+' KB)';
$('bScan').disabled=false;$('bPrev').disabled=false;$('bStart').disabled=false;
const r=new FileReader();r.onload=e=>{b64=e.target.result.split(',')[1];
log('✅ تم تحميل: '+file.name,'#00ffa3');};r.readAsDataURL(file);}
async function scan(){if(!b64)return;log('🔍 فحص...','#ffb703');
try{const r=await fetch(API+'/api/scan',{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({fileName:file.name,fileContent:b64})});
const d=await r.json();log('الحجم: '+d.size,'#00e5ff');
Object.entries(d.checks).forEach(p=>log(p[0]+': '+p[1],'#00e5ff'));}
catch(e){log('❌ '+e.message,'#ff2e63');}}
function prev(){if(!file)return;if(file.size<50000){
const r=new FileReader();r.onload=e=>log('📄 '+e.target.result.substring(0,250),'#00e5ff');
r.readAsText(file);}else log('⚠️ الملف كبير','#ffb703');}
async function start(){if(!b64)return;$('bStart').disabled=true;
log('🚀 جاري التشغيل...','#00e5ff');
try{const r=await fetch(API+'/api/start',{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({fileName:file.name,fileContent:b64,
config:{BOT_NAME:$('botName').value,DEV_NAME:$('devName').value,
DEV_USER:$('devUser').value,DEV_ID:$('devId').value,CHANNELS:$('channels').value}})});
const d=await r.json();if(!d.ok)throw new Error(d.error);
botId=d.botId;log('✔️ البوت يعمل! PID: '+d.pid,'#00ffa3');
$('bStop').disabled=false;$('bRest').disabled=false;}
catch(e){log('❌ '+e.message,'#ff2e63');$('bStart').disabled=false;}}
async function stop(){if(!botId)return;
await fetch(API+'/api/stop',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({botId:botId})});
botId=null;log('⏹️ تم الإيقاف','#ff2e63');
$('bStart').disabled=false;$('bStop').disabled=true;$('bRest').disabled=true;}
async function restart(){if(!botId)return;
await fetch(API+'/api/restart',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({botId:botId})});
log('🔄 تم إعادة التشغيل','#00ffa3');}
</script></body></html>'''

@app.route('/')
def index():
    return Response(HTML, mimetype='text/html')

@app.route('/api/scan', methods=['POST'])
def scan():
    try:
        d = request.get_json()
        raw = base64.b64decode(d.get('fileContent', ''))
        fn = d.get('fileName', '')
        ext = os.path.splitext(fn)[1].lower()
        checks = {
            'الحجم': '✅ سليم' if len(raw) < 50*1024*1024 else '❌ كبير',
            'النوع': '✅ مدعوم' if ext in ['.py','.js','.php','.zip'] else '❌ غير مدعوم',
            'الأمان': '✅ نظيف' if b'rm -rf /' not in raw else '⚠️ مشبوه'
        }
        return jsonify({'ok': all('✅' in v for v in checks.values()),
                       'fileName': fn, 'size': f"{len(raw)/1024:.2f} KB",
                       'extension': ext, 'checks': checks})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500

@app.route('/api/start', methods=['POST'])
def start():
    try:
        d = request.get_json()
        fn = d.get('fileName', '')
        raw = base64.b64decode(d.get('fileContent', ''))
        cfg = d.get('config', {})
        bid = 'bot_' + str(int(time.time()*1000))
        fpath = WORK_DIR / f"{bid}_{fn}"
        fpath.write_bytes(raw)
        run = fpath
        if fn.endswith('.zip'):
            zdir = WORK_DIR / bid
            zdir.mkdir(exist_ok=True)
            with zipfile.ZipFile(fpath) as z:
                z.extractall(zdir)
            entries = [f for f in os.listdir(zdir) if f.endswith(('.py','.js','.php'))]
            if not entries:
                return jsonify({'ok': False, 'error': 'لا يوجد ملف تشغيل'}), 400
            run = zdir / entries[0]
        ext = run.suffix.lower()
        cmds = {'.py': ['python3', str(run)], '.js': ['node', str(run)],
                '.php': ['php', str(run)]}
        if ext not in cmds:
            return jsonify({'ok': False, 'error': 'نوع غير مدعوم'}), 400
        env = os.environ.copy()
        env.update({k: str(v) for k, v in cfg.items() if v})
        proc = subprocess.Popen(cmds[ext], cwd=str(run.parent), env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        bots[bid] = {'proc': proc, 'file': str(run), 'cmd': cmds[ext],
                     'config': cfg, 'started': time.time()}
        return jsonify({'ok': True, 'botId': bid, 'pid': proc.pid})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500

@app.route('/api/stop', methods=['POST'])
def stop():
    bid = request.get_json().get('botId')
    b = bots.get(bid)
    if not b:
        return jsonify({'ok': False, 'error': 'غير موجود'}), 404
    try: b['proc'].terminate()
    except: pass
    bots.pop(bid, None)
    return jsonify({'ok': True})

@app.route('/api/restart', methods=['POST'])
def restart():
    bid = request.get_json().get('botId')
    b = bots.get(bid)
    if not b:
        return jsonify({'ok': False, 'error': 'غير موجود'}), 404
    try: b['proc'].terminate()
    except: pass
    time.sleep(1)
    env = os.environ.copy()
    env.update({k: str(v) for k, v in b['config'].items() if v})
    b['proc'] = subprocess.Popen(b['cmd'], cwd=str(Path(b['file']).parent),
                                 env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return jsonify({'ok': True})

@app.route('/api/status')
def status():
    return jsonify({'bots': [{'botId': k, 'running': v['proc'].poll() is None,
                              'uptime': str(int(time.time()-v['started']))+'s'}
                             for k, v in bots.items()],
                    'count': len(bots)})

@app.route('/health')
def health():
    return jsonify({'ok': True, 'time': time.time()})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 3000)))
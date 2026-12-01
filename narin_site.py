#!/usr/bin/env python3
# Нарын номер 1 - Заказ сайты. Бир файл, кошумча китепкана керек эмес.
# Иштетүү:  python narin_site.py     (порт: 8080)
import json, os, random, secrets, base64, re, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

D = os.path.dirname(os.path.abspath(__file__))
DB = D + '/data.json'
UP = D + '/uploads'
os.makedirs(UP, exist_ok=True)
TOK = set()
LK = threading.Lock()


def load():
    if os.path.exists(DB):
        return json.load(open(DB, encoding='utf8'))
    return {"login": "admin", "password": "1234", "operator": "", "bg": "#07070c",
            "bgimg": "", "menu": [], "codes": [], "nid": 1}


S = load()


def save():
    json.dump(S, open(DB, 'w', encoding='utf8'), ensure_ascii=False)


def img(data, name):
    m = re.match(r'data:image/\w+;base64,(.+)', data, re.S)
    if not m:
        return ''
    fn = name + '_' + secrets.token_hex(3) + '.jpg'
    open(UP + '/' + fn, 'wb').write(base64.b64decode(m.group(1)))
    return '/uploads/' + fn


def newcode():
    for n in (4, 5, 6):
        for _ in range(200):
            c = str(random.randint(10 ** (n - 1), 10 ** n - 1))
            if c not in S['codes']:
                S['codes'].append(c)
                return c


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def out(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        p = self.path.split('?')[0]
        if p == '/':
            b = HTML.encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        elif p == '/api/state':
            self.out({k: S[k] for k in ('menu', 'operator', 'bg', 'bgimg')})
        elif p.startswith('/uploads/'):
            f = UP + '/' + os.path.basename(p)
            if os.path.exists(f):
                b = open(f, 'rb').read()
                self.send_response(200)
                self.send_header('Content-Type', 'image/jpeg')
                self.send_header('Cache-Control', 'max-age=86400')
                self.send_header('Content-Length', str(len(b)))
                self.end_headers()
                self.wfile.write(b)
            else:
                self.out({'err': 'yok'}, 404)
        else:
            self.out({'err': 'yok'}, 404)

    def do_POST(self):
        p = self.path
        try:
            b = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
        except Exception:
            return self.out({'err': 'bad'}, 400)
        with LK:
            if p == '/api/login':
                if b.get('login') == S['login'] and b.get('password') == S['password']:
                    t = secrets.token_hex(16)
                    TOK.add(t)
                    return self.out({'token': t})
                return self.out({'err': 'bad'})
            if p == '/api/order':
                lines, total = [], 0
                for it in b.get('items', []):
                    m = next((x for x in S['menu'] if x['id'] == it.get('id')), None)
                    q = int(it.get('qty', 0))
                    if m and 1 <= q <= 99:
                        s = m['price'] * q
                        total += s
                        lines.append({'name': m['name'], 'qty': q, 'sum': s})
                if not lines:
                    return self.out({'ok': False, 'err': 'Корзина бош'})
                c = newcode()
                save()
                return self.out({'ok': True, 'code': c, 'total': total, 'lines': lines,
                                 'operator': S['operator']})
            if self.headers.get('X-T') not in TOK:
                return self.out({'err': 'auth'})
            if p == '/api/item':
                n = str(b.get('name', '')).strip()[:60]
                try:
                    pr = float(b.get('price') or 0)
                except Exception:
                    pr = 0
                pr = int(pr) if pr == int(pr) else pr
                if not n:
                    return self.out({'err': 'Аты жок'})
                it = next((x for x in S['menu'] if x['id'] == b.get('id')), None) if b.get('id') else None
                if not it:
                    it = {'id': S['nid'], 'img': ''}
                    S['nid'] += 1
                    S['menu'].append(it)
                it['name'], it['price'] = n, pr
                if b.get('img'):
                    it['img'] = img(b['img'], 'm')
            elif p == '/api/del':
                S['menu'] = [x for x in S['menu'] if x['id'] != b.get('id')]
            elif p == '/api/op':
                S['operator'] = re.sub(r'\D', '', str(b.get('operator', '')))
            elif p == '/api/bg':
                if b.get('img'):
                    S['bgimg'] = img(b['img'], 'bg')
                elif b.get('bg'):
                    S['bg'] = str(b['bg'])[:300]
                    S['bgimg'] = ''
            elif p == '/api/creds':
                if b.get('login') and b.get('password'):
                    S['login'], S['password'] = str(b['login']), str(b['password'])
                    TOK.clear()
            else:
                return self.out({'err': 'yok'}, 404)
            save()
            self.out({'ok': True})


HTML = r'''<!DOCTYPE html><html lang="ky"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Нарын номер 1 — Тамак заказ</title>
<style>
*{box-sizing:border-box;margin:0;-webkit-tap-highlight-color:transparent}
body{font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#07070c;color:#f2f2f7;min-height:100vh;transition:background .6s}
.top{display:flex;justify-content:space-between;align-items:center;padding:14px 18px}
.brand{font-weight:800;letter-spacing:.5px;background:linear-gradient(90deg,#a855f7,#22d3ee);-webkit-background-clip:text;color:transparent}
#ad{font-size:10px;opacity:.35;cursor:pointer;padding:6px}
.hero{text-align:center;padding:30px 18px 10px;animation:up .8s both}
.hero h1{font-size:clamp(30px,8vw,56px);font-weight:900;line-height:1.05;background:linear-gradient(120deg,#fff,#a855f7 50%,#22d3ee);-webkit-background-clip:text;color:transparent}
.hero p{opacity:.7;margin-top:10px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:14px;padding:18px;max-width:1100px;margin:auto;padding-bottom:130px}
.card{background:rgba(255,255,255,.06);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.1);border-radius:22px;overflow:hidden;display:flex;flex-direction:column;animation:up .6s both;transition:transform .25s,box-shadow .25s}
.card:hover{transform:translateY(-4px);box-shadow:0 12px 40px rgba(168,85,247,.35)}
.card .im{aspect-ratio:1;background:linear-gradient(135deg,#1b1b2e,#2a1b3d) center/cover;display:grid;place-items:center;font-size:40px}
.card .b{padding:12px;display:flex;flex-direction:column;gap:6px;flex:1}
.card b{font-size:15px}.card .pr{color:#22d3ee;font-weight:800}
.btn{border:0;border-radius:14px;padding:12px 16px;font-weight:700;color:#fff;background:linear-gradient(120deg,#a855f7,#22d3ee);cursor:pointer;font-size:15px;transition:transform .15s,filter .2s}
.btn:active{transform:scale(.96)}.btn:hover{filter:brightness(1.15)}
.btn.g{background:rgba(255,255,255,.1)}.btn.r{background:#e11d48}
.card .btn{margin-top:auto;padding:10px}
.empty{grid-column:1/-1;text-align:center;opacity:.6;padding:40px}
.fab{position:fixed;right:16px;bottom:16px;z-index:5;border-radius:50px;padding:16px 22px;box-shadow:0 8px 30px rgba(168,85,247,.5)}
.logo{text-align:center;padding:30px;font-weight:900;letter-spacing:3px;opacity:.55;font-size:13px}
.ov{position:fixed;inset:0;background:rgba(0,0,0,.65);backdrop-filter:blur(6px);z-index:10;display:none;align-items:flex-end;justify-content:center}
.ov.on{display:flex}
.sheet{width:100%;max-width:560px;max-height:92vh;overflow:auto;background:#12121c;border:1px solid rgba(255,255,255,.12);border-radius:26px 26px 0 0;padding:20px;animation:sl .35s both}
.sheet h3{margin-bottom:12px}
input{width:100%;padding:13px;border-radius:12px;border:1px solid rgba(255,255,255,.15);background:rgba(255,255,255,.07);color:#fff;font-size:15px;margin-bottom:10px}
.row{display:flex;gap:8px}.row>*{flex:1}
.li{display:flex;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid rgba(255,255,255,.08)}
.li .n{flex:1}.q{display:flex;align-items:center;gap:8px}
.q button{width:32px;height:32px;border-radius:10px;border:0;background:rgba(255,255,255,.12);color:#fff;font-size:18px}
.tot{display:flex;justify-content:space-between;font-size:20px;font-weight:800;margin:14px 0}
.tabs{display:flex;gap:6px;margin-bottom:14px;overflow:auto}.tabs button{white-space:nowrap;padding:9px 14px;border-radius:12px;border:0;background:rgba(255,255,255,.08);color:#fff}
.tabs .a{background:linear-gradient(120deg,#a855f7,#22d3ee)}
.th{width:46px;height:46px;border-radius:10px;background:#222 center/cover}
.pv{width:100%;max-height:160px;object-fit:cover;border-radius:12px;margin-bottom:10px;display:none}
.sw{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px}.sw i{width:44px;height:44px;border-radius:12px;border:2px solid rgba(255,255,255,.3);cursor:pointer}
.file{display:block;text-align:center;padding:13px;border:1px dashed rgba(255,255,255,.3);border-radius:12px;margin-bottom:10px;cursor:pointer}
@keyframes up{from{opacity:0;transform:translateY(20px)}}@keyframes sl{from{transform:translateY(60px);opacity:0}}
</style></head><body>
<div class="top"><div class="brand">🍔 ТАМАК</div><span id="ad" onclick="openAdm()">Нарын номер 1</span></div>
<div class="hero"><h1>Даамдуу тамак,<br>тез жеткирүү</h1><p>Тандаңыз, корзинага салыңыз — болду!</p></div>
<div class="grid" id="g"></div>
<div class="logo">★ НАРЫН НОМЕР 1 ★</div>
<button class="btn fab" id="fab" onclick="openCart()">🛒 Корзина <span id="cc">0</span></button>

<div class="ov" id="cov" onclick="if(event.target==this)this.classList.remove('on')"><div class="sheet">
<h3>🛒 Корзина</h3><div id="cl"></div><div class="tot"><span>Жалпы:</span><span id="ct">0 сом</span></div>
<button class="btn" style="width:100%" onclick="order()">Буйуртма берүү</button></div></div>

<div class="ov" id="aov" onclick="if(event.target==this)this.classList.remove('on')"><div class="sheet" id="ab"></div></div>

<script>
const $=s=>document.querySelector(s);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let ST={menu:[]},cart={},T=localStorage.t||'',eid=0,IMG='',BG='';
async function api(p,b){
  const r=await(await fetch(p,{method:b?'POST':'GET',headers:{'Content-Type':'application/json','X-T':T},body:b?JSON.stringify(b):undefined})).json();
  if(r.err=='auth'){T='';localStorage.t='';loginUI();throw 0}
  return r}
async function load(){ST=await api('/api/state');
  document.body.style.background=ST.bgimg?`url(${ST.bgimg}) center/cover fixed`:ST.bg;draw()}
function draw(){
  $('#g').innerHTML=ST.menu.length?ST.menu.map((m,i)=>`<div class="card" style="animation-delay:${i*.05}s"><div class="im" style="${m.img?`background-image:url(${m.img})`:''}">${m.img?'':'🍽️'}</div><div class="b"><b>${esc(m.name)}</b><span class="pr">${m.price} сом</span><button class="btn" onclick="add(${m.id})">+ Кошуу</button></div></div>`).join(''):'<div class="empty">Меню азырынча бош</div>';
  cnt()}
function cnt(){$('#cc').textContent=Object.values(cart).reduce((a,b)=>a+b,0)}
function add(id){cart[id]=(cart[id]||0)+1;cnt();const f=$('#fab');f.style.transform='scale(1.15)';setTimeout(()=>f.style.transform='',150)}
function ch(id,d){cart[id]=(cart[id]||0)+d;if(cart[id]<=0)delete cart[id];openCart()}
function openCart(){
  let t=0;const h=Object.entries(cart).map(([id,q])=>{const m=ST.menu.find(x=>x.id==id);if(!m)return'';t+=m.price*q;
    return`<div class="li"><div class="th" style="${m.img?`background-image:url(${m.img})`:''}"></div><div class="n"><b>${esc(m.name)}</b><br><small>${m.price*q} сом</small></div><div class="q"><button onclick="ch(${id},-1)">−</button><b>${q}</b><button onclick="ch(${id},1)">+</button></div></div>`}).join('');
  $('#cl').innerHTML=h||'<p style="opacity:.6;padding:20px 0">Корзина бош</p>';$('#ct').textContent=t+' сом';$('#cov').classList.add('on');cnt()}
async function order(){
  const items=Object.entries(cart).map(([id,q])=>({id:+id,qty:q}));if(!items.length)return;
  const r=await api('/api/order',{items});if(!r.ok){alert(r.err);return}
  if(!r.operator){alert('Оператор номери коюлган эмес');return}
  const m=`🧾 ЧЕК\nЗаказ коду: #${r.code}\n\n`+r.lines.map(l=>`• ${l.name} x${l.qty} = ${l.sum} сом`).join('\n')+`\n\n💰 ЖАЛПЫ: ${r.total} сом`;
  cart={};cnt();$('#cov').classList.remove('on');
  location.href='https://wa.me/'+r.operator+'?text='+encodeURIComponent(m)}

/* ---------- АДМИН ---------- */
function openAdm(){$('#aov').classList.add('on');T?adminUI():loginUI()}
function loginUI(){$('#aov').classList.add('on');$('#ab').innerHTML=`<h3>🔐 Кирүү</h3><input id="l" placeholder="Логин"><input id="p" type="password" placeholder="Пароль"><button class="btn" style="width:100%" onclick="doLogin()">Кирүү</button>`}
async function doLogin(){const r=await api('/api/login',{login:$('#l').value,password:$('#p').value});
  if(r.token){T=r.token;localStorage.t=T;adminUI()}else alert('Логин же пароль туура эмес')}
function adminUI(){
  $('#ab').innerHTML=`<h3>⚙️ Админ панель</h3><div class="tabs"><button onclick="tab(0)">Меню</button><button onclick="tab(1)">Оператор</button><button onclick="tab(2)">Логин/пароль</button><button onclick="tab(3)">Фон</button><button onclick="logout()">Чыгуу</button></div><div id="tb"></div>`;tab(0)}
function logout(){T='';localStorage.t='';$('#aov').classList.remove('on')}
function tab(n){document.querySelectorAll('.tabs button').forEach((b,i)=>b.classList.toggle('a',i==n));[tM,tO,tC,tB][n]()}
function tM(){
  $('#tb').innerHTML=`<div class="row"><input id="n" placeholder="Аты (Шаурма)"><input id="pr" type="number" placeholder="Баасы"></div><label class="file">📷 Сүрөт тандоо<input type="file" accept="image/*" hidden onchange="pick(this,v=>{IMG=v;const p=$('#pvw');p.src=v;p.style.display='block'})"></label><img id="pvw" class="pv"><button class="btn" style="width:100%" onclick="saveItem()">${eid?'💾 Сактоо':'➕ Меню кошуу'}</button><div style="margin-top:14px">`+
  ST.menu.map(m=>`<div class="li"><div class="th" style="${m.img?`background-image:url(${m.img})`:''}"></div><div class="n"><b>${esc(m.name)}</b><br><small>${m.price} сом</small></div><button class="btn g" onclick="edit(${m.id})">✏️</button><button class="btn r" onclick="del(${m.id})">🗑</button></div>`).join('')+'</div>'}
function edit(id){eid=id;IMG='';tM();const m=ST.menu.find(x=>x.id==id);$('#n').value=m.name;$('#pr').value=m.price;if(m.img){const p=$('#pvw');p.src=m.img;p.style.display='block'}}
async function saveItem(){
  const r=await api('/api/item',{id:eid,name:$('#n').value,price:$('#pr').value,img:IMG});if(r.err){alert(r.err);return}
  eid=0;IMG='';await load();tM()}
async function del(id){if(!confirm('Өчүрөбүзбү?'))return;await api('/api/del',{id});await load();tM()}
function tO(){$('#tb').innerHTML=`<p style="opacity:.7;margin-bottom:8px">Оператордун WhatsApp номери (мис: 996555123456)</p><input id="op" type="tel" value="${esc(ST.operator||'')}"><button class="btn" style="width:100%" onclick="saveOp()">💾 Сактоо</button>`}
async function saveOp(){await api('/api/op',{operator:$('#op').value});await load();alert('Сакталды')}
function tC(){$('#tb').innerHTML=`<p style="opacity:.7;margin-bottom:8px">Жаңы логин жана пароль</p><input id="nl" placeholder="Жаңы логин"><input id="np" placeholder="Жаңы пароль"><button class="btn" style="width:100%" onclick="saveC()">💾 Сактоо</button>`}
async function saveC(){if(!$('#nl').value||!$('#np').value){alert('Экөөнү тең жазыңыз');return}
  await api('/api/creds',{login:$('#nl').value,password:$('#np').value});alert('Өзгөрдү. Кайра кириңиз.');T='';localStorage.t='';loginUI()}
const BGS=['#07070c','#0f172a','#1a0b2e','#0b1f1a','#2a0a12','linear-gradient(135deg,#0f0c29,#302b63,#24243e)','linear-gradient(135deg,#000,#434343)','linear-gradient(135deg,#1e3c72,#2a5298)','linear-gradient(135deg,#42275a,#734b6d)','#ffffff'];
function tB(){$('#tb').innerHTML=`<div class="sw">${BGS.map((b,i)=>`<i style="background:${b}" onclick="setBg(BGS[${i}])"></i>`).join('')}</div><input type="color" id="cp" onchange="setBg(this.value)" style="height:46px"><label class="file">🖼 Сүрөттү фон кылуу<input type="file" accept="image/*" hidden onchange="pick(this,async v=>{await api('/api/bg',{img:v});await load()},1600)"></label>`}
async function setBg(v){await api('/api/bg',{bg:v});await load()}
function pick(inp,cb,max=900){
  const f=inp.files[0];if(!f)return;const r=new FileReader();
  r.onload=()=>{const i=new Image();i.onload=()=>{const k=Math.min(1,max/Math.max(i.width,i.height)),c=document.createElement('canvas');
    c.width=i.width*k;c.height=i.height*k;c.getContext('2d').drawImage(i,0,0,c.width,c.height);cb(c.toDataURL('image/jpeg',.88))};i.src=r.result};r.readAsDataURL(f)}
load();
</script></body></html>'''

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    print(f'\n✅ Сайт иштеп жатат: http://localhost:{port}')
    print('🔐 Админ: сайттын оң жагындагы "Нарын номер 1" — логин: admin  пароль: 1234')
    print('🌐 Ссылка алуу: cloudflared tunnel --url http://localhost:%d\n' % port)
    ThreadingHTTPServer(('0.0.0.0', port), H).serve_forever()

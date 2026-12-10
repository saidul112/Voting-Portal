"""Class Voting Portal - run:  python vote.py"""
import json, os, random, secrets, socket, threading, time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ONLINE = "RENDER" in os.environ
PORT = int(os.environ.get("PORT", 8000))
PIN = os.environ.get("PIN") or str(random.SystemRandom().randint(100000, 999999))
LOGIN_LOCK = threading.Lock()
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vote_data.json")
LOCK = threading.Lock()
ADMINS = set()
poll = {"id": "", "question": "", "options": [], "votes": {}, "status": "none"}
try:
    with open(DATA, encoding="utf-8") as f:
        poll = json.load(f)
except (OSError, ValueError):
    pass

def save():
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(poll, f, ensure_ascii=False, indent=1)

PAGE = r"""<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>クラス投票</title><style>
:root{--ink:#17213d;--paper:#fffdf8;--seal:#d9442f;--gold:#f2b632;--mute:#6d7287;--line:#e6e0d2}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;padding:24px 16px 40px;color:var(--ink);font-family:ui-rounded,"Hiragino Maru Gothic ProN","Hiragino Sans","Noto Sans JP","Yu Gothic",system-ui,sans-serif;
 background:radial-gradient(circle at 15% 0,#3d4f8f 0,transparent 55%),radial-gradient(circle at 100% 100%,#7a3b62 0,transparent 50%),#17213d;background-attachment:fixed}
header{max-width:460px;margin:0 auto 18px;color:#fff;display:flex;align-items:center;gap:12px}
header i{font-style:normal;width:48px;height:48px;border-radius:50%;background:var(--seal);display:grid;place-items:center;font-size:24px;font-weight:800;box-shadow:inset 0 0 0 3px #ffffff55;transform:rotate(-8deg)}
header b{font-size:22px;display:block}header span{font-size:13px;opacity:.7}
main{max-width:460px;margin:auto;background:var(--paper);padding:24px 20px;border-radius:24px;box-shadow:0 24px 60px #0006;animation:up .4s ease-out}
@keyframes up{from{opacity:0;transform:translateY(14px)}}
h2{font-size:25px;line-height:1.3;margin:0 0 18px;overflow-wrap:anywhere}p{color:var(--mute)}
input,button{width:100%;font:inherit;font-size:17px;padding:15px 16px;margin:6px 0;border-radius:14px}
input{border:2px solid var(--line);background:#fff;color:var(--ink)}input:focus{outline:0;border-color:var(--ink)}
button{border:0;background:var(--ink);color:#fff;font-weight:700;cursor:pointer;transition:transform .12s}button:active{transform:scale(.97)}
button:focus-visible{outline:3px solid var(--gold);outline-offset:2px}
button.opt{display:flex;align-items:center;justify-content:space-between;gap:12px;text-align:left;background:#fff;color:var(--ink);border:2px solid var(--line);min-height:70px}
button.opt::after{content:"";flex:none;width:38px;height:38px;border-radius:50%;border:2px dashed #cbc3b0}
button.sel{border-color:var(--seal);background:#fff3ee}
button.sel::after{content:"✓";display:grid;place-items:center;border:0;background:var(--seal);color:#fff;font-size:21px;box-shadow:inset 0 0 0 3px #ffffff66;transform:rotate(-10deg);animation:stamp .25s ease-out}
@keyframes stamp{from{transform:scale(2) rotate(-30deg);opacity:0}}
button.add{background:#fff;color:var(--ink);border:2px dashed #cbc3b0}
button.go,button.red{background:var(--seal);margin-top:16px;box-shadow:0 8px 18px #d9442f44}
.win{background:linear-gradient(135deg,#ffe9a8,var(--gold));padding:20px;border-radius:18px;font-weight:800;font-size:20px;text-align:center;margin-bottom:16px;animation:stamp2 .5s ease-out}
.win::before{content:attr(data-icon);display:block;font-size:46px;margin-bottom:4px}
@keyframes stamp2{from{transform:scale(.6);opacity:0}}
.res{border:2px solid var(--line);border-radius:16px;padding:14px;margin:10px 0;background:#fff}.res.top{border-color:var(--gold);background:#fffaea}
.head{display:flex;justify-content:space-between;gap:10px;font-weight:700;margin-bottom:8px;overflow-wrap:anywhere}.head span{white-space:nowrap}
.track{height:10px;background:#eeeae0;border-radius:9px;overflow:hidden}.bar{height:100%;background:var(--ink);border-radius:9px;animation:grow .7s ease-out}.top .bar{background:var(--seal)}
@keyframes grow{from{width:0}}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}.chip{background:#eef0f7;border-radius:99px;padding:5px 12px;font-size:14px}
.chip button{width:auto;margin:0 -6px 0 6px;padding:0 7px;font-size:13px;border-radius:99px;background:var(--seal)}
small{display:block;text-align:center;color:var(--mute);margin-top:12px}hr{border:0;border-top:2px dashed var(--line);margin:24px 0}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
</style></head><body><header><i>票</i><div><b>クラス投票(とうひょう)</b><span>あなたの一票(いっぴょう)を大切に</span></div></header><main id="app">読みこみ中...</main><script>
const admin=location.pathname==="/admin",app=document.getElementById("app");let last="",choice=null,typed="";
function el(tag,text,props){const e=document.createElement(tag);if(text!=null)e.textContent=text;Object.assign(e,props||{});app.appendChild(e);return e}
async function post(url,body){const r=await fetch(url,{method:"POST",body:JSON.stringify(body||{})});const j=await r.json();if(j.error)alert(j.error);last="";await load();return j}
async function load(){try{const s=await(await fetch("/state"+(admin?"?admin=1":""))).json();const k=JSON.stringify(s);if(k!==last){last=k;draw(s)}}catch(e){last="";app.textContent="つながりません。インターネットを見てください。"}}
function results(s){const total=s.options.reduce((a,_,i)=>a+s.names[i].length,0),max=Math.max(...s.names.map(n=>n.length));
 if(s.status==="ended"){const w=s.options.filter((_,i)=>s.names[i].length===max);
  const d=el("div",!total?"投票(とうひょう)はありませんでした":w.length>1?"同点(どうてん): "+w.join("・")+" "+max+"票":"一番: "+w[0]+" "+max+"票",{className:"win"});d.dataset.icon=!total?"🗳️":w.length>1?"🤝":"🏆"}
 s.options.forEach((o,i)=>{const n=s.names[i].length,p=total?Math.round(n*100/total):0;
  const add=(parent,tag,cls,text)=>{const e=document.createElement(tag);e.className=cls;if(text!=null)e.textContent=text;parent.appendChild(e);return e};
  const card=el("div",null,{className:"res"+(n&&n===max?" top":"")}),head=add(card,"div","head");add(head,"div","",o);add(head,"span","",n+"票 · "+p+"%");
  add(add(card,"div","track"),"div","bar").style.width=p+"%";
  const chips=add(card,"div","chips");s.names[i].forEach(name=>{const c=add(chips,"span","chip",name);
   if(admin&&s.status==="open"){const x=add(c,"button","","✕");x.title="消す";x.onclick=()=>confirm(name+"さんの票(ひょう)を消しますか?")&&post("/remove",{name})}})});
 el("small","合計(ごうけい): "+total+"票(ひょう)")}
function draw(s){app.textContent="";
 if(admin&&!s.admin){el("h2","先生・管理者(かんりしゃ)ログイン");const p=el("input",null,{placeholder:"暗証番号(あんしょうばんごう)",inputMode:"numeric"});el("button","ログイン",{className:"go",onclick:()=>post("/login",{pin:p.value})});return}
 if(admin&&s.status!=="open"){el("h2","新しい投票(とうひょう)");const q=el("input",null,{placeholder:"質問"});
  const box=el("div"),o=[];
  const addOption=()=>{const i=document.createElement("input");i.placeholder="えらぶもの "+(o.length+1);box.appendChild(i);o.push(i);return i};
  addOption();addOption();
  el("button","＋ 追加(ついか)する",{className:"add",onclick:()=>addOption().focus()});
  el("button","投票(とうひょう)を始める",{className:"go",onclick:()=>post("/create",{question:q.value,options:o.map(x=>x.value)})});
  if(s.status==="ended"){el("hr");el("h2",s.question);results(s)}return}
 if(s.status==="none"){el("h2","ちょっと待ってください");el("p","投票(とうひょう)はまだ始まっていません。");return}
 el("h2",s.question);
 if(admin){results(s);el("button","投票(とうひょう)を終わる",{className:"red",onclick:()=>confirm("投票(とうひょう)を終わりますか?")&&post("/end")});return}
 if(s.status==="ended"){results(s);return}
 if(s.voted){el("div","投票(とうひょう)しました",{className:"win"}).dataset.icon="✅";el("p","投票(とうひょう)が終わると、ここに結果(けっか)が出ます。");return}
 const name=el("input",null,{placeholder:"あなたの名前",maxLength:30,value:typed,oninput:e=>typed=e.target.value});
 const btns=s.options.map((o,i)=>el("button",o,{className:"opt"+(choice===i?" sel":""),onclick:()=>{choice=i;btns.forEach((b,j)=>b.classList.toggle("sel",i===j))}}));
 el("button","投票(とうひょう)する",{className:"go",onclick:()=>{if(!name.value.trim()||choice===null)return alert("名前を書いて、一つえらんでください");post("/vote",{name:name.value,choice,id:s.id})}});
 el("small","注意(ちゅうい): 投票(とうひょう)が終わると、名前とえらんだものがみんなに見えます。")}
load();setInterval(load,2000);
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, ctype="application/json", cookie=None):
        data = (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(200)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie + "; Path=/; HttpOnly; SameSite=Strict")
        self.end_headers()
        self.wfile.write(data)

    def is_admin(self):
        c = SimpleCookie(self.headers.get("Cookie", ""))
        return "admin" in c and c["admin"].value in ADMINS

    def voter(self):
        # hotspot: one vote per IP. online: one vote per browser (cookie).
        if not ONLINE:
            return self.client_address[0]
        c = SimpleCookie(self.headers.get("Cookie", ""))
        return c["vid"].value if "vid" in c else None

    def do_GET(self):
        path = self.path.split("?")[0]
        if path != "/state":
            new = ONLINE and not self.voter()
            return self.send(PAGE, "text/html", "vid=" + secrets.token_hex(16) if new else None)
        admin = "admin=1" in self.path and self.is_admin()
        with LOCK:
            s = {k: poll[k] for k in ("id", "question", "options", "status")}
            s["admin"] = admin
            s["voted"] = self.voter() in poll["votes"]
            if admin or poll["status"] == "ended":
                s["names"] = [[v["name"] for v in poll["votes"].values() if v["choice"] == i]
                              for i in range(len(poll["options"]))]
        self.send(s)

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 <= n <= 200000:
                raise ValueError
            d = json.loads(self.rfile.read(n) or "{}")
            self.handle_post(d)
        except (ValueError, KeyError, TypeError, AttributeError):
            self.send({"error": "エラーです"})

    def handle_post(self, d):
        global poll
        if self.path == "/login":
            if str(d["pin"]).strip() != PIN:
                with LOGIN_LOCK:
                    time.sleep(2)
                return self.send({"error": "暗証番号(あんしょうばんごう)がちがいます"})
            token = secrets.token_hex(16)
            ADMINS.add(token)
            return self.send({}, cookie="admin=" + token)
        if self.path != "/vote" and not self.is_admin():
            return self.send({"error": "管理者(かんりしゃ)だけができます"})
        error = None
        with LOCK:
            if self.path == "/create":
                q = d["question"].strip()
                o = [x.strip() for x in d["options"] if x.strip()]
                if not q or len(o) < 2:
                    error = "質問と、二つ以上のえらぶものを書いてください"
                else:
                    poll = {"id": secrets.token_hex(4), "question": q, "options": o, "votes": {}, "status": "open"}
            elif self.path == "/vote":
                name = " ".join(d["name"].split())[:30]
                who, c = self.voter(), d["choice"]
                if poll["status"] != "open" or d["id"] != poll["id"]:
                    error = "この投票(とうひょう)は終わりました"
                elif not who:
                    error = "ページをもう一度読みこんでください"
                elif who in poll["votes"]:
                    error = "このスマホからはもう投票(とうひょう)しました"
                elif not name or type(c) is not int or not 0 <= c < len(poll["options"]):
                    error = "名前か、えらんだものを見てください"
                elif name.lower() in (v["name"].lower() for v in poll["votes"].values()):
                    error = "この名前はもう使われています"
                else:
                    poll["votes"][who] = {"name": name, "choice": c}
            elif self.path == "/remove":
                poll["votes"] = {k: v for k, v in poll["votes"].items() if v["name"] != d["name"]}
            elif self.path == "/end" and poll["status"] == "open":
                poll["status"] = "ended"
            save()
        self.send({"error": error} if error else {})

def my_ips():
    ips = set()
    try:
        ips.update(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:
        pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            ips.add(s.getsockname()[0])
    except OSError:
        pass
    return sorted(i for i in ips if not i.startswith("127."))

if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), H)
    print("\n=== CLASS VOTING PORTAL ===")
    for ip in my_ips() or ["<your-hotspot-IP>"]:
        print(f"Student link:  http://{ip}:{PORT}")
    print(f"Admin (ei device e):  http://localhost:{PORT}/admin")
    print(f"Admin PIN: {PIN}\nBondho korte: Ctrl+C\n")
    server.serve_forever()

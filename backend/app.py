import json, os, secrets, hashlib, csv, statistics
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime
try:
    from parser import parse_request
    from policy_engine import evaluate, EMP, BUDGET
    from verifier import verify_request
    from ml_classifier import predict_category, duplicate_score, amount_anomaly
except ImportError:
    from backend.parser import parse_request
    from backend.policy_engine import evaluate, EMP, BUDGET
    from backend.verifier import verify_request
    from backend.ml_classifier import predict_category, duplicate_score, amount_anomaly

ROOT = os.path.join(os.path.dirname(__file__), "..")
DATA = os.path.join(ROOT, "data", "ps2_mock_company")
SESSIONS={}
PASSWORD_SALT=b"policyflow-demo-salt"
PASSWORD_HASH=hashlib.pbkdf2_hmac("sha256",b"1234",PASSWORD_SALT,100000)
def check_password(password):
    return hashlib.pbkdf2_hmac("sha256",password.encode(),PASSWORD_SALT,100000)==PASSWORD_HASH
INBOX = json.load(open(os.path.join(DATA, "requests", "inbox.json"), encoding="utf-8"))
TICKET_FILE=os.path.join(ROOT,"tickets.json")
TICKETS=json.load(open(TICKET_FILE)) if os.path.exists(TICKET_FILE) else []
def save_tickets(): json.dump(TICKETS,open(TICKET_FILE,"w"),indent=2)

def analytics():
    rows = list(csv.DictReader(open(os.path.join(DATA,"history","past_cases.csv"), encoding="utf-8")))
    by = {}
    for r in rows:
        wait = (datetime.fromisoformat(r["work_started_at"]) - datetime.fromisoformat(r["became_ready_at"])).total_seconds()/3600
        by.setdefault(r["step"], []).append(wait)
    return [{"step":k,"cases":len(v),"median_wait_hours":round(statistics.median(v),1)}
            for k,v in sorted(by.items(), key=lambda x:-statistics.median(x[1]))]

HTML = """<!doctype html><html><head><meta charset=utf-8><title>Approval System</title>
<style>
*{box-sizing:border-box}
body{font-family:'Plus Jakarta Sans',Inter,Arial,sans-serif;margin:0;color:#191c18;background:linear-gradient(135deg,#f8faf3 0%,#f2f4ed 50%,#fed7d2 100%);min-height:100vh}
.glass{position:sticky;top:0;z-index:10;display:flex;justify-content:space-between;align-items:center;padding:18px 36px;background:rgba(248,250,243,.7);backdrop-filter:blur(20px);border-bottom:1px solid rgba(85,98,77,.15)}
.glass b{font-family:Manrope,Arial,sans-serif;font-size:26px;color:#55624d}
.glass span{color:#755754;font-size:14px}
.hero{max-width:672px;margin:34px auto 8px;padding:0 24px}
.hero h1{font-family:Manrope,Arial,sans-serif;font-size:48px;font-weight:300;margin:0;color:#191c18}
.hero p{color:#444841;font-size:17px}
.card{background:#fff;padding:24px;margin:20px auto;max-width:672px;border-radius:24px;box-shadow:0 14px 36px rgba(85,98,77,.13)}
.login-card{max-width:520px;margin-top:36px;background:rgba(255,255,255,.88);backdrop-filter:blur(20px)}
h2{font-family:Manrope,Arial,sans-serif;color:#55624d}
button{background:#55624d;color:white;border:0;border-radius:14px;padding:11px 17px;margin:5px;cursor:pointer;font-weight:700}
button:hover{background:#98a68e}
select,input,textarea{width:100%;padding:13px;margin:7px 0;border:1px solid #d9e7cd;border-radius:14px;background:#f8faf3}
.flag{color:#755754;font-weight:700}.APPROVED{color:#55624d}.REJECTED{color:#b42318}.HOLD{color:#755754}.APPROVAL_REQUIRED{color:#55624d}
.report{background:#f2f4ed;border:1px solid #d9e7cd;border-radius:20px;padding:18px;margin:14px 0}
.score{height:14px;background:#e5e7eb;border-radius:99px;overflow:hidden}.score div{height:100%;background:#55624d}
.bar{height:12px;background:linear-gradient(90deg,#55624d,#98a68e);border-radius:99px;margin:4px 0 14px}
@media(max-width:700px){.hero h1{font-size:34px}.card{margin:14px}.glass{padding:16px}}

.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.mini{background:white;border-radius:24px;padding:18px;text-align:center;box-shadow:0 8px 24px rgba(85,98,77,.10)}
.mini.soft{background:#f2f4ed}.label{letter-spacing:.14em;text-transform:uppercase;color:#757870;font-size:12px}
.circle{width:128px;height:128px;margin:14px auto;border-radius:50%;background:#d9e7cd;border:4px solid #f8faf3;display:flex;align-items:center;justify-content:center;font-size:34px;color:#55624d;box-shadow:0 0 0 14px rgba(217,231,205,.35)}
.ring{width:82px;height:82px;margin:8px auto;border-radius:50%;border:10px solid #98a68e;display:flex;align-items:center;justify-content:center;font-size:24px;color:#55624d}
.banner{background:#fed7d2;color:#795b58;border-radius:24px;padding:20px;margin-top:18px}
.pillnav{position:fixed;left:50%;transform:translateX(-50%);bottom:18px;z-index:20;display:flex;gap:4px;background:rgba(248,250,243,.78);backdrop-filter:blur(20px);padding:8px;border-radius:99px;box-shadow:0 14px 36px rgba(85,98,77,.22)}
.pillnav button{border-radius:99px;padding:9px 14px}
.fab{position:fixed;right:28px;bottom:92px;width:56px;height:56px;border-radius:18px;font-size:30px;z-index:21}
body{padding-bottom:110px}
@media(max-width:700px){.grid2,.grid3{grid-template-columns:1fr}.pillnav{width:94%;justify-content:space-around}.pillnav button{padding:8px}}
</style></head>
<body><header class=glass><b>PolicyFlow</b><span>AI Policy-Aware Approval</span></header>
<section id=hero class=hero><h1 id=greeting>Good morning</h1><p>Track requests, AI checks, approvals and privacy in one place.</p></section>
<section class='card homePage' id=dashboardHome>
 <div class=grid2>
  <div class=mini><p class=label>AI CHECK</p><div class=circle><span id=needRing>80</span></div><p>Average need score</p></div>
  <div class=mini soft><p class=label>PENDING</p><h2 id=pendingBig>0</h2><p>Requests waiting for approval</p></div>
 </div>
 <p class=label>REQUEST HEALTH</p>
 <div class=grid3>
  <div class=mini><div class=ring id=totalRing>0</div><p>Total</p></div>
  <div class=mini><div class=ring id=approvedRing>0</div><p>Approved</p></div>
  <div class=mini><div class=ring id=holdRing>0</div><p>On hold</p></div>
 </div>
 <div class=banner><b>Policy reminder</b><p>AI recommends. Human head approves. Every decision is recorded.</p></div>
</section>
<nav class=pillnav><button onclick="document.getElementById('dashboardHome').scrollIntoView({behavior:'smooth'})">Dashboard</button><button onclick="document.getElementById('ticketsTitle').scrollIntoView({behavior:'smooth'})">Requests</button><button onclick="document.getElementById('analyticsTitle').scrollIntoView({behavior:'smooth'})">Insights</button><button onclick=logout()>Logout</button></nav>
<button class=fab onclick="document.getElementById('newTitle').scrollIntoView({behavior:'smooth'})">+</button><button id=resetBtn onclick=resetDemo()>Reset Demo</button>
<div class='card login-card' id=loginPage><h2>Welcome back</h2><p>Login to see only your requests and approvals.</p><p><b>Demo password only, stored as PBKDF2 hash.</b> Production will use company SSO/MFA.</p><select id=loginSelect></select><input id=pinInput placeholder='Demo password 1234'><button onclick=login()>Login</button><p id=loginStatus>Not logged in</p></div>
<div class='card homePage'><h2 id=newTitle>New Request</h2><select id=requesterInput disabled></select><p>Request will be created only in your logged-in name.</p><input id=subjectInput placeholder=Subject><textarea id=bodyInput rows=4 placeholder='Request details with amount and vendor'></textarea><button onclick=createTicket()>Create Ticket</button></div>
<div class='card homePage'><h2>Inbox Requests</h2><div id=inbox></div></div>
<div class='card homePage'><h2 id=ticketsTitle>Tickets</h2><p id=dashboardCounts></p><input id=searchInput placeholder='Search ticket, requester, status' oninput=showTickets()>
<label><input type=checkbox id=pendingOnly onchange=showTickets()> My pending only</label>
<div id=tickets></div></div>
<div class='card homePage'><h2>Policy Q&A Bot</h2><input id=policyQuestion placeholder='Ask: How many quotes are needed?'><button onclick=askPolicy()>Ask Policy</button><p id=policyAnswer></p></div>
<div class='card homePage'><h2 id=analyticsTitle>Where Time Is Lost</h2><p>Based on a realistic simulated dataset from the problem kit. In a pilot, analytics will run on real logs.</p><p><b>Bottleneck:</b> Finance approval waiting is highest. Delay predictor estimates completion time for each ticket.</p><div id=analytics></div></div>
<script>
let inbox=[];
function updateView(){
 const logged=!!localStorage.token;
 document.getElementById('loginPage').style.display=logged?'none':'block';
 document.querySelectorAll('.homePage').forEach(x=>x.style.display=logged?'block':'none');
 document.querySelector('.pillnav').style.display=logged?'flex':'none';
 document.querySelector('.fab').style.display=logged?'block':'none';
 document.getElementById('resetBtn').style.display=logged?'inline-block':'none';
 document.getElementById('greeting').innerText=logged?'Good morning, '+localStorage.name:'Welcome to PolicyFlow';
}
async function askPolicy(){let d=await (await fetch('/api/policy/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:policyQuestion.value})})).json();policyAnswer.innerText=d.answer}
async function load(){updateView();setTimeout(()=>{if(localStorage.employee_id)requesterInput.value=localStorage.employee_id},300);
 let e=await (await fetch('/api/employees')).json();
 loginSelect.innerHTML=e.map(x=>`<option value=${x.id}>${x.name} - ${x.role}</option>`).join('');requesterInput.innerHTML=e.map(x=>`<option value=${x.id}>${x.name} - ${x.department}</option>`).join('');
 inbox=await (await fetch('/api/inbox')).json();
 document.getElementById('inbox').innerHTML=inbox.map((x,i)=>`<p><b>${x.subject}</b> - ${x.from} <button onclick=fill(${i})>Use</button></p>`).join('');
 let a=await (await fetch('/api/analytics')).json();
 document.getElementById('analytics').innerHTML=a.map(x=>`<p>${x.step}: median wait <b>${x.median_wait_hours} hours</b> (${x.cases} cases)</p><div class=bar style='width:${Math.min(x.median_wait_hours,100)}%'></div>`).join('');
 showTickets();
}
function fill(i){requesterInput.value=localStorage.employee_id||loginSelect.value;subjectInput.value=inbox[i].subject;bodyInput.value=inbox[i].body}
async function createTicket(){
 await fetch('/api/tickets',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+localStorage.token},body:JSON.stringify({requester_id:requesterInput.value,subject:subjectInput.value,body:bodyInput.value})});
 showTickets();
}
async function showTickets(){
 let resp=await fetch('/api/tickets',{headers:{'Authorization':'Bearer '+localStorage.token}});
 if(!resp.ok){localStorage.clear();updateView();document.getElementById('tickets').innerHTML='Login again to see your tickets.';return}
 let t=await resp.json();
 let q=(document.getElementById('searchInput')?.value||'').toLowerCase();
 if(q)t=t.filter(x=>(x.subject+x.requester+x.status).toLowerCase().includes(q));
 if(document.getElementById('pendingOnly')?.checked)t=t.filter(x=>x.approvers[x.step]==localStorage.name);
 document.getElementById('pendingBig').innerText=t.filter(x=>x.status=='APPROVAL_REQUIRED').length;
 document.getElementById('totalRing').innerText=t.length;
 document.getElementById('approvedRing').innerText=t.filter(x=>x.status=='APPROVED').length;
 document.getElementById('holdRing').innerText=t.filter(x=>x.status=='HOLD').length;
 document.getElementById('needRing').innerText=t.length?Math.round(t.reduce((a,x)=>a+(x.verification?.need_score||0),0)/t.length):0;
 document.getElementById('dashboardCounts').innerText=`Total ${t.length} | Approved ${t.filter(x=>x.status=='APPROVED').length} | Hold ${t.filter(x=>x.status=='HOLD').length} | Rejected ${t.filter(x=>x.status=='REJECTED').length} | Pending ${t.filter(x=>x.status=='APPROVAL_REQUIRED').length}`;
 const cat={it_hardware:'Computer / IT item',furniture:'Furniture',software:'Software',office:'Office item',maintenance:'Repair / maintenance',logistics:'Delivery / transport',general:'General request'};
 const rec={APPROVE_RECOMMENDED:'AI suggests approval',HUMAN_REVIEW:'Head should check carefully',HOLD:'Wait - some details are missing',REJECT:'Do not approve'};
 document.getElementById('tickets').innerHTML=t.map(x=>`<div class=card>
 <h3>#${x.id} ${x.subject}</h3>
 <p><b>Requested by:</b> ${x.requester}<br><b>Item type:</b> ${cat[x.parsed.category]||x.parsed.category}<br><b>Amount:</b> ₹${x.parsed.amount.toLocaleString('en-IN')}<br><b>Vendor:</b> ${x.parsed.vendor}</p>
 <p><b>Status:</b> <span class=${x.status}>${x.status.replaceAll('_',' ')}</span><br><b>Next approver:</b> ${x.approvers[x.step]||'Completed'}<br><b>Approval path:</b> ${x.approvers.join(' → ')||'None'}</p>
 <div class=report><h4>AI Check Report</h4><p>ML does classification. Policy is deterministic, so every decision can be explained and audited. No LLM can approve anything.</p>
 <p><b>${rec[x.verification?.recommendation]||'AI check completed'}</b></p>
 <p>Need for this request: <b>${x.verification?.need_score}/100</b></p>
 <div class=score><div style="width:${x.verification?.need_score||0}%"></div></div>
 <p>Risk: <b>${x.verification?.risk_score}/100</b></p>
 <ul>${(x.verification?.reasons||[]).map(r=>`<li>${r}</li>`).join('')}</ul>
 ${x.flags.length?`<p><b>Action needed:</b></p><ul>${x.flags.map(f=>`<li class=flag>${f}</li>`).join('')}</ul>`:''}
 <details><summary>View technical details</summary>
 <p>ML category: ${x.ai_ml?.prediction?.category} (${x.ai_ml?.prediction?.confidence}% confidence)<br>
 Duplicate chance: ${x.ai_ml?.duplicate_score}%<br>
 Amount unusual: ${x.ai_ml?.amount_anomaly?'Yes':'No'}<br>
 SLA: ${x.sla_days||2} day(s), waiting ${x.age_days||0} day(s)</p></details></div>
 ${x.notifications?.length?`<p><b>Notifications:</b></p><ul>${x.notifications.map(n=>`<li>${n.to}: ${n.message}</li>`).join('')}</ul>`:''}<p><b>Predicted completion:</b> ${x.predicted_hours||'—'} hours</p>${x.po_log?.length?`<p><b>Purchase Order:</b> ${x.po_log[0].po_number}</p>`:''}
 <button onclick=decide(${x.id},'approve')>Approve</button>
 <button onclick=decide(${x.id},'reject')>Reject</button><button onclick=decide(${x.id},'request_info')>Request Info</button>
 <button onclick=simulate(${x.id})>Simulate 1 Day</button>
 <h4>History</h4>${x.audit.map(a=>`<p>${a.when} - <b>${a.who}</b> - ${a.reason}</p>`).join('')}
 </div>`).join('')||'No tickets yet';
}
async function simulate(id){await fetch(`/api/tickets/${id}/simulate-sla`,{method:'POST'});await showTickets();alert('Ticket created')}
async function decide(id,action){
 let approver=localStorage.name; if(!approver){alert('Login first');return}
 let r=await fetch(`/api/tickets/${id}/decision`,{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+localStorage.token},body:JSON.stringify({approver,action,reason:action})});
 if(!r.ok){let e=await r.json();alert(e.error)}
 showTickets();
}
function logout(){localStorage.clear();loginStatus.innerText='Not logged in';updateView();showTickets()}
async function login(){let r=await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({employee_id:loginSelect.value,pin:pinInput.value})});let d=await r.json();if(r.ok){localStorage.token=d.token;localStorage.name=d.name;localStorage.employee_id=loginSelect.value;requesterInput.value=loginSelect.value;loginStatus.innerText='Logged in: '+d.name;updateView();showTickets()}else alert(d.error)}
async function resetDemo(){await fetch('/api/reset',{method:'POST'});showTickets()}
load();
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def send_json(self, obj, code=200):
        b=json.dumps(obj).encode(); self.send_response(code)
        self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path=="/":
            b=HTML.encode(); self.send_response(200); self.send_header("Content-Type","text/html"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
        elif self.path=="/api/inbox": self.send_json(INBOX)
        elif self.path=="/api/tickets":
            token=self.headers.get("Authorization","").replace("Bearer ","")
            if token not in SESSIONS: self.send_json({"error":"Login to see tickets"},403); return
            emp=SESSIONS[token]
            if emp["role"] in ("Director","Finance Head"):
                visible=TICKETS
            else:
                visible=[t for t in TICKETS if t["requester_id"]==emp["id"] or emp["name"] in t["approvers"]]
            self.send_json(visible)
        elif self.path=="/api/analytics": self.send_json(analytics())
        elif self.path=="/api/employees": self.send_json(list(EMP.values()))
        else: self.send_json({"error":"not found"},404)
    def do_POST(self):
        data=json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))) or b"{}")
        if self.path=="/api/login":
            if not check_password(data.get("pin","")): self.send_json({"error":"Wrong PIN"},403); return
            emp=EMP[data["employee_id"]]; token=secrets.token_hex(16); SESSIONS[token]=emp
            self.send_json({"token":token,"name":emp["name"],"role":emp["role"]})
        elif self.path=="/api/policy/ask":
            q=json.loads(self.rfile.read(int(self.headers["Content-Length"]))).get("question","").lower()
            answers=[("quote","P02: Above ₹50,000 need 2 quotes. Above ₹2,00,000 need 3 quotes."),
            ("vendor","P03: Use approved vendors only. Blacklisted vendors are rejected."),
            ("budget","P04: Request cannot exceed department budget without Finance Head exception."),
            ("split","P05: Same vendor/department purchases within 7 days are added together."),
            ("leave","P07: If approver is on leave, delegate approves."),
            ("own","P08: Nobody can approve their own request."),
            ("approve","P01/P09: Approval depends on amount and named human must decide. AI cannot approve.")]
            ans=next((a for k,a in answers if k in q),"Ask about quotes, vendor, budget, split purchase, leave, self-approval or approval limit.")
            self.send_json({"answer":ans}); return
        elif self.path=="/api/reset":
            TICKETS.clear(); save_tickets(); self.send_json({"ok":True})
        elif self.path=="/api/tickets":
            token=self.headers.get("Authorization","").replace("Bearer ","")
            if token not in SESSIONS: self.send_json({"error":"Login again"},403); return
            data["requester_id"]=SESSIONS[token]["id"]
            parsed=parse_request(data["subject"]+" "+data["body"])
            recent=sum(t["parsed"]["amount"] for t in TICKETS if t["parsed"]["vendor"]==parsed["vendor"] and EMP[t["requester_id"]]["department"]==EMP[data["requester_id"]]["department"])
            result=evaluate(data["requester_id"], parsed, recent)
            t={"id":len(TICKETS)+1,"requester_id":data["requester_id"],
               "requester":EMP[data["requester_id"]]["name"],"subject":data["subject"],
               "body":data["body"],"parsed":parsed,"status":result["decision"],
               "approvers":result["approvers"],"flags":result["flags"],"step":0,"created_at":datetime.now().isoformat(),"age_days":0,"sla_days":result.get("sla_days",2),"po_log":[],"ai_ml":{"prediction":predict_category(data["subject"]+" "+data["body"]),
"duplicate_score":duplicate_score(data["subject"]+" "+data["body"],[t["subject"]+" "+t["body"] for t in TICKETS]),
"amount_anomaly":amount_anomaly(parsed["category"],parsed["amount"])},
"verification":verify_request(parsed,result,EMP[data["requester_id"]],BUDGET[EMP[data["requester_id"]]["department"]]),
               "audit":[{"who":"system","when":datetime.now().isoformat(),"policy":"P01-P10","reason":"ticket created and routed"}]}
            TICKETS.append(t); save_tickets(); self.send_json(t,201)
        elif self.path.startswith("/api/tickets/") and self.path.endswith("/simulate-sla"):
            tid=int(self.path.split("/")[3]); t=next(x for x in TICKETS if x["id"]==tid)
            t["age_days"]=t.get("age_days",0)+1
            if t["age_days"]>=t.get("sla_days",2) and t["status"] in ("APPROVAL_REQUIRED","HOLD"):
                t["audit"].append({"who":"system","when":datetime.now().isoformat(),"policy":"P06","reason":"SLA reminder sent and escalation warning"})
            save_tickets(); self.send_json(t)
        elif self.path.startswith("/api/tickets/") and self.path.endswith("/decision"):
            tid=int(self.path.split("/")[3]); t=next(x for x in TICKETS if x["id"]==tid)
            token=self.headers.get("Authorization","").replace("Bearer ","")
            if token not in SESSIONS: self.send_json({"error":"Login first"},403); return
            data["approver"]=SESSIONS[token]["name"]
            current=t["approvers"][t["step"]] if t["step"]<len(t["approvers"]) else ""
            if data["approver"].strip().lower()!=current.lower():
                self.send_json({"error":f"Only current approver {current} can decide"},403); return
            t["audit"].append({"who":data["approver"],"when":datetime.now().isoformat(),"policy":"P09/P10","reason":data["action"]})
            if data["action"]=="reject": t["status"]="REJECTED"
            else:
                t["step"]+=1
                t["status"]="APPROVED" if t["step"]>=len(t["approvers"]) else "APPROVAL_REQUIRED"
                if t["status"]=="APPROVED" and not t.get("po_log"):
                    t.setdefault("po_log",[]).append({"po_number":f"PO-2026-{t['id']:03d}","vendor":t["parsed"]["vendor"],"amount":t["parsed"]["amount"],"approved_by":data["approver"]})
                    t["audit"].append({"who":"system","when":datetime.now().isoformat(),"policy":"P01/P09","reason":"PO log created after all approvals"})
            save_tickets(); self.send_json(t)
        else: self.send_json({"error":"not found"},404)
    def log_message(self,*a): pass

if __name__=="__main__":
    print("Open http://localhost:8000")
    HTTPServer(("0.0.0.0",8000),H).serve_forever()

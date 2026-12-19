import json, os, csv, statistics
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
*{box-sizing:border-box}body{font-family:Inter,Arial,sans-serif;margin:0;background:#eef2f7;color:#172033}
h1{background:linear-gradient(135deg,#123c7a,#2563eb);color:white;margin:0;padding:28px 36px;font-size:34px}
.card{background:white;padding:22px;margin:20px 36px;border-radius:18px;box-shadow:0 8px 28px rgba(20,40,80,.10)}
button{background:#2563eb;color:white;border:0;border-radius:10px;padding:10px 16px;margin:5px;cursor:pointer;font-weight:600}
button:hover{background:#1d4ed8}select,input,textarea{width:100%;padding:12px;margin:7px 0;border:1px solid #cbd5e1;border-radius:10px;background:white}
.flag{color:#b45309;font-weight:600}.APPROVED{color:#15803d}.REJECTED{color:#dc2626}.HOLD{color:#b45309}.APPROVAL_REQUIRED{color:#2563eb}
.report{background:#f8fafc;border:1px solid #dbeafe;border-radius:14px;padding:16px;margin:12px 0}.score{height:14px;background:#e5e7eb;border-radius:99px;overflow:hidden}.score div{height:100%;background:#22c55e}.bar{height:12px;background:linear-gradient(90deg,#2563eb,#38bdf8);border-radius:99px;margin:4px 0 14px}
@media(max-width:700px){h1{font-size:25px;padding:22px}.card{margin:14px}}
</style></head>
<body><h1>AI Policy-Aware Request Approval</h1><button onclick=resetDemo()>Reset Demo</button>
<div class=card><h2>Approver Login</h2><select id=loginSelect></select><input id=pinInput placeholder='Demo PIN 1234'><button onclick=login()>Login</button><button onclick=logout()>Logout</button><p id=loginStatus>Not logged in</p></div>
<div class=card><h2>New Request</h2><select id=requesterInput></select><input id=subjectInput placeholder=Subject><textarea id=bodyInput rows=4 placeholder='Request details with amount and vendor'></textarea><button onclick=createTicket()>Create Ticket</button></div>
<div class=card><h2>Inbox Requests</h2><div id=inbox></div></div>
<div class=card><h2>Tickets</h2><p id=dashboardCounts></p><input id=searchInput placeholder='Search ticket, requester, status' oninput=showTickets()>
<label><input type=checkbox id=pendingOnly onchange=showTickets()> My pending only</label>
<div id=tickets></div></div>
<div class=card><h2>Where Time Is Lost</h2><div id=analytics></div></div>
<script>
let inbox=[];
async function load(){
 let e=await (await fetch('/api/employees')).json();
 loginSelect.innerHTML=e.map(x=>`<option value=${x.id}>${x.name} - ${x.role}</option>`).join('');requesterInput.innerHTML=e.map(x=>`<option value=${x.id}>${x.name} - ${x.department}</option>`).join('');
 inbox=await (await fetch('/api/inbox')).json();
 document.getElementById('inbox').innerHTML=inbox.map((x,i)=>`<p><b>${x.subject}</b> - ${x.from} <button onclick=fill(${i})>Use</button></p>`).join('');
 let a=await (await fetch('/api/analytics')).json();
 document.getElementById('analytics').innerHTML=a.map(x=>`<p>${x.step}: median wait <b>${x.median_wait_hours} hours</b> (${x.cases} cases)</p><div class=bar style='width:${Math.min(x.median_wait_hours,100)}%'></div>`).join('');
 showTickets();
}
function fill(i){requesterInput.value=inbox[i].from_id;subjectInput.value=inbox[i].subject;bodyInput.value=inbox[i].body}
async function createTicket(){
 await fetch('/api/tickets',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({requester_id:requesterInput.value,subject:subjectInput.value,body:bodyInput.value})});
 showTickets();
}
async function showTickets(){
 let resp=await fetch('/api/tickets',{headers:{'Authorization':'Bearer '+localStorage.token}});
 if(!resp.ok){document.getElementById('tickets').innerHTML='Login to see your tickets. Other users requests are private.';return}
 let t=await resp.json();
 let q=(document.getElementById('searchInput')?.value||'').toLowerCase();
 if(q)t=t.filter(x=>(x.subject+x.requester+x.status).toLowerCase().includes(q));
 if(document.getElementById('pendingOnly')?.checked)t=t.filter(x=>x.approvers[x.step]==localStorage.name);
 document.getElementById('dashboardCounts').innerText=`Total ${t.length} | Approved ${t.filter(x=>x.status=='APPROVED').length} | Hold ${t.filter(x=>x.status=='HOLD').length} | Rejected ${t.filter(x=>x.status=='REJECTED').length} | Pending ${t.filter(x=>x.status=='APPROVAL_REQUIRED').length}`;
 const cat={it_hardware:'Computer / IT item',furniture:'Furniture',software:'Software',office:'Office item',maintenance:'Repair / maintenance',logistics:'Delivery / transport',general:'General request'};
 const rec={APPROVE_RECOMMENDED:'AI suggests approval',HUMAN_REVIEW:'Head should check carefully',HOLD:'Wait - some details are missing',REJECT:'Do not approve'};
 document.getElementById('tickets').innerHTML=t.map(x=>`<div class=card>
 <h3>#${x.id} ${x.subject}</h3>
 <p><b>Requested by:</b> ${x.requester}<br><b>Item type:</b> ${cat[x.parsed.category]||x.parsed.category}<br><b>Amount:</b> ₹${x.parsed.amount.toLocaleString('en-IN')}<br><b>Vendor:</b> ${x.parsed.vendor}</p>
 <p><b>Status:</b> <span class=${x.status}>${x.status.replaceAll('_',' ')}</span><br><b>Next approver:</b> ${x.approvers[x.step]||'Completed'}<br><b>Approval path:</b> ${x.approvers.join(' → ')||'None'}</p>
 <div class=report><h4>AI Check Report</h4>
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
 ${x.po_log?.length?`<p><b>Purchase Order:</b> ${x.po_log[0].po_number}</p>`:''}
 <button onclick=decide(${x.id},'approve')>Approve</button>
 <button onclick=decide(${x.id},'reject')>Reject</button>
 <button onclick=simulate(${x.id})>Simulate 1 Day</button>
 <h4>History</h4>${x.audit.map(a=>`<p>${a.when} - <b>${a.who}</b> - ${a.reason}</p>`).join('')}
 </div>`).join('')||'No tickets yet';
}
async function simulate(id){await fetch(`/api/tickets/${id}/simulate-sla`,{method:'POST'});showTickets()}
async function decide(id,action){
 let approver=localStorage.name; if(!approver){alert('Login first');return}
 let r=await fetch(`/api/tickets/${id}/decision`,{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+localStorage.token},body:JSON.stringify({approver,action,reason:action})});
 if(!r.ok){let e=await r.json();alert(e.error)}
 showTickets();
}
function logout(){localStorage.clear();loginStatus.innerText='Not logged in';showTickets()}
async function login(){let r=await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({employee_id:loginSelect.value,pin:pinInput.value})});let d=await r.json();if(r.ok){localStorage.token=d.token;localStorage.name=d.name;loginStatus.innerText='Logged in: '+d.name;showTickets()}else alert(d.error)}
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
            if data.get("pin")!="1234": self.send_json({"error":"Wrong PIN"},403); return
            emp=EMP[data["employee_id"]]; token=data["employee_id"]+"-demo-token"; SESSIONS[token]=emp
            self.send_json({"token":token,"name":emp["name"],"role":emp["role"]})
        elif self.path=="/api/reset":
            TICKETS.clear(); save_tickets(); self.send_json({"ok":True})
        elif self.path=="/api/tickets":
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

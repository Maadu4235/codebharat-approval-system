import json, os, csv, statistics
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime
try:
    from parser import parse_request
    from policy_engine import evaluate, EMP, BUDGET
    from verifier import verify_request
except ImportError:
    from backend.parser import parse_request
    from backend.policy_engine import evaluate, EMP, BUDGET
    from backend.verifier import verify_request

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
<style>body{font-family:Arial;margin:30px;background:#f5f7fb} .card{background:white;padding:18px;margin:14px 0;border-radius:12px} button{padding:8px 14px;margin:4px} select,input,textarea{width:100%;padding:9px;margin:6px 0} .flag{color:#b45309}.APPROVED{color:green}.REJECTED{color:red}.HOLD{color:#b45309}.bar{height:12px;background:#2563eb;border-radius:6px}</style></head>
<body><h1>AI Policy-Aware Request Approval</h1><button onclick=resetDemo()>Reset Demo</button>
<div class=card><h2>Approver Login</h2><select id=loginSelect></select><input id=pinInput placeholder='Demo PIN 1234'><button onclick=login()>Login</button><p id=loginStatus>Not logged in</p></div>
<div class=card><h2>New Request</h2><select id=requesterInput></select><input id=subjectInput placeholder=Subject><textarea id=bodyInput rows=4 placeholder='Request details with amount and vendor'></textarea><button onclick=createTicket()>Create Ticket</button></div>
<div class=card><h2>Inbox Requests</h2><div id=inbox></div></div>
<div class=card><h2>Tickets</h2><div id=tickets></div></div>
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
 let t=await (await fetch('/api/tickets')).json();
 document.getElementById('tickets').innerHTML=t.map(x=>`<div class=card><b>#${x.id} ${x.subject}</b><br>Requester: ${x.requester}<br>Amount: ₹${x.parsed.amount} | Vendor: ${x.parsed.vendor} | Category: ${x.parsed.category}<br>Status: <b class=${x.status}>${x.status}</b><br>Current approver: ${x.approvers[x.step]||'Done'}<br>Approvers: ${x.approvers.join(' → ')||'None'}<br>AI Report: Need ${x.verification?.need_score}/100 | Risk ${x.verification?.risk_score}/100 | <b>${x.verification?.recommendation}</b><br>${(x.verification?.reasons||[]).join('<br>')}<br>${x.flags.map(f=>`<span class=flag>${f}</span>`).join('<br>')}<br><button onclick=decide(${x.id},'approve')>Approve</button><button onclick=decide(${x.id},'reject')>Reject</button><h4>Audit Timeline</h4>${x.audit.map(a=>`<p>${a.when} - <b>${a.who}</b> - ${a.policy} - ${a.reason}</p>`).join('')}</div>`).join('')||'No tickets yet';
}
async function decide(id,action){
 let approver=localStorage.name; if(!approver){alert('Login first');return}
 let r=await fetch(`/api/tickets/${id}/decision`,{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+localStorage.token},body:JSON.stringify({approver,action,reason:action})});
 if(!r.ok){let e=await r.json();alert(e.error)}
 showTickets();
}
async function login(){let r=await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({employee_id:loginSelect.value,pin:pinInput.value})});let d=await r.json();if(r.ok){localStorage.token=d.token;localStorage.name=d.name;loginStatus.innerText='Logged in: '+d.name}else alert(d.error)}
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
        elif self.path=="/api/tickets": self.send_json(TICKETS)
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
               "approvers":result["approvers"],"flags":result["flags"],"step":0,"verification":verify_request(parsed,result,EMP[data["requester_id"]],BUDGET[EMP[data["requester_id"]]["department"]]),
               "audit":[{"who":"system","when":datetime.now().isoformat(),"policy":"P01-P10","reason":"ticket created and routed"}]}
            TICKETS.append(t); save_tickets(); self.send_json(t,201)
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
            save_tickets(); self.send_json(t)
        else: self.send_json({"error":"not found"},404)
    def log_message(self,*a): pass

if __name__=="__main__":
    print("Open http://localhost:8000")
    HTTPServer(("0.0.0.0",8000),H).serve_forever()

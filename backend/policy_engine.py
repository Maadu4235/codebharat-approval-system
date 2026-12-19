import csv, os
BASE = os.path.join(os.path.dirname(__file__), "..", "data", "ps2_mock_company")
def rows(path):
    with open(os.path.join(BASE, path), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
EMP = {r["id"]: r for r in rows("org/employees.csv")}
BUDGET = {r["department"]: int(r["remaining_inr"]) for r in rows("org/budgets_2026Q4.csv")}
VENDORS = {r["name"].lower(): r for r in rows("org/vendors.csv")}
ALIAS = {"technova":"technova systems","apex it":"apex it traders","clouddesk":"clouddesk software"}

def dept_head(dept):
    return next((e for e in EMP.values() if e["department"]==dept and "Head" in e["role"]), None)

def evaluate(requester_id, p, recent_same_vendor_amount=0):
    req = EMP[requester_id]; amount = p["amount"]; flags = []
    vendor_key = ALIAS.get(p["vendor"].lower(), p["vendor"].lower())
    vendor = VENDORS.get(vendor_key)
    if vendor and vendor["status"] == "blacklisted":
        return {"decision":"REJECTED","flags":["P03 blacklisted vendor - reject and tell Procurement"],"approvers":[]}
    if amount <= 0: flags.append("Missing amount - hold for details")
    if p["vendor"] == "Unknown": flags.append("Missing vendor - hold for details")
    if vendor and vendor["status"] == "pending_onboarding":
        flags.append("P03 vendor onboarding pending - hold")
    if vendor and "security review" in vendor["note"].lower():
        flags.append("P03 IT security review needed")
    if amount > 200000 and p["quotes"] < 3: flags.append("P02 need 3 quotes")
    elif amount > 50000 and p["quotes"] < 2: flags.append("P02 need 2 quotes")
    if amount > BUDGET.get(req["department"], 0): flags.append("P04 budget exceeded - Finance Head exception needed")
    if recent_same_vendor_amount and amount <= 25000 and recent_same_vendor_amount + amount > 25000:
        flags.append("P05 possible split purchase - check 7-day total")
    head = dept_head(req["department"])
    if amount <= 25000: chain = [EMP.get(req["reports_to"])]
    elif amount <= 100000: chain = [head]
    elif amount <= 500000: chain = [head, EMP["E11"]]
    else: chain = [head, EMP["E11"], EMP["E12"]]
    if p["category"] in ("it_hardware","software") and EMP["E09"] not in chain:
        chain.append(EMP["E09"])
        flags.append("Technical check by IT Head")
    approvers = []
    for a in chain:
        if not a: continue
        if a["id"] == requester_id:
            flags.append("P08 self-approval not allowed - moved to manager")
            a = EMP.get(a["reports_to"])
            if not a: continue
        if a["delegate"]:
            flags.append(f"P07 {a['name']} on leave - delegate {EMP[a['delegate']]['name']}")
            a = EMP[a["delegate"]]
        if a["name"] not in approvers: approvers.append(a["name"])
    if amount > 25000: flags.append("P09 named human approval needed")
    decision = "HOLD" if any(x.startswith(("P02","P03","P04","Missing")) for x in flags) else "APPROVAL_REQUIRED"
    return {"decision":decision,"approvers":approvers,"flags":flags,
            "sla_days":1 if p["urgent"] else 2}

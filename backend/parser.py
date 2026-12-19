import re

VENDORS = ["Sahyadri Office Supplies","TechNova Systems","TechNova","Karnataka Furniture Works","CloudDesk Software","CloudDesk","Greenleaf Stationers","QuickFix Electricals","BlueRiver Logistics","Apex IT Traders","Apex IT","Shree Ganesh Traders","DataSafe Analytics","BrightPath Cables"]
CATEGORY = {
 "it_hardware": ["laptop","monitor","headset","charger","server","ssd","printer"],
 "furniture": ["chair","desk","furniture","whiteboard"],
 "software": ["software","licence","license","analytics","cloud"],
 "office": ["mouse","keyboard","stationery","visitor pass","hamper","ink"],
 "maintenance": ["cleaning","gloves","forklift","electrical","spare parts"],
 "logistics": ["logistics","delivery"],
}
WORDS = {"one":1,"two":2,"three":3,"four":4,"five":5}

def parse_request(text):
    low = text.lower()
    nums = [int(x.replace(",","")) for x in re.findall(r"\d+(?:,\d+)+|\d{4,}", text)]
    amount = max(nums) if nums else 0
    qty = re.search(r"\b(\d+)\s+(monitors|headsets|laptops|chairs|desks|ssds|licences|licenses)\b", low)
    if qty and "each" in low:
        amount = amount * int(qty.group(1))
    vendor = next((v for v in VENDORS if v.lower() in low), "Unknown")
    category = next((c for c,keys in CATEGORY.items() if any(k in low for k in keys)), "general")
    quotes = 0
    m = re.search(r"\b(one|two|three|four|five|\d+)\s+(quotes?|vendors?)\b", low)
    if m:
        quotes = WORDS.get(m.group(1), int(m.group(1)) if m.group(1).isdigit() else 0)
    if "quotes attached" in low and quotes == 0:
        quotes = 2
    if "no other quotes" in low:
        quotes = 1
    return {"amount": amount, "vendor": vendor, "category": category,
            "urgent": "urgent" in low, "quotes": quotes}

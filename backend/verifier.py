def verify_request(parsed, result, requester, budget_remaining, recent_subjects=None):
    score = 50
    reasons = []
    if parsed["vendor"] == "Unknown":
        score -= 20; reasons.append("Vendor not clear")
    else:
        score += 10; reasons.append("Vendor identified")
    if parsed["category"] == "general":
        score -= 10; reasons.append("Category not clear")
    else:
        score += 10; reasons.append("Category matches request")
    if parsed["amount"] <= 0:
        score -= 30; reasons.append("Amount missing")
    elif parsed["amount"] <= budget_remaining:
        score += 10; reasons.append("Amount inside department budget")
    else:
        score -= 30; reasons.append("Amount above remaining budget")
    if parsed["urgent"]:
        score += 10; reasons.append("Urgent need mentioned")
    if recent_subjects and any(s.lower() in " ".join(recent_subjects).lower() for s in ["laptop"]):
        reasons.append("Check duplicate request")
    if any(f.startswith("P03 blacklisted") for f in result["flags"]):
        score = 0; recommendation = "REJECT"
    elif any(f.startswith(("P02","P03","P04")) for f in result["flags"]):
        recommendation = "HOLD"
    elif score >= 70:
        recommendation = "APPROVE_RECOMMENDED"
    elif score >= 45:
        recommendation = "HUMAN_REVIEW"
    else:
        recommendation = "HOLD"
    score = max(0, min(100, score))
    return {"need_score": score, "risk_score": 100-score,
            "recommendation": recommendation, "reasons": reasons}

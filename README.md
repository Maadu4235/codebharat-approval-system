# AI Policy-Aware Request Approval System
Team Maximum effort - CodeBharat 2026

## Problem
Employee requests get delayed, ignored, or lost between departments because there is no transparent tracking or accountable owner. In 300 mock past cases, median full case time is 6.1 days. Finance approval median waiting is 61.8 hours, actual work is only 0.27 hours.

## Solution
System extracts amount, vendor, category, and urgency from a request, checks company policies P01-P10, creates the correct approval chain, shows live status, and records every decision. AI routes and reminds; named humans approve.

## Features
- Inbox request import and new ticket creation
- Amount/vendor/category/urgency extraction
- Approval chain by amount
- Quote, vendor, budget, split-purchase, delegate, self-approval checks
- Only current approver can approve or reject
- Live status and audit timeline: who, when, policy, reason
- Analytics: where time is lost in 300 past cases
- Works offline with Python standard library only

## Run
python3 backend/app.py
Open http://localhost:8000

## Demo Flow
1. Reset Demo
2. New laptop: hold for 2 quotes, delegate approver shown
3. Parts from Apex IT: blacklisted vendor rejected
4. Office chairs: quote and budget flags
5. Standing desk, then Second desk: split-purchase flag
6. Approve with wrong name: blocked. Approve with current approver name: status moves
7. Show Where Time Is Lost analytics

## Architecture
React-style browser UI -> Python API -> Parser -> Policy Engine -> Mock company data -> Tickets JSON audit log

## Team
Mahadev Aralikatti - parser, policy engine, analytics
Sumit Kalal - app API, UI, integration

## Security and AI Verification
- Approver login access: only logged-in current approver can approve or reject. Demo PIN is 1234; production will use company SSO/MFA.
- AI verification report checks vendor, category, amount, budget, urgency, and policy flags.
- AI gives need score, risk score, reasons, and recommendation: approve recommended, human review, hold, or reject.
- Final approval is always by named human head. AI does not approve itself.

## Offline ML and Privacy
- Naive Bayes ML model predicts request category with confidence.
- Duplicate similarity and amount anomaly checks are included.
- AI report is shown in plain language for normal users; technical ML details are inside View technical details.
- Privacy: no login means tickets hidden. Employee sees only own requests. Approver sees only requests in their approval path. Director/Finance Head can see all for control.
- No database and no API key. ML runs offline with Python standard library.

## Honest Demo Notes
- Evidence numbers are based on a realistic simulated dataset from the problem kit. In a pilot, analytics will run on real logs.
- ML does classification. Policy is deterministic, so every decision can be explained and audited. No LLM can approve anything.
- No database in demo. Tickets are saved in a local JSON file for demo continuity; sessions reset on server restart. Database is first on future-scope list.
- Demo PIN only. Production will use company SSO/MFA.
- 11 tests passed, covering all 31 inbox requests.
- Added password hashing with PBKDF2 and random session token.
- Added ticket notifications, request-more-info action, delay prediction, bottleneck analysis and Policy Q&A bot.

import json, unittest
from parser import parse_request
from policy_engine import evaluate
from ml_classifier import predict_category, duplicate_score, amount_anomaly
from verifier import verify_request
from policy_engine import EMP, BUDGET

class TestSystem(unittest.TestCase):
    def test_indian_amount(self):
        p=parse_request("50 chairs quoted 1,80,000 from Karnataka Furniture Works, one quote")
        self.assertEqual(p["amount"],180000)
        self.assertEqual(p["quotes"],1)

    def test_quantity_amount(self):
        p=parse_request("Need 4 monitors, 28,000 each, from TechNova")
        self.assertEqual(p["amount"],112000)

    def test_blacklisted_vendor_rejected(self):
        p=parse_request("Order SSDs from Apex IT Traders, 60,000")
        self.assertEqual(evaluate("E01",p)["decision"],"REJECTED")

    def test_quote_hold(self):
        p=parse_request("New laptop 70,000 from TechNova")
        result=evaluate("E01",p)
        self.assertEqual(result["decision"],"HOLD")
        self.assertTrue(any("P02" in f for f in result["flags"]))

    def test_self_approval_blocked(self):
        p=parse_request("Festival hampers 1,10,000 from Sahyadri Office Supplies, 2 quotes")
        result=evaluate("E15",p)
        self.assertNotIn("Farhan Khan",result["approvers"])
        self.assertTrue(any("P08" in f for f in result["flags"]))

    def test_missing_details_hold(self):
        p=parse_request("Same laptop again, any news?")
        self.assertEqual(evaluate("E01",p)["decision"],"HOLD")

    def test_split_purchase_flag(self):
        p=parse_request("Second desk 22,000 from Karnataka Furniture Works")
        result=evaluate("E02",p,recent_same_vendor_amount=22000)
        self.assertTrue(any("P05" in f for f in result["flags"]))

    def test_ml_category(self):
        self.assertEqual(predict_category("My laptop keeps crashing need new one")["category"],"it_hardware")
        self.assertEqual(predict_category("Need office chairs and desk")["category"],"furniture")

    def test_duplicate_and_anomaly(self):
        self.assertGreater(duplicate_score("new laptop request",["laptop request again"]),50)
        self.assertTrue(amount_anomaly("office",900000))

    def test_ai_report(self):
        p=parse_request("New laptop 70,000 from TechNova, 2 quotes")
        r=evaluate("E01",p)
        report=verify_request(p,r,EMP["E01"],BUDGET["Engineering"])
        self.assertIn("need_score",report)
        self.assertIn("recommendation",report)

    def test_all_inbox_requests(self):
        inbox=json.load(open("data/ps2_mock_company/requests/inbox.json"))
        self.assertEqual(len(inbox),31)
        agree=0
        for item in inbox:
            p=parse_request(item["subject"]+" "+item["body"])
            ml=predict_category(item["subject"]+" "+item["body"])
            if ml["category"]==p["category"]:
                agree+=1
        print(f"\nML/parser category agreement: {agree}/31 = {agree/31*100:.1f}%")

if __name__=="__main__":
    unittest.main(verbosity=2)

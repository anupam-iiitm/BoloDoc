import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "eval"))
import agents as A  # noqa: E402
import server as S  # noqa: E402
import run_eval  # noqa: E402


class Negation(unittest.TestCase):
    def test_denied_signs_not_flagged(self):
        for t in ["no chest pain", "seene me dard nahi hai", "खून नहीं आ रहा", "koi saans ki dikkat nahi"]:
            self.assertEqual(A.agent_danger_ex(t)["found"], [], t)

    def test_denied_next_to_real(self):
        self.assertIn("breathing_trouble", A.agent_danger_ex("chest pain nahi hai par saans phool rahi hai")["found"])

    def test_uncertain_still_flagged(self):
        self.assertIn("chest_pain", A.agent_danger_ex("maybe chest pain")["found"])


class Eval(unittest.TestCase):
    def test_synthetic_sensitivity_floor(self):
        r = run_eval.run()
        hit = sum(v[0] for v in r["per"].values())
        self.assertGreaterEqual(hit / r["n"], 0.95)
        self.assertEqual(r["neg"][0], r["neg"][1])
        self.assertEqual(r["tri"][0], r["tri"][1])


class Loop(unittest.TestCase):
    def test_doctor_action_closes_loop(self):
        s = S.new_session("hi", "latin")
        for l in ["Ramesh 58", "haan", "seene me dard hai"]:
            r = S.turn(s["id"], l)
        cid = r["result"]["case_id"]
        code, out = S.handle("POST", "/api/status", {"id": cid})
        self.assertIn('"new"', out)
        S.handle("POST", "/api/action", {"id": cid, "action": "refer"})
        self.assertIn("108", S.handle("POST", "/api/status", {"id": cid})[1])

    def test_delete_all(self):
        S.handle("POST", "/api/reset", {})
        self.assertEqual(S.handle("GET", "/api/cases")[1], "[]")

    def test_no_webhook_by_default(self):
        self.assertEqual(S.ALERT_WEBHOOK, "")


if __name__ == "__main__":
    unittest.main()

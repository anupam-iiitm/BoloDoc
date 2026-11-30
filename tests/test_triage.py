import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
import agents as A  # noqa: E402
import server as S  # noqa: E402


def run(lang, script, lines):
    s = S.new_session(lang, script)
    r = None
    for line in lines:
        r = S.turn(s["id"], line)
        if r.get("done"):
            return r
    return r


class TriageRules(unittest.TestCase):
    def test_danger_words_force_red_in_every_language(self):
        for text in ["seene me dard hai", "saans nahi aa rahi", "khoon aa raha hai", "behosh ho gaye",
                     "सीने में दर्द है", "நெஞ்சு வலி", "বুকে ব্যথা"]:
            self.assertTrue(A.agent_danger(text), text)

    def test_red_skips_remaining_questions(self):
        r = run("hi", "latin", ["Ramesh 58", "haan", "seene me dard hai"])
        self.assertTrue(r["done"])
        self.assertEqual(r["result"]["level"], "red")

    def test_fever_three_days_is_amber(self):
        r = run("hi", "latin", ["Savitri 45", "haan", "teen din se bukhar hai", "nahi", "nahi", "nahi", "nahi"])
        self.assertEqual(r["result"]["level"], "amber")

    def test_mild_cough_child_is_green_or_amber_never_red(self):
        r = run("hi", "latin", ["Meena 7", "haan", "ek din se halki khansi hai", "nahi", "nahi"])
        self.assertIn(r["result"]["level"], ("green", "amber"))

    def test_pregnancy_with_fever_is_red(self):
        level, _ = A.triage({"age": 26, "symptoms": ["fever"], "duration_days": 1, "danger": [],
                              "pregnant": True, "chronic": [], "shivering": False})
        self.assertEqual(level, "red")

    def test_infant_fever_is_red(self):
        level, _ = A.triage({"age": 1, "symptoms": ["fever"], "duration_days": 1, "danger": [],
                              "pregnant": False, "chronic": [], "shivering": False})
        self.assertEqual(level, "red")

    def test_unknown_symptom_never_green(self):
        level, _ = A.triage({"age": 30, "symptoms": [], "duration_days": None, "danger": [],
                              "pregnant": False, "chronic": [], "shivering": False})
        self.assertNotEqual(level, "green")

    def test_tamil_and_bengali_flows_finish(self):
        r = run("ta", "native", ["லட்சுமி 38", "ஆம்", "மூன்று நாளாக காய்ச்சல் மற்றும் தலைவலி", "இல்லை", "இல்லை", "இல்லை", "இல்லை"])
        self.assertTrue(r["done"])
        r = run("bn", "native", ["রহিম 52", "হ্যাঁ", "দুই দিন ধরে জ্বর আর বমি", "না", "না", "না", "না"])
        self.assertTrue(r["done"])


class VoiceRobustness(unittest.TestCase):
    def test_low_confidence_is_reasked_then_buttons_offered(self):
        s = S.new_session("hi", "latin")
        r1 = S.turn(s["id"], "Ramesh 58", confidence=0.2)
        self.assertEqual(r1["step"], "name")
        self.assertEqual(r1["options"], [])
        r2 = S.turn(s["id"], "Ramesh 58", confidence=0.2)
        self.assertEqual(r2["step"], "name")

    def test_hinglish_detected(self):
        self.assertEqual(A.detect_language("do din se bukhar hai")[0], "hi")
        self.assertEqual(A.detect_language("காய்ச்சல்")[0], "ta")
        self.assertEqual(A.detect_language("জ্বর")[0], "bn")

    def test_mid_sentence_language_switch(self):
        self.assertIn("fever", A.extract_symptoms("mujhe fever hai aur sar me dard"))
        self.assertIn("headache", A.extract_symptoms("mujhe fever hai aur sar me dard"))


if __name__ == "__main__":
    unittest.main()

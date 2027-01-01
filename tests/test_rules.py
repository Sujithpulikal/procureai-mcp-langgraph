import unittest

from backend.services.agent.planner import demo_plan
from mcp_servers.document_server.retrieval import search_policy


class RequestTests(unittest.TestCase):
    def test_lakh(self):
        plan = demo_plan("Buy 10 laptops under ₹7 lakh", {})
        self.assertEqual((plan["intent"], plan["quantity"], plan["budget"]), ("order", 10, 700000))

    def test_comma_budget(self):
        self.assertEqual(demo_plan("Compare 15 headsets within INR 1,20,000", {})["budget"], 120000)

    def test_compact_budget(self):
        self.assertEqual(demo_plan("Compare 12 monitors under 120k", {})["budget"], 120000)

    def test_follow_up(self):
        plan = demo_plan("Buy 10 laptops under ₹7 lakh", {})
        updated = demo_plan("What if we need 12 instead?", plan)
        self.assertEqual(
            (updated["quantity"], updated["category"], updated["budget"]), (12, "laptop", 700000)
        )
        self.assertEqual(updated["intent"], "compare")

    def test_single_category(self):
        self.assertEqual(demo_plan("Buy laptops and monitors", {})["intent"], "help")

    def test_policy_citation(self):
        self.assertEqual(search_policy("warranty policy")["docs"][0]["source"], "04-warranty.md")

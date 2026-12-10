import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from subnet_heartbeat import Node, NodeState, Status, evaluate, run_checks

NODE = Node("miner-1", "miner", netuid=8, endpoint="tcp://127.0.0.1:8091",
            grace_seconds=600)
T0 = 1_700_000_000.0


class TestStateMachine(unittest.TestCase):
    def test_ok_keeps_active(self):
        s = evaluate(NODE, NodeState("miner-1"), True, T0)
        self.assertEqual(s.status, Status.ACTIVE)
        self.assertEqual(s.last_ok_at, T0)

    def test_failure_inside_grace_is_missed(self):
        s = NodeState("miner-1")
        evaluate(NODE, s, True, T0)
        evaluate(NODE, s, False, T0 + 599)
        self.assertEqual(s.status, Status.MISSED)
        self.assertEqual(s.consecutive_failures, 1)

    def test_grace_expiry_alerts(self):
        s = NodeState("miner-1")
        evaluate(NODE, s, True, T0)
        evaluate(NODE, s, False, T0 + 600)
        self.assertEqual(s.status, Status.ALERT)
        self.assertEqual(s.alerted_at, T0 + 600)

    def test_recovery_resets(self):
        s = NodeState("miner-1")
        evaluate(NODE, s, True, T0)
        evaluate(NODE, s, False, T0 + 900)
        self.assertEqual(s.status, Status.ALERT)
        evaluate(NODE, s, True, T0 + 960)
        self.assertEqual(s.status, Status.ACTIVE)
        self.assertEqual(s.consecutive_failures, 0)
        self.assertIsNone(s.alerted_at)

    def test_never_seen_node_gets_grace_from_first_check(self):
        s = NodeState("miner-1")
        evaluate(NODE, s, False, T0)
        self.assertEqual(s.status, Status.MISSED)

    def test_alert_fires_once_per_outage(self):
        states = {}
        a1 = run_checks([NODE], states, now=T0, checker=lambda ep: True)
        a2 = run_checks([NODE], states, now=T0 + 700, checker=lambda ep: False)
        a3 = run_checks([NODE], states, now=T0 + 800, checker=lambda ep: False)
        self.assertEqual((len(a1), len(a2), len(a3)), (0, 1, 0))
        self.assertIn("netuid 8", a2[0]["message"])


if __name__ == "__main__":
    unittest.main()

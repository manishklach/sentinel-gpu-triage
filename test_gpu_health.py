import unittest

from gpu_health import health_report


class ProbeCoverageTests(unittest.TestCase):
    def test_transitions_gaps_and_failures(self):
        probes = [(1,"healthy"), (2,"healthy"), (3,"failed"), (4,"failed"), (10,"failed")]
        samples = [dict(probe=dict(uuid="GPU-test", time_ns=t*10**6, state=s)) for t,s in probes]
        result = health_report(samples,"GPU-test",0,11*10**6,1)
        self.assertEqual(result["interval_ns"],dict(healthy=10**6,failed=10**6,unobserved=9*10**6))
        self.assertEqual(result["observed_availability_pct"],50)
        self.assertIsNone(health_report([],"GPU-test",0,1,1)["observed_availability_pct"])

"""Run the full v0.2 behavioral suite against v0.3 too."""
import test_v02
from preflight_v03 import inspect
class V03Regression(test_v02.Tests):
    @classmethod
    def setUpClass(cls):
        cls.original_inspect=test_v02.inspect
        test_v02.inspect=inspect
    @classmethod
    def tearDownClass(cls):
        test_v02.inspect=cls.original_inspect

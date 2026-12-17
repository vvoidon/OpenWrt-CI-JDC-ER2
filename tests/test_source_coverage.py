from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from source_coverage import relevant_path


class KernelChanges(unittest.TestCase):
    def test_shared_and_device_inputs(self):
        for path in ("Makefile", "generic/config-6.18", "qualcommbe/image/ipq53xx.mk"):
            self.assertTrue(relevant_path("source", "firmware", "target/linux/" + path), path)

    def test_unrelated_targets(self):
        for path in ("mediatek/Makefile", "qualcommbe/image/ipq95xx.mk"):
            self.assertFalse(relevant_path("source", "firmware", "target/linux/" + path), path)

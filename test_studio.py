import os
import unittest
from unittest.mock import patch
from codex_provider import configured

class StudioTests(unittest.TestCase):
    def test_disabled_without_configuration(self):
        with patch.dict(os.environ,{},clear=True):
            self.assertFalse(configured())
    def test_reject_root(self):
        with patch.dict(os.environ,{"BUILD_STUDIO_CODEX":"/bin/sh","BUILD_STUDIO_PASSWORD":"test"}):
            with patch("os.geteuid",return_value=0):
                self.assertFalse(configured())

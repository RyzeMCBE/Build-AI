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

    def test_explicit_root_opt_in_requires_password(self):
        with patch.dict(os.environ,{"BUILD_STUDIO_CODEX":"/bin/sh","BUILD_STUDIO_ROOT_CLI":"1"},clear=True):
            with patch("os.geteuid",return_value=0):
                self.assertFalse(configured())
                with patch.dict(os.environ,{"BUILD_STUDIO_PASSWORD":"test"}):
                    self.assertTrue(configured())

    def test_http_access_is_explicit_and_local_only(self):
        from app import detailed_access
        from types import SimpleNamespace
        http=SimpleNamespace(url=SimpleNamespace(scheme="http"))
        with patch.dict(os.environ,{"BUILD_STUDIO_PASSWORD":"test"},clear=True):
            with patch("app.local_configured",return_value=True):
                self.assertFalse(detailed_access(http))
                with patch.dict(os.environ,{"BUILD_STUDIO_LOCAL_HTTP":"1"}):
                    self.assertTrue(detailed_access(http))
            with patch("app.local_configured",return_value=False):
                with patch.dict(os.environ,{"BUILD_STUDIO_LOCAL_HTTP":"1"}):
                    self.assertFalse(detailed_access(http))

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

    def test_provider_failure_has_safe_reason(self):
        import app
        import threading
        from provider_errors import ProviderError
        key="test-safe-error"
        app._jobs[key]={"state":"working","stage":"Interpretación"}
        app._cancel[key]=threading.Event()
        data=app.ArchitectRequest(description="Castillo",size=150,height=60)
        provider=__import__("unittest.mock",fromlist=["Mock"]).Mock(side_effect=ProviderError("Codex agotó el tiempo máximo."))
        app._ai_lock.acquire()
        try:
            with patch("app.projects.finish_job"):
                app._run_job(key,data,provider)
            self.assertEqual(app._jobs[key]["state"],"error")
            self.assertIn("Codex agotó el tiempo máximo",app._jobs[key]["error"])
            self.assertIn("Planificación",app._jobs[key]["error"])
            self.assertEqual(provider.call_count,1)
        finally:
            app._jobs.pop(key,None)

    def test_invalid_plan_retries_once(self):
        import app
        import threading
        from unittest.mock import Mock
        from provider_errors import InvalidPlanError
        key="test-invalid-plan"
        app._jobs[key]={"state":"working","stage":"Interpretación"}
        app._cancel[key]=threading.Event()
        data=app.ArchitectRequest(description="Castillo",size=150,height=60)
        provider=Mock(side_effect=InvalidPlanError("Plano inválido"))
        app._ai_lock.acquire()
        try:
            with patch("app.projects.finish_job"):
                app._run_job(key,data,provider)
            self.assertEqual(provider.call_count,2)
            self.assertIn("Corrección",app._jobs[key]["error"])
            self.assertIn("Castillo",provider.call_args.args[0])
        finally:
            app._jobs.pop(key,None)

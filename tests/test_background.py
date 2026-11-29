"""Check that a worker delivers its result from another thread.
GUI widgets are never needed for this check.
"""
from queue import Queue
from threading import get_ident
from unittest import TestCase

from services.background import start_worker


class BackgroundTests(TestCase):
    def test_delivers_result_from_worker_thread(self) -> None:
        results = Queue()
        start_worker(get_ident, results)
        self.assertNotEqual(results.get(timeout=2), get_ident())

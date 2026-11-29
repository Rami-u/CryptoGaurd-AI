"""Run work away from the desktop event loop.
Deliver results through a queue so only the Tkinter thread updates widgets.
"""
from queue import Queue
from threading import Thread
from typing import Callable, TypeVar

T = TypeVar("T")


def start_worker(work: Callable[[], T], results: Queue[T]) -> None:
    # Tkinter widgets belong to the main thread. Workers only put results here.
    Thread(target=lambda: results.put(work()), daemon=True).start()

import asyncio
import threading
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from rig_motion.client import RigClient
from rig_motion.marlin_simulator import FakeMarlin
from rig_motion.server import Config, RigService


class ServiceThread:
    """A RigService on its own event loop in a background thread, as in production."""

    def __init__(self, config, link):
        self.loop = asyncio.new_event_loop()
        self.service = RigService(config, link)
        self.ready = threading.Event()
        self.error = None
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        asyncio.set_event_loop(self.loop)
        try:
            self.server = self.loop.run_until_complete(self.service.start())
        except Exception as exc:          # surface start-up failures in the test
            self.error = exc
            self.ready.set()
            return
        self.ready.set()
        self.loop.run_forever()

    def start(self):
        self.thread.start()
        assert self.ready.wait(10), "service didn't start"
        if self.error:
            raise self.error
        return self

    def call(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result(30)

    def stop(self):
        if getattr(self, "stopped", False):
            return
        self.stopped = True

        async def shutdown():
            self.server.close()
            await self.service.close()
        if not self.error:
            self.call(shutdown())
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join(5)


@pytest.fixture
def socket_path():
    # macOS temp paths combined with pytest test names exceed the Unix socket limit.
    with TemporaryDirectory(dir="/tmp", prefix="rig-test-") as directory:
        yield str(Path(directory) / "rig.sock")


@pytest.fixture
def make_rig(tmp_path, socket_path):
    """make_rig(homing=False, reset_on_open=True, **config) -> (service_thread, fake, client)"""
    started = []

    def make(homing=False, spindle=False, reset_on_open=True, fake=None, state_file=None, **overrides):
        fake = fake or FakeMarlin(homing=homing, spindle=spindle).start(banner=False)
        config = Config(device=fake.path, socket_path=socket_path,
                        state_file=str(state_file or tmp_path / "state.json"),
                        boot_wait_s=1.0, command_timeout_s=2.0, wait_timeout_s=5.0, **overrides)
        st = ServiceThread(config, fake.make_link(reset_on_open=reset_on_open)).start()
        started.append((st, fake))
        return st, fake, RigClient(config.socket_path, owner="test")

    yield make
    for st, fake in started:
        st.stop()
        fake.close()

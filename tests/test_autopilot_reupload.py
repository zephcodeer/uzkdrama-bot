"""Forward-restricted donors: download + re-upload fallback with strict resource guards."""

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
for p in (BASE_DIR, BASE_DIR / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from scripts.autopilot_reupload import ReuploadPolicy, ReuploadSkipped, reupload_message


class FakeClient:
    def __init__(self, fail_upload=False):
        self.downloads = []
        self.uploads = []
        self.fail_upload = fail_upload

    async def download_media(self, msg, file=None, **kwargs):
        Path(file).write_bytes(b"x" * 16)
        self.downloads.append(file)
        return file

    async def send_file(self, entity, file, **kwargs):
        if self.fail_upload:
            raise RuntimeError("upload broke")
        self.uploads.append((entity, file, kwargs))
        return SimpleNamespace(id=777)


def make_msg(size=1000, text="Doktor X 3-qism"):
    media = SimpleNamespace(size=size, attributes=["video-attr"])
    return SimpleNamespace(id=5, chat_id=-1001, message=text, text=text, video=media, document=media, file=SimpleNamespace(size=size))


def run(coro):
    return asyncio.run(coro)


def policy(**kw):
    base = dict(max_bytes=10_000, min_free_after=100, free_bytes=lambda path: 10_000_000)
    base.update(kw)
    return ReuploadPolicy(**base)


def test_successful_reupload_keeps_caption_and_attributes_and_cleans_up(tmp_path):
    client = FakeClient()
    sent = run(reupload_message(client, make_msg(), -100999, tmp_path, policy()))
    assert sent.id == 777
    entity, file, kwargs = client.uploads[0]
    assert entity == -100999
    assert kwargs["caption"] == "Doktor X 3-qism"
    assert kwargs["attributes"] == ["video-attr"]
    assert kwargs["supports_streaming"] is True
    assert not Path(file).exists(), "temp file must be removed after upload"


def test_oversize_media_is_skipped_without_downloading(tmp_path):
    client = FakeClient()
    with pytest.raises(ReuploadSkipped) as exc:
        run(reupload_message(client, make_msg(size=50_000), -100999, tmp_path, policy()))
    assert exc.value.reason == "too_big"
    assert client.downloads == []


def test_low_disk_space_is_skipped_without_downloading(tmp_path):
    client = FakeClient()
    with pytest.raises(ReuploadSkipped) as exc:
        run(reupload_message(client, make_msg(size=5_000), -100999, tmp_path, policy(free_bytes=lambda p: 5_050)))
    assert exc.value.reason == "low_disk"
    assert client.downloads == []


def test_failed_upload_still_removes_temp_file(tmp_path):
    client = FakeClient(fail_upload=True)
    with pytest.raises(RuntimeError):
        run(reupload_message(client, make_msg(), -100999, tmp_path, policy()))
    assert list(tmp_path.iterdir()) == []


def test_transfers_are_serialised(tmp_path):
    order = []

    class SlowClient(FakeClient):
        async def download_media(self, msg, file=None, **kwargs):
            order.append(("start", msg.id))
            await asyncio.sleep(0.05)
            order.append(("end", msg.id))
            return await super().download_media(msg, file=file)

    async def go():
        client = SlowClient()
        a, b = make_msg(), make_msg()
        b.id = 6
        await asyncio.gather(
            reupload_message(client, a, -1, tmp_path, policy()),
            reupload_message(client, b, -1, tmp_path, policy()),
        )

    run(go())
    assert [e[0] for e in order] == ["start", "end", "start", "end"]

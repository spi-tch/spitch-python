import sys
import runpy
from pathlib import Path

import httpx
import respx
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("status", [200, 403])
def test_download_file(
    status: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    respx_mock: respx.MockRouter,
) -> None:
    output = tmp_path / "sample.wav"
    wav = (ROOT / "scripts" / "fixtures" / "silence.wav").read_bytes()
    signed_url = "https://storage.test/fixture?signature=opaque"
    metadata = respx_mock.get("https://api.test/v1/files/fixture/url?ttl=15").mock(
        return_value=httpx.Response(
            200,
            json={"file_id": "fixture", "url": signed_url, "expires_at": "2026-12-02T09:15:00Z", "size_bytes": None},
        )
    )
    storage = respx_mock.get(signed_url).mock(
        return_value=httpx.Response(status, content=wav if status == 200 else b"")
    )
    monkeypatch.setenv("SPITCH_BASE_URL", "https://api.test")
    monkeypatch.setenv("SPITCH_API_KEY", "fixture-key")
    monkeypatch.setattr(sys, "argv", ["download_file.py", "fixture", str(output)])

    if status == 200:
        runpy.run_path(str(ROOT / "examples" / "download_file.py"), run_name="__main__")
        assert output.read_bytes() == wav
    else:
        with pytest.raises(SystemExit, match="1"):
            runpy.run_path(str(ROOT / "examples" / "download_file.py"), run_name="__main__")
        assert not output.exists()

    assert metadata.calls.last.request.headers["authorization"] == "Bearer fixture-key"
    assert "authorization" not in storage.calls.last.request.headers
    out, err = capsys.readouterr()
    assert signed_url not in out + err
    if status == 200:
        assert "2026-12-02T09:15:00Z" in out
    else:
        assert "HTTP 403" in err

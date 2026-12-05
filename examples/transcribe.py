"""Transcribe a local recording, or use the public demo when no path is supplied."""

import argparse
from pathlib import Path

from spitch import Spitch

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("recording", nargs="?", type=Path, help="Path to a local audio file")
args = parser.parse_args()

with Spitch() as client:
    if args.recording is None:
        result = client.speech.transcribe(url="https://spitch.app/docs-assets/audio/voices/ngozi.wav")
    else:
        with args.recording.open("rb") as audio:
            result = client.speech.transcribe(content=audio)
    print(result.text)

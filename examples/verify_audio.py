"""Check the provenance of a local audio file or a public audio URL."""

import argparse
from pathlib import Path

from spitch import Spitch

parser = argparse.ArgumentParser(description=__doc__)
source = parser.add_mutually_exclusive_group(required=True)
source.add_argument("--file", type=Path, help="Path to a recording, for example a generated WAV")
source.add_argument("--url", help="Public HTTP(S) audio URL")
args = parser.parse_args()

with Spitch() as client:
    if args.file:
        with args.file.open("rb") as audio:
            result = client.speech.verify(content=audio)
    else:
        result = client.speech.verify(url=args.url)

if result.metadata_verified:
    print("Verified signed Spitch metadata")
    if result.request_id:
        print("Generation request ID:", result.request_id)
elif result.watermark_detected:
    print("Legacy watermark signal only; origin unverified")
else:
    print("No verified Spitch metadata")

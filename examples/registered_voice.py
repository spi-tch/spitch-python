"""Register a short reference recording, generate a WAV, and delete the newly created voice."""

import argparse
from pathlib import Path

from spitch import Spitch, omit


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", required=True, type=Path, help="Clear 2–30 second recording of one speaker")
    parser.add_argument("--transcript", required=True, help="Exact words spoken in the recording")
    parser.add_argument("--name", required=True, help="Display name for the new voice")
    parser.add_argument("--text", required=True, help="Line to synthesize")
    parser.add_argument("--language", help="Language of the recording and synthesized line (e.g. yo)")
    parser.add_argument("--consent", action="store_true", required=True, help="Confirm the speaker gave permission")
    parser.add_argument("--output", type=Path, default=Path("voice-preview.wav"))
    args = parser.parse_args()

    with Spitch(max_retries=0) as client:
        print(f"{len(client.voices.list().voices)} voices available before registration.")
        voice = client.voices.register(
            audio=args.audio, name=args.name, transcript=args.transcript, language=args.language, consent=True
        )
        print(f"Registered {voice.voice_id}", flush=True)
        try:
            registered = client.voices.retrieve(voice.voice_id)
            print(f"{registered.name}: {registered.status}")
            response = client.speech.generate(
                voice=registered.voice_id,
                text=args.text,
                format="wav",
                language=args.language or omit,
            )
            response.write_to_file(args.output)
            print(f"Saved {args.output}")
        finally:
            receipt = client.voices.delete(voice.voice_id)
            print(f"Deleted {receipt.voice_id}")


if __name__ == "__main__":
    main()

"""Download a ready file: python download_file.py FILE_ID OUTPUT_PATH."""

import argparse
from pathlib import Path

import httpx

from spitch import Spitch, APIError


def download(file_id: str, output: Path) -> None:
    with Spitch() as client:
        link = client.files.download(file_id, ttl=15)
    # The URL already grants read access. Use a separate client without the workspace key.
    with httpx.stream("GET", link["url"]) as response:
        if not response.is_success:
            raise RuntimeError(f"Storage returned HTTP {response.status_code}. Request a fresh link and try again.")
        destination = output.open("xb")
        try:
            with destination:
                for chunk in response.iter_bytes():
                    destination.write(chunk)
        except BaseException:
            output.unlink()
            raise
    print(f"Saved {output}. Link expires at {link['expires_at']}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download a workspace file using SPITCH_API_KEY.")
    parser.add_argument("file_id")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        download(args.file_id, args.output)
    except APIError as exc:
        parser.exit(1, f"Could not request a download link ({type(exc).__name__}).\n")
    except httpx.HTTPError:
        parser.exit(1, "Could not read the signed download. Request a fresh link and try again.\n")
    except (OSError, RuntimeError) as exc:
        parser.exit(1, f"{exc}\n")

# Speech

Types:

```python
from spitch.types import Segment, Transcription
```

Methods:

- <code title="post /v1/speech">client.speech.<a href="./src/spitch/resources/speech.py">generate</a>(\*\*<a href="src/spitch/types/speech_generate_params.py">params</a>) -> BinaryAPIResponse</code>
- <code title="post /v1/transcriptions">client.speech.<a href="./src/spitch/resources/speech.py">transcribe</a>(\*\*<a href="src/spitch/types/speech_transcribe_params.py">params</a>) -> <a href="./src/spitch/types/transcription.py">Transcription</a></code>

Pass one source to `speech.transcribe`: `content` for an upload or `url` for a public HTTP(S) audio URL. [Run the transcription example](examples/transcribe.py) with `SPITCH_API_KEY` set.

# Text

Types:

```python
from spitch.types import Diacritics, Translation
```

Methods:

- <code title="post /v1/diacritics">client.text.<a href="./src/spitch/resources/text.py">tone_mark</a>(\*\*<a href="src/spitch/types/text_tone_mark_params.py">params</a>) -> <a href="./src/spitch/types/diacritics.py">Diacritics</a></code>
- <code title="post /v1/translate">client.text.<a href="./src/spitch/resources/text.py">translate</a>(\*\*<a href="src/spitch/types/text_translate_params.py">params</a>) -> <a href="./src/spitch/types/translation.py">Translation</a></code>

# Files

Types:

```python
from spitch.types import FileMeta, FileUsage, FileDeleteResponse
```

Methods:

- <code title="get /v1/files">client.files.<a href="./src/spitch/resources/files.py">list</a>(\*\*<a href="src/spitch/types/file_list_params.py">params</a>) -> <a href="./src/spitch/types/file_meta.py">SyncFilesCursor[FileMeta]</a></code>
- <code title="delete /v1/files/{file_id}">client.files.<a href="./src/spitch/resources/files.py">delete</a>(file_id) -> <a href="./src/spitch/types/file_delete_response.py">FileDeleteResponse</a></code>
- <code title="get /v1/files/{file_id}/url">client.files.<a href="./src/spitch/resources/files.py">download</a>(file_id, \*\*<a href="src/spitch/types/file_download_params.py">params</a>) -> <a href="./src/spitch/types/file_download_response.py">FileDownloadResponse</a></code>
- <code title="get /v1/files/{file_id}">client.files.<a href="./src/spitch/resources/files.py">get</a>(file_id) -> <a href="./src/spitch/types/file_meta.py">FileMeta</a></code>
- <code title="post /v1/files">client.files.<a href="./src/spitch/resources/files.py">upload</a>(\*\*<a href="src/spitch/types/file_upload_params.py">params</a>) -> <a href="./src/spitch/types/file_meta.py">FileMeta</a></code>
- <code title="get /v1/files:usage">client.files.<a href="./src/spitch/resources/files.py">usage</a>() -> <a href="./src/spitch/types/file_usage.py">FileUsage</a></code>

Set `SPITCH_API_KEY` for the workspace that owns the file and run [`python examples/download_file.py FILE_ID OUTPUT_PATH`](./examples/download_file.py) to save the audio. The link expires at `expires_at`. Call `files.download` again for a fresh link.

# Balance

Read the prepaid USD credit for the account that owns the API key with `client.balance.get()` or `await async_client.balance.get()`. The amount is an exact decimal string. An unsuccessful lookup raises an SDK error. [Endpoint reference](https://spitch.app/docs/api-reference/billing/check-balance) · [Runnable batch credit check](examples/check_balance.py)

## Background transcription

`client.speech.submit_transcription()`, `client.speech.get_transcription()`, `client.speech.wait_for_transcription()`. See the [two-process example](examples/transcription_job.py).

# Voices

Use the API key for the workspace that owns the voice. All four methods are also available on `AsyncSpitch`.

- `client.voices.list().voices` lists the available built-in and custom voices. The list can be empty.
- `client.voices.retrieve(voice_id)` returns its metadata.
- `client.voices.register(audio=Path("reference.wav"), name=name, transcript=transcript, consent=True)` registers a recording of a speaker who gave permission. Supply the exact transcript. You can also pass a reference `language`. Registration sends one multipart request; if the connection fails, check your workspace before submitting again.
- `client.voices.delete(voice_id)` deletes a custom voice owned by the workspace and returns its ID and deletion status.

Pass the returned `voice_id` to `client.speech.generate(voice=voice.voice_id, text=...)`. The [runnable example](examples/registered_voice.py) generates a WAV and deletes the voice it created. Set `SPITCH_API_KEY` and supply your own consented recording:

```bash
python examples/registered_voice.py --audio reference.wav --name "Demo voice" \
  --transcript "The exact words in your recording" --consent \
  --text "The line to synthesize" --language en
```

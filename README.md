# Spitch Python API library

<!-- prettier-ignore -->
[![PyPI version](https://img.shields.io/pypi/v/spitch.svg?label=pypi%20(stable))](https://pypi.org/project/spitch/)

The Spitch Python library provides convenient access to the Spitch REST API from any Python 3.9+
application. The library includes type definitions for all request params and response fields,
and offers both synchronous and asynchronous clients powered by [httpx](https://github.com/encode/httpx).

Spitch maintains this SDK. See [CONTRIBUTING.md](CONTRIBUTING.md) for development and release instructions.

## Documentation

See the REST API documentation and the full Python interface. [Spitch documentation](https://spitch.app/docs) · [Python API reference](api.md)

## Installation

```sh
# install from PyPI
pip install spitch
```

## First speech request

Create an API key in the workspace you want to use. Set `SPITCH_API_KEY` in the shell that will run the example. In Bash or zsh, these commands read the key with input hidden. [Studio API keys](https://spitch.app/api/keys)

```sh
printf 'Spitch API key: '
IFS= read -rs SPITCH_API_KEY
printf '\n'
export SPITCH_API_KEY
```

To start in a clean Python environment, run the following in your project directory.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install spitch==1.54.0
```

Save the example as `first_request.py` and run `python first_request.py`. It makes one speech request with retries disabled and writes the Igbo greeting to `hello.wav` in the current directory. [Runnable starter](examples/first_request.py)

```python
from spitch import Spitch

with Spitch(max_retries=0) as client:
    response = client.speech.generate(
        text="Nnọọ na Spitch. Ọ dị ezigbo mma inwe gị ebe a.",
        voice="ngozi",
        language="ig",
        format="wav",
    )
    response.write_to_file("hello.wav")

print("Saved hello.wav")
request_id = response.headers.get("x-request-id")
if not request_id:
    raise SystemExit("The response did not include a request ID.")
print(f"Request ID: {request_id}")
```

The second line contains the ID returned for your call.

```text
Saved hello.wav
Request ID: <your request ID>
```

Open Logs in the workspace that owns the key. Select the recent successful `POST /v1/speech` and compare the request ID in its details with the one printed above. [Studio Logs](https://spitch.app/api/logs)

## Async usage

The async starter makes the same request with `AsyncSpitch`, awaits the response and writes `hello.wav`. Run it with `python first_request_async.py` after saving the example. [Async starter](examples/first_request_async.py)

### With aiohttp

By default, the async client uses `httpx` for HTTP requests. However, for improved concurrency performance you may also use `aiohttp` as the HTTP backend.

You can enable this by installing `aiohttp`:

```sh
# install from PyPI
pip install spitch[aiohttp]
```

Then you can enable it by instantiating the client with `http_client=DefaultAioHttpClient()`:

```python
import os
import asyncio
from spitch import DefaultAioHttpClient
from spitch import AsyncSpitch


async def main() -> None:
    async with AsyncSpitch(
        api_key=os.environ.get("SPITCH_API_KEY"),  # This is the default and can be omitted
        http_client=DefaultAioHttpClient(),
    ) as client:
        response = await client.speech.generate(
            text="Bawo ni, ololufe?",
            voice="femi",
        )


asyncio.run(main())
```

## Using types

Nested request parameters are [TypedDicts](https://docs.python.org/3/library/typing.html#typing.TypedDict). Responses are [Pydantic models](https://docs.pydantic.dev) which also provide helper methods for things like:

- Serializing back into JSON, `model.to_json()`
- Converting to a dictionary, `model.to_dict()`

Typed requests and responses provide autocomplete and documentation within your editor. If you would like to see type errors in VS Code to help catch bugs earlier, set `python.analysis.typeCheckingMode` to `basic`.

## Pagination

List methods in the Spitch API are paginated.

This library provides auto-paginating iterators with each list response, so you do not have to request successive pages manually:

```python
from spitch import Spitch

client = Spitch()

all_files = []
# Automatically fetches more pages as needed.
for file in client.files.list(
    limit=50,
):
    # Do something with file here
    all_files.append(file)
print(all_files)
```

Or, asynchronously:

```python
import asyncio
from spitch import AsyncSpitch

client = AsyncSpitch()


async def main() -> None:
    all_files = []
    # Iterate through items across all pages, issuing requests as needed.
    async for file in client.files.list(
        limit=50,
    ):
        all_files.append(file)
    print(all_files)


asyncio.run(main())
```

Alternatively, you can use the `.has_next_page()`, `.next_page_info()`, or `.get_next_page()` methods for more granular control working with pages:

```python
first_page = await client.files.list(
    limit=50,
)
if first_page.has_next_page():
    print(f"will fetch next page using these details: {first_page.next_page_info()}")
    next_page = await first_page.get_next_page()
    print(f"number of items we just fetched: {len(next_page.items)}")

# Remove `await` for non-async usage.
```

Or just work directly with the returned data:

```python
first_page = await client.files.list(
    limit=50,
)

print(f"next page cursor: {first_page.next_cursor}")  # => "next page cursor: ..."
for file in first_page.items:
    print(file.file_id)

# Remove `await` for non-async usage.
```

## File uploads

Request parameters that correspond to file uploads can be passed as `bytes`, or a [`PathLike`](https://docs.python.org/3/library/os.html#os.PathLike) instance or a tuple of `(filename, contents, media type)`.

```python
from pathlib import Path
from spitch import Spitch

client = Spitch()

client.speech.transcribe(
    content=Path("/path/to/file"),
)
```

The async client uses the exact same interface. If you pass a [`PathLike`](https://docs.python.org/3/library/os.html#os.PathLike) instance, the file contents will be read asynchronously automatically.

## Handling errors

When the library is unable to connect to the API (for example, due to network connection problems or a timeout), a subclass of `spitch.APIConnectionError` is raised.

When the API returns a non-success status code (that is, 4xx or 5xx
response), a subclass of `spitch.APIStatusError` is raised, containing `status_code` and `response` properties.

All errors inherit from `spitch.APIError`.

```python
import spitch
from spitch import Spitch

client = Spitch()

try:
    client.speech.generate(
        text="Bawo ni, ololufe?",
        voice="sade",
    )
except spitch.APIConnectionError as e:
    print("The server could not be reached")
    print(e.__cause__)  # an underlying Exception, likely raised within httpx.
except spitch.RateLimitError as e:
    print("A 429 status code was received; we should back off a bit.")
except spitch.APIStatusError as e:
    print("Another non-200-range status code was received")
    print(e.status_code)
    print(e.response)
```

Error codes are as follows:

| Status Code | Error Type                 |
| ----------- | -------------------------- |
| 400         | `BadRequestError`          |
| 401         | `AuthenticationError`      |
| 403         | `PermissionDeniedError`    |
| 404         | `NotFoundError`            |
| 422         | `UnprocessableEntityError` |
| 429         | `RateLimitError`           |
| >=500       | `InternalServerError`      |
| N/A         | `APIConnectionError`       |

### Retries

Certain errors are automatically retried 2 times by default, with a short exponential backoff.
Connection errors (for example, due to a network connectivity problem), 408 Request Timeout, 409 Conflict,
429 Rate Limit, and >=500 Internal errors are all retried by default.

The [bounded batch example](examples/rate_limited_batch.py) reads metadata for workspace files one at a time. It prints the server’s retry advice, allows three total attempts within 30 seconds per file and stops on a billing failure. With `SPITCH_API_KEY` set, run:

```sh
python examples/rate_limited_batch.py FILE_ID [FILE_ID ...]
```

You can use the `max_retries` option to configure or disable retry settings:

```python
from spitch import Spitch

# Configure the default for all requests:
client = Spitch(
    # default is 2
    max_retries=0,
)

# Or, configure per-request:
client.with_options(max_retries=5).speech.generate(
    text="Bawo ni, ololufe?",
    voice="sade",
)
```

### Timeouts

By default requests time out after 1 minute. You can configure this with a `timeout` option,
which accepts a float or an [`httpx.Timeout`](https://www.python-httpx.org/advanced/timeouts/#fine-tuning-the-configuration) object:

```python
from spitch import Spitch

# Configure the default for all requests:
client = Spitch(
    # 20 seconds (default is 1 minute)
    timeout=20.0,
)

# More granular control:
client = Spitch(
    timeout=httpx.Timeout(60.0, read=5.0, write=10.0, connect=2.0),
)

# Override per-request:
client.with_options(timeout=5.0).speech.generate(
    text="Bawo ni, ololufe?",
    voice="sade",
)
```

On timeout, an `APITimeoutError` is thrown.

Note that requests that time out are [retried twice by default](#retries).

## Receiving signed transcription webhooks

Pass the unmodified request bytes, the `Spitch-Signature` header and your endpoint signing secret to the verifier before parsing the body.

```python
import json

from spitch import verify_webhook_signature

if verify_webhook_signature(raw_body, signature_header, endpoint_secret):
    event = json.loads(raw_body)
```

The default freshness window is five minutes in either direction. Keep the receiver's clock synchronized. During secret rotation the header can contain two signatures and either corresponding secret can verify the delivery.

The local receiver persists one receipt per signed event name and resource ID in SQLite. It accepts both job IDs (`data.id`) and task IDs (`data.task_id`). Set `SPITCH_WEBHOOK_SECRET` to the endpoint signing secret in your environment, then start it from the repository root. [Runnable receiver](examples/webhook_receiver.py)

```sh
python examples/webhook_receiver.py --port 8000 --database webhook-effects.sqlite3
```

POST requests go to `/webhooks/spitch`. The example accepts bodies up to 1 MiB. The first commit returns `{"status":"accepted"}`. A valid retry returns `{"status":"duplicate"}`, even after a restart. Use a separate database for each endpoint. If your application needs to trigger external work, queue that work durably in the same transaction.

## Advanced

### Logging

We use the standard library [`logging`](https://docs.python.org/3/library/logging.html) module.

You can enable logging by setting the environment variable `SPITCH_LOG` to `debug`.

```shell
$ export SPITCH_LOG=debug
```

### How to tell whether `None` means `null` or missing

In an API response, a field may be explicitly `null`, or missing entirely; in either case, its value is `None` in this library. You can differentiate the two cases with `.model_fields_set`:

```py
if response.my_field is None:
  if 'my_field' not in response.model_fields_set:
    print('Got json like {}, without a "my_field" key present at all.')
  else:
    print('Got json like {"my_field": null}.')
```

### Accessing raw response data (e.g. headers)

The "raw" Response object can be accessed by prefixing `.with_raw_response.` to any HTTP method call, e.g.,

```py
from spitch import Spitch

client = Spitch()
response = client.speech.with_raw_response.generate(
    text="Bawo ni, ololufe?",
    voice="sade",
)
print(response.headers.get('X-My-Header'))

speech = response.parse()  # get the object that `speech.generate()` would have returned
print(speech)
```

These methods return an [`APIResponse`](https://github.com/spi-tch/spitch-python/tree/main/src/spitch/_response.py) object.

The async client returns an [`AsyncAPIResponse`](https://github.com/spi-tch/spitch-python/tree/main/src/spitch/_response.py) with the same structure, the only difference being `await`able methods for reading the response content.

#### `.with_streaming_response`

The above interface eagerly reads the full response body when you make the request, which may not always be what you want.

To stream the response body, use `.with_streaming_response` instead, which requires a context manager and only reads the response body once you call `.read()`, `.text()`, `.json()`, `.iter_bytes()`, `.iter_text()`, `.iter_lines()` or `.parse()`. In the async client, these are async methods.

```python
with client.speech.with_streaming_response.generate(
    text="Bawo ni, ololufe?",
    voice="sade",
) as response:
    print(response.headers.get("X-My-Header"))

    for line in response.iter_lines():
        print(line)
```

The context manager is required so that the response will reliably be closed.

### Making custom/undocumented requests

This library is typed for convenient access to the documented API.

If you need to access undocumented endpoints, params, or response properties, the library can still be used.

#### Undocumented endpoints

To make requests to undocumented endpoints, you can make requests using `client.get`, `client.post`, and other
http verbs. Options on the client will be respected (such as retries) when making this request.

```py
import httpx

response = client.post(
    "/foo",
    cast_to=httpx.Response,
    body={"my_param": True},
)

print(response.headers.get("x-foo"))
```

#### Undocumented request params

If you want to explicitly send an extra param, you can do so with the `extra_query`, `extra_body`, and `extra_headers` request
options.

#### Undocumented response properties

To access undocumented response properties, you can access the extra fields like `response.unknown_prop`. You
can also get all the extra fields on the Pydantic model as a dict with
[`response.model_extra`](https://docs.pydantic.dev/latest/api/base_model/#pydantic.BaseModel.model_extra).

### Configuring the HTTP client

You can directly override the [httpx client](https://www.python-httpx.org/api/#client) to customize it for your use case, including:

- Support for proxies
- Custom transports
- Additional [advanced](https://www.python-httpx.org/advanced/clients/) functionality

```python
from spitch import Spitch, DefaultHttpxClient

client = Spitch(
    # Or use the `SPITCH_BASE_URL` env var
    base_url="http://my.test.server.example.com:8083",
    http_client=DefaultHttpxClient(
        proxies="http://my.test.proxy.example.com",
        transport=httpx.HTTPTransport(local_address="0.0.0.0"),
    ),
)
```

You can also customize the client on a per-request basis by using `with_options()`:

```python
client.with_options(http_client=DefaultHttpxClient(...))
```

### Managing HTTP resources

By default the library closes underlying HTTP connections whenever the client is [garbage collected](https://docs.python.org/3/reference/datamodel.html#object.__del__). You can manually close the client using the `.close()` method if desired, or with a context manager that closes when exiting.

```py
from spitch import Spitch

with Spitch() as client:
  # make requests here
  ...

# HTTP client is now closed
```

## Versioning

This package generally follows [SemVer](https://semver.org/spec/v2.0.0.html) conventions, though certain backwards-incompatible changes may be released as minor versions:

1. Changes that only affect static types, without breaking runtime behavior.
2. Changes to library internals which are technically public but not intended or documented for external use. _(Please open a GitHub issue to let us know if you are relying on such internals.)_
3. Changes that we do not expect to impact the vast majority of users in practice.

We take backwards-compatibility seriously and work hard to ensure you can rely on a smooth upgrade experience.

We are keen for your feedback; please open an [issue](https://www.github.com/spi-tch/spitch-python/issues) with questions, bugs, or suggestions.

### Determining the installed version

If you've upgraded to the latest version but aren't seeing any new features you were expecting then your python environment is likely still using an older version.

You can determine the version that is being used at runtime with:

```py
import spitch
print(spitch.__version__)
```

## Requirements

The published `spitch==1.52.0` wheel requires Python 3.9 or higher and declares `httpx>=0.23.0,<1`. The synchronous and asynchronous speech starters were verified on CPython 3.12.7 with HTTPX 0.28.0, 0.28.1 and 0.29.0. A clean install of the SDK on November 28, 2026 resolved HTTPX 0.29.0 by default. Each made one request to a local HTTP fixture, saved its WAV response, and printed the matching request ID. [PyPI release metadata](https://pypi.org/pypi/spitch/1.52.0/json) · [HTTPX compatibility issue #162](https://github.com/spi-tch/spitch-python/issues/162)

## Contributing

See [the contributing documentation](./CONTRIBUTING.md).

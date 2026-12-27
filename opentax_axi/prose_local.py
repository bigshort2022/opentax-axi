"""Finite, proxy-free, redirect-denied inference to an explicit IPv4 loopback API."""

import http.client
import json
import time
import urllib.error
import urllib.parse
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise urllib.error.HTTPError(args[0].full_url, 302, "REDIRECT_REFUSED", None, None)


class LoopbackSource(urllib.request.HTTPHandler):
    """Bind the client socket to IPv4 loopback so the request cannot leave the host."""

    def http_open(self, req):
        return self.do_open(http.client.HTTPConnection, req, source_address=("127.0.0.1", 0))


def chat(endpoint, model, messages, *, max_tokens=512, timeout=120):
    parsed = urllib.parse.urlsplit(endpoint)
    if (
        parsed.scheme != "http"
        or parsed.hostname != "127.0.0.1"
        or not parsed.port
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path != "/v1/chat/completions"
    ):
        raise ValueError("LOOPBACK_ENDPOINT_REQUIRED")
    if type(max_tokens) is not int or not 1 <= max_tokens <= 2048 or not 0 < timeout <= 240:
        raise ValueError("INVALID_INFERENCE_BOUND")
    body = json.dumps(
        {
            "model": model,
            "messages": messages,
            "temperature": 0,
            "stream": False,
            "max_tokens": max_tokens,
            "chat_template_kwargs": {"enable_thinking": False},
        }
    ).encode()
    if len(body) > 256000:
        raise ValueError("REQUEST_TOO_LARGE")
    started = time.monotonic()
    result = {"status": "harness_error", "raw_text": "", "finish_reason": None, "error_code": None}
    try:
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), NoRedirect(), LoopbackSource()
        )
        request = urllib.request.Request(
            endpoint, data=body, headers={"Content-Type": "application/json"}
        )
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(131073)
        if len(raw) > 131072:
            result["error_code"] = "RESPONSE_TOO_LARGE"
        else:
            data = json.loads(raw)
            choice = data["choices"][0]
            message = choice["message"]
            content = message.get("content")
            if not isinstance(content, str) or not content.strip() or message.get("tool_calls"):
                result["error_code"] = "INVALID_RESPONSE"
            else:
                result.update(raw_text=content, finish_reason=choice.get("finish_reason"))
                if choice.get("finish_reason") == "stop":
                    result["status"] = "completed"
                else:
                    result["error_code"] = "INCOMPLETE_RESPONSE"
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        if isinstance(exc, urllib.error.HTTPError):
            exc.close()
        result["error_code"] = (
            "TIMEOUT" if isinstance(exc, TimeoutError) else "LOCAL_INFERENCE_ERROR"
        )
    result["seconds"] = round(time.monotonic() - started, 3)
    return result

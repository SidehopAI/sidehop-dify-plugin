import glob
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
import yaml
from dify_plugin.entities.model import AIModelEntity, ModelPropertyKey
from dify_plugin.entities.model.message import PromptMessageTool, UserPromptMessage
from dify_plugin.errors.model import CredentialsValidateFailedError, InvokeAuthorizationError

import models.llm.llm as llm_module
from models.llm.llm import NO_TOOL_MODELS, SidehopLargeLanguageModel, _http_error

ROOT = Path(__file__).resolve().parents[1]


def _schemas():
    files = sorted(glob.glob(str(ROOT / "models/llm/*.yaml")))
    return [AIModelEntity(**yaml.safe_load(open(f))) for f in files if not f.endswith("_position.yaml")]


def _model():
    return SidehopLargeLanguageModel(model_schemas=_schemas())


class _Handler(BaseHTTPRequestHandler):
    requests: list = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).requests.append({"auth": self.headers.get("Authorization"), "body": body})
        if self.headers.get("Authorization") != "Bearer good":
            self.send_response(401)
            self.end_headers()
            self.wfile.write(b'{"error":{"message":"bad key"}}')
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        chunks = [
            {
                "choices": [
                    {
                        "index": 0,
                        "delta": {
                            "role": "assistant",
                            "tool_calls": [
                                {
                                    "index": 0,
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {"name": "get_weather", "arguments": ""},
                                }
                            ],
                        },
                    }
                ]
            },
            {
                "choices": [
                    {
                        "index": 0,
                        "delta": {"tool_calls": [{"index": 0, "function": {"arguments": '{"city": "Bangkok"}'}}]},
                    }
                ]
            },
            {
                "choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            },
        ]
        for chunk in chunks:
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")

    def log_message(self, *args):
        pass


@pytest.fixture
def server(monkeypatch):
    _Handler.requests = []
    httpd = HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    monkeypatch.setattr(llm_module, "BASE_URL", f"http://127.0.0.1:{httpd.server_port}/v1")
    yield _Handler
    httpd.shutdown()


def test_every_predefined_model_parses():
    schemas = _schemas()
    assert len(schemas) == 34
    assert all(s.model_properties[ModelPropertyKey.MODE] == "chat" for s in schemas)


def test_no_tool_models_have_no_tool_features():
    for schema in _schemas():
        has_tools = any("tool-call" in str(f.value) for f in (schema.features or []))
        assert has_tools == (schema.model not in NO_TOOL_MODELS), schema.model


def test_http_error_mapping():
    assert isinstance(_http_error(401), InvokeAuthorizationError)
    assert "rate limit" in str(_http_error(429))
    assert "unavailable" in str(_http_error(503))


def test_missing_key_fails_validation():
    with pytest.raises(CredentialsValidateFailedError):
        _model().validate_credentials("glm-5.3", {})


def test_bad_integer_fails_validation():
    with pytest.raises(CredentialsValidateFailedError):
        _model().validate_credentials("glm-5.3", {"api_key": "good", "context_size": "lots"})


def test_streaming_tool_call(server):
    tool = PromptMessageTool(
        name="get_weather",
        description="Weather for a city",
        parameters={"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]},
    )
    chunks = list(
        _model()._invoke(
            "glm-5.3",
            {"api_key": "good"},
            [UserPromptMessage(content="Weather in Bangkok?")],
            {"max_tokens": 64},
            tools=[tool],
            stream=True,
        )
    )
    calls = [c for chunk in chunks for c in chunk.delta.message.tool_calls]
    assert calls and calls[0].function.name == "get_weather"
    assert json.loads(calls[0].function.arguments) == {"city": "Bangkok"}
    sent = server.requests[0]["body"]
    assert sent["model"] == "glm-5.3" and sent["stream"] is True
    assert sent["tools"][0]["function"]["name"] == "get_weather"


def test_bad_key_maps_to_authorization_error(server):
    with pytest.raises(InvokeAuthorizationError):
        list(
            _model()._invoke(
                "glm-5.3", {"api_key": "bad"}, [UserPromptMessage(content="hi")], {"max_tokens": 8}, stream=True
            )
        )


def test_no_tool_model_sends_no_tools(server):
    tool = PromptMessageTool(name="t", description="d", parameters={"type": "object", "properties": {}})
    list(
        _model()._invoke(
            "venice-uncensored-1.2", {"api_key": "good"}, [UserPromptMessage(content="hi")], {}, tools=[tool]
        )
    )
    assert "tools" not in server.requests[0]["body"]

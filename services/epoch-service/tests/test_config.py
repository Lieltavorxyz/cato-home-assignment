import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import load_config
from app.main import create_app


def test_shipped_config_file_is_valid():
    assert load_config("config.yaml").server.port == 8081


def test_config_file_controls_port_and_endpoints(tmp_path):
    file = tmp_path / "config.yaml"
    file.write_text("server: {port: 9000}\nendpoints: {epoch: /v1/epoch}\n")

    config = load_config(file)
    client = TestClient(create_app(config))

    assert config.server.port == 9000
    assert client.post("/v1/epoch", json={"date": "1970-01-01T00:00:00Z"}).status_code == 200
    assert client.post("/epoch", json={"date": "1970-01-01T00:00:00Z"}).status_code == 404


@pytest.mark.parametrize("text", ["server: {port: 99999}", "endpoints: {epoch: nope}", "prot: 1"])
def test_invalid_config_is_rejected(tmp_path, text):
    file = tmp_path / "config.yaml"
    file.write_text(text)

    with pytest.raises(ValidationError):
        load_config(file)

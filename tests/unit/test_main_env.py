"""Unit tests for the environment variables read by the standalone server."""

import importlib

import pytest

# ros_mcp re-exports main() under the same name, so fetch the module explicitly.
main_module = importlib.import_module("ros_mcp.main")

ENV_VARS = ("ROSBRIDGE_IP", "ROSBRIDGE_PORT", "MCP_TRANSPORT", "MCP_HOST", "MCP_PORT")


@pytest.fixture
def clean_env(monkeypatch):
    """Start from an environment with none of the server variables set."""
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


def parse(monkeypatch, *argv):
    monkeypatch.setattr("sys.argv", ["ros-mcp", *argv])
    return main_module.parse_arguments()


def test_rosbridge_defaults_without_env(clean_env):
    assert main_module.rosbridge_address() == ("127.0.0.1", 9090)


def test_rosbridge_address_from_env(clean_env):
    clean_env.setenv("ROSBRIDGE_IP", "192.168.1.100")
    clean_env.setenv("ROSBRIDGE_PORT", "9191")

    assert main_module.rosbridge_address() == ("192.168.1.100", 9191)


def test_rosbridge_port_from_env_must_be_an_integer(clean_env):
    clean_env.setenv("ROSBRIDGE_PORT", "not-a-port")

    with pytest.raises(ValueError, match="ROSBRIDGE_PORT must be an integer"):
        main_module.rosbridge_address()


def test_transport_defaults_without_env(clean_env):
    args = parse(clean_env)

    assert (args.transport, args.host, args.port) == ("stdio", "127.0.0.1", 9000)


def test_transport_settings_from_env(clean_env):
    clean_env.setenv("MCP_TRANSPORT", "streamable-http")
    clean_env.setenv("MCP_HOST", "0.0.0.0")
    clean_env.setenv("MCP_PORT", "8080")

    args = parse(clean_env)

    assert (args.transport, args.host, args.port) == ("streamable-http", "0.0.0.0", 8080)


def test_command_line_takes_precedence_over_env(clean_env):
    clean_env.setenv("MCP_TRANSPORT", "streamable-http")
    clean_env.setenv("MCP_HOST", "0.0.0.0")
    clean_env.setenv("MCP_PORT", "8080")

    args = parse(clean_env, "--transport", "http", "--host", "127.0.0.1", "--port", "9001")

    assert (args.transport, args.host, args.port) == ("http", "127.0.0.1", 9001)


def test_unsupported_transport_from_env_is_rejected(clean_env):
    clean_env.setenv("MCP_TRANSPORT", "carrier-pigeon")
    clean_env.setattr("sys.argv", ["ros-mcp"])
    clean_env.setattr(main_module.mcp, "run", lambda **kwargs: None)  # never start a server

    with pytest.raises(ValueError, match="Unsupported MCP_TRANSPORT"):
        main_module.main()

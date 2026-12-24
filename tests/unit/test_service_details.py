"""Offline coverage for the field names an agent sees before calling a service."""

import asyncio
from unittest.mock import MagicMock

import pytest
from fastmcp import FastMCP

from ros_mcp.tools.services import register_service_tools


def get_details(service_type, request_types, response_types):
    replies = {
        "service_type": {"type": service_type},
        "service_request_details": {"typedefs": request_types},
        "service_response_details": {"typedefs": response_types},
        "service_node": {"node": "/provider"},
    }
    ws = MagicMock()
    ws.request.side_effect = lambda msg: {"values": replies[msg["service"].rsplit("/", 1)[-1]]}
    mcp = FastMCP("test-ros-mcp")
    register_service_tools(mcp, ws)
    tool = asyncio.run(mcp.get_tool("get_service_details"))
    return tool.fn(service="/test_service")


def test_nested_types_do_not_replace_the_service_fields():
    # Keep the first and last typedefs returned by rosapi for GetPlan on ROS 2 Jazzy.
    request = {
        "fieldnames": ["start", "goal", "tolerance"],
        "fieldtypes": ["geometry_msgs/PoseStamped", "geometry_msgs/PoseStamped", "float"],
    }
    response = {"fieldnames": ["plan"], "fieldtypes": ["nav_msgs/Path"]}
    quaternion = {"fieldnames": ["x", "y", "z", "w"], "fieldtypes": ["double"] * 4}

    details = get_details("nav_msgs/srv/GetPlan", [request, quaternion], [response, quaternion])

    assert details["request"] == {
        "fields": {
            "start": "geometry_msgs/PoseStamped",
            "goal": "geometry_msgs/PoseStamped",
            "tolerance": "float",
        },
        "field_count": 3,
    }
    assert details["response"] == {"fields": {"plan": "nav_msgs/Path"}, "field_count": 1}


@pytest.mark.parametrize(
    "request_types, expected",
    [
        ([{"fieldnames": [], "fieldtypes": []}], {"fields": {}, "field_count": 0}),
        ([], {}),
    ],
    ids=["empty-request", "missing-request"],
)
def test_flat_response_and_provider_survive_an_empty_or_missing_request(request_types, expected):
    response = {"fieldnames": ["success", "message"], "fieldtypes": ["boolean", "string"]}

    details = get_details("std_srvs/srv/Trigger", request_types, [response])

    assert details["request"] == expected
    assert details["response"] == {
        "fields": {"success": "boolean", "message": "string"},
        "field_count": 2,
    }
    assert details["providers"] == ["/provider"]
    assert details["provider_count"] == 1


def test_missing_typedefs_are_not_an_empty_service():
    details = get_details("std_srvs/srv/Trigger", [], [])

    assert "error" in details

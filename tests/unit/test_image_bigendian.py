"""16-bit sensor_msgs/Image data is big-endian when is_bigendian is 1."""

import base64
import json

import cv2
import numpy as np
import pytest

from ros_mcp.utils.websocket import parse_input


@pytest.mark.parametrize("encoding", ["mono16", "16UC1"])
@pytest.mark.parametrize("hint", [None, True])
def test_big_endian_16bit_image_keeps_its_values(tmp_path, monkeypatch, encoding, hint):
    monkeypatch.setenv("ROS_MCP_IMAGE_DIR", str(tmp_path))
    pixels = (np.arange(15, dtype=np.uint16).reshape(3, 5) * 1000) + 7
    frame = {
        "op": "publish",
        "topic": "/camera/depth",
        "msg": {
            "height": 3,
            "width": 5,
            "encoding": encoding,
            "is_bigendian": 1,
            "step": 10,
            "data": base64.b64encode(pixels.astype(">u2").tobytes()).decode(),
        },
    }
    expected = cv2.normalize(pixels, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)
    ok, encoded = cv2.imencode(".jpeg", expected, [cv2.IMWRITE_JPEG_QUALITY, 95])
    assert ok
    assert parse_input(json.dumps(frame), expects_image=hint) == (frame, True)
    assert (tmp_path / "received_image.jpeg").read_bytes() == encoded.tobytes()

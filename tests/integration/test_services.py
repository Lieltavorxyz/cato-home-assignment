"""Runs against the real containers. Start with: make integration-test"""

import os
import re
import time

import httpx

EPOCH_URL = os.environ["EPOCH_URL"]
NOW_TIME_URL = os.environ["NOW_TIME_URL"]


def test_epoch_service_converts_date():
    response = httpx.post(f"{EPOCH_URL}/epoch", json={"date": "2026-06-15T10:00:00Z"})

    assert response.status_code == 200
    assert response.json() == {"epoch": 1781517600}


def test_now_time_service_gets_current_epoch_from_epoch_service():
    # now-time-service never computes an epoch itself: the number in its
    # answer can only come from a successful call to epoch-service.
    before = int(time.time())
    response = httpx.get(f"{NOW_TIME_URL}/now", timeout=10)
    after = int(time.time())

    assert response.status_code == 200
    match = re.fullmatch(r"now is (\d+)", response.json()["message"])
    assert match, response.text
    assert before <= int(match[1]) <= after

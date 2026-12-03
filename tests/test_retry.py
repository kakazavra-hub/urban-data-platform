from app.core.retry import retry_call


def test_retry_call_retries_until_success(monkeypatch):
    attempts = {"count": 0}
    delays = []

    def operation():
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise RuntimeError("temporary failure")
        return "ok"

    monkeypatch.setattr("app.core.retry.time.sleep", delays.append)
    result = retry_call(operation, attempts=3, initial_delay=1)

    assert result == "ok"
    assert attempts["count"] == 3
    assert delays == [1, 2]


def test_retry_call_does_not_retry_permanent_error():
    attempts = {"count": 0}

    def operation():
        attempts["count"] += 1
        raise ValueError("invalid request")

    try:
        retry_call(operation, attempts=4, retry_on=lambda error: not isinstance(error, ValueError))
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError")

    assert attempts["count"] == 1

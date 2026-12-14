"""Safe, read-only production API smoke checks.

Run with ARISE_BACKEND_URL and optional ARISE_FRONTEND_URL. No paid inference
or generation is dispatched. All checks have finite timeouts.
"""
import json
import os
import time
import urllib.error
import urllib.request


def get(base, path):
    request = urllib.request.Request(base.rstrip("/") + path)
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            assert response.status == 200, (path, response.status)
            return json.loads(response.read())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"{path} returned HTTP {exc.code}: {detail}") from exc


def wait_for_readiness(base, attempts=6, interval_seconds=5):
    last_error = None
    for attempt in range(attempts):
        try:
            return get(base, "/api/readiness")
        except RuntimeError as exc:
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(interval_seconds)
    raise RuntimeError(f"Backend readiness did not recover: {last_error}")


def main():
    backend = os.environ["ARISE_BACKEND_URL"]
    health = get(backend, "/api/health")
    assert health["status"] == "ok"
    ready = wait_for_readiness(backend)
    assert ready["status"] == "ready", ready
    assert ready["ledger_available"] is True
    assert ready["ledger_write_verified"] is True
    capabilities = get(backend, "/api/capabilities")
    assert capabilities["compute_explanation"]["physics"]["gpu_role"]
    hardware = get(backend, "/api/hardware")
    assert hardware
    rover = get(backend, "/api/reference/rover")
    assert rover["robot"]["classification"] == "rover"
    frontend = os.getenv("ARISE_FRONTEND_URL")
    if frontend:
        proxy = get(frontend, "/api/health")
        assert proxy["status"] == "ok"
    print("PASS: health, PostgreSQL write/read readiness, capabilities, hardware, rover reference, optional frontend proxy.")
    print("NOT TESTED: persistence across restart, Nebius authentication/inference, arbitrary robot missions.")


if __name__ == "__main__":
    main()

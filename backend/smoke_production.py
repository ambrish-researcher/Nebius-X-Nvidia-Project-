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


def check_readiness(base):
    request = urllib.request.Request(base.rstrip("/") + "/api/readiness")
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as exc:
        payload = json.loads(exc.read().decode("utf-8", errors="replace") or "{}")
        if (
            exc.code == 503
            and payload.get("status") == "degraded"
            and payload.get("ledger_available") is False
        ):
            print("NOTICE: local learning API is live; optional paid AI tutoring is disabled until the usage ledger is available.")
            return None
        raise RuntimeError(f"/api/readiness returned HTTP {exc.code}") from exc


def main():
    backend = os.environ["ARISE_BACKEND_URL"]
    health = get(backend, "/api/health")
    assert health["status"] == "ok"
    ready = check_readiness(backend)
    if ready is not None:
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
    print("PASS: health, capabilities, hardware, rover reference, optional frontend proxy.")
    if ready is not None:
        print("PASS: usage-ledger read/write readiness.")
    else:
        print("DEGRADED: paid AI tutoring remains disabled; core learning features are available.")
    print("NOT TESTED: persistence across restart, live Nebius inference, arbitrary robot missions.")


if __name__ == "__main__":
    main()

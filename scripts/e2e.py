#!/usr/bin/env python3
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "http://localhost:8000"
TIMEOUT_SECONDS = 120


def http_json(method: str, path: str, payload: dict | None = None) -> tuple[int, dict | list]:
    body = None
    headers = {}
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(f"{BASE_URL}{path}", data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = resp.read().decode("utf-8")
            return resp.getcode(), json.loads(data)
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8")
        raise RuntimeError(f"{method} {path} failed with {exc.code}: {text}") from exc


def wait_for_backend() -> None:
    deadline = time.time() + TIMEOUT_SECONDS
    while time.time() < deadline:
        try:
            status, body = http_json("GET", "/health")
            if status == 200 and isinstance(body, dict) and body.get("status") in {"healthy", "degraded"}:
                print(f"Backend ready: health status={body.get('status')}")
                return
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError("Backend did not become ready in time")


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def main() -> int:
    wait_for_backend()

    _, health = http_json("GET", "/health")
    expect(isinstance(health, dict), "Health response must be an object")
    expect(health["status"] in {"healthy", "degraded"}, "Health status must be healthy or degraded in CI")
    expect("database" in health["dependencies"], "Health response missing database dependency")
    expect("llm_provider" in health["dependencies"], "Health response missing llm_provider dependency")

    _, traces_before = http_json("GET", "/traces")
    expect(isinstance(traces_before, list), "GET /traces must return a list")
    initial_count = len(traces_before)
    expect(initial_count >= 20, f"Expected at least 20 seeded traces, found {initial_count}")

    _, analytics_before = http_json("GET", "/analytics")
    expect(isinstance(analytics_before, dict), "GET /analytics must return an object")
    total_before = int(analytics_before["total_traces"])

    _, created = http_json(
        "POST",
        "/traces",
        {
            "user_message": "I need help changing my card on file.",
            "bot_response": "I can help update your saved payment method in billing settings.",
            "response_time_ms": 321,
        },
    )
    expect(isinstance(created, dict), "POST /traces must return an object")
    created_id = created["id"]
    created_category = created["category"]
    expect(created_category in {"Billing", "Refund", "Account Access", "Cancellation", "General Inquiry"}, "Invalid category from POST /traces")

    _, analytics_after = http_json("GET", "/analytics")
    total_after = int(analytics_after["total_traces"])
    expect(total_after == total_before + 1, f"Analytics total did not increment: {total_before} -> {total_after}")

    encoded_category = urllib.parse.quote(created_category)
    _, filtered = http_json("GET", f"/traces?category={encoded_category}")
    expect(isinstance(filtered, list), "Filtered traces response must be a list")
    expect(len(filtered) >= 1, "Filtered traces should include created trace")
    expect(all(item["category"] == created_category for item in filtered), "Category filter returned non-matching traces")
    expect(any(item["id"] == created_id for item in filtered), "Created trace not found in filtered results")

    _, chat_trace = http_json("POST", "/chat", {"user_message": "I cannot access my account after reset."})
    expect(isinstance(chat_trace, dict), "POST /chat must return a trace object")
    expect(len(chat_trace["bot_response"].strip()) > 0, "Chat response should not be empty")

    print("E2E checks passed")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"E2E failure: {exc}", file=sys.stderr)
        raise

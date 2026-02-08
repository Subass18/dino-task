"""
Test script for Wallet API. Run: python scripts/test_api.py [base_url]
Default base_url: http://localhost:8010
"""
import json
import sys
import urllib.request
import urllib.error

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8010"


def req(method, path, body=None):
    url = f"{BASE}{path}"
    data = json.dumps(body).encode() if body else None
    req_obj = urllib.request.Request(url, data=data, method=method)
    req_obj.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req_obj, timeout=10) as r:
            return r.getcode(), json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read()
        try:
            return e.code, json.loads(body.decode()) if body else {}
        except json.JSONDecodeError:
            return e.code, {"detail": body.decode() if body else ""}

def main():
    print(f"Testing Wallet API at {BASE}\n")
    code, out = req("GET", "/health")
    assert code == 200, out
    print("GET /health -> 200 OK")

    code, out = req("GET", "/api/v1/balance/user1/GOLD")
    assert code == 200, out
    print(f"GET /api/v1/balance/user1/GOLD -> {code} balance={out.get('balance')}")

    code, out = req("GET", "/api/v1/balance/user2/GOLD")
    assert code == 200, out
    print(f"GET /api/v1/balance/user2/GOLD -> {code} balance={out.get('balance')}")

    code, out = req("POST", "/api/v1/topup", {
        "idempotency_key": "test-topup-1",
        "user_id": "user1",
        "asset_code": "GOLD",
        "amount": 25
    })
    assert code == 200, out
    topup_balance = out.get("balance_after")
    print(f"POST /api/v1/topup (user1 +25 GOLD) -> {code} balance_after={topup_balance}")

    code, out = req("POST", "/api/v1/bonus", {
        "idempotency_key": "test-bonus-1",
        "user_id": "user2",
        "asset_code": "GOLD",
        "amount": 10
    })
    assert code == 200, out
    print(f"POST /api/v1/bonus (user2 +10 GOLD) -> {code} balance_after={out.get('balance_after')}")

    code, out = req("POST", "/api/v1/spend", {
        "idempotency_key": "test-spend-1",
        "user_id": "user1",
        "asset_code": "GOLD",
        "amount": 30
    })
    assert code == 200, out
    print(f"POST /api/v1/spend (user1 -30 GOLD) -> {code} balance_after={out.get('balance_after')}")

    code, out = req("GET", "/api/v1/balance/user1/GOLD")
    assert code == 200, out
    print(f"GET /api/v1/balance/user1/GOLD -> {code} balance={out.get('balance')} (expect 95: 100+25-30)")

    code, out2 = req("POST", "/api/v1/topup", {
        "idempotency_key": "test-topup-1",
        "user_id": "user1",
        "asset_code": "GOLD",
        "amount": 999
    })
    assert code == 200 and str(out2.get("balance_after")) == str(topup_balance), "idempotency should return same balance"
    print("POST /api/v1/topup (same idempotency_key) -> 200 idempotent, same balance_after")

    code, out = req("POST", "/api/v1/spend", {
        "idempotency_key": "test-spend-2",
        "user_id": "user1",
        "asset_code": "GOLD",
        "amount": 1000
    })
    assert code == 400, out
    print("POST /api/v1/spend (over balance) -> 400 insufficient balance")

    print("\nAll tests passed.")

if __name__ == "__main__":
    main()

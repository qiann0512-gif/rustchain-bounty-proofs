# RustChain `/attest/submit` Fuzz Report (#1112)

GitHub: `qiann0512-gif`

RTC wallet / miner ID: `github-qiann0512-gif`

Target: `POST https://rustchain.org/attest/submit`

Run time: `2026-06-07T20:02:16Z`

## Scope

This was a bounded, rate-limited fuzz pass against the public attestation submission endpoint.

- Cases attempted: `263`
- Delay between requests: `0.25s`
- Valid mining attempts: none
- Filesystem or auth bypass attempts: none
- High-volume traffic: no
- Payload categories: missing fields, wrong types, oversized strings, injection-style strings, non-JSON bodies, and non-object JSON roots

Artifacts:

- Fuzzer: [`fuzz_attest_submit.py`](./fuzz_attest_submit.py)
- Raw JSONL results: [`attest_submit_fuzz_results.jsonl`](./attest_submit_fuzz_results.jsonl)
- Summary JSON: [`attest_submit_fuzz_summary.json`](./attest_submit_fuzz_summary.json)

## Summary Counts

```json
{
  "400": 239,
  "409": 12,
  "500": 12
}
```

By category:

```json
{
  "missing_fields": {
    "400": 14,
    "409": 2
  },
  "wrong_types": {
    "400": 154,
    "409": 10,
    "500": 12
  },
  "oversized": {
    "400": 15
  },
  "injection": {
    "400": 50
  },
  "non_json": {
    "400": 2
  },
  "non_object_json": {
    "400": 4
  }
}
```

## Main Finding

The live endpoint still returns `500 INTERNAL_ERROR` for truthy non-string `signature` and `public_key` values.

These cases should be deterministic 4xx validation failures, not server-side errors.

Confirmed 500 classes:

- `signature: true`
- `signature: 123`
- `signature: -1`
- `signature: 1.5`
- `signature: ["x"]`
- `signature: {"x":"y"}`
- same value classes for `public_key`

Observed response:

```json
{
  "code": "INTERNAL_ERROR",
  "error": "internal_error",
  "message": "Attestation submission failed due to an internal error",
  "ok": false
}
```

## Minimal Reproduction

```bash
curl -sS -i https://rustchain.org/attest/submit \
  -H 'Content-Type: application/json' \
  --data '{
    "miner": "github-qiann0512-gif-fuzz-1112",
    "miner_id": "github-qiann0512-gif-fuzz-1112",
    "nonce": "invalid-fuzz-nonce",
    "timestamp": 1780862536,
    "device": {
      "family": "Windows",
      "arch": "AMD64",
      "model": "Windows NT 10.0.26200.0",
      "cpu": "AMD64",
      "cores": 8,
      "memory_gb": 16,
      "machine": "AMD64"
    },
    "signals": {
      "macs": ["02:00:00:00:00:01"],
      "hostname": "redacted-fuzz-host"
    },
    "report": {
      "nonce": "invalid-fuzz-nonce",
      "commitment": "0000000000000000000000000000000000000000000000000000000000000000"
    },
    "fingerprint": {
      "checks": {},
      "all_passed": false
    },
    "signature": true,
    "public_key": "not-a-valid-public-key"
  }'
```

Expected result:

- `400` validation error such as `INVALID_SIGNATURE_TYPE`

Actual result:

- `500 INTERNAL_ERROR`

## Notes On Overlap

This overlaps with earlier reports about non-string `signature` / `public_key` values returning 500. I am treating this as fresh live regression / production verification rather than a completely new vulnerability class.

The useful new evidence here is that, on this run, the broader malformed-input surface behaved well:

- oversized identity/signature strings returned 400
- injection-style strings returned 400
- non-JSON bodies returned 400
- non-object JSON roots returned 400

The remaining server-error path appears concentrated around truthy non-string `signature` and `public_key` values.

## Suggested Fix

- Validate that `signature` and `public_key` are strings before any normalization, `.strip()`, `.lower()`, hex parsing, or crypto verification.
- Return a deterministic 400-class validation response for non-string values.
- Add regression tests for boolean, integer, float, list, and object values for both fields.

import csv
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import requests


BASE_URL = "https://rustchain.org"
OUT_DIR = Path(__file__).resolve().parent / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)


FOUNDER_HINTS = ("sophia", "scott", "elyan", "founder")


def get_json(url, *, timeout=20):
    response = requests.get(url, timeout=timeout)
    return {
        "url": url,
        "status": response.status_code,
        "content_type": response.headers.get("content-type", ""),
        "json": response.json() if response.headers.get("content-type", "").startswith("application/json") else None,
        "preview": response.text[:300],
    }


def gini(values):
    clean = sorted(float(v) for v in values if float(v) >= 0)
    n = len(clean)
    total = sum(clean)
    if n == 0 or total == 0:
        return 0.0
    weighted_sum = sum((i + 1) * value for i, value in enumerate(clean))
    return (2 * weighted_sum) / (n * total) - (n + 1) / n


def lorenz_points(values):
    clean = sorted(float(v) for v in values if float(v) >= 0)
    total = sum(clean)
    points = [(0.0, 0.0)]
    running = 0.0
    if not clean or total == 0:
        return points + [(1.0, 1.0)]
    for idx, value in enumerate(clean, start=1):
        running += value
        points.append((idx / len(clean), running / total))
    return points


def svg_lorenz(points, path):
    width, height = 720, 520
    pad = 60

    def scale(point):
        x, y = point
        return pad + x * (width - 2 * pad), height - pad - y * (height - 2 * pad)

    curve = " ".join(f"{scale(p)[0]:.1f},{scale(p)[1]:.1f}" for p in points)
    diag = f"{pad},{height-pad} {width-pad},{pad}"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="100%" height="100%" fill="#ffffff"/>
  <text x="{width/2}" y="32" text-anchor="middle" font-family="Arial" font-size="20" font-weight="700">RTC Visible Active-Miner Lorenz Curve</text>
  <line x1="{pad}" y1="{height-pad}" x2="{width-pad}" y2="{height-pad}" stroke="#222" stroke-width="2"/>
  <line x1="{pad}" y1="{height-pad}" x2="{pad}" y2="{pad}" stroke="#222" stroke-width="2"/>
  <polyline points="{diag}" fill="none" stroke="#999" stroke-width="2" stroke-dasharray="6 6"/>
  <polyline points="{curve}" fill="none" stroke="#0a66c2" stroke-width="4"/>
  <text x="{width/2}" y="{height-18}" text-anchor="middle" font-family="Arial" font-size="14">Cumulative share of visible active wallets</text>
  <text x="18" y="{height/2}" transform="rotate(-90 18 {height/2})" text-anchor="middle" font-family="Arial" font-size="14">Cumulative share of visible RTC</text>
  <text x="{width-pad}" y="{height-pad+24}" text-anchor="end" font-family="Arial" font-size="12">100%</text>
  <text x="{pad-12}" y="{pad+4}" text-anchor="end" font-family="Arial" font-size="12">100%</text>
</svg>
"""
    path.write_text(svg, encoding="utf-8")


def svg_histogram(buckets, path):
    width, height = 720, 460
    pad = 60
    max_count = max(bucket["wallets"] for bucket in buckets) or 1
    bar_w = (width - 2 * pad) / len(buckets) * 0.7
    gap = (width - 2 * pad) / len(buckets) * 0.3
    bars = []
    for idx, bucket in enumerate(buckets):
        x = pad + idx * (bar_w + gap + 1)
        h = (bucket["wallets"] / max_count) * (height - 2 * pad - 30)
        y = height - pad - h
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" fill="#0a66c2"/>'
            f'<text x="{x + bar_w/2:.1f}" y="{y - 8:.1f}" text-anchor="middle" font-family="Arial" font-size="12">{bucket["wallets"]}</text>'
            f'<text x="{x + bar_w/2:.1f}" y="{height - pad + 18}" text-anchor="middle" font-family="Arial" font-size="11">{bucket["label"]}</text>'
        )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="100%" height="100%" fill="#ffffff"/>
  <text x="{width/2}" y="32" text-anchor="middle" font-family="Arial" font-size="20" font-weight="700">RTC Visible Active-Miner Balance Buckets</text>
  <line x1="{pad}" y1="{height-pad}" x2="{width-pad}" y2="{height-pad}" stroke="#222" stroke-width="2"/>
  <line x1="{pad}" y1="{height-pad}" x2="{pad}" y2="{pad}" stroke="#222" stroke-width="2"/>
  {''.join(bars)}
  <text x="{width/2}" y="{height-12}" text-anchor="middle" font-family="Arial" font-size="14">Balance bucket</text>
</svg>
"""
    path.write_text(svg, encoding="utf-8")


def is_founder_like(miner_id):
    lower = miner_id.lower()
    return any(hint in lower for hint in FOUNDER_HINTS)


def main():
    api_probes = []
    miner_response = get_json(f"{BASE_URL}/api/miners?limit=1000")
    api_probes.append({k: v for k, v in miner_response.items() if k != "json"})
    miners = miner_response["json"].get("miners", []) if miner_response["json"] else []

    for probe in [
        "/api/stats",
        "/epoch",
        "/api/balances",
        "/api/wallets",
        "/api/holders",
        "/wallet/rich-list",
        "/wallet/top",
    ]:
        result = get_json(f"{BASE_URL}{probe}")
        api_probes.append({k: v for k, v in result.items() if k != "json"})

    rows = []
    for miner in miners:
        miner_id = miner.get("miner", "")
        balance_url = f"{BASE_URL}/wallet/balance?miner_id={requests.utils.quote(miner_id, safe='')}"
        balance_response = get_json(balance_url)
        balance_json = balance_response["json"] or {}
        rows.append(
            {
                "miner_id": miner_id,
                "balance_rtc": float(balance_json.get("amount_rtc", 0) or 0),
                "balance_i64": int(balance_json.get("amount_i64", 0) or 0),
                "device_family": miner.get("device_family", ""),
                "device_arch": miner.get("device_arch", ""),
                "hardware_type": miner.get("hardware_type", ""),
                "antiquity_multiplier": float(miner.get("antiquity_multiplier", 0) or 0),
                "last_attest": miner.get("last_attest", ""),
                "founder_like": is_founder_like(miner_id),
                "balance_status": balance_response["status"],
            }
        )
        time.sleep(0.05)

    rows.sort(key=lambda r: r["balance_rtc"], reverse=True)
    non_founder_rows = [r for r in rows if not r["founder_like"]]
    balances = [r["balance_rtc"] for r in rows]
    non_founder_balances = [r["balance_rtc"] for r in non_founder_rows]

    bucket_defs = [
        ("0", lambda v: v == 0),
        (">0-1", lambda v: 0 < v <= 1),
        (">1-10", lambda v: 1 < v <= 10),
        (">10-100", lambda v: 10 < v <= 100),
        (">100", lambda v: v > 100),
    ]
    buckets = []
    for label, predicate in bucket_defs:
        members = [r for r in rows if predicate(r["balance_rtc"])]
        buckets.append(
            {
                "label": label,
                "wallets": len(members),
                "rtc": round(sum(r["balance_rtc"] for r in members), 6),
            }
        )

    total = sum(balances)
    non_founder_total = sum(non_founder_balances)

    summary = {
        "snapshot_utc": datetime.now(timezone.utc).isoformat(),
        "source": {
            "miners": f"{BASE_URL}/api/miners?limit=1000",
            "balances": f"{BASE_URL}/wallet/balance?miner_id=<miner_id>",
        },
        "api_probes": api_probes,
        "active_visible_wallets": len(rows),
        "active_visible_nonzero_wallets": sum(1 for v in balances if v > 0),
        "active_visible_total_rtc": round(total, 6),
        "gini_active_visible": round(gini(balances), 6),
        "founder_filter_hints": list(FOUNDER_HINTS),
        "non_founder_visible_wallets": len(non_founder_rows),
        "non_founder_visible_nonzero_wallets": sum(1 for v in non_founder_balances if v > 0),
        "non_founder_visible_total_rtc": round(non_founder_total, 6),
        "gini_non_founder_visible": round(gini(non_founder_balances), 6),
        "top_10_non_founder": non_founder_rows[:10],
        "bucket_distribution": buckets,
        "concentration": {
            "top_1_share_all_visible": round((rows[0]["balance_rtc"] / total) if total else 0, 6),
            "top_5_share_all_visible": round((sum(r["balance_rtc"] for r in rows[:5]) / total) if total else 0, 6),
            "top_10_share_all_visible": round((sum(r["balance_rtc"] for r in rows[:10]) / total) if total else 0, 6),
            "top_1_share_non_founder": round((non_founder_rows[0]["balance_rtc"] / non_founder_total) if non_founder_total else 0, 6),
            "top_5_share_non_founder": round((sum(r["balance_rtc"] for r in non_founder_rows[:5]) / non_founder_total) if non_founder_total else 0, 6),
            "top_10_share_non_founder": round((sum(r["balance_rtc"] for r in non_founder_rows[:10]) / non_founder_total) if non_founder_total else 0, 6),
        },
    }

    with (OUT_DIR / "rtc_active_miner_balances.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else [])
        writer.writeheader()
        writer.writerows(rows)
    (OUT_DIR / "rtc_distribution_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    svg_lorenz(lorenz_points(balances), OUT_DIR / "rtc_lorenz_curve.svg")
    svg_histogram(buckets, OUT_DIR / "rtc_balance_histogram.svg")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

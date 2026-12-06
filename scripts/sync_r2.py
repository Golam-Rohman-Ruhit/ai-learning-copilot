"""Sync the corpus PDFs to Cloudflare R2 under the hard 9.5 GB breaker.

Usage: python scripts/sync_r2.py [--check-only]

- Uploads data/open_corpus/** (and data/seed/**) to the R2 bucket.
- Before every upload the REMOTE usage + incoming size is checked against
  STORAGE_BUDGET_GB (default 9.5) — the breaker refuses to exceed it.
- --check-only prints remote usage and the reminder state.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import boto3  # noqa: E402

from app.config import PROJECT_ROOT, Settings  # noqa: E402
from app.storage_budget import budget_bytes, storage_message  # noqa: E402

ENDPOINT = "https://{account}.r2.cloudflarestorage.com"
SYNC_DIRS = [PROJECT_ROOT / "data" / "open_corpus", PROJECT_ROOT / "data" / "seed"]


def _s3(settings: Settings):
    if not settings.r2_access_key_id or not settings.r2_secret_access_key:
        sys.exit("R2 credentials missing — set R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY in .env")
    # R2 is directly reachable; a flaky local proxy (Clash) drops large PUTs.
    import os

    for key in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        os.environ.pop(key, None)
    return boto3.client(
        "s3",
        endpoint_url=ENDPOINT.format(account=settings.r2_account_id),
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key,
        region_name="auto",
    )


def remote_usage(s3, bucket: str) -> int:
    try:
        response = s3.list_objects_v2(Bucket=bucket)
        return sum(obj["Size"] for obj in response.get("Contents", []))
    except Exception:  # noqa: BLE001 — bucket may not exist yet
        return 0


def ensure_bucket(s3, bucket: str) -> None:
    try:
        s3.head_bucket(Bucket=bucket)
    except Exception:  # noqa: BLE001
        s3.create_bucket(Bucket=bucket)
        print(f"Created bucket {bucket}")


def sync(settings: Settings, check_only: bool = False) -> None:
    s3 = _s3(settings)
    bucket = settings.r2_bucket
    ensure_bucket(s3, bucket)
    used = remote_usage(s3, bucket)
    print(storage_message(used, settings))
    if check_only:
        return
    limit = budget_bytes(settings)
    for directory in SYNC_DIRS:
        for path in sorted(directory.rglob("*")):
            if not path.is_file():
                continue
            key = str(path.relative_to(PROJECT_ROOT)).replace("\\", "/")
            size = path.stat().st_size
            if used + size > limit:
                print("HARD BUDGET BREAKER: refusing further uploads (9.5 GB limit).")
                return
            if s3.list_objects_v2(Bucket=bucket, Prefix=key, MaxKeys=1).get("KeyCount", 0):
                continue  # already synced
            print(f"uploading {key} ({size / 1e6:.1f} MB)")
            s3.upload_file(str(path), bucket, key)
            used += size
    print(storage_message(used, settings))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    settings = Settings()
    sync(settings, check_only=args.check_only)


if __name__ == "__main__":
    main()

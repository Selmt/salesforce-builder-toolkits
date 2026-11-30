#!/usr/bin/env python3
"""Apply a plan from s3_dedup_plan.py: archive, verify, then delete.

The bucket has no versioning, so a delete is permanent. Every removed object is first
copied to `--archive-prefix`, which must sit outside the notification prefix
(`--notifier-prefix` or S3_NOTIFIER_PREFIX) so the copies are not ingested. Deleting the
originals fires ObjectRemoved notifications, which the unstructured-data Lambda forwards to
Data 360; deletes are therefore sent in throttled batches. The AWS profile defaults to
AWS_PROFILE.

    python3 scripts/s3_dedup_apply.py plan.json --bucket <BUCKET> --notifier-prefix <notifier-prefix>/ \
        --archive-prefix archive/<project>-dedup-<yyyymmdd>/ archive
    ... verify
    ... delete --batch 500 --pause 60
"""

import argparse
import concurrent.futures
import json
import os
import time

import boto3


def removals(plan):
    return plan["remove_exact"] + plan["remove_superseded"]


def archive_key(prefix, key):
    return prefix + key


def cmd_archive(s3, bucket, prefix, keys):
    def copy(key):
        s3.copy_object(Bucket=bucket, Key=archive_key(prefix, key),
                       CopySource={"Bucket": bucket, "Key": key}, MetadataDirective="COPY")
        return key

    done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=32) as pool:
        for _ in pool.map(copy, keys):
            done += 1
            if done % 2000 == 0:
                print(f"archived {done}/{len(keys)}", flush=True)
    print(f"archived {done}/{len(keys)}")


def listing(s3, bucket, prefix):
    found = {}
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            found[obj["Key"]] = obj["Size"]
    return found


def cmd_verify(s3, bucket, prefix, keys):
    source_prefix = os.path.commonprefix(keys).rsplit("/", 1)[0] + "/" if keys else ""
    originals = listing(s3, bucket, source_prefix)
    archived = listing(s3, bucket, prefix)
    missing = [k for k in keys if archive_key(prefix, k) not in archived]
    size_mismatch = [k for k in keys if k in originals and archive_key(prefix, k) in archived
                     and originals[k] != archived[archive_key(prefix, k)]]
    print(json.dumps({"to_remove": len(keys), "archived": len(keys) - len(missing),
                      "missing_from_archive": len(missing), "size_mismatch": len(size_mismatch),
                      "examples": (missing + size_mismatch)[:5]}, indent=2))
    return not missing and not size_mismatch


def cmd_delete(s3, bucket, prefix, keys, batch, pause):
    if not cmd_verify(s3, bucket, prefix, keys):
        raise SystemExit("Archive incomplete; refusing to delete.")
    deleted = 0
    for start in range(0, len(keys), batch):
        chunk = keys[start:start + batch]
        response = s3.delete_objects(Bucket=bucket, Delete={"Objects": [{"Key": k} for k in chunk], "Quiet": True})
        errors = response.get("Errors", [])
        if errors:
            raise SystemExit(f"Delete errors after {deleted} objects: {errors[:3]}")
        deleted += len(chunk)
        print(f"deleted {deleted}/{len(keys)}", flush=True)
        if deleted < len(keys):
            time.sleep(pause)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("plan")
    parser.add_argument("phase", choices=("archive", "verify", "delete"))
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--archive-prefix", required=True)
    parser.add_argument("--notifier-prefix", default=os.environ.get("S3_NOTIFIER_PREFIX"),
                        help="S3 prefix watched by the notifier Lambda (default: $S3_NOTIFIER_PREFIX)")
    parser.add_argument("--profile", default=os.environ.get("AWS_PROFILE"))
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--batch", type=int, default=500)
    parser.add_argument("--pause", type=float, default=60)
    args = parser.parse_args()

    if not args.notifier_prefix:
        raise SystemExit("Give --notifier-prefix (or S3_NOTIFIER_PREFIX) so the archive can be checked against it.")
    if args.archive_prefix.startswith(args.notifier_prefix):
        raise SystemExit(f"Archive prefix must be outside {args.notifier_prefix} or the copies get ingested.")
    with open(args.plan, encoding="utf-8") as handle:
        keys = removals(json.load(handle))

    s3 = boto3.Session(profile_name=args.profile, region_name=args.region).client("s3")
    if args.phase == "archive":
        cmd_archive(s3, args.bucket, args.archive_prefix, keys)
    elif args.phase == "verify":
        raise SystemExit(0 if cmd_verify(s3, args.bucket, args.archive_prefix, keys) else 1)
    else:
        cmd_delete(s3, args.bucket, args.archive_prefix, keys, args.batch, args.pause)


if __name__ == "__main__":
    raise SystemExit(main())

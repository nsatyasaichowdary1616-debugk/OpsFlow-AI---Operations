"""One new private, disposable bucket on the loopback test service only."""

import os, uuid, hashlib

if os.environ.get("S3_ENDPOINT") != "http://127.0.0.1:19000":
    raise SystemExit("Requires disposable loopback MinIO")
import db

client = db.s3_client()
bucket = os.environ["BUCKET"] = "test-" + uuid.uuid4().hex
client.create_bucket(Bucket=bucket)
data = b"synthetic invoice"
key = hashlib.sha256(data).hexdigest()
try:
    db.migrate()
    db.blob(key, data)
    assert db.blob(key) == data
    assert client.head_object(Bucket=bucket, Key=key)["Metadata"]["file_sha256"] == key
    assert client.get_object_tagging(Bucket=bucket, Key=key)["TagSet"] == [
        {"Key": "file_sha256", "Value": key}
    ]
    assert db.inventory()["unreferenced"] == [key]
    import httpx

    assert (
        httpx.get(os.environ["S3_ENDPOINT"] + "/" + bucket + "/" + key).status_code
        == 403
    )
    client.put_object(Bucket=bucket, Key=key, Body=b"corrupt")
    try:
        db.blob(key)
    except OSError:
        pass
    else:
        raise AssertionError("Corruption missed")
finally:
    client.delete_object(Bucket=bucket, Key=key)
    client.delete_bucket(Bucket=bucket)
print(
    "MinIO round trip, private access, metadata, tags, integrity and test cleanup passed"
)

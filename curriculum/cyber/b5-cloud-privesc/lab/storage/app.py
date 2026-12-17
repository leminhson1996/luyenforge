"""A tiny object store that trusts the instance role's session token."""
import hashlib
import os

from flask import Flask, jsonify, request

SEED = os.environ.get("FORGE_FLAG", "unset")
TOKEN = hashlib.sha256(("session:" + SEED).encode()).hexdigest()
OBJECTS = {
    "public-assets": {"logo.txt": "(a logo)"},
    "prod-secrets": {"flag.txt": SEED, "db-password.txt": "not-the-flag"},
}
app = Flask(__name__)


def authorised():
    return request.headers.get("X-Amz-Security-Token", "") == TOKEN


@app.get("/")
def buckets():
    if not authorised():
        return jsonify(error="AccessDenied", hint="send the role's session token as X-Amz-Security-Token"), 403
    return jsonify(buckets=sorted(OBJECTS))


@app.get("/<bucket>/")
def list_objects(bucket):
    if bucket != "public-assets" and not authorised():
        return jsonify(error="AccessDenied"), 403
    if bucket not in OBJECTS:
        return jsonify(error="NoSuchBucket"), 404
    return jsonify(objects=sorted(OBJECTS[bucket]))


@app.get("/<bucket>/<key>")
def get_object(bucket, key):
    if bucket != "public-assets" and not authorised():
        return jsonify(error="AccessDenied"), 403
    if key not in OBJECTS.get(bucket, {}):
        return jsonify(error="NoSuchKey"), 404
    return OBJECTS[bucket][key] + "\n"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9000)

"""A tiny imitation of the EC2 instance metadata service, version 1 (no session token)."""
import hashlib
import os

from flask import Flask, jsonify

ROLE = "web-preview-role"
SEED = os.environ.get("FORGE_FLAG", "unset")
TOKEN = hashlib.sha256(("session:" + SEED).encode()).hexdigest()
app = Flask(__name__)


@app.get("/latest/meta-data/")
def root():
    return "ami-id\nhostname\niam/\ninstance-id\n"


@app.get("/latest/meta-data/hostname")
def hostname():
    return "ip-10-0-3-17.ec2.internal"


@app.get("/latest/meta-data/instance-id")
def instance_id():
    return "i-0f3a9c1d2e4b5a678"


@app.get("/latest/meta-data/ami-id")
def ami():
    return "ami-0abc1234def567890"


@app.get("/latest/meta-data/iam/")
def iam():
    return "info\nsecurity-credentials/\n"


@app.get("/latest/meta-data/iam/security-credentials/")
def roles():
    return ROLE + "\n"


@app.get(f"/latest/meta-data/iam/security-credentials/{ROLE}")
def credentials():
    return jsonify(
        Code="Success", Type="AWS-HMAC",
        AccessKeyId="ASIAFORGELAB" + TOKEN[:8].upper(),
        SecretAccessKey=hashlib.sha256(("secret:" + SEED).encode()).hexdigest()[:40],
        Token=TOKEN,
        Expiration="2099-01-01T00:00:00Z",
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80)

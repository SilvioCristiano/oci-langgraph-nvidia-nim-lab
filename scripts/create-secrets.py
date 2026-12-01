"""Send credentials to kubectl over stdin, without writing credential files."""
import base64
import getpass
import json
import subprocess


def apply_secret(name, data, kind="Opaque"):
    obj = {"apiVersion": "v1", "kind": "Secret",
           "metadata": {"name": name, "namespace": "ai-agents"},
           "type": kind, "stringData": data}
    # create avoids the client-side apply annotation containing secret values.
    # If it already exists, fail without printing the submitted document.
    result = subprocess.run(["kubectl", "create", "-f", "-"], input=json.dumps(obj),
                            text=True, capture_output=True)
    if result.returncode:
        raise SystemExit("Secret creation failed; check access and whether it already exists. No credentials printed.")
    print(f"Created {name}")


registry = getpass.getpass("OCIR registry hostname (hidden): ")
username = getpass.getpass("Full OCIR login username (hidden): ")
token = getpass.getpass("OCI auth token (hidden): ")
key = getpass.getpass("NVIDIA API key (hidden): ")
model = input("Tool-capable NVIDIA model ID: ").strip()
if not all([registry, username, token, key, model]):
    raise SystemExit("All values are required")
auth = base64.b64encode(f"{username}:{token}".encode()).decode()
apply_secret("ocir-secret", {".dockerconfigjson": json.dumps({"auths": {registry: {"auth": auth}}})},
             "kubernetes.io/dockerconfigjson")
apply_secret("nim-api-secret", {"NVIDIA_API_KEY": key, "NVIDIA_MODEL": model})

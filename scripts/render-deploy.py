"""Write an ignored deployment without publishing account-specific image paths."""
import os
import re
from pathlib import Path

image = os.environ.get("IMAGE_URI", "")
if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/:@-]+", image):
    raise SystemExit("Set IMAGE_URI to a valid registry image reference")
Path(".local").mkdir(mode=0o700, exist_ok=True)
Path(".local/deployment.yaml").write_text(
    Path("k8s/deployment.yaml").read_text().replace("IMAGE_URI_PLACEHOLDER", image)
)
print("Deployment rendered in ignored .local directory")

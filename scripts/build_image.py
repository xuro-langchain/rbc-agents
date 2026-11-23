"""Build the sandbox images. Skip an image that exists.

    uv run --env-file .env python scripts/build_image.py

credit-analytics is the image that each analyst sandbox boots from. Its version is in sandbox/VERSION.
creditlib-suite is the repository that the coding agent's Harbor tasks start from. Its version is in
harbor/environments/creditlib/VERSION.
"""
from credit_memo.workspace import IMAGE, IMAGE_DIR, SUITE_DIR, SUITE_IMAGE
from langsmith.sandbox import SandboxClient

FOLDERS = {IMAGE: IMAGE_DIR, SUITE_IMAGE: SUITE_DIR}

client = SandboxClient()
built = {snapshot.name for snapshot in client.list_snapshots()}
for image, folder in FOLDERS.items():
    if image in built:
        print(f"{image}: exists")
        continue
    snapshot = client.create_snapshot_from_dockerfile(image, folder / "Dockerfile", context=folder, vcpus=2, timeout=900)
    print(f"{image}: built ({snapshot.id})")

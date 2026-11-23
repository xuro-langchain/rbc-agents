"""Build the sandbox images for the version in sandbox/VERSION. Skip an image that exists.

    uv run --env-file .env python scripts/build_image.py

credit-analytics is the image that each analyst sandbox boots from. creditlib-dev
has the library with its tests. The Harbor maintenance suite boots from it.
"""
from credit_memo.workspace import DEV_IMAGE, IMAGE, IMAGE_DIR
from langsmith.sandbox import SandboxClient

DOCKERFILES = {IMAGE: "Dockerfile", DEV_IMAGE: "dev.Dockerfile"}

client = SandboxClient()
built = {snapshot.name for snapshot in client.list_snapshots()}
for image, dockerfile in DOCKERFILES.items():
    if image in built:
        print(f"{image}: exists")
        continue
    snapshot = client.create_snapshot_from_dockerfile(image, IMAGE_DIR / dockerfile, context=IMAGE_DIR,
                                                      vcpus=2, timeout=900)
    print(f"{image}: built ({snapshot.id})")

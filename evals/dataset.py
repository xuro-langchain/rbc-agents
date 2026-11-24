"""Publish the reference memos as a version of the certification dataset.

    uv run --env-file .env python evals/dataset.py

Credit analysts reviewed each reference memo. The platform created the dataset,
with its tags, when it registered the agent. This script adds or updates the
examples and then tags the version.

You can run the script again safely. If nothing changed, it changes nothing,
and the version tag stays where it is.
"""
import json
import pathlib

import yaml

from langsmith import Client
from langsmith.utils import LangSmithNotFoundError

NAME = "credit-memo-certification"
HERE = pathlib.Path(__file__).parent
TAG = yaml.safe_load((HERE.parent / "agent.yaml").read_text())["dataset_tag"]   # The version that the gate reads.
MEMOS = json.loads((HERE / "reference_memos.json").read_text())


def tagged(client: Client, dataset_id) -> bool:
    try:
        client.read_dataset_version(dataset_id=dataset_id, tag=TAG)
        return True
    except LangSmithNotFoundError:
        return False


def main() -> None:
    client = Client()
    dataset = client.read_dataset(dataset_name=NAME)
    existing = {}
    for example in client.list_examples(dataset_id=dataset.id):
        metadata = example.metadata or {}
        case = metadata.get("case") or metadata.get("borrower_id")
        if case:   # An example with no case and no borrower is not a reference memo. Leave it.
            existing[case] = example
    changed = 0
    for memo in MEMOS:
        fields = dict(inputs={"borrower_id": memo["borrower_id"], "request": memo["request"]},
                      outputs=memo["reference"],
                      metadata={key: memo[key] for key in ("case", "kind", "borrower_id", "sector")})
        example = existing.get(memo["case"])
        if example is None:
            client.create_example(dataset_id=dataset.id, **fields)
        elif (example.inputs, example.outputs) != (fields["inputs"], fields["outputs"]) or any(
                example.metadata.get(key) != value for key, value in fields["metadata"].items()):
            client.update_example(example.id, **fields)
        else:
            continue
        changed += 1

    if changed or not tagged(client, dataset.id):
        latest = max(e.modified_at or e.created_at for e in client.list_examples(dataset_id=dataset.id))
        client.update_dataset_tag(dataset_id=dataset.id, as_of=latest, tag=TAG)
    print(f"{NAME}: {len(MEMOS)} reference memos, {changed} changed, version {TAG}")


if __name__ == "__main__":
    main()

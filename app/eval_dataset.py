import json
from pathlib import Path


DATASET_PATH = (
    Path(__file__).resolve().parent.parent
    / "sample_conversations.jsonl"
)


def load_eval_dataset():
    samples = []

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Evaluation dataset not found: {DATASET_PATH}"
        )

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                samples.append(json.loads(line))

    return samples


if __name__ == "__main__":
    dataset = load_eval_dataset()
    print(f"Loaded {len(dataset)} evaluation samples")
    print("First sample:")
    print(json.dumps(dataset[0], indent=2, ensure_ascii=False))
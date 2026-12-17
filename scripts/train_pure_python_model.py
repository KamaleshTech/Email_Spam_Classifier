import argparse
import json

from pure_python_nb import DEFAULT_DATASET, DEFAULT_MODEL, train_and_save


def main():
    parser = argparse.ArgumentParser(
        description="Train MailGuard's standard-library Multinomial Naive Bayes model."
    )
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET))
    parser.add_argument("--output", default=str(DEFAULT_MODEL))
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    arguments = parser.parse_args()
    metadata = train_and_save(
        dataset_path=arguments.dataset,
        model_path=arguments.output,
        test_size=arguments.test_size,
        seed=arguments.seed,
    )
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()

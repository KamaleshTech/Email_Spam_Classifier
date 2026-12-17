import sys


try:
    from scripts.train_model import main
except ImportError as error:
    message = str(error)
    if "Application Control policy" in message or "DLL load failed" in message:
        sys.exit(
            "Training cannot load scikit-learn's native Windows extension because "
            "Windows Application Control blocked it. Ask your administrator to "
            "approve the trusted Python/scikit-learn installation, or run this "
            "command in an approved environment."
        )
    if (
        "scikit-learn has not been built correctly" in message
        or "compiled module files exist" in message
    ):
        sys.exit(
            "An installed native dependency does not match this Python interpreter. "
            "Create a clean virtual environment with Python 3.12, then install "
            "requirements.txt into that environment. Do not copy site-packages "
            "between Python versions."
        )
    raise


if __name__ == "__main__":
    main()

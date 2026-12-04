"""Run from the folder that contains app.py:  python diagnose.py
Prints the real errors behind the SHAP, VQA and assistant messages."""
import os
import sys
import traceback

os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
sys.path.insert(0, os.getcwd())


def check(name, fn):
    print(f"\n=== {name} ===", flush=True)
    try:
        result = fn()
        print("OK", "" if result is None else result, flush=True)
    except BaseException:
        traceback.print_exc()
        sys.stderr.flush()


def versions():
    from importlib.metadata import PackageNotFoundError, version
    print("Python", sys.version)
    for pkg in ["flask", "flask-cors", "tensorflow", "torch", "transformers", "shap",
                "numpy", "scikit-learn", "joblib", "matplotlib", "pillow"]:
        try:
            print(f"{pkg}: {version(pkg)}")
        except PackageNotFoundError:
            print(f"{pkg}: NOT INSTALLED")


def files():
    for f in ["app.py", "vqa_service.py", "disease_knowledge.py", "rf_model.pkl",
              "scaler.pkl", "label_encoder.pkl", "cow_skin_mobilenet.keras"]:
        print(f"{f}: {'found' if os.path.exists(f) else 'MISSING'}")


def shap_test():
    import joblib
    import numpy as np
    from rf_shap_explainer import explain_rf_prediction

    rf = joblib.load("rf_model.pkl")
    le = joblib.load("label_encoder.pkl")
    # A random feature row is enough to see whether SHAP itself runs.
    x = np.random.default_rng(0).normal(size=(1, rf.n_features_in_)).astype("float32")
    image = np.zeros((224, 224, 3), dtype="uint8")
    out = explain_rf_prediction(rf, le, x, int(rf.predict(x)[0]), image)
    return f"SHAP produced a picture for class {out['class']}"


def vqa_test():
    from PIL import Image
    from vqa_service import answer_question
    return answer_question(Image.new("RGB", (224, 224), "white"), "What color is this?")


check("Versions", versions)
check("Files", files)
check("SHAP", shap_test)
check("VQA (first run downloads the BLIP model)", vqa_test)
print("\nFinished. If this line is missing, Python crashed in the last section shown.")

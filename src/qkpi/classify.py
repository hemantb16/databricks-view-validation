"""Step 7: classify complaint descriptions into defect categories and evaluate against reference labels.

Three classifiers, same 100 evaluation rows:
  keyword   - a hand-written word list, the "what would I do in Excel" baseline
  tfidf_lr  - scikit-learn TF-IDF + logistic regression, trained on the other complaints
  ai_classify - Databricks AI Function, only when the workspace allows it (see notebook 06)
"""
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.pipeline import make_pipeline

from qkpi.generate import CATEGORIES

EVAL_SIZE, EVAL_SEED = 100, 2025
LABEL_COLUMNS = ["complaint_id", "description", "label"]

# Words a quality engineer would list without looking at the data; first category with most hits wins.
KEYWORDS = {
    "leakage": ["leak", "oil", "seal", "drip"],
    "dimensional": ["tolerance", "dimension", "fit", "diameter", "thread"],
    "surface_damage": ["scratch", "rust", "paint", "dent", "corrosion"],
    "noise_vibration": ["noise", "vibrat", "loud", "sound"],
    "pressure_loss": ["pressure", "drop", "weak"],
}


def keyword_predict(texts):
    out = []
    for t in texts:
        t = t.lower()
        hits = {c: sum(w in t for w in words) for c, words in KEYWORDS.items()}
        best = max(hits, key=hits.get)
        out.append(best if hits[best] else "unclassified")
    return out


def split(complaints):
    """Fixed-seed sample of EVAL_SIZE complaints to label; the rest is training data."""
    ev = complaints.sample(EVAL_SIZE, random_state=EVAL_SEED).sort_values("complaint_id")
    return ev, complaints[~complaints.complaint_id.isin(ev.complaint_id)]


def label_sheet(eval_rows):
    """The reference label sheet: no generator category, so labelling is blind."""
    return eval_rows.assign(label="")[LABEL_COLUMNS]


def train_tfidf(train):
    model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=2),
                          LogisticRegression(max_iter=1000, random_state=0))
    return model.fit(train.description, train.true_category)


def evaluate(truth, predictions, descriptions, n_errors=5):
    """truth: list of labels; predictions: {name: list}. Returns summary, confusion matrices, example errors."""
    labels = CATEGORIES + ["unclassified"]
    summary, matrices, errors = [], {}, []
    for name, pred in predictions.items():
        summary.append({"classifier": name, "n": len(truth), "correct": sum(a == b for a, b in zip(truth, pred)),
                        "accuracy": round(accuracy_score(truth, pred), 4)})
        cm = confusion_matrix(truth, pred, labels=labels)
        matrices[name] = pd.DataFrame(cm, index=[f"true:{x}" for x in labels], columns=labels)
        wrong = [(d, t, p) for d, t, p in zip(descriptions, truth, pred) if t != p][:n_errors]
        errors += [{"classifier": name, "description": d, "label": t, "predicted": p} for d, t, p in wrong]
    return pd.DataFrame(summary), matrices, pd.DataFrame(errors)


def _save(prefix, out, summary, matrices, errors):
    summary.to_csv(out / f"{prefix}_summary.csv", index=False, lineterminator="\n")
    errors.to_csv(out / f"{prefix}_errors.csv", index=False, lineterminator="\n")
    for name, m in matrices.items():
        m.to_csv(out / f"{prefix}_confusion_{name}.csv", lineterminator="\n")


def run_evaluation(complaints, labels_path, out_dir, ai_predict=None):
    """complaints: silver customer_complaints ordered by complaint_id.
    ai_predict: optional function(list of texts) -> list of labels (ai_classify on Databricks).
    Returns a short status text."""
    from pathlib import Path
    out, labels_path = Path(out_dir), Path(labels_path)
    out.mkdir(parents=True, exist_ok=True)
    ev, train = split(complaints.sort_values("complaint_id").reset_index(drop=True))
    model = train_tfidf(train)
    preds = {"keyword": keyword_predict(ev.description), "tfidf_lr": list(model.predict(ev.description))}

    # Check against the generator's answer key: shows the code works before the reference labels exist.
    _save("ai_eval_answer_key", out, *evaluate(list(ev.true_category), preds, list(ev.description)))

    if not labels_path.exists():
        labels_path.parent.mkdir(parents=True, exist_ok=True)
        label_sheet(ev).to_csv(labels_path, index=False, lineterminator="\n")
        return f"label sheet written to {labels_path}; fill the 'label' column, then run again"
    labels = pd.read_csv(labels_path, dtype=str, keep_default_na=False)
    if (labels.label == "").any():
        return f"{(labels.label == '').sum()} of {len(labels)} rows still unlabelled in {labels_path}"
    bad = labels[~labels.label.isin(CATEGORIES)]
    if not bad.empty:  # hand-typed input: refuse typos instead of counting them as errors
        raise ValueError(f"labels must be one of {CATEGORIES}; invalid rows:\n{bad}")
    if set(labels.complaint_id) != set(ev.complaint_id):
        raise ValueError("label sheet rows do not match the evaluation sample; regenerate it")

    ev = ev.merge(labels[["complaint_id", "label"]], on="complaint_id")
    preds = {"keyword": keyword_predict(ev.description), "tfidf_lr": list(model.predict(ev.description))}
    if ai_predict is not None:
        preds["ai_classify"] = ai_predict(list(ev.description))
    preds["generator_answer_key"] = list(ev.true_category)  # how often the reference labels agree with the generator
    _save("ai_eval", out, *evaluate(list(ev.label), preds, list(ev.description)))
    return "evaluated against reference labels"

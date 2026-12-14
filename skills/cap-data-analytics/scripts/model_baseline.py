#!/usr/bin/env python3
"""Baseline + standard models with proper validation (CAP tasks 5.1-5.3).

Trains: (1) naive baseline, (2) interpretable model (linear / logistic regression),
(3) gradient boosting. Uses a time-based split when --time-col is given, otherwise
a stratified/random holdout. Reports metrics vs baseline, permutation feature
importance, leakage warnings, and saves the best model.

Example:
  python model_baseline.py --data churn.csv --target churned --drop customer_id --out model
  python model_baseline.py --data sales.csv --target revenue --time-col date --out model
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

from _common import dump_json, read_table, require


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--sheet")
    ap.add_argument("--target", required=True)
    ap.add_argument("--task", choices=["auto", "regression", "classification"], default="auto")
    ap.add_argument("--time-col", help="Use a time-based split on this column (train=past, test=latest)")
    ap.add_argument("--drop", default="", help="Comma-separated columns to exclude (IDs, leakage)")
    ap.add_argument("--test-size", type=float, default=0.2)
    ap.add_argument("--max-categories", type=int, default=30)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="model")
    args = ap.parse_args()

    require("sklearn", "modeling")
    from sklearn.compose import ColumnTransformer
    from sklearn.dummy import DummyClassifier, DummyRegressor
    from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
    from sklearn.impute import SimpleImputer
    from sklearn.inspection import permutation_importance
    from sklearn.linear_model import LogisticRegression, Ridge
    from sklearn.metrics import (accuracy_score, average_precision_score, f1_score, mean_absolute_error,
                                 mean_squared_error, precision_score, r2_score, recall_score, roc_auc_score)
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler

    df = read_table(args.data, sheet=args.sheet)
    df = df.dropna(subset=[args.target])
    drop = [c.strip() for c in args.drop.split(",") if c.strip()]
    y = df[args.target]
    task = args.task
    if task == "auto":
        task = "classification" if (not pd.api.types.is_numeric_dtype(y) or y.nunique() <= 10) else "regression"

    warnings = []
    if args.time_col:
        df[args.time_col] = pd.to_datetime(df[args.time_col], errors="coerce")
        df = df.sort_values(args.time_col)
        cut = int(len(df) * (1 - args.test_size))
        train, test = df.iloc[:cut], df.iloc[cut:]
        split_desc = f"time-based: train up to {train[args.time_col].max().date()}, test from {test[args.time_col].min().date()}"
    else:
        strat = y if task == "classification" and y.value_counts().min() >= 2 else None
        train, test = train_test_split(df, test_size=args.test_size, random_state=args.seed, stratify=strat)
        split_desc = f"random holdout {int(args.test_size * 100)}%" + (" (stratified)" if strat is not None else "")

    feats = [c for c in df.columns if c not in drop + [args.target] + ([args.time_col] if args.time_col else [])]
    X_tr, X_te = train[feats].copy(), test[feats].copy()
    y_tr, y_te = train[args.target], test[args.target]

    if args.time_col:  # simple calendar features
        for X, src in ((X_tr, train), (X_te, test)):
            X["_month"] = src[args.time_col].dt.month
            X["_dayofweek"] = src[args.time_col].dt.dayofweek

    num_cols = [c for c in X_tr.columns if pd.api.types.is_numeric_dtype(X_tr[c])]
    cat_cols = [c for c in X_tr.columns if c not in num_cols]
    for c in list(cat_cols):
        n_unique = X_tr[c].nunique()
        if n_unique > args.max_categories:
            if n_unique > 0.5 * len(X_tr):
                warnings.append(f"`{c}` dropped: looks like an ID/free text ({n_unique} unique values).")
            else:
                warnings.append(f"`{c}` dropped: {n_unique} categories > --max-categories.")
            cat_cols.remove(c)
            X_tr, X_te = X_tr.drop(columns=c), X_te.drop(columns=c)
    for c in cat_cols:
        X_tr[c], X_te[c] = X_tr[c].astype(str), X_te[c].astype(str)

    # leakage hints: near-perfect single-feature correlation with the target
    if task == "regression":
        for c in num_cols:
            if c in X_tr and X_tr[c].nunique() > 1:
                r = np.corrcoef(X_tr[c].fillna(X_tr[c].median()), y_tr)[0, 1]
                if abs(r) > 0.95:
                    warnings.append(f"Possible leakage: `{c}` correlates {r:.3f} with the target.")
    else:
        # classification: a single feature that (almost) separates the classes on its own
        from sklearn.metrics import roc_auc_score as _auc
        classes = y_tr.value_counts().index.tolist()
        if len(classes) == 2:
            yb_tr = (y_tr == classes[-1]).astype(int)
            for c in num_cols:
                if c in X_tr and X_tr[c].nunique() > 1:
                    xv = X_tr[c].fillna(X_tr[c].median())
                    a = _auc(yb_tr, xv)
                    a = max(a, 1 - a)
                    nz = (xv != 0).astype(int)
                    a_nz = max(_auc(yb_tr, nz), 1 - _auc(yb_tr, nz)) if nz.nunique() > 1 else 0.5
                    if a >= 0.95 or a_nz >= 0.95:
                        warnings.append(f"LEAKAGE SUSPECT: `{c}` alone separates the target (single-feature AUC "
                                        f"{max(a, a_nz):.3f}). Check whether it is recorded after the outcome; "
                                        f"if so, rerun with --drop {c}.")
            for c in cat_cols:
                if c in X_tr:
                    purity = pd.crosstab(X_tr[c], yb_tr, normalize="index").max(axis=1)
                    share = X_tr[c].value_counts(normalize=True)
                    if (purity.reindex(share.index) * share).sum() >= 0.98 and X_tr[c].nunique() < len(X_tr) * 0.5:
                        warnings.append(f"LEAKAGE SUSPECT: categories of `{c}` almost perfectly determine the target.")

    pre_lin = ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols),
        ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")),
                          ("oh", OneHotEncoder(handle_unknown="ignore", min_frequency=5))]), cat_cols),
    ])
    pre_tree = ColumnTransformer([
        ("num", SimpleImputer(strategy="median"), num_cols),
        ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")),
                          ("oh", OneHotEncoder(handle_unknown="ignore", min_frequency=5, sparse_output=False))]), cat_cols),
    ])

    if task == "regression":
        models = {
            "baseline_mean": Pipeline([("pre", pre_tree), ("m", DummyRegressor(strategy="mean"))]),
            "ridge_regression": Pipeline([("pre", pre_lin), ("m", Ridge(alpha=1.0))]),
            "gradient_boosting": Pipeline([("pre", pre_tree), ("m", HistGradientBoostingRegressor(random_state=args.seed))]),
        }
    else:
        models = {
            "baseline_majority": Pipeline([("pre", pre_tree), ("m", DummyClassifier(strategy="most_frequent"))]),
            "logistic_regression": Pipeline([("pre", pre_lin), ("m", LogisticRegression(max_iter=2000, class_weight="balanced"))]),
            "gradient_boosting": Pipeline([("pre", pre_tree), ("m", HistGradientBoostingClassifier(random_state=args.seed, class_weight="balanced"))]),
        }
        rate = y_tr.value_counts(normalize=True)
        if rate.min() < 0.1:
            warnings.append(f"Imbalanced target (minority {rate.min():.1%}); judge by PR-AUC / recall, not accuracy.")

    results = {}
    for name, m in models.items():
        m.fit(X_tr, y_tr)
        pred = m.predict(X_te)
        if task == "regression":
            nz = y_te != 0
            results[name] = {
                "MAE": float(mean_absolute_error(y_te, pred)),
                "RMSE": float(np.sqrt(mean_squared_error(y_te, pred))),
                "MAPE": float(np.mean(np.abs((y_te[nz] - pred[nz]) / y_te[nz]))) if nz.any() else None,
                "R2": float(r2_score(y_te, pred)),
            }
        else:
            binary = y_tr.nunique() == 2
            avg = "binary" if binary else "macro"
            pos = sorted(y_tr.unique())[-1] if binary else None
            r = {"accuracy": float(accuracy_score(y_te, pred)),
                 "precision": float(precision_score(y_te, pred, average=avg, pos_label=pos, zero_division=0)) if binary else float(precision_score(y_te, pred, average=avg, zero_division=0)),
                 "recall": float(recall_score(y_te, pred, average=avg, pos_label=pos, zero_division=0)) if binary else float(recall_score(y_te, pred, average=avg, zero_division=0)),
                 "F1": float(f1_score(y_te, pred, average=avg, pos_label=pos, zero_division=0)) if binary else float(f1_score(y_te, pred, average=avg, zero_division=0))}
            if binary and hasattr(m, "predict_proba"):
                proba = m.predict_proba(X_te)[:, list(m.classes_).index(pos)]
                yb = (y_te == pos).astype(int)
                if yb.nunique() == 2:
                    r["ROC_AUC"] = float(roc_auc_score(yb, proba))
                    r["PR_AUC"] = float(average_precision_score(yb, proba))
            results[name] = r

    for name, r in results.items():
        if not name.startswith("baseline") and r.get("ROC_AUC", 0) >= 0.98:
            warnings.append(f"LEAKAGE SUSPECT: {name} reaches ROC-AUC {r['ROC_AUC']:.3f}. Real-world models rarely "
                            "do this; find the feature that gives the answer away before trusting the result.")
            break

    key = "RMSE" if task == "regression" else ("PR_AUC" if all("PR_AUC" in v for v in results.values()) else "F1")
    better_low = task == "regression"
    cands = {k: v for k, v in results.items() if not k.startswith("baseline") and v.get(key) is not None}
    best = (min if better_low else max)(cands, key=lambda k: cands[k][key])
    base_name = next(k for k in results if k.startswith("baseline"))
    base_val = results[base_name].get(key)
    if better_low:
        improvement = (base_val - results[best][key]) / base_val if base_val else 0.0
    else:
        improvement = results[best][key] - base_val

    imp = permutation_importance(models[best], X_te, y_te, n_repeats=5, random_state=args.seed,
                                 scoring="neg_root_mean_squared_error" if task == "regression" else "f1_macro")
    fi = pd.DataFrame({"feature": X_te.columns, "importance": imp.importances_mean, "std": imp.importances_std})
    fi = fi.sort_values("importance", ascending=False)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    fi.to_csv(out / "feature_importance.csv", index=False, encoding="utf-8-sig")
    try:
        import joblib
        joblib.dump(models[best], out / f"best_model_{best}.joblib")
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Model not saved: {e}")
    try:
        from _charts import plt, save
        p = plt()
        top = fi.head(15)
        fig, ax = p.subplots(figsize=(7, max(2.5, 0.35 * len(top) + 1)))
        ax.barh(top["feature"][::-1], top["importance"][::-1], color="#2F6DB5")
        ax.set_title(f"Feature importance ({best})", loc="left", fontweight="bold")
        ax.grid(axis="y", alpha=0)
        save(fig, out / "feature_importance.png")
    except Exception:  # noqa: BLE001
        pass

    summary = {"task": task, "target": args.target, "split": split_desc, "train_rows": len(X_tr), "test_rows": len(X_te),
               "features": list(X_tr.columns), "metrics": results, "selection_metric": key, "best_model": best,
               "improvement_vs_baseline": float(improvement), "warnings": warnings,
               "top_features": fi.head(10).to_dict("records")}
    dump_json(summary, out / "metrics.json")

    allm = sorted({k for v in results.values() for k in v})
    md = [f"# Model results: `{args.target}` ({task})", "", f"- Split: {split_desc}",
          f"- Train rows: {len(X_tr):,} · Test rows: {len(X_te):,}", f"- Best model: **{best}** (by {key})",
          f"- Improvement vs baseline: **{improvement:+.1%}** lower {key}" if better_low else f"- Improvement vs baseline: **{improvement:+.3f}** {key}",
          "", "| Model | " + " | ".join(allm) + " |", "|---|" + "---|" * len(allm)]
    for name, r in results.items():
        md.append(f"| {name} | " + " | ".join("" if r.get(k) is None else f"{r[k]:.4g}" for k in allm) + " |")
    md += ["", "## Top features (permutation importance)", "", "| Feature | Importance |", "|---|---|"]
    md += [f"| {r.feature} | {r.importance:.4g} |" for r in fi.head(10).itertuples()]
    md += ["", "## Warnings", ""] + ([f"- {w}" for w in warnings] or ["- None"])
    md += ["", "Importance shows what the model relies on, not causal effects."]
    (out / "model_report.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())

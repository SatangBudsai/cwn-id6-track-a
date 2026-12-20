"""Shared helpers for ai/train (B09): tag, NONCE → SEED, class mapping, rules R1–R4/G7, metrics.

Spec sources: PROBLEM.md §2 §3 §5 §6 · README_hw.md "ค่าที่ได้จาก nonce" · "รูปแบบของไฟล์ผล".
Pure standard library so the checker/eval scripts can import it without torch.
"""
from __future__ import annotations

import csv
import datetime as _dt
import hashlib
import json
import os
import re
import shutil
from fractions import Fraction
from pathlib import Path

TAG_DEFAULT = "hw-6a-6ne9uh"
SMOKE_NONCE = "6ne9uhsmoke0"  # placeholder for --smoke only (prefix matches the tag, suffix is fake)

# answer keys (PROBLEM §4) ↔ raw class names (PROBLEM §2) · canonical YOLO index order
ANSWER_KEYS = ("cola", "fanta", "sprite")
RAW_NAMES = ("coca-cola", "fanta", "sprite")
RAW_TO_KEY = dict(zip(RAW_NAMES, ANSWER_KEYS))

RAW_MIN_CONF = 0.10        # raw.boxes must contain every box with conf >= 0.10
CONF_GRID = [round(0.10 + 0.01 * i, 2) for i in range(81)]  # 0.10 … 0.90
BASELINE_EPOCH = 3         # baseline.pt = end of epoch 3 (1-indexed)
MIN_EPOCHS = 10
EXPECTED_COUNTS = {"train": 1547, "val": 486}

HW_DIR = Path(__file__).resolve().parents[3]            # …/hw  (app/ai/train → hw)
DEFAULT_OUT = HW_DIR / "results" / "train"
DEFAULT_WORK = Path(os.environ.get("CC_WORK", str(Path.home() / "cc-work")))
RELEASE_NAMES = ("best.pt", "baseline.pt")  # assets of Release hw-final (PROBLEM §3)

TRAIN_LOG_COLS = ["tag", "ts_utc", "step", "epoch", "train_loss", "lr", "gpu_mem_mb"]
VAL_LOG_COLS = ["tag", "ts_utc", "epoch", "step", "val_loss", "val_metric"]


# ---------------------------------------------------------------- identity / seed
def get_tag() -> str:
    return os.environ.get("STUDENT_TAG", TAG_DEFAULT)


def resolve_nonce(cli_nonce: str | None, smoke: bool, tag: str) -> tuple[str, str]:
    """Return (nonce, source). Real runs require NONCE (env or --nonce) whose first 6 chars match the tag."""
    nonce = cli_nonce or os.environ.get("NONCE")
    source = "cli" if cli_nonce else ("env" if nonce else None)
    if not nonce:
        if not smoke:
            raise SystemExit("NONCE is required (export NONCE=<12 chars> or --nonce). Only --smoke may run without it.")
        nonce, source = SMOKE_NONCE, "smoke-placeholder"
    if not re.fullmatch(r"[a-z0-9]{12}", nonce):
        raise SystemExit("NONCE must be 12 characters a-z0-9")
    nonce6 = tag.rsplit("-", 1)[-1]
    if nonce[:6] != nonce6:
        raise SystemExit(f"NONCE prefix {nonce[:6]!r} does not match tag {tag!r}")
    return nonce, source


def seed_from_nonce(nonce: str) -> int:
    return int(hashlib.sha256(nonce.encode()).hexdigest()[:8], 16)


def seed_everything(seed: int) -> None:
    import random
    random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    try:
        import numpy as np
        np.random.seed(seed)
    except ImportError:
        pass
    try:
        import torch
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
    except ImportError:
        pass


# ---------------------------------------------------------------- small utils
def utc_iso(ts: float | None = None) -> str:
    d = _dt.datetime.now(_dt.timezone.utc) if ts is None else _dt.datetime.fromtimestamp(ts, _dt.timezone.utc)
    return d.strftime("%Y-%m-%dT%H:%M:%S.") + f"{d.microsecond // 1000:03d}Z"


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def release_dir(out: Path) -> Path:
    """Release weights live in <out>/weights (= <hw>/results/train/weights) — the folder recorder.py watches,
    so the sha256 of best.pt / baseline.pt appears in a heartbeat before `teardown` (README_hw K5)."""
    return Path(out) / "weights"


def atomic_copy(src: Path, dst: Path) -> Path:
    """Copy src → dst via a temp file in the same folder + fsync + os.replace (the watcher never hashes a half file)."""
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(f".{dst.name}.tmp-{os.getpid()}")
    try:
        with open(src, "rb") as fi, open(tmp, "wb") as fo:
            shutil.copyfileobj(fi, fo, 1 << 20)
            fo.flush()
            os.fsync(fo.fileno())
        shutil.copystat(src, tmp)
        os.replace(tmp, dst)
    finally:
        if tmp.exists():
            tmp.unlink()
    try:  # persist the rename itself
        fd = os.open(dst.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        pass
    return dst


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def round1(num, den) -> float | None:
    """num/den×100 rounded half-up to 1 decimal using exact fractions (no float drift)."""
    if den == 0:
        return None
    q = Fraction(num) * 100 / Fraction(den)
    tenths = (q * 10 + Fraction(1, 2)).__floor__()
    return float(Fraction(tenths, 10))


# ---------------------------------------------------------------- rules R1–R4 + G7
_PRIO = {"INVALID": 3, "ALERT": 2, "WARN": 1, "OK": 0}


def status_of(ans: dict | None) -> str | None:
    """Status of an answer {cola,fanta,sprite}. None answer → None (counts as mismatch)."""
    if ans is None:
        return None
    c = [int(ans[k]) for k in ANSWER_KEYS]
    t, n = sum(c), min(c)
    hits = []
    hits.append("OK" if t >= 20 else ("WARN" if t >= 10 else "ALERT"))   # R1
    if n == 0:
        hits.append("ALERT")                                              # R2
    if n in (1, 2):
        hits.append("WARN")                                               # R3 (at least WARN)
    if t == 0 or t > 45:
        hits.append("INVALID")                                            # R4
    return max(hits, key=_PRIO.__getitem__)                               # G7


def answer_from_boxes(boxes: list[dict], thr: float) -> dict:
    """answer = count of boxes with conf >= thr per class (conf as stored, 4 dp)."""
    out = {k: 0 for k in ANSWER_KEYS}
    for b in boxes:
        if b["conf"] >= thr and b["cls"] in RAW_TO_KEY:
            out[RAW_TO_KEY[b["cls"]]] += 1
    return out


def compute_metrics(pairs: list[tuple[dict | None, dict]]) -> dict:
    """pairs = [(answer|None, truth)] → PROBLEM §6 metrics (1 decimal)."""
    m = len(pairs)
    agree = 0
    err = {k: 0 for k in ANSWER_KEYS}
    tot = {k: 0 for k in ANSWER_KEYS}
    err_t = tot_t = 0
    for ans, truth in pairs:
        a = ans if ans is not None else {k: 0 for k in ANSWER_KEYS}
        if ans is not None and status_of(ans) == status_of(truth):
            agree += 1
        for k in ANSWER_KEYS:
            err[k] += abs(int(a[k]) - int(truth[k]))
            tot[k] += int(truth[k])
        ta, tt = sum(int(a[k]) for k in ANSWER_KEYS), sum(int(truth[k]) for k in ANSWER_KEYS)
        err_t += abs(ta - tt)
        tot_t += tt
    out = {"M": m, "status_agreement": round1(agree, m), "agree_count": agree}
    for k in ANSWER_KEYS:
        out[f"wape_{k}"] = round1(err[k], tot[k])
    out["wape_total"] = round1(err_t, tot_t)
    out["_wape_total_exact"] = (err_t / tot_t) if tot_t else None
    return out


# ---------------------------------------------------------------- curves.png
def plot_curves(out: Path, selection: dict | None = None) -> Path:
    """curves.png from train-log.csv / val-log.csv (+ status_agreement per candidate if selection given).

    Two panels, one y-scale each: (1) losses, (2) validation metrics in % (mAP50×100 and status_agreement).
    Palette: series-1 blue #2a78d6, series-2 orange #eb6834 on surface #fcfcfb (dataviz reference palette).
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    blue, orange, ink, muted, surf = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#fcfcfb"
    tl = read_csv(out / "train-log.csv")
    vl = read_csv(out / "val-log.csv") if (out / "val-log.csv").exists() else []
    tag = tl[0]["tag"] if tl else get_tag()
    steps_per_epoch = {}
    for r in tl:
        steps_per_epoch[int(r["epoch"])] = int(r["step"])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.0), dpi=120, facecolor=surf)
    for ax in (a1, a2):
        ax.set_facecolor(surf)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color("#c9c8c2")
        ax.tick_params(colors=muted, labelsize=9)
        ax.grid(True, color="#e8e7e2", linewidth=0.8)
        ax.set_axisbelow(True)
    if tl:
        x = [int(r["step"]) for r in tl]
        y = [float(r["train_loss"]) for r in tl]
        a1.plot(x, y, color=blue, linewidth=1, alpha=0.35)
        # epoch mean of train loss at the epoch's last step
        by_ep: dict[int, list[float]] = {}
        for r in tl:
            by_ep.setdefault(int(r["epoch"]), []).append(float(r["train_loss"]))
        ex = [steps_per_epoch[e] for e in sorted(by_ep)]
        a1.plot(ex, [sum(v) / len(v) for _, v in sorted(by_ep.items())], color=blue, linewidth=2,
                label="train loss (per step · line = epoch mean)")
    if vl:
        a1.plot([int(r["step"]) for r in vl], [float(r["val_loss"]) for r in vl], color=orange, linewidth=2,
                marker="o", markersize=4, label="val loss (per epoch)")
    if BASELINE_EPOCH in steps_per_epoch:
        for ax in (a1,):
            ax.axvline(steps_per_epoch[BASELINE_EPOCH], color=muted, linewidth=1, linestyle="--")
            ax.annotate("baseline.pt (end of epoch 3)", (steps_per_epoch[BASELINE_EPOCH], 0), xycoords=("data", "axes fraction"),
                        textcoords="offset points", xytext=(4, 6), fontsize=8, color=muted)
    a1.set_xlabel("optimizer step", color=muted)
    a1.set_ylabel("loss (box + cls + dfl)", color=muted)
    a1.set_title("Loss", color=ink, loc="left", fontsize=11)
    a1.legend(frameon=False, fontsize=8, labelcolor=ink, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2)

    if vl:
        a2.plot([int(r["epoch"]) for r in vl], [float(r["val_metric"]) * 100 for r in vl], color=blue,
                linewidth=2, marker="o", markersize=4, label="val mAP50 × 100")
    if selection and selection.get("per_epoch"):
        pe = sorted(selection["per_epoch"].items(), key=lambda kv: int(kv[0]))
        a2.plot([int(k) for k, _ in pe], [v for _, v in pe], color=orange, linewidth=2, marker="s",
                markersize=5, label=f"status_agreement @ conf {selection['conf_threshold']:.2f}")
        se = selection.get("selected_epoch")
        if se is not None:
            a2.axvline(se, color=muted, linewidth=1, linestyle="--")
            a2.annotate(f"selected epoch {se}", (se, 2), textcoords="offset points", xytext=(-4, 0),
                        ha="right", fontsize=8, color=muted)
    a2.axvline(BASELINE_EPOCH, color="#c9c8c2", linewidth=1, linestyle=":")
    a2.set_ylim(0, 100)
    a2.set_xlabel("epoch", color=muted)
    a2.set_ylabel("%", color=muted)
    a2.set_title("Validation", color=ink, loc="left", fontsize=11)
    a2.legend(frameon=False, fontsize=8, labelcolor=ink, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2)
    fig.suptitle(f"CoolerCheck · YOLO11s fine-tune · {tag}", color=ink, fontsize=12, x=0.01, ha="left")
    fig.tight_layout()
    p = out / "curves.png"
    fig.savefig(p, facecolor=surf)
    plt.close(fig)
    return p


def _selftest() -> None:
    # PROBLEM §5 boundary table + §6 hand example
    cases = {
        (7, 6, 6): "WARN", (8, 6, 6): "OK", (9, 6, 6): "OK",
        (3, 3, 3): "ALERT", (4, 3, 3): "WARN", (5, 3, 3): "WARN",
        (12, 12, 0): "ALERT", (12, 12, 1): "WARN", (12, 12, 2): "WARN",
        (12, 12, 3): "OK", (12, 12, 4): "OK",
        (20, 18, 6): "OK", (20, 19, 6): "OK", (20, 20, 6): "INVALID",
        (0, 0, 0): "INVALID", (1, 0, 0): "ALERT", (1, 1, 0): "ALERT",
        (30, 15, 1): "INVALID", (8, 8, 8): "OK",
    }
    for c, want in cases.items():
        got = status_of(dict(zip(ANSWER_KEYS, c)))
        assert got == want, (c, got, want)
    d = lambda *v: dict(zip(ANSWER_KEYS, v))  # noqa: E731
    m = compute_metrics([(d(8, 6, 5), d(8, 6, 6)), (d(12, 11, 0), d(12, 12, 0)),
                         (d(3, 3, 4), d(3, 3, 3)), (d(10, 9, 8), d(10, 9, 8))])
    assert m["status_agreement"] == 50.0 and m["wape_sprite"] == 11.8 and m["wape_total"] == 3.8, m
    assert compute_metrics([(None, d(1, 1, 1))])["status_agreement"] == 0.0
    assert round1(1, 8) == 12.5 and round1(1, 16) == 6.3


_selftest()

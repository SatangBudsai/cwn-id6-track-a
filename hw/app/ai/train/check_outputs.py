#!/usr/bin/env python3
"""B09 done-check: validate every results/train file against README_hw "รูปแบบของไฟล์ผล" + PROBLEM §3 §6.

    python3 ai/train/check_outputs.py --out hw/results/train [--release <out>/weights] [--nonce …] [--smoke]
Release weights must be real files in <out>/weights (= hw/results/train/weights, watched by recorder.py · K5).
Exit 0 = all PASS. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

ISO = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$")
HEX64, HEX32 = re.compile(r"^[0-9a-f]{64}$"), re.compile(r"^[0-9a-f]{32}$")


class Report:
    def __init__(self):
        self.fails, self.passes = [], []

    def check(self, ok: bool, what: str):
        (self.passes if ok else self.fails).append(what)
        return ok


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _float(s) -> float | None:
    try:
        v = float(s)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=C.DEFAULT_OUT)
    ap.add_argument("--release", type=Path, default=None, help="default <out>/weights")
    ap.add_argument("--nonce")
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args(argv)
    out, R = a.out.expanduser().resolve(), Report()
    release = (a.release or C.release_dir(out)).expanduser().resolve()
    tag = C.get_tag()
    nonce, _ = C.resolve_nonce(a.nonce, a.smoke, tag)
    seed = C.seed_from_nonce(nonce)

    need = ["split.json", "train-config.json", "train-log.csv", "val-log.csv", "model-card.json", "curves.png",
            "DATA-CARD.md", "data.yaml", "val_predictions.jsonl"]
    for n in need:
        R.check((out / n).exists() and (out / n).stat().st_size > 0, f"exists {n}")
    if R.fails:
        return finish(R)

    # split.json
    sp = C.read_json(out / "split.json")
    R.check(set(sp) == {"train", "val"}, "split.json keys train,val")
    ids_all = []
    for s in ("train", "val"):
        items = sp.get(s, [])
        R.check(all(set(x) == {"id", "sha256"} and isinstance(x["id"], str) and HEX64.match(x["sha256"]) for x in items),
                f"split.json {s} items {{id, sha256}}")
        if not a.smoke:
            R.check(len(items) == C.EXPECTED_COUNTS[s], f"split.json {s} count {len(items)} == {C.EXPECTED_COUNTS[s]}")
        else:
            R.check(len(items) > 0, f"split.json {s} non-empty ({len(items)})")
        ids_all += [x["id"] for x in items]
    R.check(len(ids_all) == len(set(ids_all)), "split.json ids unique")

    # train-config.json
    cfg = C.read_json(out / "train-config.json")
    req = {"tag": str, "base_model": str, "method": str, "seed": int, "epochs": int, "batch_size": int,
           "learning_rate": (int, float), "image_size": int, "gpus": int, "conf_threshold": float,
           "selected_checkpoint": str}
    for k, t in req.items():
        R.check(k in cfg and isinstance(cfg[k], t) and not isinstance(cfg[k], bool), f"train-config {k} type")
    R.check(cfg.get("tag") == tag, "train-config tag")
    R.check(cfg.get("seed") == seed, f"train-config seed == sha256(NONCE)[:8] ({seed})")
    R.check(cfg.get("method") == "finetune", "train-config method finetune")
    R.check("yolo11s" in str(cfg.get("base_model")), "train-config base_model yolo11s")
    R.check(isinstance(cfg.get("epochs"), int) and cfg["epochs"] >= C.MIN_EPOCHS, "train-config epochs >= 10")
    R.check(cfg.get("gpus") in (1, 2), "train-config gpus 1|2")
    thr = cfg.get("conf_threshold")
    R.check(_num(thr) and 0.10 <= thr <= 0.90, "train-config conf_threshold in 0.10–0.90")
    R.check("val" in str(cfg.get("selection_status", "")) or "status_agreement" in str(cfg.get("selected_checkpoint")),
            "train-config selected_checkpoint chosen on validation")

    # train-log.csv
    tl_lines = (out / "train-log.csv").read_text(encoding="utf-8").splitlines()
    R.check(tl_lines[0] == ",".join(C.TRAIN_LOG_COLS), "train-log.csv header")
    tl = C.read_csv(out / "train-log.csv")
    R.check(len(tl) > 0, f"train-log.csv rows ({len(tl)})")
    bad = [i for i, r in enumerate(tl, 2) if r["tag"] != tag]
    R.check(not bad, f"train-log.csv tag on every row (bad lines {bad[:5]})")
    R.check(all(ISO.match(r["ts_utc"]) for r in tl), "train-log.csv ts_utc ISO-8601 ms Z")
    R.check([int(r["step"]) for r in tl] == list(range(1, len(tl) + 1)), "train-log.csv step = 1..N (every optimizer step)")
    eps = [int(r["epoch"]) for r in tl]
    R.check(eps == sorted(eps) and eps[0] == 1, "train-log.csv epoch 1-indexed non-decreasing")
    R.check(all(_float(r["train_loss"]) is not None and _float(r["lr"]) is not None for r in tl),
            "train-log.csv train_loss/lr numeric")
    R.check(all(r["gpu_mem_mb"].isdigit() for r in tl), "train-log.csv gpu_mem_mb integer")
    R.check(tl == sorted(tl, key=lambda r: r["ts_utc"]), "train-log.csv ts_utc ordered")

    # val-log.csv
    vl_lines = (out / "val-log.csv").read_text(encoding="utf-8").splitlines()
    R.check(vl_lines[0] == ",".join(C.VAL_LOG_COLS), "val-log.csv header")
    vl = C.read_csv(out / "val-log.csv")
    bad = [i for i, r in enumerate(vl, 2) if r["tag"] != tag]
    R.check(not bad, f"val-log.csv tag on every row (bad lines {bad[:5]})")
    R.check([int(r["epoch"]) for r in vl] == list(range(1, len(vl) + 1)), "val-log.csv one row per epoch 1..E")
    R.check(len(vl) == cfg.get("epochs"), f"val-log.csv rows {len(vl)} == train-config epochs")
    R.check(len(vl) >= C.MIN_EPOCHS, "val-log.csv >= 10 epochs")
    R.check(all(ISO.match(r["ts_utc"]) for r in vl), "val-log.csv ts_utc ISO-8601 ms Z")
    last_step = {}
    for r in tl:
        last_step[int(r["epoch"])] = int(r["step"])
    R.check(all(int(r["step"]) == last_step.get(int(r["epoch"])) for r in vl), "val-log.csv step = last train step of epoch")
    R.check(all(_float(r["val_loss"]) is not None and 0 <= (_float(r["val_metric"]) or -1) <= 1 for r in vl),
            "val-log.csv val_loss numeric · val_metric (mAP50) 0–1")
    R.check(set(eps) == {int(r["epoch"]) for r in vl}, "train-log epochs == val-log epochs")

    # model-card.json
    mc = C.read_json(out / "model-card.json")
    R.check(mc.get("tag") == tag, "model-card tag")
    R.check(mc.get("base_model") == cfg.get("base_model"), "model-card base_model == train-config")
    R.check(_num(mc.get("train_seconds")) and 0 < mc["train_seconds"] <= 3600, "model-card train_seconds (0, 3600]")
    R.check(isinstance(mc.get("best_epoch"), int) and 1 <= mc["best_epoch"] <= len(vl), "model-card best_epoch in range")
    msel = re.match(r"e(\d+)\.pt", str(cfg.get("selected_checkpoint")))
    R.check(bool(msel) and int(msel.group(1)) == mc.get("best_epoch"), "model-card best_epoch matches selected_checkpoint")
    files = {f.get("name"): f for f in mc.get("files", [])}
    R.check(set(files) >= {"best.pt", "baseline.pt"}, "model-card files has best.pt + baseline.pt")
    for n, f in files.items():
        R.check(set(f) == {"name", "sha256", "bytes"} and HEX64.match(f["sha256"]) and isinstance(f["bytes"], int),
                f"model-card files[{n}] schema")
        p = release / n
        if R.check(p.is_file() and not p.is_symlink(), f"release {n} is a regular file in {release}"):
            R.check(C.sha256_file(p) == f["sha256"] and p.stat().st_size == f["bytes"], f"model-card {n} sha256/bytes match file")
    R.check(release == C.release_dir(out), f"release folder is <out>/weights (watched by recorder · K5): {release}")
    leftovers = sorted(p.name for p in release.glob(".*.tmp-*")) if release.is_dir() else []
    R.check(not leftovers, f"no temp files left in weights/ {leftovers}")
    if "best.pt" in files and "baseline.pt" in files:
        R.check(files["best.pt"]["sha256"] != files["baseline.pt"]["sha256"], "best.pt differs from baseline.pt")

    # curves.png
    R.check((out / "curves.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", "curves.png is PNG")

    # DATA-CARD.md
    dc = (out / "DATA-CARD.md").read_text(encoding="utf-8")
    R.check(f"| train | {len(sp['train'])}" in dc and f"| val | {len(sp['val'])}" in dc, "DATA-CARD counts == split.json")
    R.check("Test Set" in dc, "DATA-CARD states Test Set handling")
    R.check(all(n in (out / "data.yaml").read_text() for n in C.RAW_NAMES), "data.yaml has 3 class names")

    # val_predictions.jsonl
    keys = {"tag", "id", "model", "request_id", "x_upstream", "t_send", "t_recv", "status", "raw", "answer", "truth", "error"}
    val_ids = [x["id"] for x in sp["val"]]
    seen = {"baseline": [], "trained": []}
    pairs = {"baseline": [], "trained": []}
    bad_schema, bad_recalc, bad_tag = [], [], []
    for ln, line in enumerate((out / "val_predictions.jsonl").read_text(encoding="utf-8").splitlines(), 1):
        d = json.loads(line)
        ok = (set(d) == keys and d["model"] in seen and isinstance(d["id"], str) and HEX32.match(d["request_id"] or "")
              and isinstance(d["x_upstream"], str) and ISO.match(d["t_send"]) and ISO.match(d["t_recv"])
              and isinstance(d["status"], int) and isinstance(d["raw"], dict))
        if ok:
            raw = d["raw"]
            ok = (set(raw) >= {"boxes", "conf_threshold", "imgsz"} and raw["conf_threshold"] == thr
                  and raw["imgsz"] == cfg["image_size"]
                  and all(set(b) == {"cls", "conf", "xyxy"} and b["cls"] in C.RAW_NAMES and _num(b["conf"])
                          and C.RAW_MIN_CONF <= b["conf"] <= 1 and round(b["conf"], 4) == b["conf"]
                          and len(b["xyxy"]) == 4 and all(_num(v) for v in b["xyxy"]) for b in raw["boxes"])
                  and isinstance(d["truth"], dict) and set(d["truth"]) == set(C.ANSWER_KEYS))
        if d.get("tag") != tag:
            bad_tag.append(ln)
        if not ok:
            bad_schema.append(ln)
            continue
        if d["answer"] is not None:
            if d["answer"] != C.answer_from_boxes(d["raw"]["boxes"], thr) or d["error"] is not None:
                bad_recalc.append(ln)
        seen[d["model"]].append(d["id"])
        pairs[d["model"]].append((d["answer"], d["truth"]))
    R.check(not bad_tag, f"val_predictions tag on every line (bad {bad_tag[:5]})")
    R.check(not bad_schema, f"val_predictions schema (bad lines {bad_schema[:5]})")
    R.check(not bad_recalc, f"val_predictions answer recomputed from raw (bad {bad_recalc[:5]})")
    for m in seen:
        R.check(sorted(seen[m]) == sorted(val_ids), f"val_predictions {m}: 1 line per val id ({len(seen[m])}/{len(val_ids)})")
    vm_path = out / "val-metrics.json"
    if R.check(vm_path.exists(), "val-metrics.json exists"):
        vm = C.read_json(vm_path)
        for m in seen:
            re_m = C.compute_metrics(pairs[m])
            same = all(re_m[k] == vm[m][k] for k in ("status_agreement", "wape_cola", "wape_fanta", "wape_sprite", "wape_total"))
            R.check(same, f"val-metrics {m} == recomputed from val_predictions ({re_m['status_agreement']})")
        R.check(vm.get("selected_epoch") == mc.get("best_epoch") and vm.get("conf_threshold") == thr,
                "val-metrics selection == model-card/train-config")
    return finish(R)


def finish(R: Report) -> int:
    for p in R.passes:
        print(f"PASS  {p}")
    for f in R.fails:
        print(f"FAIL  {f}")
    print(f"\n{len(R.passes)} PASS · {len(R.fails)} FAIL")
    return 1 if R.fails else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""B09 · M3 (phase `eval`): pick checkpoint + conf_threshold on VALIDATION by status_agreement, write val_predictions.jsonl.

1. Candidates = per-epoch checkpoints <work>/ckpt/eNNN.pt with epoch > 3 (auto: all if ≤ 12, else top-8 by
   val mAP50 ∪ last 3 epochs). Each is run once on all val images at conf ≥ 0.10 (raw boxes, conf 4 dp).
2. conf_threshold grid 0.10…0.90 step 0.01 → status_agreement (PROBLEM §6). Best = max agreement, then lower
   wape_total, then wider plateau of equally-good thresholds; the threshold is the middle of that plateau.
3. <out>/weights/best.pt ← selected checkpoint (temp file + rename) · baseline.pt = epoch 3 (unchanged) · both evaluated with the SAME
   conf_threshold and imgsz → val_predictions.jsonl (2 lines per val id: model=baseline / trained).
4. Updates train-config.json (conf_threshold, selected_checkpoint), model-card.json (best_epoch, files),
   val-metrics.json, curves.png.
The Test Set is never read here (it no longer exists after prepare_data.py).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402


def predict_raw(weights: Path, files: list[Path], imgsz: int, device: str, iou: float, max_det: int,
                batch: int = 16, timed: bool = False) -> list[dict]:
    """Return per image {'boxes': [...], 't_send', 't_recv'} with boxes conf ≥ 0.10 (rounded 4 dp), xyxy in original px."""
    from ultralytics import YOLO
    model = YOLO(str(weights))
    names = model.names
    res_all = []
    step = 1 if timed else batch
    for i in range(0, len(files), step):
        chunk = [str(f) for f in files[i:i + step]]
        t_send = time.time()
        results = model.predict(chunk, imgsz=imgsz, conf=C.RAW_MIN_CONF - 0.001, iou=iou, max_det=max_det,
                                device=device, verbose=False, batch=len(chunk))
        t_recv = time.time()
        for r in results:
            boxes = []
            b = r.boxes
            if b is not None and len(b):
                xyxy = b.xyxy.cpu().tolist()
                confs = b.conf.cpu().tolist()
                clss = b.cls.cpu().tolist()
                for xy, cf, cl in zip(xyxy, confs, clss):
                    conf = round(float(cf), 4)
                    if conf < C.RAW_MIN_CONF:
                        continue
                    boxes.append({"cls": str(names[int(cl)]), "conf": conf, "xyxy": [int(round(v)) for v in xy]})
            boxes.sort(key=lambda x: -x["conf"])
            res_all.append({"boxes": boxes, "t_send": t_send, "t_recv": t_recv})
    return res_all


def grid_eval(raws: list[dict], truths: list[dict]) -> list[dict]:
    rows = []
    for thr in C.CONF_GRID:
        m = C.compute_metrics([(C.answer_from_boxes(r["boxes"], thr), t) for r, t in zip(raws, truths)])
        rows.append({"thr": thr, "agree": m["agree_count"], "status_agreement": m["status_agreement"],
                     "wape_total": m["wape_total"], "wape_exact": m["_wape_total_exact"]})
    return rows


def best_on_grid(rows: list[dict]) -> dict:
    """Max agreement → min wape → widest plateau; threshold = middle of the winning plateau."""
    best_agree = max(r["agree"] for r in rows)
    runs, cur = [], []
    for r in rows:
        if r["agree"] == best_agree:
            cur.append(r)
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)

    def key(run):
        w = min((x["wape_exact"] if x["wape_exact"] is not None else 1e9) for x in run)
        return (w, -len(run))

    run = min(runs, key=key)
    w_min = key(run)[0]
    good = [x for x in run if (x["wape_exact"] if x["wape_exact"] is not None else 1e9) <= w_min + 0.005] or run
    pick = good[len(good) // 2]
    return {**pick, "plateau": [run[0]["thr"], run[-1]["thr"]], "wape_key": w_min}


def choose_candidates(ckpts: dict[int, Path], val_log: list[dict], mode: str) -> list[int]:
    eps = sorted(e for e in ckpts if e > C.BASELINE_EPOCH) or sorted(ckpts)
    if mode == "all" or len(eps) <= 12:
        return eps
    if mode != "auto":
        want = {int(x) for x in mode.split(",")}
        return [e for e in eps if e in want]
    m = {int(r["epoch"]): float(r["val_metric"]) for r in val_log}
    top = sorted(eps, key=lambda e: -m.get(e, 0))[:8]
    return sorted(set(top) | set(eps[-3:]))


def write_predictions(path: Path, tag: str, model_name: str, ids: list[str], raws: list[dict], truths: list[dict],
                      thr: float, imgsz: int, x_upstream: str, mode: str = "w") -> list[tuple]:
    pairs = []
    with open(path, mode, encoding="utf-8") as f:
        for iid, r, t in zip(ids, raws, truths):
            ans = C.answer_from_boxes(r["boxes"], thr)
            pairs.append((ans, t))
            f.write(json.dumps({
                "tag": tag, "id": iid, "model": model_name, "request_id": uuid.uuid4().hex,
                "x_upstream": x_upstream, "t_send": C.utc_iso(r["t_send"]), "t_recv": C.utc_iso(r["t_recv"]),
                "status": 200, "raw": {"boxes": r["boxes"], "conf_threshold": thr, "imgsz": imgsz},
                "answer": ans, "truth": t, "error": None,
            }, ensure_ascii=False, separators=(",", ":")) + "\n")
    return pairs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", type=Path, default=C.DEFAULT_WORK)
    ap.add_argument("--out", type=Path, default=C.DEFAULT_OUT)
    ap.add_argument("--device", default=None)
    ap.add_argument("--candidates", default="auto", help="auto | all | comma list of epochs")
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--nonce")
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args(argv)

    work, out = a.work.expanduser().resolve(), a.out.expanduser().resolve()
    tag = C.get_tag()
    C.resolve_nonce(a.nonce, a.smoke, tag)  # same guard as training
    cfg = C.read_json(out / "train-config.json")
    if cfg["tag"] != tag:
        raise SystemExit(f"train-config tag {cfg['tag']} != {tag}")
    C.seed_everything(cfg["seed"])
    import torch
    device = a.device or ("0" if torch.cuda.is_available() else "cpu")
    imgsz = int(cfg["image_size"])
    inf = cfg.get("inference", {})
    iou, max_det = float(inf.get("nms_iou", 0.7)), int(inf.get("max_det", 300))

    ds = work / "dataset"
    split = C.read_json(out / "split.json")
    vt = C.read_json(ds / "val_truth.json")
    ids = [x["id"] for x in split["val"]]
    files = [ds / "val" / "images" / vt[i]["file"] for i in ids]
    truths = [vt[i]["truth"] for i in ids]
    for f, x in zip(files[:5], split["val"][:5]):
        assert C.sha256_file(f) == x["sha256"], f"val image changed: {f}"

    ckpts = {int(p.stem[1:]): p for p in sorted((work / "ckpt").glob("e*.pt"))}
    if not ckpts:
        raise SystemExit("no checkpoints in <work>/ckpt — run train.py first")
    val_log = C.read_csv(out / "val-log.csv")
    cands = choose_candidates(ckpts, val_log, a.candidates)
    print(f"[eval_val] candidates: {cands} · imgsz={imgsz} · device={device}", flush=True)

    results = {}
    for e in cands:
        t0 = time.time()
        raws = predict_raw(ckpts[e], files, imgsz, device, iou, max_det, a.batch)
        rows = grid_eval(raws, truths)
        b = best_on_grid(rows)
        results[e] = {"best": b, "grid": rows}
        print(f"[eval_val] e{e:03d}: status_agreement {b['status_agreement']} @ {b['thr']:.2f} "
              f"(plateau {b['plateau']}) wape_total {b['wape_total']} · {time.time() - t0:.1f}s", flush=True)

    sel = max(cands, key=lambda e: (results[e]["best"]["agree"], -results[e]["best"]["wape_key"],
                                    results[e]["best"]["plateau"][1] - results[e]["best"]["plateau"][0], e))
    thr = results[sel]["best"]["thr"]
    release = C.release_dir(out)  # <hw>/results/train/weights · watched by recorder.py (K5)
    C.atomic_copy(ckpts[sel], release / "best.pt")
    base = release / "baseline.pt"
    if not base.exists():
        raise SystemExit("baseline.pt missing")

    # final passes, one image per call, same thr + imgsz for both models
    dev = str(device)
    xu = "local:" + (f"cuda:{dev}" if dev.isdigit() else dev)  # in-process inference, not via NGINX
    vp = out / "val_predictions.jsonl"
    raw_b = predict_raw(base, files, imgsz, device, iou, max_det, timed=True)
    m_b = C.compute_metrics(write_predictions(vp, tag, "baseline", ids, raw_b, truths, thr, imgsz, xu, "w"))
    raw_t = predict_raw(release / "best.pt", files, imgsz, device, iou, max_det, timed=True)
    m_t = C.compute_metrics(write_predictions(vp, tag, "trained", ids, raw_t, truths, thr, imgsz, xu, "a"))
    base_best = best_on_grid(grid_eval(raw_b, truths))
    for m in (m_b, m_t):
        m.pop("_wape_total_exact", None)

    per_epoch = {str(e): results[e]["grid"][C.CONF_GRID.index(thr)]["status_agreement"] for e in cands}
    C.write_json(out / "val-metrics.json", {
        "tag": tag, "split": "val", "M": len(ids), "conf_threshold": thr, "imgsz": imgsz,
        "selected_epoch": sel, "selected_checkpoint": f"e{sel:03d}.pt",
        "baseline": m_b, "trained": m_t,
        "delta_status_agreement": round(m_t["status_agreement"] - m_b["status_agreement"], 1),
        "baseline_best_own_threshold": {"thr": base_best["thr"], "status_agreement": base_best["status_agreement"],
                                        "note": "info only; baseline is scored at the trained model's threshold"},
        "candidates": {str(e): {k: results[e]["best"][k] for k in ("thr", "status_agreement", "wape_total", "plateau")}
                       for e in cands},
        "status_agreement_at_selected_thr": per_epoch,
        "rule": "max status_agreement → min wape_total → widest threshold plateau; thr = plateau middle",
    })
    cfg.update({"conf_threshold": thr, "selected_checkpoint": f"e{sel:03d}.pt (epoch {sel}, val status_agreement)",
                "selection_status": "done: validation only (status_agreement)",
                "selection": {"metric": "status_agreement", "split": "val", "grid": "0.10-0.90 step 0.01",
                              "candidates": cands}})
    C.write_json(out / "train-config.json", cfg)
    card = C.read_json(out / "model-card.json")
    card.update({"best_epoch": sel, "files": [
        {"name": n, "sha256": C.sha256_file(release / n), "bytes": (release / n).stat().st_size}
        for n in C.RELEASE_NAMES],
        "best_epoch_basis": "max val status_agreement over candidate epochs (eval_val.py)",
        "conf_threshold": thr, "image_size": imgsz})
    C.write_json(out / "model-card.json", card)
    C.plot_curves(out, {"per_epoch": per_epoch, "conf_threshold": thr, "selected_epoch": sel})
    print(f"[eval_val] selected e{sel:03d} conf_threshold={thr:.2f} · val status_agreement trained "
          f"{m_t['status_agreement']} vs baseline {m_b['status_agreement']} · wape_total {m_t['wape_total']} vs "
          f"{m_b['wape_total']}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

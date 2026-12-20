#!/usr/bin/env python3
"""B09 · M2 (phase `train`): fine-tune YOLO11s on the 3 soda classes with a self-imposed time budget.

Writes (into --out, default hw/results/train):
  train-config.json  tag · base_model · method · seed · epochs · batch_size · learning_rate · image_size · gpus ·
                     conf_threshold · selected_checkpoint (+ inference settings for serving)
  train-log.csv      1 row per optimizer step : tag,ts_utc,step,epoch,train_loss,lr,gpu_mem_mb
  val-log.csv        1 row per epoch          : tag,ts_utc,epoch,step,val_loss,val_metric (mAP50)
  model-card.json    tag · base_model · train_seconds · best_epoch · files[name,sha256,bytes]
  curves.png
and into <out>/weights (= hw/results/train/weights, watched by recorder.py → sha256 in heartbeat · K5):
  baseline.pt (end of epoch 3) · best.pt — written as temp file + rename · plus <work>/ckpt/eNNN.pt per epoch.

conf_threshold / selected_checkpoint are chosen afterwards on validation by eval_val.py (status_agreement);
until then train-config.json carries the provisional best-by-mAP checkpoint with conf_threshold=null.

Real run:   NONCE=... python3 ai/train/train.py --data ~/cc-work/dataset/data.yaml
            python3 ai/train/eval_val.py            # select checkpoint + conf_threshold, val_predictions.jsonl
Smoke run:  python3 ai/train/train.py --smoke --work /tmp/cc-smoke --out /tmp/cc-smoke/results
            (= prepare_data --smoke → train 10 epochs on CPU → eval_val → check_outputs)
"""
from __future__ import annotations

import argparse
import csv
import os
import shutil
import sys
import time
from pathlib import Path

T_PROCESS_START = time.time()
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402


class Budget:
    """Stop before `limit_s` (measured from process start): epoch-level forecast + per-batch hard stop."""

    def __init__(self, limit_s: float, reserve_s: float):
        self.limit, self.reserve = limit_s, reserve_s
        self.epoch_times: list[float] = []
        self.val_times: list[float] = []
        self.reason = "completed planned epochs"

    def elapsed(self) -> float:
        return time.time() - T_PROCESS_START

    def final_cost(self) -> float:
        v = max(self.val_times) if self.val_times else 0.0
        return self.reserve + 1.5 * v

    def stop_after_epoch(self) -> bool:
        if not self.epoch_times:
            return False
        nxt = max(self.epoch_times[-3:]) * 1.10
        if self.elapsed() + nxt + self.final_cost() > self.limit:
            self.reason = (f"time budget: elapsed {self.elapsed():.0f}s + next epoch ~{nxt:.0f}s + final "
                           f"~{self.final_cost():.0f}s > {self.limit:.0f}s")
            return True
        return False

    def stop_now(self) -> bool:
        if self.elapsed() + self.final_cost() > self.limit:
            self.reason = f"time budget hard stop mid-epoch at {self.elapsed():.0f}s"
            return True
        return False


class Logger:
    """Callback bundle wired into the Ultralytics trainer (single process; DDP would drop callbacks)."""

    def __init__(self, out: Path, ckpt_dir: Path, release: Path, tag: str, budget: Budget, min_epochs: int):
        self.out, self.ckpt_dir, self.release, self.tag = out, ckpt_dir, release, tag
        self.budget, self.min_epochs = budget, min_epochs
        self.step = 0
        self.epoch_steps: dict[int, int] = {}
        self.epoch_t0 = None
        self.train_end_t = None
        self.val_t0 = None
        self.in_final_eval = False
        self.epochs_logged = 0
        self.partial_last_epoch = False
        self.t_train_start = None
        self.t_train_end = None
        self.tf = open(out / "train-log.csv", "w", newline="", encoding="utf-8")
        self.tw = csv.writer(self.tf)
        self.tw.writerow(C.TRAIN_LOG_COLS)
        self.vf = open(out / "val-log.csv", "w", newline="", encoding="utf-8")
        self.vw = csv.writer(self.vf)
        self.vw.writerow(C.VAL_LOG_COLS)

    # -- helpers
    @staticmethod
    def _gpu_mem_mb(trainer) -> int:
        import torch
        if trainer.device.type == "cuda":
            return int(torch.cuda.memory_reserved(trainer.device) / 2**20)
        return 0

    @staticmethod
    def _lr(trainer) -> float:
        groups = trainer.optimizer.param_groups
        for g in groups:
            if g.get("param_group") == "weight":
                return float(g["lr"])
        return float(groups[min(1, len(groups) - 1)]["lr"])

    # -- callbacks
    def on_train_start(self, trainer):
        self.t_train_start = time.time()
        orig = trainer.optimizer_step

        def logged_optimizer_step(*a, **k):
            r = orig(*a, **k)
            self.step += 1
            li = trainer.loss_items
            loss = float(sum(float(v) for v in li.values())) if isinstance(li, dict) else float(li.sum())
            ep = trainer.epoch + 1
            self.epoch_steps[ep] = self.step
            self.tw.writerow([self.tag, C.utc_iso(), self.step, ep, f"{loss:.6f}", f"{self._lr(trainer):.8g}",
                              self._gpu_mem_mb(trainer)])
            self.tf.flush()
            return r

        trainer.optimizer_step = logged_optimizer_step
        orig_final = trainer.final_eval

        def final_eval_flagged(*a, **k):
            self.in_final_eval = True
            return orig_final(*a, **k)

        trainer.final_eval = final_eval_flagged

    def on_train_epoch_start(self, trainer):
        self.epoch_t0 = time.time()

    def on_train_batch_end(self, trainer):
        if not trainer.stop and self.budget.stop_now():  # wall-clock limit wins over min_epochs (K5)
            trainer.stop = True
            self.partial_last_epoch = True

    def on_train_epoch_end(self, trainer):
        self.val_t0 = time.time()

    def on_model_save(self, trainer):
        ep = trainer.epoch + 1
        from ultralytics.utils.torch_utils import strip_optimizer
        self.ckpt_dir.mkdir(parents=True, exist_ok=True)
        dst = self.ckpt_dir / f"e{ep:03d}.pt"
        strip_optimizer(trainer.last, str(dst))
        if ep == C.BASELINE_EPOCH:
            C.atomic_copy(dst, self.release / "baseline.pt")
            print(f"[train] baseline.pt saved at end of epoch {ep}", flush=True)

    def on_fit_epoch_end(self, trainer):
        if self.in_final_eval:
            return
        now = time.time()
        ep = trainer.epoch + 1
        m = trainer.metrics or {}
        vloss = sum(float(m.get(k, 0.0)) for k in m if k.startswith("val/") and k.endswith("_loss"))
        vmetric = float(m.get("metrics/mAP50(B)", 0.0))
        self.vw.writerow([self.tag, C.utc_iso(now), ep, self.epoch_steps.get(ep, self.step),
                          f"{vloss:.6f}", f"{vmetric:.6f}"])
        self.vf.flush()
        self.epochs_logged = ep
        if self.epoch_t0:
            self.budget.epoch_times.append(now - self.epoch_t0)
        if self.val_t0:
            self.budget.val_times.append(now - self.val_t0)
        if not trainer.stop and ep >= self.min_epochs and self.budget.stop_after_epoch():
            trainer.stop = True
        if trainer.stop and ep < self.min_epochs:
            print(f"[train] WARNING stopping at epoch {ep} < {self.min_epochs}", flush=True)

    def on_train_end(self, trainer):
        self.t_train_end = time.time()

    def close(self):
        self.tf.close()
        self.vf.close()


def write_config(out: Path, cfg: dict) -> None:
    C.write_json(out / "train-config.json", cfg)


def release_files(release: Path) -> list[dict]:
    files = []
    for name in C.RELEASE_NAMES:
        p = release / name
        if p.exists():
            files.append({"name": name, "sha256": C.sha256_file(p), "bytes": p.stat().st_size})
    return files


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, help="data.yaml from prepare_data.py (default <work>/dataset/data.yaml)")
    ap.add_argument("--work", type=Path, default=C.DEFAULT_WORK)
    ap.add_argument("--out", type=Path, default=C.DEFAULT_OUT)
    ap.add_argument("--model", default="yolo11s.pt")
    ap.add_argument("--epochs", type=int, default=None, help="default 40 (smoke 10); >= 10")
    ap.add_argument("--imgsz", type=int, default=None, help="default 960 (smoke 192)")
    ap.add_argument("--batch", type=int, default=None, help="default 16 (smoke 8)")
    ap.add_argument("--lr0", type=float, default=0.01)
    ap.add_argument("--optimizer", default="SGD")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--cache", default="ram", choices=["ram", "disk", "none"])
    ap.add_argument("--device", default=None, help="'0' (default when CUDA) or 'cpu'")
    ap.add_argument("--time-budget-min", type=float, default=55.0, help="stop by itself before this (process wall time)")
    ap.add_argument("--reserve-s", type=float, default=90.0, help="time kept for final eval/strip/writes")
    ap.add_argument("--nonce")
    ap.add_argument("--select", action="store_true", help="run eval_val.py selection right after training")
    ap.add_argument("--smoke", action="store_true", help="synthetic data, CPU, tiny imgsz, full pipeline + checks")
    a = ap.parse_args(argv)

    tag = C.get_tag()
    nonce, nsrc = C.resolve_nonce(a.nonce, a.smoke, tag)
    seed = C.seed_from_nonce(nonce)
    work = a.work.expanduser().resolve()
    out = a.out.expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)

    if a.smoke:
        import prepare_data
        prepare_data.main(["--smoke", "--work", str(work), "--out", str(out)] + (["--nonce", a.nonce] if a.nonce else []))
        a.epochs = a.epochs or C.MIN_EPOCHS
        a.imgsz = a.imgsz or 192
        a.batch = a.batch or 8
        a.workers = min(a.workers, 2)
        a.cache = "none"
        a.device = a.device or "cpu"
        a.select = True
    a.epochs, a.imgsz, a.batch = a.epochs or 40, a.imgsz or 960, a.batch or 16
    if a.epochs < C.MIN_EPOCHS:
        raise SystemExit(f"--epochs must be >= {C.MIN_EPOCHS} (PROBLEM §3)")
    data = (a.data or work / "dataset" / "data.yaml").expanduser().resolve()
    if not data.exists():
        raise SystemExit(f"{data} not found — run prepare_data.py first")

    C.seed_everything(seed)
    import torch
    from ultralytics import YOLO

    device = a.device or ("0" if torch.cuda.is_available() else "cpu")
    if "," in str(device):
        raise SystemExit("single GPU only: Ultralytics DDP re-launches workers without our logging callbacks")
    ckpt_dir, release = work / "ckpt", C.release_dir(out)
    shutil.rmtree(ckpt_dir, ignore_errors=True)
    ckpt_dir.mkdir(parents=True)
    release.mkdir(parents=True, exist_ok=True)
    for stale in [release / n for n in C.RELEASE_NAMES] + list(release.glob(".*.tmp-*")):
        stale.unlink(missing_ok=True)  # only our own assets: weights from an earlier run must not survive
    for stale in ("val_predictions.jsonl", "val-metrics.json"):
        (out / stale).unlink(missing_ok=True)

    os.chdir(work)  # Ultralytics downloads yolo11s.pt / AMP-check weights into cwd → keep them out of the repo
    budget = Budget(a.time_budget_min * 60, a.reserve_s)
    cfg = {
        "tag": tag, "base_model": a.model, "method": "finetune", "seed": seed,
        "epochs": a.epochs, "batch_size": a.batch, "learning_rate": a.lr0, "image_size": a.imgsz,
        "lora_rank": None, "gpus": 1, "conf_threshold": None, "selected_checkpoint": None,
        "selection_status": "pending: run eval_val.py",
        "epochs_planned": a.epochs, "optimizer": a.optimizer, "nbs": a.batch,
        "baseline_checkpoint": f"end of epoch {C.BASELINE_EPOCH} → baseline.pt",
        "time_budget_min": a.time_budget_min, "device": str(device), "nonce_source": nsrc,
        "data": {"yaml": "results/train/data.yaml", "names": list(C.RAW_NAMES)},
        "inference": {"imgsz": a.imgsz, "nms_iou": 0.7, "max_det": 300, "raw_min_conf": C.RAW_MIN_CONF,
                      "conf_decimals": 4, "classes": list(C.RAW_NAMES)},
        "smoke": a.smoke,
    }
    write_config(out, cfg)

    log = Logger(out, ckpt_dir, release, tag, budget, C.MIN_EPOCHS)
    model = YOLO(a.model)
    for ev in ("on_train_start", "on_train_epoch_start", "on_train_batch_end", "on_train_epoch_end",
               "on_model_save", "on_fit_epoch_end", "on_train_end"):
        model.add_callback(ev, getattr(log, ev))
    t0 = time.time()
    try:
        model.train(
            data=str(data), epochs=a.epochs, imgsz=a.imgsz, batch=a.batch, device=device,
            optimizer=a.optimizer, lr0=a.lr0, nbs=a.batch,  # nbs=batch → 1 batch = 1 optimizer step
            seed=seed, deterministic=True, workers=a.workers,
            cache=False if a.cache == "none" else a.cache,
            project=str(work / "runs"), name="train", exist_ok=True,
            plots=False, val=True, save=True, save_period=-1, patience=a.epochs, verbose=not a.smoke,
            amp=not a.smoke,
        )
    finally:
        log.close()
    t1 = log.t_train_end or time.time()
    train_seconds = round(t1 - (log.t_train_start or t0), 1)

    wdir = work / "runs" / "train" / "weights"
    best_src = wdir / "best.pt" if (wdir / "best.pt").exists() else wdir / "last.pt"
    C.atomic_copy(best_src, release / "best.pt")
    vl = C.read_csv(out / "val-log.csv")
    best_row = max(vl, key=lambda r: float(r["val_metric"])) if vl else None
    if not (release / "baseline.pt").exists():
        print("[train] WARNING baseline.pt missing (training ended before epoch 3)")

    cfg.update({
        "epochs": log.epochs_logged,
        "selected_checkpoint": f"e{int(best_row['epoch']):03d}.pt (provisional: best val mAP50)" if best_row else None,
        "stop_reason": budget.reason, "partial_last_epoch": log.partial_last_epoch,
        "optimizer_steps": log.step, "train_seconds": train_seconds,
        "process_seconds": round(time.time() - T_PROCESS_START, 1),
    })
    write_config(out, cfg)
    C.write_json(out / "model-card.json", {
        "tag": tag, "base_model": a.model, "train_seconds": train_seconds,
        "best_epoch": int(best_row["epoch"]) if best_row else None,
        "files": release_files(release),
        "best_epoch_basis": "provisional: best val mAP50 (eval_val.py replaces with status_agreement selection)",
    })
    C.plot_curves(out)
    print(f"[train] done: {log.epochs_logged} epochs · {log.step} steps · {train_seconds}s · {budget.reason}", flush=True)

    rc = 0
    if a.select:
        import eval_val
        eval_val.main(["--work", str(work), "--out", str(out), "--device", str(device)]
                      + (["--nonce", a.nonce] if a.nonce else []) + (["--smoke"] if a.smoke else []))
    if a.smoke:
        import check_outputs
        rc = check_outputs.main(["--out", str(out), "--release", str(release), "--smoke"]
                                + (["--nonce", a.nonce] if a.nonce else []))
    return rc


if __name__ == "__main__":
    sys.exit(main())

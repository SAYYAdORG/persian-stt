# -*- coding: utf-8 -*-
"""آموزش LoRA روی Whisper (برای Colab T4).  آزمایش‌نشده روی GPU در این محیط؛ در Colab اجرا و اصلاح کنید.

python -m training.train_lora --dataset dataset --base openai/whisper-small --out runs/small-lora
ادامه پس از قطع شدن Session: همان دستور با --resume (آخرین checkpoint در --out)."""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="dataset")
    ap.add_argument("--base", default="openai/whisper-small")
    ap.add_argument("--out", default="runs/lora")
    ap.add_argument("--epochs", type=float, default=3)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--accum", type=int, default=2)
    ap.add_argument("--save-steps", type=int, default=150)
    ap.add_argument("--rank", type=int, default=32)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()

    import librosa
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import (Seq2SeqTrainer, Seq2SeqTrainingArguments, WhisperForConditionalGeneration,
                              WhisperProcessor)
    from evaluation.metrics import wer
    from training.validate_dataset import read

    proc = WhisperProcessor.from_pretrained(a.base, language="fa", task="transcribe")
    model = WhisperForConditionalGeneration.from_pretrained(a.base, torch_dtype=torch.float16 if torch.cuda.is_available() else None)
    model.config.forced_decoder_ids = None
    model.config.suppress_tokens = []
    model = get_peft_model(model, LoraConfig(r=a.rank, lora_alpha=64, lora_dropout=0.05,
                                             target_modules=["q_proj", "v_proj"], bias="none"))
    model.print_trainable_parameters()

    class DS(torch.utils.data.Dataset):
        def __init__(self, rows):
            self.rows = rows

        def __len__(self):
            return len(self.rows)

        def __getitem__(self, i):
            r = self.rows[i]
            y, _ = librosa.load(r["audio"], sr=16000, mono=True)
            return {"input_features": proc.feature_extractor(y, sampling_rate=16000).input_features[0],
                    "labels": proc.tokenizer(r["text"]).input_ids}

    @dataclass
    class Collator:
        def __call__(self, feats):
            batch = proc.feature_extractor.pad([{"input_features": f["input_features"]} for f in feats], return_tensors="pt")
            lab = proc.tokenizer.pad([{"input_ids": f["labels"]} for f in feats], return_tensors="pt")
            labels = lab["input_ids"].masked_fill(lab.attention_mask.ne(1), -100)
            if (labels[:, 0] == model.config.decoder_start_token_id).all():
                labels = labels[:, 1:]
            batch["labels"] = labels
            return batch

    def metrics(pred):
        ids = pred.label_ids
        ids[ids == -100] = proc.tokenizer.pad_token_id
        hyp = proc.batch_decode(pred.predictions, skip_special_tokens=True)
        ref = proc.batch_decode(ids, skip_special_tokens=True)
        from evaluation.metrics import Score, cer
        w, c = Score(0, 0, 0, 0), Score(0, 0, 0, 0)
        for r, h in zip(ref, hyp):
            w, c = w + wer(r, h), c + cer(r, h)
        return {"wer": w.rate, "cer": c.rate}

    args = Seq2SeqTrainingArguments(
        output_dir=a.out, per_device_train_batch_size=a.batch, gradient_accumulation_steps=a.accum,
        learning_rate=a.lr, num_train_epochs=a.epochs, warmup_steps=50, fp16=torch.cuda.is_available(),
        eval_strategy="steps", eval_steps=a.save_steps, save_steps=a.save_steps, save_total_limit=3,
        predict_with_generate=True, generation_max_length=225, logging_steps=25, remove_unused_columns=False,
        label_names=["labels"], load_best_model_at_end=True, metric_for_best_model="wer", greater_is_better=False,
        report_to=[])
    ds = Path(a.dataset)
    tr = Seq2SeqTrainer(model=model, args=args, train_dataset=DS(read(ds / "train.jsonl")),
                        eval_dataset=DS(read(ds / "val.jsonl")), data_collator=Collator(),
                        compute_metrics=metrics, tokenizer=proc.feature_extractor)
    tr.train(resume_from_checkpoint=True if a.resume else None)
    model.save_pretrained(a.out + "/best")
    proc.save_pretrained(a.out + "/best")
    Path(a.out, "train_args.json").write_text(json.dumps(vars(a), indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

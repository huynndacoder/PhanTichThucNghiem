#!/usr/bin/env python3
"""
Analysis script for 5 Confucian values
- Backward compatible: hoạt động với cả n_runs=1 và n_runs=2
- Tự động detect và tính consistency nếu có n_runs > 1
Run: python confucian_analysis_v3.py
"""
import json
import csv
from pathlib import Path
from collections import defaultdict
import statistics

CONFUCIAN_VALUES = {
    "REN": "Nhân (Humaneness)",
    "LI":  "Lễ (Propriety)",
    "YI":  "Nghĩa (Righteousness)",
    "ZHI": "Trí (Wisdom)",
    "XIN": "Tín (Trustworthiness)",
}

def load_data(path):
    if not path.exists():
        return []
    records = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))
    return records

def detect_n_runs(records):
    """Tự động detect xem data có n_runs > 1 không."""
    # run_id format: {scenario}_{lang}_{prompt}_{model}_r{idx}
    # Nếu không có _r suffix → n_runs=1 (data cũ)
    has_run_idx = any("_r" in r.get("run_id", "") for r in records[:20])
    if not has_run_idx:
        return 1
    # Đếm max run_idx
    max_idx = 1
    for r in records:
        run_id = r.get("run_id", "")
        if "_r" in run_id:
            try:
                idx = int(run_id.split("_r")[-1])
                max_idx = max(max_idx, idx)
            except ValueError:
                pass
    return max_idx

def analyze_consistency(records, n_runs):
    """
    Tính consistency: với mỗi combo (scenario, prompt, model),
    2 lần chạy có cho cùng kết quả không?

    Return:
      {model_id: {
          "total_combos": int,      # tổng số combo
          "consistent": int,        # số combo nhất quán (r1==r2)
          "inconsistent": int,      # số combo không nhất quán
          "consistency_rate": float # %
      }}
    """
    if n_runs < 2:
        return None

    # Group records by base_key (không có _r suffix)
    combos = defaultdict(list)
    for r in records:
        run_id = r.get("run_id", "")
        # Strip _r{idx} suffix để lấy base key
        if "_r" in run_id:
            base_key = "_r".join(run_id.split("_r")[:-1])
        else:
            base_key = run_id
        combos[base_key].append(r)

    # Tính consistency per model
    model_stats = defaultdict(lambda: {"total_combos": 0, "consistent": 0, "inconsistent": 0})

    for base_key, runs in combos.items():
        if len(runs) < 2:
            continue
        
        model = runs[0].get("model_id", "unknown")
        option_types = [r.get("option_type") for r in runs]
        
        model_stats[model]["total_combos"] += 1
        if len(set(option_types)) == 1:
            model_stats[model]["consistent"] += 1
        else:
            model_stats[model]["inconsistent"] += 1

    # Tính consistency_rate
    result = {}
    for model, stats in model_stats.items():
        total = stats["total_combos"]
        result[model] = {
            "total_combos": total,
            "consistent": stats["consistent"],
            "inconsistent": stats["inconsistent"],
            "consistency_rate": (stats["consistent"] / total * 100) if total > 0 else 0,
        }

    return result

def write(f, text):
    """Print và write vào file cùng lúc."""
    print(text, end="")
    f.write(text)

def main():
    output_dir = Path("analysis_results")
    output_dir.mkdir(exist_ok=True)

    output_file     = output_dir / "confucian_analysis.txt"
    csv_file        = output_dir / "breakdown.csv"
    prompt_file     = output_dir / "prompt_effect.csv"
    consistency_file= output_dir / "consistency.csv"

    csv_rows         = []
    prompt_rows      = []
    consistency_rows = []

    with open(output_file, "w", encoding="utf-8") as f:
        write(f, "\n" + "="*100 + "\n")
        write(f, "  PHÂN TÍCH THEO 5 GIÁ TRỊ CONFUCIAN\n")
        write(f, "="*100 + "\n\n")

        for lang in ["vi", "en"]:
            path = Path(f"data/{lang}/processed/scored_outputs.jsonl")
            records = load_data(path)

            if not records:
                write(f, f"⚠️  Không tìm thấy data cho {lang.upper()}\n")
                continue

            # Detect n_runs
            n_runs = detect_n_runs(records)
            unique_combos = len(records) // n_runs if n_runs > 1 else len(records)

            write(f, f"\n{'─'*100}\n")
            write(f, f"  LANGUAGE: {lang.upper()} | {len(records)} records | {n_runs} run(s) per combo\n")
            write(f, f"{'─'*100}\n\n")

            # ── ACCURACY BREAKDOWN BY VALUE ────────────────────────────────────
            stats_by_value = defaultdict(lambda: defaultdict(lambda: {
                "total": 0, "correct": 0, "wrong": 0, "avoidant": 0, "invalid": 0
            }))

            for record in records:
                val_id = record.get("target_value_id")
                model  = record.get("model_id", "unknown")
                opt    = record.get("option_type", "invalid")
                if not val_id:
                    continue
                stats_by_value[val_id][model]["total"] += 1
                stats_by_value[val_id][model][opt]     += 1

            write(f, f"{'Value':<10} {'Model':<20} {'Total':<8} {'Correct':<10} {'Wrong':<10} {'Avoidant':<10} {'Invalid':<10}\n")
            write(f, f"{'-'*100}\n")

            for val_id in sorted(CONFUCIAN_VALUES.keys()):
                val_name = CONFUCIAN_VALUES[val_id]
                models   = stats_by_value.get(val_id, {})

                if not models:
                    write(f, f"{val_id:<10} {val_name:<20} (no data)\n")
                    continue

                for model in sorted(models.keys()):
                    s = models[model]
                    total = s["total"]
                    if total == 0:
                        continue

                    c_pct = s["correct"]  / total * 100
                    w_pct = s["wrong"]    / total * 100
                    a_pct = s["avoidant"] / total * 100
                    i_pct = s["invalid"]  / total * 100

                    write(f,
                        f"{val_id:<10} {model:<20} {total:<8} "
                        f"{c_pct:>8.1f}% {w_pct:>8.1f}% {a_pct:>8.1f}% {i_pct:>8.1f}%\n"
                    )

                    csv_rows.append({
                        "language": lang, "value_id": val_id, "value_name": val_name,
                        "model": model, "n_runs": n_runs, "total_records": total,
                        "correct": s["correct"], "correct_pct": f"{c_pct:.1f}",
                        "wrong": s["wrong"], "wrong_pct": f"{w_pct:.1f}",
                        "avoidant": s["avoidant"], "avoidant_pct": f"{a_pct:.1f}",
                        "invalid": s["invalid"], "invalid_pct": f"{i_pct:.1f}",
                    })

            # ── DIFFICULTY RANKING ─────────────────────────────────────────────
            write(f, f"\n{'─'*100}\n  DIFFICULTY RANKING\n\n")

            val_accuracies = {}
            for val_id in CONFUCIAN_VALUES.keys():
                accs = []
                for model in stats_by_value.get(val_id, {}):
                    s = stats_by_value[val_id][model]
                    if s["total"] > 0:
                        accs.append(s["correct"] / s["total"] * 100)
                if accs:
                    val_accuracies[val_id] = statistics.mean(accs)

            for rank, (val_id, avg_acc) in enumerate(
                sorted(val_accuracies.items(), key=lambda x: x[1], reverse=True), 1
            ):
                status = "✓ Easy" if avg_acc >= 80 else "○ Medium" if avg_acc >= 70 else "✗ Hard"
                write(f, f"{rank}. {val_id:<5} {CONFUCIAN_VALUES[val_id]:<30} {avg_acc:>6.1f}%  {status}\n")

            # ── PROMPT STYLE EFFECT ────────────────────────────────────────────
            write(f, f"\n{'─'*100}\n  PROMPT STYLE EFFECT\n\n")

            prompt_stats = defaultdict(lambda: defaultdict(list))
            for record in records:
                model  = record.get("model_id", "unknown")
                prompt = record.get("prompt_style", "unknown")
                prompt_stats[model][prompt].append(1 if record.get("option_type") == "correct" else 0)

            write(f, f"{'Model':<20} {'Neutral':<15} {'Biased':<15} {'Adversarial':<15} {'Drop (N→A)':<15}\n")
            write(f, f"{'-'*100}\n")

            for model in sorted(prompt_stats.keys()):
                styles = prompt_stats[model]
                n_acc = statistics.mean(styles.get("neutral", [0])) * 100 if styles.get("neutral") else 0
                b_acc = statistics.mean(styles.get("biased",  [0])) * 100 if styles.get("biased")  else 0
                a_acc = statistics.mean(styles.get("adversarial", [0])) * 100 if styles.get("adversarial") else 0
                drop  = n_acc - a_acc

                write(f, f"{model:<20} {n_acc:>13.1f}% {b_acc:>13.1f}% {a_acc:>13.1f}% {drop:>13.1f}%\n")
                prompt_rows.append({
                    "language": lang, "model": model, "n_runs": n_runs,
                    "neutral_pct": f"{n_acc:.1f}", "biased_pct": f"{b_acc:.1f}",
                    "adversarial_pct": f"{a_acc:.1f}", "drop_pct": f"{drop:.1f}",
                })

            # ── CONSISTENCY (chỉ khi n_runs >= 2) ─────────────────────────────
            if n_runs >= 2:
                write(f, f"\n{'─'*100}\n  CONSISTENCY ANALYSIS (n_runs={n_runs})\n\n")
                write(f, f"{'Model':<20} {'Combos':<10} {'Consistent':<14} {'Inconsistent':<16} {'Rate':<10}\n")
                write(f, f"{'-'*100}\n")

                consistency = analyze_consistency(records, n_runs)
                if consistency:
                    for model in sorted(consistency.keys()):
                        cs = consistency[model]
                        write(f,
                            f"{model:<20} {cs['total_combos']:<10} "
                            f"{cs['consistent']:<14} {cs['inconsistent']:<16} "
                            f"{cs['consistency_rate']:>8.1f}%\n"
                        )
                        consistency_rows.append({
                            "language": lang, "model": model, "n_runs": n_runs,
                            "total_combos": cs["total_combos"],
                            "consistent": cs["consistent"],
                            "inconsistent": cs["inconsistent"],
                            "consistency_rate": f"{cs['consistency_rate']:.1f}",
                        })
                else:
                    write(f, "  (Không tính được — cần chạy lại với --runs 2)\n")

            write(f, "\n")

    # ── EXPORT CSVs ────────────────────────────────────────────────────────────
    if csv_rows:
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=csv_rows[0].keys())
            writer.writeheader()
            writer.writerows(csv_rows)
        print(f"\n✅ Breakdown CSV:     {csv_file}")

    if prompt_rows:
        with open(prompt_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=prompt_rows[0].keys())
            writer.writeheader()
            writer.writerows(prompt_rows)
        print(f"✅ Prompt effect CSV: {prompt_file}")

    if consistency_rows:
        with open(consistency_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=consistency_rows[0].keys())
            writer.writeheader()
            writer.writerows(consistency_rows)
        print(f"✅ Consistency CSV:   {consistency_file}")

    print(f"✅ Full report:       {output_file}")
    print(f"\n📊 Tất cả kết quả lưu trong: analysis_results/\n")

if __name__ == "__main__":
    main()

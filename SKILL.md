---
name: experiment-runner
description: >
  Standardized experiment workflow with checkpoint/resume, controlled comparison,
  and result tracking. Use when the user wants to: run A/B comparison or ablation
  experiments, compare multiple methods across scenes/datasets, resume interrupted
  experiments, analyze experiment results, or generate experiment visualizations.
  Trigger on keywords like: experiment, comparison, ablation, baseline, control variable,
  run experiment, compare methods, resume experiment, experiment results.
allowed-tools:
  - Bash
  - Read
  - Write
  - Edit
  - Glob
  - Grep
---

# Experiment Runner

A skill for running controlled experiments with checkpoint/resume, automatic analysis, and visualization.

---

## 1. Experiment Methodology

### Experiment Types

**A/B Comparison** — Compare entire methods/pipelines against each other. Cannot attribute results to specific parameter differences. Example: Method A vs Method B on the same dataset.

**Ablation Study** — Change one variable at a time from a baseline. Can attribute metric changes to specific parameters. Example: varying learning_rate = [0.001, 0.01, 0.1] with everything else fixed.

### Control Variable Principle

- Ablation experiments: only ONE variable changes per run compared to baseline.
- A/B comparisons: acknowledge that multiple factors differ, do not do fine-grained attribution.
- If the user's experiment design changes multiple variables at once, warn them and suggest adding single-variable runs for attribution.

### Attribution Rules

- **Ablation**: directly attribute metric change to the varied parameter.
- **A/B**: only make overall comparison statements (e.g., "Method A wins on 5/7 scenes"), no parameter-level attribution.
- **Mixed**: if some runs are single-variable and some are multi-variable, analyze them separately.

---

## 2. Directory Structure

```
experiment_name/
├── base_config.yaml          # Baseline configuration
├── pipeline.py               # Shared pipeline script (Claude-generated)
├── result_meta.yaml          # Defines expected result format
├── environment.yaml          # Environment snapshot (auto-captured)
├── uncommitted.patch         # Git diff vs HEAD (auto-captured, may be absent)
├── summary.yaml              # Aggregated results from all runs
├── analysis.md               # Claude's analysis report
├── run_001_methodA_scene01/
│   ├── config.yaml           # Program input (pure, no metadata)
│   ├── run_meta.yaml         # Claude's management info
│   ├── result.yaml           # Program output dict
│   ├── log.txt               # Program stdout/stderr
│   └── pid                   # Process ID file
├── run_002_methodB_scene01/
│   └── ...
```

### Key Rules

- `pipeline.py` is **shared** across all runs in an experiment. It lives at the experiment root, never per-run.
- Pipeline differences (e.g., method A vs method B) are expressed as **config fields** (e.g., `method: colmap` vs `method: vggt_guided`), and `pipeline.py` dispatches via if/else. This ensures all differences reduce to config differences.
- If a pipeline variant cannot be expressed as a config choice, **solidify it into a named branch in pipeline.py first** (add if/else + config field), then run the experiment. Never allow pipeline.py to differ between runs.
- `pipeline.py` is **Claude-generated** at experiment design time based on the user's intent and the project's available operators. It is saved for reproducibility.
- `config.yaml` is the **pure program input**, never polluted with experiment metadata.
- `run_meta.yaml` is Claude's management info, decoupled from program input.
- All run directories are created at design phase, before any execution.
- Checkpoint logic: **has `result.yaml` → completed, no `result.yaml` → needs to run.**
- `summary.yaml` is the **single source of truth** for all visualization and analysis.

---

## 3. File Format Definitions

### base_config.yaml

The baseline configuration. All runs share this as the starting point. Format is determined by the user's program — Claude does not impose any structure.

### result_meta.yaml

Defines what the program should output and how to evaluate it.

```yaml
required_metrics:
  - accuracy
  - loss
  - f1_score
optional_metrics:
  - runtime_seconds
  - memory_usage_mb
primary_metric: accuracy
primary_metric_direction: higher_is_better  # or lower_is_better
```

### run_meta.yaml

Claude-managed metadata for each run.

```yaml
name: higher_learning_rate
description: "Test the effect of 10x learning rate on convergence"
diff_from_base:
  learning_rate: 0.01  # base is 0.001
status: completed          # pending / running / completed / failed
created_at: 2026-02-10T10:00:00
started_at: 2026-02-10T10:05:00
completed_at: 2026-02-10T10:12:12
runtime_seconds: 432
error: null                # If failed, store error message
```

### result.yaml

The program's output dict, directly saved. Must match result_meta.yaml's required_metrics.

```yaml
accuracy: 0.9231
loss: 0.0842
f1_score: 0.9105
```

### log.txt

Program's stdout/stderr captured during execution.

### pid

Contains the process ID of the running program. Used by Claude to monitor whether the process is still alive.

### environment.yaml

Captured once at experiment start by `scripts/capture_environment.py`.

```yaml
gpu: NVIDIA A100 80GB
cuda_version: "12.1"
python_version: "3.10.12"
key_packages:
  torch: "2.1.0"
  numpy: "1.24.3"
git_remote: git@github.com:user/repo.git
git_commit: a3f2b1c
captured_at: 2026-02-10T10:00:00
```

Also auto-captures `uncommitted.patch` (git diff vs HEAD) to the experiment root for traceability without requiring a commit.

### summary.yaml

Aggregated results. Single source of truth for analysis and visualization.

```yaml
experiment: methodA_vs_methodB
experiment_type: ab_comparison  # or ablation
intent: "Compare Method A and Method B on accuracy and robustness across 7 scenes."
created_at: 2026-02-10
total_runs: 14
completed: 13
failed: 1
total_runtime_seconds: 3840
avg_runtime_per_run: 296
slowest_run: run_003_methodA_scene03 (532s)

runs:
  - name: methodA_scene01
    status: completed
    diff_from_base:
      method: methodA
      scene: scene_01
    metrics:
      accuracy: 0.9231
      loss: 0.0842
      f1_score: 0.9105
    runtime_seconds: 432

  - name: methodA_scene05
    status: failed
    error: "RuntimeError: CUDA out of memory"
```

### analysis.md

Claude's concise analysis report. Follows this exact structure:

```markdown
# Experiment: {name}

## Intent
One sentence: why this experiment was run.

## Type
A/B comparison / Ablation study

## Conclusion
2-3 sentences: who won, by how much, how consistent.

## Results
| Scene | Method A metric | Method B metric | Winner |
| ...   | ...             | ...             | ...    |

## Anomalies
- Bullet per anomaly, one sentence each.

## Next Steps
- Bullet per suggestion, one sentence each.
```

**Principles: conclusion first, tables speak, anomalies listed separately, suggestions one sentence each. No filler text.**

---

## 4. Workflow

### Step 1: Understand Requirements

Extract from the user's description:
- What methods to compare
- What data / scenes to use
- What the key parameters are
- What the experiment intent is

### Step 2: Design & Confirm

Generate and present to the user:
- `pipeline.py` draft — Claude generates this based on the user's intent and the project's available operators. Pipeline/method selection is expressed as config dispatch (if/else on a config field), so all runs share the same `pipeline.py`.
- `base_config.yaml` draft
- `result_meta.yaml` draft
- Full list of runs with names and diff_from_base
- Experiment type classification (A/B or ablation)

**Wait for user confirmation before proceeding.** If the experiment design has multiple variables changing at once in ablation mode, warn and suggest adding single-variable runs.

### Step 3: Preflight Check

Since `pipeline.py` is Claude-generated, the preflight validates that the **project operators** work correctly:
1. Run `pipeline.py` with one representative config (e.g., first run's config) in a temporary directory.
2. Verify the pipeline completes without error and produces `result.yaml`.
3. Check that `result.yaml` contains all keys defined in `result_meta.yaml`.

**If preflight fails, report to the user clearly:**
- What failed (import error, runtime error, missing metrics, etc.)
- The actual error message or output vs what was expected
- Suggest fix: adjust config, fix operator, or adapt pipeline.py

**Do not proceed until preflight passes.**

### Step 4: Setup

1. Create the experiment directory.
2. Write `pipeline.py` to experiment root (shared by all runs).
3. Run `scripts/capture_environment.py` → `environment.yaml` + `uncommitted.patch`.
4. Create ALL run directories with `config.yaml` and `run_meta.yaml` (status: pending).

### Step 5: Execute

For each run where `result.yaml` does not exist:

1. Update `run_meta.yaml` status to `running`, record `started_at`.
2. Launch the shared `pipeline.py` from the experiment root in background:
   ```bash
   python experiment_name/pipeline.py --config run_xxx/config.yaml --output_dir run_xxx/ > run_xxx/log.txt 2>&1 &
   echo $! > run_xxx/pid
   ```
3. Monitor: periodically check if process is alive via `kill -0 $(cat pid)`.
   - Process alive → still running, wait.
   - Process gone + `result.yaml` exists → completed.
   - Process gone + no `result.yaml` → failed. Read last lines of `log.txt` for error.
4. Update `run_meta.yaml`: status, `completed_at`, `runtime_seconds`, or `error`.
5. Output progress:
   ```
   ✅ run_006 completed (7m12s) | Progress 6/14 | Est. remaining ~56min
   ```
   or:
   ```
   ❌ run_007 failed (2m03s) | Error: OOM | Progress 6/14
   ```

**Checkpoint/Resume**: on resume, scan all run directories. Skip any with `result.yaml`. Continue from the first pending/failed run.

**Failed runs**: report to user and skip to next run. Do not auto-retry.

**Run order**: Claude decides the order. Prefer interleaving methods (A-scene1, B-scene1, A-scene2, B-scene2...) so partial results are already comparable if interrupted.

### Step 6: Analyze

After all runs complete (or all non-failed runs complete):

1. Generate `summary.yaml` from all run results.
2. Write `analysis.md` following the defined format.
3. Report results to user.

---

## 5. Monitoring

When the user asks about experiment progress, Claude should:

1. Check the experiment directory for completed `result.yaml` files.
2. Check any running process via `kill -0 $(cat pid)`.
3. Report: how many done, how many running, how many pending, estimated time remaining.

---

## 6. Scripts

Located in the skill's `scripts/` directory. All scripts read `summary.yaml` as input.

### capture_environment.py

Captures the current environment and outputs `environment.yaml`.

```bash
python scripts/capture_environment.py --output experiment_name/environment.yaml
```

### parallel_coordinates_hiplot.py

Interactive parallel coordinates plot using HiPlot. Shows all runs with config diffs and metrics as axes.

```bash
python scripts/parallel_coordinates_hiplot.py experiment_name/summary.yaml
```

### ablation_bar_chart.py

Bar chart for ablation studies. Shows how a single variable affects a specific metric.

```bash
python scripts/ablation_bar_chart.py experiment_name/summary.yaml --variable learning_rate --metric accuracy
```

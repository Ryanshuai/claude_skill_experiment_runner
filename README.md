# claude_skill_experiment_runner

A Claude Code skill for running controlled experiments with checkpoint/resume, automatic analysis, and visualization.

## Installation

Copy to one of these locations:

**Global (all projects):**
```
~/.claude/skills/experiment-runner/
├── SKILL.md
└── scripts/
```

**Project-level (single project):**
```
your_project/.claude/skills/experiment-runner/
├── SKILL.md
└── scripts/
```

Claude Code will auto-detect the skill when you mention keywords like "run experiment", "compare methods", "ablation", etc.

## What's Inside

- `SKILL.md` — The skill definition (methodology, workflow, file formats)
- `scripts/capture_environment.py` — Capture GPU/CUDA/Python/package versions
- `scripts/parallel_coordinates_hiplot.py` — Interactive HiPlot visualization
- `scripts/ablation_bar_chart.py` — Bar chart for ablation studies

---
name: flagsmith-experiment
description: Run a complete A/B test with Flagsmith Experimentation through the Flagsmith CLI, from idea to cleanup. Use when the user wants to test a change, set up an experiment, check experiment results, decide or roll out a winning variation, stop or roll back an experiment, or remove an experiment flag and its dead code. Plans the hypothesis and metric, creates the multivariate flag, metric and experiment, instruments the code after approval, reads results behind sample-ratio and sample-size gates, completes the experiment with the winner after approval, opens a cleanup PR and archives the flag.
license: MIT
compatibility: Requires the Flagsmith CLI v2+, Python 3.9+, git, and a Flagsmith instance with Experimentation and a connected warehouse. gh is optional, for the cleanup PR.
metadata:
  author: dhaanish597
  version: "1.0.0"
---

# Flagsmith Experiment Lifecycle (Verdict)

Work in progress.

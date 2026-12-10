"""Replay a NoL2 finalist notebook with the unchanged finalist replay (finalist_replay_20261209/src/replay.py).

Only the cell markers of Stage 8b and Stage 9 differ: in the NoL2 builds those cells are stubs
(experiments/weaklinks_20261210/nol2_build.py). Everything else, including the second implementation of the
final ordering that must reproduce the notebook's top-25 for every view, runs unchanged.
"""
import sys

sys.path.insert(0, "/media/knight2/claude-data/knight1/finalist_replay_20261209/src")
import replay  # noqa: E402

replay.MARKS["stage8b"] = 'CTX.stage_timings["8b_l2tims_gpu_scorer"] = 0.0'
replay.MARKS["stage9"] = 'CTX.stage_timings["9_multi_neural_hub"] = 0.0'
replay.main()

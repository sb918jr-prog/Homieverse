import os
import sys
import subprocess
from datetime import datetime

ROOT = r"F:\HomieverseAI\JarvisProject"
DIAG = os.path.join(ROOT, "diagnostics")

TRACE_LOG = os.path.join(DIAG, "pipeline_trace.log")
BASELINE = os.path.join(DIAG, "baseline.json")

SCRIPTS = {
    "trace_analyzer": "pipeline_trace_analyzer.py",
    "latency_profiler": "pipeline_latency_profiler.py",
    "failure_heatmap": "pipeline_failure_heatmap.py",
    "drift_detector": "pipeline_drift_detector.py",
    "drift_visualizer": "pipeline_drift_visualizer.py",
    "mp4_batch": "pipeline_drift_mp4_batch_generator.py",
}

def run(label, cmd):
    print(f"\n=== {label} ===")
    try:
        subprocess.run(cmd, cwd=DIAG, check=True)
        print(f"[OK] {label}")
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] {label} failed with exit code {e.returncode}")

def main():
    print("\n===========================================================")
    print("        HOMIEVERSE OS — FULL DIAGNOSTIC PIPELINE")
    print("===========================================================\n")

    if not os.path.exists(TRACE_LOG):
        print(f"[FATAL] Missing pipeline_trace.log at:\n  {TRACE_LOG}")
        sys.exit(1)

    # 1. Pipeline Trace Analyzer → current_signature.json
    run("Pipeline Trace Analyzer", [
        sys.executable,
        SCRIPTS["trace_analyzer"],
        TRACE_LOG
    ])

    # 2. Latency Profiler → latency_summary.json
    run("Latency Profiler", [
        sys.executable,
        SCRIPTS["latency_profiler"],
        TRACE_LOG
    ])

    # 3. Failure Heatmap → failure_heatmap.json
    run("Failure Heatmap", [
        sys.executable,
        SCRIPTS["failure_heatmap"],
        TRACE_LOG
    ])

    # 4. Drift Detector → drift_summary.json
    run("Drift Detector", [
        sys.executable,
        SCRIPTS["drift_detector"],
        TRACE_LOG,
        BASELINE
    ])

    # 5. Drift Visualizer → pipeline_drift.html
    run("Drift Visualizer", [
        sys.executable,
        SCRIPTS["drift_visualizer"],
        TRACE_LOG,
        BASELINE
    ])

    # 6. MP4 Batch Generator → pipeline_drift.mp4
    run("MP4 Batch Generator", [
        sys.executable,
        SCRIPTS["mp4_batch"]
    ])

    print("\n===========================================================")
    print(" DIAGNOSTIC PIPELINE COMPLETE — ARTIFACTS GENERATED:")
    print("-----------------------------------------------------------")
    print("  • current_signature.json")
    print("  • latency_summary.json")
    print("  • failure_heatmap.json")
    print("  • drift_summary.json")
    print("  • pipeline_drift.html")
    print("  • pipeline_drift.mp4")
    print("  • pipeline_trace.log (input)")
    print("===========================================================\n")

if __name__ == "__main__":
    main()

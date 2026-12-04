"""Copy one results zip (and the pod's status/log files) to a PRIVATE Hugging Face dataset, so results survive even if
nobody downloads them before the pod self-terminates. Repo from $HF_RESULTS_REPO, folder $RUN_NAME; uses $HF_TOKEN.
Never fails the run: errors are only logged.   python push_results.py results_<stage>.zip"""
import glob, os, sys, time
repo, run = os.environ.get("HF_RESULTS_REPO"), os.environ.get("RUN_NAME", "run")
if not repo or not os.environ.get("HF_TOKEN"):
    sys.exit(0)
try:
    from huggingface_hub import HfApi
    api = HfApi()
    files = sys.argv[1:] + [f for f in ["status.txt", "setup.log"] + glob.glob("runs_*.log") if os.path.exists(f)]
    for f in files:
        for attempt in range(5):
            try:
                api.upload_file(path_or_fileobj=f, path_in_repo=f"{run}/{os.path.basename(f)}", repo_id=repo,
                                repo_type="dataset", commit_message=f"{run}: {os.path.basename(f)}")
                break
            except Exception as e:                      # network hiccup: wait and retry
                print("push retry", f, e, file=sys.stderr); time.sleep(30 * (attempt + 1))
    print(f"{time.strftime('%T')} pushed {' '.join(files)} to {repo}/{run}")
except Exception as e:
    print("push failed:", e, file=sys.stderr)

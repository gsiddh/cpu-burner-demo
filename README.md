# cpu-burner-demo

Demo workload for GCE (`g4g-operate-demo`) that intentionally burns CPU via `eat_cpu()` in `app.py` to trigger a Cloud Monitoring high-CPU alert and deliver it to the staging Gemini Enterprise agent.

## Root Cause
When `ENABLE_CPU_BUG=1` (the default), `main()` spawns `multiprocessing.cpu_count()` worker processes running `eat_cpu()`, which hashes in an unbounded tight loop and pins vCPU utilization near 100%.

## Fix
Set `ENABLE_CPU_BUG=0` or remove the `eat_cpu()` worker launch in `app.py`.

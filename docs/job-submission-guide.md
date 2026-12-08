# Job Submission Guide (for AI / automated command generation)

This document is a reference so another AI agent (or script) can generate correct commands for submitting jobs to this infrastructure.

## System Overview

```
Client (MacBook, etc.) → Redis (Droplet, via Tunnel) → worker (mini PC) → jobs.py function executes → result returned
```

- A job is represented as a Python function call. The function must be defined in `jobs.py` (`/home/joohan/jobs/jobs.py` on the mini PC) so the worker can execute it.
- The client submits shell commands as jobs via `~/submit.py`.
- Results are checked via `~/check_job.py`, passing the job_id.

## Prerequisites (check every time)

1. The local Redis proxy must be alive:
   ```bash
   lsof -i :16379
   ```
   If empty, restart it:
   ```bash
   launchctl kickstart -k gui/$(id -u)/com.cloudflared.redis-tunnel   # macOS
   # or manually:
   cloudflared access tcp --hostname redis.<YOUR_DOMAIN> --url localhost:16379
   ```
2. The mini PC's `rq-worker.service` must be `active (running)` for jobs to actually get processed. (If you can't check this remotely, submitting and seeing whether it stays "pending" is a reasonable signal.)

## How to Submit a Job

### Method A — Run a shell command (most common pattern)

```bash
python3 ~/submit.py <command> [args...]
```

Examples:
```bash
python3 ~/submit.py echo hello world
python3 ~/submit.py npm run build
python3 ~/submit.py python3 /home/joohan/scripts/train.py --epochs 10
python3 ~/submit.py git pull
```

**Rules**
- `submit.py` takes `sys.argv[1:]` as-is as a list and enqueues `jobs.run_command(args_list)`.
- Do not join everything into a single shell string — pass each token as a separate argument. Since `shell=True` is not used, shell syntax like pipes (`|`), redirects (`>`), and `&&` will NOT work — wrap those in `bash -c "..."` if needed.
  ```bash
  python3 ~/submit.py bash -c "cd /home/joohan/repo && make build"
  ```

### Method B — Enqueue directly from Python (when finer control is needed)

```python
from redis import Redis
from rq import Queue

redis_conn = Redis(host='localhost', port=16379, password='<REDIS_PASSWORD>')
q = Queue(connection=redis_conn)

job = q.enqueue('jobs.run_command', ['npm', 'run', 'build'], cwd='/home/joohan/myproject')
print(job.id)
```

Functions defined in `jobs.py` and their signatures:

```python
def run_command(args, cwd=None, env=None, timeout=None):
    """
    args: list, e.g. ['npm', 'run', 'build']
    cwd: working directory (default: worker's default location)
    env: dict of additional environment variables
    timeout: limit in seconds
    Returns: {'stdout': str, 'stderr': str, 'returncode': int}
    """

def run_script(path, args=None, interpreter='python3'):
    """
    Run a specific script with the given interpreter.
    Internally calls run_command([interpreter, path] + args).
    """

def git_pull_and_run(repo_dir, command_args):
    """
    git pull in repo_dir, then run command_args (CI pattern).
    Return includes {'stage': 'git_pull'|'build', ...} so you can tell
    which stage failed.
    """
```

When enqueuing, pass the function as a string path (`'jobs.run_command'`) — this lets the worker resolve and run it even if the client doesn't have that function imported locally. **Use this pattern by default.**

## Checking Job Results

```bash
python3 ~/check_job.py <job_id>
```

Or in Python:
```python
from redis import Redis
from rq.job import Job

redis_conn = Redis(host='localhost', port=16379, password='<REDIS_PASSWORD>')
job = Job.fetch(job_id, connection=redis_conn)
job.refresh()
print(job.get_status())   # queued / started / finished / failed
print(job.result)          # {'stdout': ..., 'stderr': ..., 'returncode': ...}
```

**Note**: Job results are kept in Redis for only 500 seconds by default after completion. Checking after that window may return `None` — for long-running jobs or ones you need to check later, it's recommended to have the function in `jobs.py` also write results to a file/log separately.

## Polling Pattern While Waiting for a Result

```python
import time

job = q.enqueue('jobs.run_command', ['sleep', '5'])
for _ in range(30):
    job.refresh()
    if job.result is not None:
        break
    time.sleep(1)

print(job.result)
```

## Adding a New Kind of Job

1. Add a new function to `/home/joohan/jobs/jobs.py` on the mini PC (arguments must be JSON-serializable types only — str, list, dict, int, etc. Do not pass function objects or custom class instances as arguments).
2. After saving, restart the worker so it picks up the new code:
   ```bash
   sudo systemctl restart rq-worker
   ```
3. From the client, call it via `q.enqueue('jobs.<new_function_name>', ...)`.

## Checking Execution Logs (when something goes wrong)

```bash
# Full worker log on the mini PC
sudo journalctl -u rq-worker -f

# Web dashboard
https://dashboard.<YOUR_DOMAIN>
```

## Common Mistakes Checklist

- [ ] Did NOT pass a single joined shell string to `submit.py` (since `shell=True` is not used, pipes/redirects won't work — wrap in `bash -c` instead)
- [ ] Confirmed the Redis proxy (`localhost:16379`) is alive before submitting
- [ ] Aware that if `cwd` isn't specified, the job runs from the worker's default location
- [ ] Did NOT try to check a job result more than 500 seconds after completion
- [ ] Remembered to restart `rq-worker` after adding a new function to `jobs.py`

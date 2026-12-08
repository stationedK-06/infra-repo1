# /home/joohan/jobs/jobs.py on worker01
# Functions that the RQ worker can execute. Called by string path,
# e.g. q.enqueue('jobs.run_command', [...]) from the client side.

import subprocess
import os


def run_command(args, cwd=None, env=None, timeout=None):
    """
    args: list, e.g. ['npm', 'run', 'build']
    cwd: working directory (default: worker's default location)
    env: dict of additional environment variables
    timeout: limit in seconds
    Returns: {'stdout': str, 'stderr': str, 'returncode': int}
    """
    full_env = os.environ.copy()
    if env:
        full_env.update(env)

    result = subprocess.run(
        args,
        cwd=cwd,
        env=full_env,
        capture_output=True,
        text=True,
        timeout=timeout
    )
    return {
        'stdout': result.stdout,
        'stderr': result.stderr,
        'returncode': result.returncode
    }


def run_script(path, args=None, interpreter='python3'):
    """Run a specific script with the given interpreter."""
    cmd = [interpreter, path] + (args or [])
    return run_command(cmd)


def git_pull_and_run(repo_dir, command_args):
    """git pull in repo_dir, then run command_args (CI pattern)."""
    pull_result = run_command(['git', 'pull'], cwd=repo_dir)
    if pull_result['returncode'] != 0:
        return {'stage': 'git_pull', **pull_result}

    build_result = run_command(command_args, cwd=repo_dir)
    return {'stage': 'build', **build_result}

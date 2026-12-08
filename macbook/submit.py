# ~/submit.py on the MacBook
# Usage: python3 submit.py <command> [args...]
# e.g.:  python3 submit.py echo hello world
#        python3 submit.py npm run build
#        python3 submit.py bash -c "cd /home/joohan/repo && make build"
#
# Requires the local Redis proxy (see macbook/launchd/) to be running
# on localhost:16379. Fill in <REDIS_PASSWORD>.

import sys
from redis import Redis
from rq import Queue

redis_conn = Redis(host='localhost', port=16379, password='<REDIS_PASSWORD>')
q = Queue(connection=redis_conn)

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 submit.py <command> [args...]")
        sys.exit(1)

    cmd_args = sys.argv[1:]
    job = q.enqueue('jobs.run_command', cmd_args)
    print(f"Job submitted: {job.id}")

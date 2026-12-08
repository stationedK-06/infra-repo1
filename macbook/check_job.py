# ~/check_job.py on the MacBook
# Usage: python3 check_job.py <job_id>
# Fill in <REDIS_PASSWORD>.

import sys
from redis import Redis
from rq.job import Job

redis_conn = Redis(host='localhost', port=16379, password='<REDIS_PASSWORD>')

job_id = sys.argv[1]
job = Job.fetch(job_id, connection=redis_conn)
job.refresh()
print(f"Status: {job.get_status()}")
print(f"Result: {job.result}")

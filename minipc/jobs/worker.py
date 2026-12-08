# /home/joohan/jobs/worker.py on worker01
# Run via the rq-worker systemd service (see minipc/systemd/rq-worker.service).
# Connects to the local cloudflared proxy (redis-tunnel.service), which
# forwards to the Droplet's Redis over the Cloudflare Tunnel.

from redis import Redis
from rq import Worker, Queue

redis_conn = Redis(host='localhost', port=16379, password='<REDIS_PASSWORD>')
queue = Queue(connection=redis_conn)

if __name__ == '__main__':
    worker = Worker([queue], connection=redis_conn)
    worker.work()

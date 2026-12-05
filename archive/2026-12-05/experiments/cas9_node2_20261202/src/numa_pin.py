"""Pin the calling process to the CPU socket of its GPU (A6000 rank0 -> socket 0, A5000 rank1 -> socket 1). Call once at start of each rank."""
import os
def pin(local_rank=None):
    r = int(os.environ.get('LOCAL_RANK', 0)) if local_rank is None else local_rank
    spec = os.environ.get(f'NUMA_CPUS_RANK{r}')
    if not spec: return None
    cpus = set()
    for part in spec.split(','):
        a, _, b = part.partition('-'); cpus.update(range(int(a), int(b or a) + 1))
    os.sched_setaffinity(0, cpus); return sorted(cpus)

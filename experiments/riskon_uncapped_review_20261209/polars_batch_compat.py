"""Bounded row iteration without requiring Polars 2.x or truncating candidates."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import polars as pl


@contextmanager
def query_batches(frame, chunk_size=4096):
    if not isinstance(chunk_size, int) or chunk_size <= 0:
        raise ValueError('chunk_size must be a positive integer')
    native = getattr(frame, 'collect_batches', None)
    if callable(native):
        batches = native(chunk_size=chunk_size, maintain_order=True, lazy=True, engine='streaming')
        try:
            yield batches
        finally:
            close = getattr(batches, 'close', None)
            if close is not None:
                close()
        return
    # Older Polars can stream to disk. Arrow reads bounded batches from that
    # materialization. Context lifetime also cleans up on early exit or error.
    import pyarrow.parquet as pq
    with TemporaryDirectory(prefix='casmi-vt0-') as directory:
        path = Path(directory) / 'filtered.parquet'
        frame.sink_parquet(path, maintain_order=True)
        parquet = pq.ParquetFile(path)
        try:
            yield (pl.from_arrow(batch) for batch in parquet.iter_batches(batch_size=chunk_size))
        finally:
            parquet.close()

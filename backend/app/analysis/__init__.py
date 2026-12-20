"""The evidence analysis pipeline (M4).

- `types.py`    what any provider must return (validated with Pydantic)
- `mock.py`     the default provider: offline, free, deterministic
- `cache.py`    wraps any provider so the same file is never analysed (or paid for) twice
- `frames.py`   stills from videos, near-duplicates dropped
- `pipeline.py` one job: frames -> rooms -> draft findings
- `worker.py`   runs queued jobs in the background
"""

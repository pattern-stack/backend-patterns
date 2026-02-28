"""Cache backends package.

Available backends:
- MemoryCache: in-process with TTL + LRU
- RedisCache: Redis-backed (requires redis>=5)
- FileCache: disk-backed JSON files with TTL
"""

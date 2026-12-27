"""Adapt only mixed QSA singleton/batch extension for the installed MLX-VLM API."""

def attach(arena):
    from mlx_vlm.models.qwen4_exp.language import BatchQSAKVCache, QSAKVCache
    original_merge = arena.merge_single_caches
    original_extend = arena.extend_batch_cache

    def extend(existing, added):
        if not existing or not added:
            return original_extend(existing, added)
        if not any(isinstance(c, (BatchQSAKVCache, QSAKVCache)) for c in existing):
            return original_extend(existing, added)
        added_cache = original_merge(added)
        out = []
        for a, b in zip(existing, added_cache, strict=True):
            if (type(a) is QSAKVCache and type(b) is BatchQSAKVCache):
                a = BatchQSAKVCache.merge([a])
            elif (type(b) is QSAKVCache and type(a) is BatchQSAKVCache):
                b = BatchQSAKVCache.merge([b])
            if type(a) is BatchQSAKVCache and type(b) is BatchQSAKVCache:
                a.extend(b)
                out.append(a)
            elif type(a) is QSAKVCache and type(b) is QSAKVCache:
                out.append(BatchQSAKVCache.merge([a, b]))
            else:
                # Already compacted right side; call the same upstream per-layer operation.
                out.extend(original_extend([a], [[b]]))
        return out

    arena.extend_batch_cache = extend


def self_test():
    import mlx.core as mx
    from mlx_vlm.models.qwen4_exp.language import BatchQSAKVCache, QSAKVCache
    from types import SimpleNamespace
    from hyperlab.hyper_prefix import extend_batch_cache, merge_single_caches
    arena = SimpleNamespace(extend_batch_cache=extend_batch_cache, merge_single_caches=merge_single_caches)
    attach(arena)

    def row(n, mark):
        c = QSAKVCache()
        k = mx.arange(n, dtype=mx.float32).reshape(1, 1, n, 1) + mark
        c.update_and_fetch(k, k + 10)
        c.update_indexer((k + 20).reshape(1, n, 1), mx.arange(n).reshape(1, n))
        return c

    def state_eq(got, expected):
        assert got.offset == expected.offset
        for field, a, b in zip(('keys', 'values', 'index_keys', 'index_position_ids'), got.state[:4], expected.state[:4]):
            assert a.shape == b.shape and mx.array_equal(a, b).item(), (field, a.shape, b.shape)

    for nl, nr in ((2, 1), (1, 2), (2, 2), (1, 1)):
        expected = [row(n + 1, n * 100) for n in range(nl + nr)]
        lefts = [[row(n + 1, n * 100)] for n in range(nl)]
        left = [BatchQSAKVCache.merge([r[0] for r in lefts])] if nl > 1 else lefts[0]
        right = [[row(n + 1, n * 100)] for n in range(nl, nl + nr)]
        batch = arena.extend_batch_cache(left, right)[0]
        assert type(batch) is BatchQSAKVCache
        for i, original in enumerate(expected):
            state_eq(batch.extract(i), original)
    print('QSA cache compatibility: 4 singleton/batch shapes preserve row offsets, KV, index keys, and positions', flush=True)

"""Measure tensor payload for a standard Transformers key/value pair per layer."""


def cache_snapshot(cache, batch):
    if hasattr(cache, "to_legacy_cache"):
        cache = cache.to_legacy_cache()
    layers = []
    positions = None
    total = 0
    for key, value in cache:
        layer = {}
        for role, tensor in (("key", key), ("value", value)):
            shape = list(tensor.shape)
            if len(shape) != 4 or shape[0] != batch or shape[2] <= 0:
                raise ValueError("Expected [batch, heads, cached positions, head dimension]")
            if positions is None:
                positions = shape[2]
            if positions != shape[2]:
                raise ValueError("Mixed cache lengths require a model-specific accounting rule")
            size = tensor.numel() * tensor.element_size()
            layer[role] = dict(shape=shape, dtype=str(tensor.dtype), logical_bytes=size)
            total += size
        layers.append(layer)
    if not layers:
        raise ValueError("Empty cache")
    return dict(layers=layers, positions_per_sequence=positions, logical_bytes=total,
                bytes_per_cached_token=total / (batch * positions))

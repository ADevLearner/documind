import pytest
from documind.scale_sim import assign_partition, estimate_batch_chunks, partition_items


def test_partition_assignment_is_deterministic_and_complete():
    items = [f"doc-{i}" for i in range(1, 101)]
    buckets_first = partition_items(items, num_partitions=8)
    buckets_second = partition_items(items, num_partitions=8)

    assert buckets_first == buckets_second
    assert sum(len(v) for v in buckets_first.values()) == 100
    assert assign_partition("doc-1", num_partitions=8) in range(8)


def test_estimate_batch_chunks_and_errors():
    assert estimate_batch_chunks(0, batch_size=250) == 0
    assert estimate_batch_chunks(1, batch_size=250) == 1
    assert estimate_batch_chunks(1_000_000, batch_size=1000) == 1000

    with pytest.raises(ValueError):
        assign_partition("doc-1", num_partitions=0)

    with pytest.raises(ValueError):
        estimate_batch_chunks(-5, batch_size=100)

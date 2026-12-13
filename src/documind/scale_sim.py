import hashlib


def assign_partition(item_key: str, num_partitions: int = 8) -> int:
    """Anahtarı tutarlı biçimde 0..num_partitions-1 aralığında bir bölüme atar."""
    if num_partitions < 1:
        raise ValueError("num_partitions en az 1 olmalıdır.")
    digest = hashlib.sha256(item_key.encode("utf-8")).hexdigest()
    return int(digest, 16) % num_partitions


def partition_items(items: list[str], num_partitions: int = 8) -> dict[int, list[str]]:
    """Öğeleri bölüm kimliklerine göre gruplar."""
    buckets: dict[int, list[str]] = {idx: [] for idx in range(num_partitions)}
    for item in items:
        part = assign_partition(item, num_partitions=num_partitions)
        buckets[part].append(item)
    return buckets


def estimate_batch_chunks(total_chunks: int, batch_size: int = 250) -> int:
    """Toplam parça sayısı için gereken iş/batch sayısını hesaplar."""
    if total_chunks < 0:
        raise ValueError("total_chunks negatif olamaz.")
    if batch_size < 1:
        raise ValueError("batch_size en az 1 olmalıdır.")
    if total_chunks == 0:
        return 0
    return (total_chunks + batch_size - 1) // batch_size

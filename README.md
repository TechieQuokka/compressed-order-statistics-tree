# Compressed Order Statistics Tree (COST)

A memory-efficient data structure for dynamic rank operations on clustered data.

## Features

- **Memory Efficient**: Uses adaptive compression strategies (RLE, Sparse, Dense) to minimize memory usage
- **Dynamic Operations**: Supports insertions, deletions, and k-th order queries
- **High Performance**: Optimized for clustered and sequential data patterns
- **Advanced Operations**: Range queries, bulk operations, quantiles, and more
- **Configurable**: Customizable compression thresholds and tree parameters

## Installation

```bash
pip install compressed-order-statistics
```

For development:

```bash
git clone https://github.com/example/compressed-order-statistics
cd compressed-order-statistics
pip install -e .[dev]
```

## Quick Start

```python
from cost import COST, AdvancedCOST

# Basic usage
tree = COST()

# Insert values
tree.insert(5)
tree.insert(2)
tree.insert(8)
tree.insert(1)

# Find k-th smallest element (1-indexed)
print(tree.find_kth(1))  # Output: 1 (smallest)
print(tree.find_kth(3))  # Output: 5 (third smallest)

# Remove elements
tree.remove(2)
print(tree.find_kth(2))  # Output: 5 (now second smallest)

# Advanced operations
advanced_tree = AdvancedCOST()
advanced_tree.bulk_insert([1, 3, 5, 7, 9, 2, 4, 6, 8])

# Range queries
result = advanced_tree.range_query(3, 7)  # Elements in [3, 7]
print(result)  # Output: [3, 4, 5, 6, 7]

# Statistics
print(advanced_tree.median())     # Median value
print(advanced_tree.quantile(0.9))  # 90th percentile
```

## Architecture

### Core Components

1. **TreeNode Hierarchy**
   - `TreeNode`: Abstract base class
   - `LeafNode`: Compressed data storage with pluggable compression strategies
   - `InternalNode`: Internal nodes with child pointers and subtree size tracking

2. **Compression Strategies**
   - `RLECompression`: Run Length Encoding for sequential data
   - `SparseCompression`: Hash map for scattered values
   - `DenseCompression`: Sorted arrays for dense ranges
   - `CompressionFactory`: Automatic strategy selection

3. **Tree Management**
   - Adaptive node splitting and merging
   - Automatic rebalancing
   - Memory optimization

### Performance Characteristics

- **Insert**: O(log n) average case
- **Find k-th**: O(log n)
- **Range Query**: O(log n + m) where m is result size
- **Memory**: Compressed based on data patterns
- **Space Complexity**: O(n/c) where c is compression ratio

## Configuration

```python
from cost import COST, TreeConfig

config = TreeConfig(
    max_node_size=1024,        # Maximum elements per node
    min_node_size=256,         # Minimum elements per node
    compression_threshold=0.7,  # Compression efficiency threshold
    auto_optimize=True,        # Enable automatic optimization
    memory_limit_mb=512        # Memory limit in MB
)

tree = COST(config)
```

## Advanced Features

### Bulk Operations

```python
tree = AdvancedCOST()

# Bulk insert
values = list(range(10000))
tree.bulk_insert(values)

# Bulk remove
to_remove = [i for i in range(0, 10000, 2)]  # Remove even numbers
removed_count = tree.bulk_remove(to_remove)
```

### Statistical Operations

```python
tree = AdvancedCOST()
tree.bulk_insert([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])

print(tree.median())        # 5.5
print(tree.quantile(0.25))  # First quartile
print(tree.percentile(90))  # 90th percentile
print(tree.top_k(3))        # [1, 2, 3] (smallest 3)
print(tree.top_k(3, reverse=True))  # [10, 9, 8] (largest 3)
```

### Tree Operations

```python
tree1 = AdvancedCOST()
tree2 = AdvancedCOST()

# Populate trees...
tree1.bulk_insert(range(1, 6))
tree2.bulk_insert(range(6, 11))

# Merge trees
merged = tree1.merge(tree2)

# Split tree
left, right = merged.split_at_value(5)
```

## Benchmarking

Run built-in benchmarks:

```bash
# Quick benchmark
cost-benchmark --quick

# Full benchmark with custom sizes
cost-benchmark --sizes 1000 10000 100000 --output results.json --plot performance.png

# Python API
from cost.benchmark import PerformanceBenchmark

benchmark = PerformanceBenchmark([1000, 5000, 10000])
results = benchmark.run_full_benchmark()
benchmark.plot_results(results, 'benchmark_results.png')
```

## Testing

Run the test suite:

```bash
# Install test dependencies
pip install -e .[dev]

# Run all tests
pytest

# Run with coverage
pytest --cov=cost --cov-report=html

# Run specific test categories
pytest tests/test_core.py -v
pytest tests/test_advanced.py -v
```

## Use Cases

### Time Series Data
```python
# Efficient storage and querying of timestamp data
tree = AdvancedCOST()
timestamps = [1609459200, 1609545600, 1609632000, ...]  # Sequential timestamps
tree.bulk_insert(timestamps)

# Find median timestamp
median_time = tree.median()

# Query time range
morning_times = tree.range_query(1609459200, 1609502400)
```

### Database Indexing
```python
# Order statistics for database queries
tree = AdvancedCOST()
user_ids = [1001, 1002, 1003, ...]  # Clustered user IDs
tree.bulk_insert(user_ids)

# Find top 10% users by ID
total_users = len(tree)
percentile_90 = tree.quantile(0.9)
top_users = tree.range_query(percentile_90, float('inf'))
```

### Streaming Analytics
```python
# Real-time quantile tracking
tree = AdvancedCOST()

for value in data_stream:
    tree.insert(value)

    if len(tree) % 1000 == 0:  # Every 1000 elements
        p95 = tree.percentile(95)
        p99 = tree.percentile(99)
        print(f"P95: {p95}, P99: {p99}")
```

## Performance Tips

1. **Choose Right Configuration**: Adjust `max_node_size` based on your data size
2. **Use Bulk Operations**: `bulk_insert()` is much faster than individual inserts
3. **Enable Auto-optimization**: Let the tree choose optimal compression strategies
4. **Memory Management**: Call `optimize_memory()` periodically for long-running applications

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Setup

```bash
git clone https://github.com/example/compressed-order-statistics
cd compressed-order-statistics

# Install in development mode
pip install -e .[dev,benchmark]

# Run tests
pytest

# Format code
black cost/ tests/
isort cost/ tests/

# Type checking
mypy cost/
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Citation

If you use this library in academic work, please cite:

```bibtex
@software{compressed_order_statistics,
  title={Compressed Order Statistics Tree: A Memory-Efficient Data Structure for Dynamic Rank Operations},
  author={Research Team},
  year={2024},
  url={https://github.com/example/compressed-order-statistics}
}
```

## Changelog

### Version 1.0.0 (2024-01-XX)
- Initial release
- Core COST implementation with multiple compression strategies
- Advanced operations (range queries, bulk operations, statistics)
- Comprehensive test suite and benchmarking tools
- Full documentation and examples
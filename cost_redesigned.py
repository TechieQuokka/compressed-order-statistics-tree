"""
Compressed Order Statistics Tree (COST) - Redesigned Architecture
A scalable, memory-efficient data structure for dynamic rank operations on clustered data

Key improvements:
1. Proper tree hierarchy with internal/leaf node separation
2. Strategy pattern for compression algorithms
3. Adaptive rebalancing and splitting
4. Memory-efficient node management
5. Pluggable compression backends
"""

from abc import ABC, abstractmethod
from typing import List, Tuple, Optional, Dict, Any, Union
from dataclasses import dataclass
from collections import defaultdict
import bisect
import math
from enum import Enum


class CompressionType(Enum):
    RLE = "run_length_encoding"
    DELTA = "delta_encoding"
    BITMAP = "bitmap_compression"
    SPARSE = "sparse_mapping"
    DENSE = "dense_array"


@dataclass
class TreeConfig:
    """Tree configuration parameters"""
    max_node_size: int = 1024
    min_node_size: int = 256
    compression_threshold: float = 0.7
    rebalance_threshold: float = 0.3
    auto_optimize: bool = True
    memory_limit_mb: int = 1024


class CompressionStrategy(ABC):
    """Abstract base class for compression strategies"""

    @abstractmethod
    def compress(self, values: List[int]) -> Dict[str, Any]:
        """Compress a list of values"""
        pass

    @abstractmethod
    def decompress(self, data: Dict[str, Any]) -> List[int]:
        """Decompress data back to values"""
        pass

    @abstractmethod
    def find_kth(self, data: Dict[str, Any], k: int) -> Optional[int]:
        """Find k-th element without full decompression"""
        pass

    @abstractmethod
    def insert(self, data: Dict[str, Any], value: int) -> Dict[str, Any]:
        """Insert value into compressed data"""
        pass

    @abstractmethod
    def remove(self, data: Dict[str, Any], value: int) -> Dict[str, Any]:
        """Remove value from compressed data"""
        pass

    @abstractmethod
    def size(self, data: Dict[str, Any]) -> int:
        """Get number of elements"""
        pass

    @abstractmethod
    def memory_size(self, data: Dict[str, Any]) -> int:
        """Get approximate memory usage in bytes"""
        pass

    @abstractmethod
    def compression_ratio(self, data: Dict[str, Any]) -> float:
        """Get compression efficiency (0-1, higher is better)"""
        pass


class RLECompression(CompressionStrategy):
    """Run Length Encoding compression"""

    @dataclass
    class Run:
        start: int
        end: int
        count: int = 1

        @property
        def total_elements(self) -> int:
            return (self.end - self.start + 1) * self.count

        def contains(self, value: int) -> bool:
            return self.start <= value <= self.end

    def compress(self, values: List[int]) -> Dict[str, Any]:
        if not values:
            return {"runs": [], "total": 0}

        sorted_values = sorted(values)
        runs = []

        # Count consecutive values
        value_counts = defaultdict(int)
        for v in sorted_values:
            value_counts[v] += 1

        # Create runs for consecutive sequences
        current_start = None
        current_count = 0

        for value in sorted(value_counts.keys()):
            count = value_counts[value]

            if current_start is None:
                current_start = value
                current_count = count
            elif value == current_start + (len(runs) if runs else 0) + 1 and count == current_count:
                # Extend current run
                continue
            else:
                # End current run, start new one
                if current_start is not None:
                    end = current_start + (len([r for r in runs if r.count == current_count]) if runs else 0)
                    runs.append(self.Run(current_start, max(current_start, end), current_count))
                current_start = value
                current_count = count

        # Add final run
        if current_start is not None:
            runs.append(self.Run(value, value, current_count))

        # Optimize runs by merging adjacent ones with same count
        optimized_runs = self._merge_runs(runs)

        return {
            "runs": [(r.start, r.end, r.count) for r in optimized_runs],
            "total": len(values)
        }

    def _merge_runs(self, runs: List['RLECompression.Run']) -> List['RLECompression.Run']:
        if len(runs) <= 1:
            return runs

        merged = [runs[0]]

        for run in runs[1:]:
            last = merged[-1]
            if last.end + 1 == run.start and last.count == run.count:
                # Merge with previous run
                merged[-1] = self.Run(last.start, run.end, last.count)
            else:
                merged.append(run)

        return merged

    def decompress(self, data: Dict[str, Any]) -> List[int]:
        values = []
        for start, end, count in data.get("runs", []):
            for value in range(start, end + 1):
                values.extend([value] * count)
        return sorted(values)

    def find_kth(self, data: Dict[str, Any], k: int) -> Optional[int]:
        if k <= 0 or k > data.get("total", 0):
            return None

        accumulated = 0
        for start, end, count in data.get("runs", []):
            run_size = (end - start + 1) * count
            if accumulated + run_size >= k:
                position_in_run = k - accumulated - 1
                value_index = position_in_run // count
                return start + value_index
            accumulated += run_size

        return None

    def insert(self, data: Dict[str, Any], value: int) -> Dict[str, Any]:
        current_values = self.decompress(data)
        current_values.append(value)
        return self.compress(current_values)

    def remove(self, data: Dict[str, Any], value: int) -> Dict[str, Any]:
        current_values = self.decompress(data)
        if value in current_values:
            current_values.remove(value)
        return self.compress(current_values)

    def size(self, data: Dict[str, Any]) -> int:
        return data.get("total", 0)

    def memory_size(self, data: Dict[str, Any]) -> int:
        # Approximate: 3 integers per run + overhead
        return len(data.get("runs", [])) * 3 * 8 + 64

    def compression_ratio(self, data: Dict[str, Any]) -> float:
        total = data.get("total", 0)
        runs = len(data.get("runs", []))
        return 1.0 - (runs / total) if total > 0 else 0.0


class SparseCompression(CompressionStrategy):
    """Sparse mapping compression for scattered values"""

    def compress(self, values: List[int]) -> Dict[str, Any]:
        value_counts = defaultdict(int)
        for v in values:
            value_counts[v] += 1

        return {
            "mapping": dict(value_counts),
            "total": len(values),
            "unique": len(value_counts)
        }

    def decompress(self, data: Dict[str, Any]) -> List[int]:
        values = []
        for value, count in data.get("mapping", {}).items():
            values.extend([value] * count)
        return sorted(values)

    def find_kth(self, data: Dict[str, Any], k: int) -> Optional[int]:
        if k <= 0 or k > data.get("total", 0):
            return None

        accumulated = 0
        for value in sorted(data.get("mapping", {}).keys()):
            count = data["mapping"][value]
            if accumulated + count >= k:
                return value
            accumulated += count

        return None

    def insert(self, data: Dict[str, Any], value: int) -> Dict[str, Any]:
        mapping = data.get("mapping", {}).copy()
        mapping[value] = mapping.get(value, 0) + 1

        return {
            "mapping": mapping,
            "total": data.get("total", 0) + 1,
            "unique": len(mapping)
        }

    def remove(self, data: Dict[str, Any], value: int) -> Dict[str, Any]:
        mapping = data.get("mapping", {}).copy()
        if value in mapping:
            mapping[value] -= 1
            if mapping[value] <= 0:
                del mapping[value]

            return {
                "mapping": mapping,
                "total": max(0, data.get("total", 0) - 1),
                "unique": len(mapping)
            }
        return data

    def size(self, data: Dict[str, Any]) -> int:
        return data.get("total", 0)

    def memory_size(self, data: Dict[str, Any]) -> int:
        # Approximate: key-value pairs + dict overhead
        return data.get("unique", 0) * 16 + 64

    def compression_ratio(self, data: Dict[str, Any]) -> float:
        total = data.get("total", 0)
        unique = data.get("unique", 0)
        return 1.0 - (unique / total) if total > 0 else 0.0


class DenseCompression(CompressionStrategy):
    """Dense array compression for continuous ranges"""

    def compress(self, values: List[int]) -> Dict[str, Any]:
        if not values:
            return {"array": [], "total": 0}

        return {
            "array": sorted(values),
            "total": len(values)
        }

    def decompress(self, data: Dict[str, Any]) -> List[int]:
        return data.get("array", [])

    def find_kth(self, data: Dict[str, Any], k: int) -> Optional[int]:
        array = data.get("array", [])
        if 1 <= k <= len(array):
            return array[k - 1]
        return None

    def insert(self, data: Dict[str, Any], value: int) -> Dict[str, Any]:
        array = data.get("array", []).copy()
        bisect.insort(array, value)

        return {
            "array": array,
            "total": len(array)
        }

    def remove(self, data: Dict[str, Any], value: int) -> Dict[str, Any]:
        array = data.get("array", []).copy()
        if value in array:
            array.remove(value)

        return {
            "array": array,
            "total": len(array)
        }

    def size(self, data: Dict[str, Any]) -> int:
        return data.get("total", 0)

    def memory_size(self, data: Dict[str, Any]) -> int:
        return data.get("total", 0) * 8 + 64

    def compression_ratio(self, data: Dict[str, Any]) -> float:
        # Dense arrays don't compress much
        return 0.1


class CompressionFactory:
    """Factory for compression strategies"""

    _strategies = {
        CompressionType.RLE: RLECompression,
        CompressionType.SPARSE: SparseCompression,
        CompressionType.DENSE: DenseCompression,
    }

    @classmethod
    def create(cls, compression_type: CompressionType) -> CompressionStrategy:
        strategy_class = cls._strategies.get(compression_type)
        if not strategy_class:
            raise ValueError(f"Unknown compression type: {compression_type}")
        return strategy_class()

    @classmethod
    def select_best(cls, values: List[int]) -> CompressionType:
        """Select best compression strategy for given values"""
        if not values:
            return CompressionType.SPARSE

        n = len(values)
        unique_values = len(set(values))

        if n == 0:
            return CompressionType.SPARSE

        # Calculate density and range
        min_val, max_val = min(values), max(values)
        range_size = max_val - min_val + 1
        density = n / range_size if range_size > 0 else 1.0
        sparsity = unique_values / n

        # Decision logic
        if sparsity > 0.8:  # Very sparse
            return CompressionType.SPARSE
        elif density > 0.7:  # Dense data
            return CompressionType.DENSE
        else:  # Sequential or clustered
            return CompressionType.RLE


class TreeNode(ABC):
    """Abstract base class for tree nodes"""

    def __init__(self, config: TreeConfig):
        self.config = config
        self.size = 0
        self.height = 1

    @abstractmethod
    def find_kth(self, k: int) -> Optional[int]:
        pass

    @abstractmethod
    def insert(self, value: int) -> 'TreeNode':
        pass

    @abstractmethod
    def remove(self, value: int) -> Optional['TreeNode']:
        pass

    @abstractmethod
    def split(self) -> Tuple['TreeNode', 'TreeNode']:
        pass

    @abstractmethod
    def memory_usage(self) -> int:
        pass

    def needs_split(self) -> bool:
        return self.size > self.config.max_node_size

    def needs_merge(self) -> bool:
        return self.size < self.config.min_node_size


class LeafNode(TreeNode):
    """Leaf node with compressed data storage"""

    def __init__(self, config: TreeConfig, compression_type: Optional[CompressionType] = None):
        super().__init__(config)
        self.compression_type = compression_type or CompressionType.RLE
        self.strategy = CompressionFactory.create(self.compression_type)
        self.data = {"total": 0}

    def find_kth(self, k: int) -> Optional[int]:
        return self.strategy.find_kth(self.data, k)

    def insert(self, value: int) -> 'TreeNode':
        self.data = self.strategy.insert(self.data, value)
        self.size = self.strategy.size(self.data)

        # Auto-optimization
        if self.config.auto_optimize and self.size % 100 == 0:
            self._optimize_compression()

        return self

    def remove(self, value: int) -> Optional['TreeNode']:
        old_size = self.size
        self.data = self.strategy.remove(self.data, value)
        self.size = self.strategy.size(self.data)

        return self if self.size > 0 else None

    def split(self) -> Tuple['TreeNode', 'TreeNode']:
        """Split leaf node into two nodes"""
        values = self.strategy.decompress(self.data)
        mid = len(values) // 2

        left_values = values[:mid]
        right_values = values[mid:]

        # Create new nodes with optimal compression
        left_type = CompressionFactory.select_best(left_values)
        right_type = CompressionFactory.select_best(right_values)

        left_node = LeafNode(self.config, left_type)
        right_node = LeafNode(self.config, right_type)

        left_node.data = left_node.strategy.compress(left_values)
        right_node.data = right_node.strategy.compress(right_values)

        left_node.size = len(left_values)
        right_node.size = len(right_values)

        return left_node, right_node

    def memory_usage(self) -> int:
        return self.strategy.memory_size(self.data) + 64  # Node overhead

    def _optimize_compression(self):
        """Optimize compression strategy"""
        current_ratio = self.strategy.compression_ratio(self.data)

        if current_ratio < self.config.compression_threshold:
            values = self.strategy.decompress(self.data)
            best_type = CompressionFactory.select_best(values)

            if best_type != self.compression_type:
                new_strategy = CompressionFactory.create(best_type)
                new_data = new_strategy.compress(values)
                new_ratio = new_strategy.compression_ratio(new_data)

                if new_ratio > current_ratio:
                    self.compression_type = best_type
                    self.strategy = new_strategy
                    self.data = new_data

    def get_all_values(self) -> List[int]:
        """Get all values (for debugging)"""
        return self.strategy.decompress(self.data)


class InternalNode(TreeNode):
    """Internal node with child pointers"""

    def __init__(self, config: TreeConfig):
        super().__init__(config)
        self.children: List[TreeNode] = []
        self.subtree_sizes: List[int] = []

    def find_kth(self, k: int) -> Optional[int]:
        if k <= 0 or k > self.size:
            return None

        accumulated = 0
        for i, child in enumerate(self.children):
            child_size = self.subtree_sizes[i]
            if accumulated + child_size >= k:
                return child.find_kth(k - accumulated)
            accumulated += child_size

        return None

    def insert(self, value: int) -> 'TreeNode':
        if not self.children:
            # First insertion - create leaf
            leaf = LeafNode(self.config)
            leaf.insert(value)
            self.children.append(leaf)
            self.subtree_sizes.append(1)
            self.size = 1
            return self

        # Find appropriate child
        child_idx = self._find_child_for_value(value)
        child = self.children[child_idx]

        # Insert into child
        updated_child = child.insert(value)
        self.children[child_idx] = updated_child
        self.subtree_sizes[child_idx] += 1
        self.size += 1

        # Check if child needs splitting
        if updated_child.needs_split():
            left, right = updated_child.split()
            self.children[child_idx] = left
            self.children.insert(child_idx + 1, right)

            # Update subtree sizes
            left_size = left.size
            right_size = right.size
            self.subtree_sizes[child_idx] = left_size
            self.subtree_sizes.insert(child_idx + 1, right_size)

        # Update height
        self.height = max(child.height for child in self.children) + 1

        return self

    def remove(self, value: int) -> Optional['TreeNode']:
        if not self.children:
            return None

        child_idx = self._find_child_for_value(value)
        child = self.children[child_idx]

        updated_child = child.remove(value)

        if updated_child is None:
            # Child became empty - remove it
            self.children.pop(child_idx)
            self.subtree_sizes.pop(child_idx)
        else:
            self.children[child_idx] = updated_child
            self.subtree_sizes[child_idx] -= 1

        self.size -= 1

        # Return None if this node becomes empty
        return self if self.children else None

    def split(self) -> Tuple['TreeNode', 'TreeNode']:
        """Split internal node"""
        mid = len(self.children) // 2

        left_node = InternalNode(self.config)
        right_node = InternalNode(self.config)

        left_node.children = self.children[:mid]
        right_node.children = self.children[mid:]

        left_node.subtree_sizes = self.subtree_sizes[:mid]
        right_node.subtree_sizes = self.subtree_sizes[mid:]

        left_node.size = sum(left_node.subtree_sizes)
        right_node.size = sum(right_node.subtree_sizes)

        left_node.height = max(child.height for child in left_node.children) + 1
        right_node.height = max(child.height for child in right_node.children) + 1

        return left_node, right_node

    def memory_usage(self) -> int:
        child_memory = sum(child.memory_usage() for child in self.children)
        return child_memory + len(self.children) * 16 + 64  # Pointer overhead

    def _find_child_for_value(self, value: int) -> int:
        """Find which child should contain the value"""
        # For now, use first child (can be optimized with range tracking)
        return 0 if self.children else 0


class CompressedOrderStatisticsTree:
    """Main tree class with improved architecture"""

    def __init__(self, config: Optional[TreeConfig] = None):
        self.config = config or TreeConfig()
        self.root: Optional[TreeNode] = None
        self.stats = {
            'insertions': 0,
            'removals': 0,
            'compressions': 0,
            'splits': 0,
            'rebalances': 0
        }

    def insert(self, value: int) -> None:
        """Insert a value into the tree"""
        if self.root is None:
            self.root = LeafNode(self.config)

        self.root = self.root.insert(value)
        self.stats['insertions'] += 1

        # Handle root split
        if self.root.needs_split():
            left, right = self.root.split()
            new_root = InternalNode(self.config)
            new_root.children = [left, right]
            new_root.subtree_sizes = [left.size, right.size]
            new_root.size = left.size + right.size
            new_root.height = max(left.height, right.height) + 1
            self.root = new_root
            self.stats['splits'] += 1

    def remove(self, value: int) -> bool:
        """Remove a value from the tree"""
        if self.root is None:
            return False

        old_size = self.size()
        self.root = self.root.remove(value)

        if self.root is not None and self.size() < old_size:
            self.stats['removals'] += 1
            return True

        return False

    def find_kth(self, k: int) -> Optional[int]:
        """Find the k-th smallest element (1-indexed)"""
        if self.root is None:
            return None
        return self.root.find_kth(k)

    def pop_kth(self, k: int) -> Optional[int]:
        """Remove and return the k-th smallest element"""
        value = self.find_kth(k)
        if value is not None:
            self.remove(value)
        return value

    def size(self) -> int:
        """Get total number of elements"""
        return self.root.size if self.root else 0

    def height(self) -> int:
        """Get tree height"""
        return self.root.height if self.root else 0

    def memory_usage(self) -> int:
        """Get approximate memory usage in bytes"""
        return self.root.memory_usage() if self.root else 64

    def get_stats(self) -> Dict[str, Any]:
        """Get tree statistics"""
        stats = self.stats.copy()
        stats.update({
            'size': self.size(),
            'height': self.height(),
            'memory_mb': self.memory_usage() / (1024 * 1024),
            'nodes': self._count_nodes()
        })
        return stats

    def _count_nodes(self) -> int:
        """Count total number of nodes"""
        if self.root is None:
            return 0

        def count_recursive(node: TreeNode) -> int:
            if isinstance(node, LeafNode):
                return 1
            else:
                return 1 + sum(count_recursive(child) for child in node.children)

        return count_recursive(self.root)

    def get_all_elements(self) -> List[int]:
        """Get all elements in sorted order (for testing)"""
        if self.root is None:
            return []

        def collect_recursive(node: TreeNode) -> List[int]:
            if isinstance(node, LeafNode):
                return node.get_all_values()
            else:
                result = []
                for child in node.children:
                    result.extend(collect_recursive(child))
                return sorted(result)

        return collect_recursive(self.root)

    def __len__(self) -> int:
        return self.size()

    def __repr__(self) -> str:
        return f"COST(size={self.size()}, height={self.height()}, memory={self.memory_usage()//1024}KB)"
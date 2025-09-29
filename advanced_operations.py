"""
Advanced operations and optimizations for COST
Includes range queries, bulk operations, and rebalancing
"""

from typing import List, Tuple, Optional, Dict, Any, Iterator
from cost_redesigned import CompressedOrderStatisticsTree, TreeNode, InternalNode, LeafNode, TreeConfig
import bisect
import heapq


class AdvancedCOST(CompressedOrderStatisticsTree):
    """Extended COST with advanced operations"""

    def __init__(self, config: Optional[TreeConfig] = None):
        super().__init__(config)
        self.rebalance_counter = 0

    def range_query(self, min_val: int, max_val: int) -> List[int]:
        """Find all values in range [min_val, max_val]"""
        if self.root is None:
            return []

        result = []
        self._range_query_recursive(self.root, min_val, max_val, result)
        return sorted(result)

    def _range_query_recursive(self, node: TreeNode, min_val: int, max_val: int, result: List[int]):
        """Recursive range query"""
        if isinstance(node, LeafNode):
            values = node.get_all_values()
            for value in values:
                if min_val <= value <= max_val:
                    result.append(value)
        else:
            for child in node.children:
                # In a real implementation, we'd use range bounds to prune
                self._range_query_recursive(child, min_val, max_val, result)

    def rank(self, value: int) -> int:
        """Find rank (1-indexed position) of value"""
        if self.root is None:
            return 0

        return self._rank_recursive(self.root, value)

    def _rank_recursive(self, node: TreeNode, value: int) -> int:
        """Recursive rank calculation"""
        if isinstance(node, LeafNode):
            values = node.get_all_values()
            count = 0
            for v in values:
                if v < value:
                    count += 1
                elif v == value:
                    return count + 1
            return count
        else:
            # For internal nodes, we'd maintain min/max ranges
            # This is a simplified version
            rank = 0
            for child in node.children:
                child_rank = self._rank_recursive(child, value)
                if child_rank > 0:  # Found the value
                    return rank + child_rank
                rank += child.size
            return rank

    def bulk_insert(self, values: List[int]) -> None:
        """Efficiently insert multiple values"""
        if not values:
            return

        # Sort values for better insertion order
        sorted_values = sorted(values)

        # Batch insert for better performance
        batch_size = min(1000, len(sorted_values) // 4 + 1)

        for i in range(0, len(sorted_values), batch_size):
            batch = sorted_values[i:i + batch_size]
            for value in batch:
                self.insert(value)

            # Rebalance periodically during bulk operations
            if i % (batch_size * 4) == 0:
                self._maybe_rebalance()

    def bulk_remove(self, values: List[int]) -> int:
        """Remove multiple values, return count of removed elements"""
        removed_count = 0
        for value in values:
            if self.remove(value):
                removed_count += 1

        self._maybe_rebalance()
        return removed_count

    def median(self) -> Optional[float]:
        """Find median value"""
        size = self.size()
        if size == 0:
            return None

        if size % 2 == 1:
            return float(self.find_kth((size + 1) // 2))
        else:
            left = self.find_kth(size // 2)
            right = self.find_kth(size // 2 + 1)
            return (left + right) / 2.0 if left is not None and right is not None else None

    def quantile(self, q: float) -> Optional[int]:
        """Find q-th quantile (0 <= q <= 1)"""
        if not (0 <= q <= 1):
            raise ValueError("Quantile must be between 0 and 1")

        size = self.size()
        if size == 0:
            return None

        k = max(1, int(q * size + 0.5))
        return self.find_kth(k)

    def percentile(self, p: float) -> Optional[int]:
        """Find p-th percentile (0 <= p <= 100)"""
        return self.quantile(p / 100.0)

    def top_k(self, k: int, reverse: bool = False) -> List[int]:
        """Get top-k elements (largest if reverse=True, smallest if reverse=False)"""
        size = self.size()
        if k <= 0 or size == 0:
            return []

        k = min(k, size)
        result = []

        if reverse:
            # Get k largest elements
            for i in range(k):
                elem = self.find_kth(size - i)
                if elem is not None:
                    result.append(elem)
        else:
            # Get k smallest elements
            for i in range(1, k + 1):
                elem = self.find_kth(i)
                if elem is not None:
                    result.append(elem)

        return result

    def merge(self, other: 'AdvancedCOST') -> 'AdvancedCOST':
        """Merge with another tree"""
        if other.size() == 0:
            return self

        # Simple merge: extract all elements and rebuild
        other_elements = other.get_all_elements()
        self.bulk_insert(other_elements)
        return self

    def split_at_value(self, value: int) -> Tuple['AdvancedCOST', 'AdvancedCOST']:
        """Split tree at given value"""
        all_elements = self.get_all_elements()

        left_elements = [x for x in all_elements if x < value]
        right_elements = [x for x in all_elements if x >= value]

        left_tree = AdvancedCOST(self.config)
        right_tree = AdvancedCOST(self.config)

        if left_elements:
            left_tree.bulk_insert(left_elements)
        if right_elements:
            right_tree.bulk_insert(right_elements)

        return left_tree, right_tree

    def is_balanced(self) -> bool:
        """Check if tree is balanced"""
        if self.root is None:
            return True

        return self._check_balance(self.root)

    def _check_balance(self, node: TreeNode) -> bool:
        """Recursive balance check"""
        if isinstance(node, LeafNode):
            return True

        if isinstance(node, InternalNode):
            if not node.children:
                return True

            # Check if all children have similar sizes
            sizes = [child.size for child in node.children]
            min_size, max_size = min(sizes), max(sizes)

            if max_size > min_size * 3:  # Unbalanced threshold
                return False

            return all(self._check_balance(child) for child in node.children)

        return True

    def rebalance(self) -> None:
        """Force rebalance the entire tree"""
        if self.root is None:
            return

        all_elements = self.get_all_elements()
        self._rebuild_from_elements(all_elements)
        self.stats['rebalances'] += 1

    def _rebuild_from_elements(self, elements: List[int]) -> None:
        """Rebuild tree from sorted elements"""
        self.root = None

        if not elements:
            return

        # Build balanced tree bottom-up
        self.root = self._build_balanced_tree(elements)

    def _build_balanced_tree(self, elements: List[int]) -> TreeNode:
        """Build balanced tree from sorted elements"""
        if len(elements) <= self.config.max_node_size:
            # Create leaf node
            leaf = LeafNode(self.config)
            for elem in elements:
                leaf.insert(elem)
            return leaf

        # Split into chunks for internal node
        chunk_size = min(self.config.max_node_size, len(elements) // 4 + 1)
        chunks = [elements[i:i + chunk_size] for i in range(0, len(elements), chunk_size)]

        internal = InternalNode(self.config)
        for chunk in chunks:
            child = self._build_balanced_tree(chunk)
            internal.children.append(child)
            internal.subtree_sizes.append(child.size)

        internal.size = sum(internal.subtree_sizes)
        internal.height = max(child.height for child in internal.children) + 1
        return internal

    def _maybe_rebalance(self) -> None:
        """Rebalance if necessary"""
        self.rebalance_counter += 1

        if self.rebalance_counter % 1000 == 0:  # Check every 1000 operations
            if not self.is_balanced():
                self.rebalance()

    def optimize_memory(self) -> None:
        """Optimize memory usage by recompressing nodes"""
        if self.root is None:
            return

        self._optimize_memory_recursive(self.root)

    def _optimize_memory_recursive(self, node: TreeNode) -> None:
        """Recursive memory optimization"""
        if isinstance(node, LeafNode):
            node._optimize_compression()
        elif isinstance(node, InternalNode):
            for child in node.children:
                self._optimize_memory_recursive(child)

    def get_detailed_stats(self) -> Dict[str, Any]:
        """Get detailed statistics"""
        stats = self.get_stats()

        if self.root:
            stats.update({
                'leaf_nodes': self._count_leaf_nodes(),
                'internal_nodes': self._count_internal_nodes(),
                'average_leaf_size': self._average_leaf_size(),
                'compression_ratios': self._get_compression_ratios(),
                'memory_by_level': self._memory_by_level(),
                'is_balanced': self.is_balanced()
            })

        return stats

    def _count_leaf_nodes(self) -> int:
        """Count leaf nodes"""
        if self.root is None:
            return 0

        def count_leaves(node: TreeNode) -> int:
            if isinstance(node, LeafNode):
                return 1
            return sum(count_leaves(child) for child in node.children)

        return count_leaves(self.root)

    def _count_internal_nodes(self) -> int:
        """Count internal nodes"""
        total_nodes = self._count_nodes()
        leaf_nodes = self._count_leaf_nodes()
        return total_nodes - leaf_nodes

    def _average_leaf_size(self) -> float:
        """Calculate average leaf node size"""
        leaf_count = self._count_leaf_nodes()
        if leaf_count == 0:
            return 0.0

        total_elements = self.size()
        return total_elements / leaf_count

    def _get_compression_ratios(self) -> Dict[str, float]:
        """Get compression ratios by type"""
        ratios = {}

        def collect_ratios(node: TreeNode):
            if isinstance(node, LeafNode):
                compression_type = node.compression_type.value
                ratio = node.strategy.compression_ratio(node.data)

                if compression_type not in ratios:
                    ratios[compression_type] = []
                ratios[compression_type].append(ratio)
            elif isinstance(node, InternalNode):
                for child in node.children:
                    collect_ratios(child)

        if self.root:
            collect_ratios(self.root)

        # Calculate averages
        return {k: sum(v) / len(v) for k, v in ratios.items()}

    def _memory_by_level(self) -> List[int]:
        """Get memory usage by tree level"""
        if self.root is None:
            return []

        memory_by_level = []
        current_level = [self.root]

        while current_level:
            level_memory = sum(node.memory_usage() for node in current_level)
            memory_by_level.append(level_memory)

            next_level = []
            for node in current_level:
                if isinstance(node, InternalNode):
                    next_level.extend(node.children)

            current_level = next_level

        return memory_by_level

    def validate(self) -> bool:
        """Validate tree integrity"""
        if self.root is None:
            return self.size() == 0

        return self._validate_node(self.root)

    def _validate_node(self, node: TreeNode) -> bool:
        """Validate single node"""
        if isinstance(node, LeafNode):
            # Check if leaf data is consistent
            expected_size = node.strategy.size(node.data)
            return node.size == expected_size

        elif isinstance(node, InternalNode):
            # Check internal node consistency
            if len(node.children) != len(node.subtree_sizes):
                return False

            expected_size = sum(node.subtree_sizes)
            if node.size != expected_size:
                return False

            # Recursively validate children
            for i, child in enumerate(node.children):
                if not self._validate_node(child):
                    return False
                if child.size != node.subtree_sizes[i]:
                    return False

            return True

        return False

    def __iter__(self) -> Iterator[int]:
        """Iterate over all elements in sorted order"""
        for i in range(1, self.size() + 1):
            yield self.find_kth(i)

    def __contains__(self, value: int) -> bool:
        """Check if value exists in tree"""
        rank = self.rank(value)
        if rank > 0:
            kth_element = self.find_kth(rank)
            return kth_element == value
        return False
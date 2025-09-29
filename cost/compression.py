"""
적응형 압축 전략 선택 (논문 Algorithm 1)

논문: "압축 순서 통계 트리: 클러스터된 데이터의 동적 순위 연산을 위한 메모리 효율적 접근법"
"""

from typing import List, Dict, Any
from enum import Enum
import statistics
from .core import CompressionStrategy, Run


class CompressionSelector:
    """
    논문 Algorithm 1: 적응형 압축 선택

    function SELECT_COMPRESSION(data, range):
        density ← |data| / |range|

        if density > 0.9:
            return DENSE_ARRAY      // 직접 배열
        else if density < 0.1:
            return SPARSE_MAP       // 해시 맵
        else if is_sequential(data):
            return RLE_ENCODING     // 런-길이
        else if range < 64:
            return BIT_PACKING     // 비트맵
        else:
            return HYBRID          // 혼합 전략
    """

    @staticmethod
    def select_best_compression(data: List[int]) -> CompressionStrategy:
        """데이터 패턴 분석하여 최적 압축 전략 선택"""
        if not data:
            return CompressionStrategy.RLE

        # 데이터 분석
        unique_values = set(data)
        data_range = max(data) - min(data) + 1 if data else 1
        density = len(unique_values) / data_range if data_range > 0 else 0

        # 논문의 적응형 압축 선택 알고리즘
        if density > 0.9:
            return CompressionStrategy.DENSE_ARRAY
        elif density < 0.1:
            return CompressionStrategy.SPARSE_MAP
        elif CompressionSelector._is_sequential(data):
            return CompressionStrategy.RLE
        elif data_range < 64:
            return CompressionStrategy.BIT_PACKING
        else:
            return CompressionStrategy.HYBRID

    @staticmethod
    def _is_sequential(data: List[int]) -> bool:
        """데이터가 순차적 패턴을 가지는지 확인"""
        if len(data) < 2:
            return True

        sorted_unique = sorted(set(data))

        # 연속성 체크
        sequential_count = 0
        for i in range(1, len(sorted_unique)):
            if sorted_unique[i] - sorted_unique[i-1] == 1:
                sequential_count += 1

        # 80% 이상이 연속이면 순차적으로 판단
        return sequential_count / (len(sorted_unique) - 1) >= 0.8 if len(sorted_unique) > 1 else True

    @staticmethod
    def estimate_compression_ratio(data: List[int], strategy: CompressionStrategy) -> float:
        """압축 전략별 압축률 추정"""
        if not data:
            return 0.0

        if strategy == CompressionStrategy.RLE:
            return CompressionSelector._estimate_rle_ratio(data)
        elif strategy == CompressionStrategy.DENSE_ARRAY:
            return CompressionSelector._estimate_dense_ratio(data)
        elif strategy == CompressionStrategy.SPARSE_MAP:
            return CompressionSelector._estimate_sparse_ratio(data)
        elif strategy == CompressionStrategy.BIT_PACKING:
            return CompressionSelector._estimate_bitpack_ratio(data)
        else:  # HYBRID
            return CompressionSelector._estimate_hybrid_ratio(data)

    @staticmethod
    def _estimate_rle_ratio(data: List[int]) -> float:
        """RLE 압축률 추정"""
        if not data:
            return 0.0

        # 실제 런 개수 계산
        sorted_data = sorted(data)
        runs = 1
        current_value = sorted_data[0]

        for value in sorted_data[1:]:
            if value != current_value and value != current_value + 1:
                runs += 1
            current_value = value

        compression_ratio = (1.0 - runs / len(data)) * 100
        return max(0.0, compression_ratio)

    @staticmethod
    def _estimate_dense_ratio(data: List[int]) -> float:
        """밀집 배열 압축률 추정"""
        # 밀집 배열은 압축이 거의 없음
        return 10.0

    @staticmethod
    def _estimate_sparse_ratio(data: List[int]) -> float:
        """희소 맵 압축률 추정"""
        unique_count = len(set(data))
        return (1.0 - unique_count / len(data)) * 100

    @staticmethod
    def _estimate_bitpack_ratio(data: List[int]) -> float:
        """비트 패킹 압축률 추정"""
        # 작은 범위에서 비트 단위 저장
        data_range = max(data) - min(data) + 1 if data else 1
        if data_range <= 64:
            return 75.0  # 비트 레벨 압축으로 75% 절약
        return 25.0

    @staticmethod
    def _estimate_hybrid_ratio(data: List[int]) -> float:
        """혼합 전략 압축률 추정"""
        # 여러 전략의 평균
        rle_ratio = CompressionSelector._estimate_rle_ratio(data)
        sparse_ratio = CompressionSelector._estimate_sparse_ratio(data)
        return (rle_ratio + sparse_ratio) / 2


class DataPatternAnalyzer:
    """데이터 패턴 분석기"""

    @staticmethod
    def analyze_pattern(data: List[int]) -> Dict[str, Any]:
        """데이터 패턴 종합 분석"""
        if not data:
            return {}

        analysis = {
            'size': len(data),
            'unique_count': len(set(data)),
            'min_value': min(data),
            'max_value': max(data),
            'range': max(data) - min(data) + 1,
            'density': 0.0,
            'is_sequential': False,
            'is_clustered': False,
            'cluster_count': 0,
            'recommended_strategy': CompressionStrategy.RLE
        }

        unique_values = set(data)
        analysis['density'] = len(unique_values) / analysis['range'] if analysis['range'] > 0 else 0
        analysis['is_sequential'] = CompressionSelector._is_sequential(data)

        # 클러스터 분석
        clusters = DataPatternAnalyzer._find_clusters(sorted(unique_values))
        analysis['is_clustered'] = len(clusters) < len(unique_values) * 0.5
        analysis['cluster_count'] = len(clusters)

        # 최적 전략 선택
        analysis['recommended_strategy'] = CompressionSelector.select_best_compression(data)

        return analysis

    @staticmethod
    def _find_clusters(sorted_values: List[int]) -> List[List[int]]:
        """값들을 클러스터로 그룹화"""
        if not sorted_values:
            return []

        clusters = []
        current_cluster = [sorted_values[0]]

        for i in range(1, len(sorted_values)):
            if sorted_values[i] - sorted_values[i-1] <= 5:  # 5 이하 차이면 같은 클러스터
                current_cluster.append(sorted_values[i])
            else:
                clusters.append(current_cluster)
                current_cluster = [sorted_values[i]]

        clusters.append(current_cluster)
        return clusters


def demonstrate_paper_examples():
    """논문의 예제들로 압축 효과 검증"""
    print("=== 논문 예제 압축 효과 검증 ===\n")

    # 논문 예제 1: 순차 데이터
    sequential_data = [1, 2, 3, 4, 5, 100, 101, 102, 1000, 1001, 1002]
    print(f"순차 데이터: {sequential_data}")
    print(f"원소 개수: {len(sequential_data)}")

    strategy = CompressionSelector.select_best_compression(sequential_data)
    ratio = CompressionSelector.estimate_compression_ratio(sequential_data, strategy)
    print(f"선택된 전략: {strategy.value}")
    print(f"예상 압축률: {ratio:.1f}%")
    print(f"논문 예상: 72% (11개 → 3개 런)\n")

    # 클러스터된 데이터
    clustered_data = list(range(100, 110)) + list(range(500, 510)) + list(range(1000, 1020))
    print(f"클러스터된 데이터 크기: {len(clustered_data)}")

    strategy = CompressionSelector.select_best_compression(clustered_data)
    ratio = CompressionSelector.estimate_compression_ratio(clustered_data, strategy)
    print(f"선택된 전략: {strategy.value}")
    print(f"예상 압축률: {ratio:.1f}%")

    # 패턴 분석
    analysis = DataPatternAnalyzer.analyze_pattern(clustered_data)
    print(f"클러스터 개수: {analysis['cluster_count']}")
    print(f"밀도: {analysis['density']:.3f}")
    print(f"순차적: {analysis['is_sequential']}")
    print(f"클러스터됨: {analysis['is_clustered']}")


if __name__ == "__main__":
    demonstrate_paper_examples()
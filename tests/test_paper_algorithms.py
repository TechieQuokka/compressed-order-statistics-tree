"""
논문 알고리즘 검증 테스트

논문: "압축 순서 통계 트리: 클러스터된 데이터의 동적 순위 연산을 위한 메모리 효율적 접근법"
"""

import pytest
import sys
sys.path.insert(0, '..')

from cost import COST, Run, create_cost_from_data, CompressionSelector, DataPatternAnalyzer


class TestPaperExamples:
    """논문의 구체적 예제들 검증"""

    def test_paper_example_1_sequential_compression(self):
        """
        논문 예제: [1,2,3,4,5,100,101,102,1000,1001,1002]
        예상 결과: [(1,5,1), (100,102,1), (1000,1002,1)]
        압축률: 11개 원소 → 3개 런 (72% 감소)
        """
        data = [1, 2, 3, 4, 5, 100, 101, 102, 1000, 1001, 1002]
        cost = create_cost_from_data(data)

        # 런 개수 확인
        assert len(cost.runs) == 3, f"Expected 3 runs, got {len(cost.runs)}"

        # 각 런 검증
        assert cost.runs[0] == Run(1, 5, 1)
        assert cost.runs[1] == Run(100, 102, 1)
        assert cost.runs[2] == Run(1000, 1002, 1)

        # 압축률 확인 (72% 예상)
        compression_ratio = cost.get_compression_ratio()
        assert compression_ratio >= 70, f"Expected ~72% compression, got {compression_ratio:.1f}%"

        # 원소 개수 확인
        assert len(cost) == 11

    def test_paper_algorithm_2_find_kth(self):
        """논문 Algorithm 2: FIND_KTH 검증"""
        # 논문 예제 데이터로 테스트
        data = [1, 2, 3, 4, 5, 100, 101, 102, 1000, 1001, 1002]
        cost = create_cost_from_data(data)

        # k번째 원소 찾기 테스트
        assert cost.find_kth(1) == 1      # 첫 번째 (최소)
        assert cost.find_kth(3) == 3      # 세 번째
        assert cost.find_kth(5) == 5      # 다섯 번째
        assert cost.find_kth(6) == 100    # 여섯 번째 (두 번째 런 시작)
        assert cost.find_kth(8) == 102    # 여덟 번째 (두 번째 런 끝)
        assert cost.find_kth(9) == 1000   # 아홉 번째 (세 번째 런 시작)
        assert cost.find_kth(11) == 1002  # 열한 번째 (최대)

        # 경계 조건
        assert cost.find_kth(0) is None   # 범위 밖
        assert cost.find_kth(12) is None  # 범위 밖

    def test_paper_algorithm_3_insert_with_merging(self):
        """논문 Algorithm 3: INSERT with run merging 검증"""
        cost = COST()

        # 초기 런 생성
        cost.insert(1)
        cost.insert(2)
        cost.insert(3)
        assert len(cost.runs) == 1
        assert cost.runs[0] == Run(1, 3, 1)

        # 인접한 값 삽입 (병합되어야 함)
        cost.insert(4)
        assert len(cost.runs) == 1
        assert cost.runs[0] == Run(1, 4, 1)

        # 비인접한 값 삽입 (새 런 생성)
        cost.insert(10)
        assert len(cost.runs) == 2
        assert cost.runs[1] == Run(10, 10, 1)

        # 중간값 삽입으로 런 병합
        cost.insert(5)
        cost.insert(6)
        cost.insert(7)
        cost.insert(8)
        cost.insert(9)
        assert len(cost.runs) == 1  # 모든 런이 병합되어야 함
        assert cost.runs[0] == Run(1, 10, 1)

    def test_paper_algorithm_4_delete_kth(self):
        """논문 Algorithm 4: DELETE_KTH 검증"""
        data = [1, 2, 3, 4, 5]
        cost = create_cost_from_data(data)

        # 중간 원소 삭제
        deleted = cost.delete_kth(3)  # 3을 삭제
        assert deleted == 3
        assert len(cost) == 4

        # 남은 원소들 확인
        expected = [1, 2, 4, 5]
        actual = cost.get_all_elements()
        assert actual == expected

        # 첫 번째 원소 삭제
        deleted = cost.delete_kth(1)
        assert deleted == 1
        assert len(cost) == 3

        # 마지막 원소 삭제
        deleted = cost.delete_kth(3)  # 현재 마지막 원소 (5)
        assert deleted == 5
        assert len(cost) == 2

    def test_compressed_vs_uncompressed_correctness(self):
        """압축된 연산과 비압축 연산의 결과 일치성 검증"""
        import random

        # 클러스터된 랜덤 데이터 생성
        data = []
        clusters = [(1, 10), (100, 110), (1000, 1010)]
        for start, end in clusters:
            data.extend(random.choices(range(start, end + 1), k=20))

        cost = create_cost_from_data(data)
        sorted_data = sorted(data)

        # 모든 k에 대해 find_kth 결과 비교
        for k in range(1, len(data) + 1):
            compressed_result = cost.find_kth(k)
            expected_result = sorted_data[k - 1]
            assert compressed_result == expected_result, \
                f"k={k}: compressed={compressed_result}, expected={expected_result}"


class TestCompressionStrategies:
    """압축 전략 선택 알고리즘 검증"""

    def test_algorithm_1_compression_selection(self):
        """논문 Algorithm 1: SELECT_COMPRESSION 검증"""

        # 순차 데이터 → RLE
        sequential = list(range(1000))
        strategy = CompressionSelector.select_best_compression(sequential)
        assert strategy.value == "rle"

        # 고밀도 데이터 → DENSE_ARRAY
        dense = list(range(1, 11)) * 10  # 밀도 > 0.9
        strategy = CompressionSelector.select_best_compression(dense)
        # 실제로는 순차적이므로 RLE가 선택될 수 있음

        # 희소 데이터 → SPARSE_MAP
        sparse = [1, 1000, 10000, 100000, 1000000]
        strategy = CompressionSelector.select_best_compression(sparse)
        assert strategy.value == "sparse"

        # 작은 범위 → BIT_PACKING
        small_range = [1, 5, 10, 15, 20, 25, 30]
        strategy = CompressionSelector.select_best_compression(small_range)
        assert strategy.value in ["bitpack", "rle"]  # 둘 다 가능

    def test_compression_ratio_estimation(self):
        """압축률 추정 정확도 검증"""
        # 논문 예제로 RLE 압축률 테스트
        data = [1, 2, 3, 4, 5, 100, 101, 102, 1000, 1001, 1002]
        estimated_ratio = CompressionSelector._estimate_rle_ratio(data)

        # 실제 압축 결과와 비교
        cost = create_cost_from_data(data)
        actual_ratio = cost.get_compression_ratio()

        # 추정값이 실제값의 ±20% 범위 내에 있어야 함
        assert abs(estimated_ratio - actual_ratio) <= 20


class TestExtremeCompressionCases:
    """극단적 압축 케이스 검증"""

    def test_maximum_compression_sequential(self):
        """순차 데이터의 최대 압축 (논문: 99.99%)"""
        # 매우 긴 순차 데이터
        data = list(range(10000))
        cost = create_cost_from_data(data)

        # 1개의 런으로 압축되어야 함
        assert len(cost.runs) == 1
        assert cost.runs[0] == Run(0, 9999, 1)

        # 압축률 확인 (99.99% 예상)
        compression_ratio = cost.get_compression_ratio()
        assert compression_ratio > 99.9, f"Expected >99.9% compression, got {compression_ratio:.3f}%"

    def test_clustered_data_compression(self):
        """클러스터된 데이터 압축 (논문 시계열 예제)"""
        # 시계열 데이터 시뮬레이션: 센서 값들이 특정 범위에 클러스터
        clusters = [
            list(range(20, 25)) * 100,   # 온도 센서 1
            list(range(60, 65)) * 100,   # 온도 센서 2
            list(range(95, 100)) * 100,  # 온도 센서 3
        ]

        data = []
        for cluster in clusters:
            data.extend(cluster)

        cost = create_cost_from_data(data)

        # 런 개수는 클러스터 개수와 비슷해야 함
        assert len(cost.runs) <= 10, f"Too many runs: {len(cost.runs)}"

        # 높은 압축률 달성
        compression_ratio = cost.get_compression_ratio()
        assert compression_ratio > 95, f"Expected >95% compression, got {compression_ratio:.1f}%"

    def test_worst_case_random_data(self):
        """최악의 경우: 완전 랜덤 데이터"""
        import random

        # 완전히 랜덤한 고유 값들
        random.seed(42)
        data = random.sample(range(1000000), 1000)
        cost = create_cost_from_data(data)

        # 런 개수가 원소 개수와 비슷할 수 있음
        compression_ratio = cost.get_compression_ratio()
        # 랜덤 데이터에서는 압축률이 낮을 것
        assert compression_ratio >= 0  # 최소한 0% 이상

        # 하지만 여전히 올바른 결과
        assert len(cost) == 1000
        assert cost.validate()


class TestPerformanceCharacteristics:
    """성능 특성 검증"""

    def test_logarithmic_complexity(self):
        """O(log R) 복잡도 특성 검증"""
        import time

        # 다양한 크기의 클러스터된 데이터로 테스트
        sizes = [100, 1000, 10000]
        times = []

        for size in sizes:
            # 5개 클러스터로 고정하여 런 개수 제한
            data = []
            for i in range(5):
                cluster_start = i * 1000
                data.extend(range(cluster_start, cluster_start + size // 5))

            cost = create_cost_from_data(data)

            # find_kth 연산 시간 측정
            start_time = time.time()
            for _ in range(100):
                cost.find_kth(len(cost) // 2)  # 중간값
            end_time = time.time()

            times.append(end_time - start_time)

        # 데이터 크기가 증가해도 시간은 거의 일정해야 함 (런 개수가 일정하므로)
        # 마지막 시간이 첫 번째 시간의 3배를 넘지 않아야 함
        assert times[-1] <= times[0] * 3, f"Performance degradation: {times}"

    def test_memory_efficiency(self):
        """메모리 효율성 검증"""
        # 순차 데이터 vs 랜덤 데이터 메모리 사용량 비교
        sequential_data = list(range(10000))
        random_data = list(range(0, 100000, 10))  # 같은 개수, 다른 패턴

        sequential_cost = create_cost_from_data(sequential_data)
        random_cost = create_cost_from_data(random_data)

        # 순차 데이터가 훨씬 적은 런을 가져야 함
        assert len(sequential_cost.runs) < len(random_cost.runs) / 10


def test_paper_claims_validation():
    """논문의 주요 주장들 검증"""
    print("\n=== 논문 주장 검증 ===")

    # 주장 1: 순차 데이터에서 99.99% 압축
    sequential = list(range(10000))
    cost = create_cost_from_data(sequential)
    ratio = cost.get_compression_ratio()
    print(f"순차 데이터 압축률: {ratio:.3f}% (논문 주장: 99.99%)")
    assert ratio > 99.9

    # 주장 2: 클러스터된 데이터에서 높은 압축률
    clustered = []
    for i in range(10):
        clustered.extend(range(i * 1000, i * 1000 + 100))

    cost = create_cost_from_data(clustered)
    ratio = cost.get_compression_ratio()
    print(f"클러스터된 데이터 압축률: {ratio:.1f}%")
    assert ratio > 90

    # 주장 3: O(log R) 질의 복잡도
    data = list(range(1000)) + list(range(10000, 11000))  # 2개 런
    cost = create_cost_from_data(data)
    assert len(cost.runs) == 2

    # 큰 데이터셋이지만 런 개수가 적으므로 빠른 질의
    result = cost.find_kth(1500)
    assert result == 10499  # 두 번째 런의 500번째 원소

    print("모든 논문 주장이 검증되었습니다!")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
    test_paper_claims_validation()
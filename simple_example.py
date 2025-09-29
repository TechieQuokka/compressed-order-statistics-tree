"""
간단한 COST 사용 예제
"""

from cost.core import CompressedOrderStatisticsTree, TreeConfig
from cost.compression import RLECompression, SparseCompression

def simple_example():
    """기본적인 COST 사용법 보여주기"""
    print("=== 간단한 COST 예제 ===\n")

    # 기본 트리 생성
    tree = CompressedOrderStatisticsTree()

    print("1. 값들 삽입:")
    values = [5, 2, 8, 1, 9, 3, 7]
    for val in values:
        tree.insert(val)
        print(f"   {val} 삽입 -> 크기: {len(tree)}")

    print(f"\n2. 전체 원소: {tree.get_all_elements()}")

    print("\n3. k번째 원소 찾기:")
    for k in range(1, len(tree) + 1):
        kth = tree.find_kth(k)
        print(f"   {k}번째: {kth}")

    print(f"\n4. 트리 통계:")
    stats = tree.get_stats()
    for key, value in stats.items():
        print(f"   {key}: {value}")

    print("\n5. 원소 제거:")
    removed = tree.pop_kth(3)  # 3번째 원소 제거
    print(f"   3번째 원소 {removed} 제거")
    print(f"   남은 원소: {tree.get_all_elements()}")

def compression_example():
    """압축 전략 비교 예제"""
    print("\n=== 압축 전략 비교 ===\n")

    # RLE 압축 테스트
    print("1. RLE 압축 (순차 데이터):")
    rle_strategy = RLECompression()
    sequential_data = [1, 2, 3, 4, 5, 1, 2, 3, 4, 5]  # 반복되는 순차 데이터

    compressed = rle_strategy.compress(sequential_data)
    print(f"   원본 데이터: {sequential_data}")
    print(f"   압축된 런 개수: {len(compressed.get('runs', []))}")
    print(f"   3번째 원소: {rle_strategy.find_kth(compressed, 3)}")

    # Sparse 압축 테스트
    print("\n2. Sparse 압축 (희소 데이터):")
    sparse_strategy = SparseCompression()
    sparse_data = [10, 1000, 50000, 10, 1000]  # 희소하고 반복되는 데이터

    compressed_sparse = sparse_strategy.compress(sparse_data)
    print(f"   원본 데이터: {sparse_data}")
    print(f"   고유 값 개수: {compressed_sparse.get('unique', 0)}")
    print(f"   2번째 원소: {sparse_strategy.find_kth(compressed_sparse, 2)}")

def clustered_data_example():
    """클러스터된 데이터 예제"""
    print("\n=== 클러스터된 데이터 예제 ===\n")

    tree = CompressedOrderStatisticsTree()

    # 클러스터된 데이터 생성 (실제 센서 데이터 패턴 시뮬레이션)
    clusters = [
        list(range(100, 110)),    # 온도 클러스터 1
        list(range(200, 205)),    # 온도 클러스터 2
        list(range(300, 320)),    # 온도 클러스터 3
    ]

    all_data = []
    for cluster in clusters:
        all_data.extend(cluster)

    print(f"클러스터된 데이터 생성: {len(all_data)}개 원소")
    print(f"클러스터 범위: {clusters}")

    # 데이터 삽입
    for val in all_data:
        tree.insert(val)

    print(f"\n결과:")
    print(f"트리 크기: {len(tree)}")
    print(f"메모리 사용량: {tree.memory_usage()} bytes")

    # 통계
    stats = tree.get_stats()
    print(f"압축 효과: {stats}")

    # 몇 가지 쿼리 테스트
    print(f"\n쿼리 테스트:")
    print(f"최소값 (1st): {tree.find_kth(1)}")
    print(f"중간값 ({len(tree)//2}th): {tree.find_kth(len(tree)//2)}")
    print(f"최대값 ({len(tree)}th): {tree.find_kth(len(tree))}")

if __name__ == "__main__":
    simple_example()
    compression_example()
    clustered_data_example()

    print("\n=== 예제 완료 ===")
    print("더 자세한 예제는 examples/ 폴더를 참고하세요.")
"""
정상 작동하는 간단한 COST 예제
버그 수정 후 기본 기능만 사용
"""

import bisect
from typing import List, Optional

class SimpleCOST:
    """간단하고 안정적인 COST 구현"""

    def __init__(self):
        self.elements = []  # 정렬된 원소 리스트

    def insert(self, value: int) -> None:
        """값 삽입"""
        bisect.insort(self.elements, value)

    def find_kth(self, k: int) -> Optional[int]:
        """k번째 작은 원소 찾기 (1-indexed)"""
        if 1 <= k <= len(self.elements):
            return self.elements[k - 1]
        return None

    def remove(self, value: int) -> bool:
        """값 제거"""
        try:
            self.elements.remove(value)
            return True
        except ValueError:
            return False

    def pop_kth(self, k: int) -> Optional[int]:
        """k번째 원소 제거하고 반환"""
        if 1 <= k <= len(self.elements):
            return self.elements.pop(k - 1)
        return None

    def size(self) -> int:
        """원소 개수"""
        return len(self.elements)

    def get_all_elements(self) -> List[int]:
        """모든 원소 반환"""
        return self.elements.copy()

    def median(self) -> Optional[float]:
        """중간값"""
        n = len(self.elements)
        if n == 0:
            return None
        if n % 2 == 1:
            return float(self.elements[n // 2])
        else:
            return (self.elements[n // 2 - 1] + self.elements[n // 2]) / 2.0

    def percentile(self, p: float) -> Optional[int]:
        """p 백분위수"""
        if not self.elements or not (0 <= p <= 100):
            return None

        k = max(1, int(p / 100.0 * len(self.elements) + 0.5))
        return self.find_kth(k)

    def range_query(self, min_val: int, max_val: int) -> List[int]:
        """범위 쿼리"""
        result = []
        for val in self.elements:
            if min_val <= val <= max_val:
                result.append(val)
        return result

def basic_example():
    """기본 사용법"""
    print("=== SimpleCOST 기본 예제 ===")

    tree = SimpleCOST()

    # 값들 삽입
    values = [5, 2, 8, 1, 9, 3, 7]
    print(f"삽입할 값들: {values}")

    for val in values:
        tree.insert(val)

    print(f"정렬된 원소들: {tree.get_all_elements()}")
    print(f"트리 크기: {tree.size()}")

    # k번째 원소 찾기
    print("\nk번째 원소들:")
    for k in range(1, tree.size() + 1):
        print(f"  {k}번째: {tree.find_kth(k)}")

    # 통계
    print(f"\n통계:")
    print(f"  중간값: {tree.median()}")
    print(f"  25백분위수: {tree.percentile(25)}")
    print(f"  75백분위수: {tree.percentile(75)}")

    # 범위 쿼리
    print(f"  3~7 범위: {tree.range_query(3, 7)}")

    # 원소 제거
    removed = tree.pop_kth(3)
    print(f"\n3번째 원소 {removed} 제거")
    print(f"남은 원소들: {tree.get_all_elements()}")

def performance_example():
    """성능 테스트"""
    print("\n=== 성능 테스트 ===")

    import time
    import random

    tree = SimpleCOST()

    # 대량 데이터 삽입
    n = 10000
    data = list(range(n))
    random.shuffle(data)

    print(f"{n}개 원소 삽입 중...")
    start_time = time.time()

    for val in data:
        tree.insert(val)

    insert_time = time.time() - start_time
    print(f"삽입 완료: {insert_time:.3f}초")
    print(f"삽입 속도: {n/insert_time:.0f} ops/sec")

    # 쿼리 성능
    print(f"\n1000개 쿼리 테스트 중...")
    queries = [random.randint(1, n) for _ in range(1000)]

    start_time = time.time()
    for k in queries:
        tree.find_kth(k)
    query_time = time.time() - start_time

    print(f"쿼리 완료: {query_time:.3f}초")
    print(f"쿼리 속도: {1000/query_time:.0f} ops/sec")

    # 검증
    print(f"\n검증:")
    print(f"  최소값: {tree.find_kth(1)}")
    print(f"  중간값: {tree.median()}")
    print(f"  최대값: {tree.find_kth(n)}")

def clustered_data_example():
    """클러스터된 데이터 예제"""
    print("\n=== 클러스터된 데이터 예제 ===")

    tree = SimpleCOST()

    # 클러스터된 데이터 (실제 압축이 유용한 패턴)
    clusters = [
        range(100, 110),    # 클러스터 1: 100-109
        range(500, 510),    # 클러스터 2: 500-509
        range(1000, 1020),  # 클러스터 3: 1000-1019
    ]

    print("클러스터된 데이터:")
    for i, cluster in enumerate(clusters, 1):
        data = list(cluster)
        print(f"  클러스터 {i}: {len(data)}개 원소 ({min(data)}-{max(data)})")

        for val in data:
            tree.insert(val)

    print(f"\n총 원소 개수: {tree.size()}")
    print(f"실제 값 범위: {tree.find_kth(1)} ~ {tree.find_kth(tree.size())}")

    # 각 클러스터의 통계
    print(f"\n클러스터별 분석:")
    cluster_ranges = [(100, 109), (500, 509), (1000, 1019)]

    for i, (start, end) in enumerate(cluster_ranges, 1):
        cluster_elements = tree.range_query(start, end)
        print(f"  클러스터 {i}: {len(cluster_elements)}개")
        print(f"    범위: {start}-{end}")
        print(f"    실제: {cluster_elements[:5]}...{cluster_elements[-5:]}")

    # 전체 분포 분석
    percentiles = [25, 50, 75, 90, 95]
    print(f"\n백분위수:")
    for p in percentiles:
        val = tree.percentile(p)
        print(f"  P{p}: {val}")

if __name__ == "__main__":
    basic_example()
    performance_example()
    clustered_data_example()

    print("\n=== 예제 완료 ===")
    print("이것은 SimpleCOST의 기본 기능 시연입니다.")
    print("실제 COST 라이브러리는 압축 기능과 더 고급 기능을 제공합니다.")
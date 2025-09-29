"""
압축 순서 통계 트리 (COST) - 논문 알고리즘 정확 구현
Compressed Order Statistics Trees

논문: "압축 순서 통계 트리: 클러스터된 데이터의 동적 순위 연산을 위한 메모리 효율적 접근법"
"""

from typing import List, Optional, Tuple, Dict, Any
import bisect
from dataclasses import dataclass
from enum import Enum


@dataclass
class Run:
    """
    런 (Run) - 논문 정의 1

    Run R = (start, end, count)는 범위 [start, end]의
    각 값에 대해 'count'개의 복사본을 나타낸다.

    예시:
    - Run(1, 5, 1) = [1, 2, 3, 4, 5] (각 값이 1번씩)
    - Run(100, 102, 2) = [100, 100, 101, 101, 102, 102] (각 값이 2번씩)
    """
    start: int
    end: int
    count: int

    def size(self) -> int:
        """런이 나타내는 총 원소 개수"""
        return (self.end - self.start + 1) * self.count

    def contains_value(self, value: int) -> bool:
        """값이 이 런의 범위에 있는지 확인"""
        return self.start <= value <= self.end

    def get_all_values(self) -> List[int]:
        """런이 나타내는 모든 값들을 리스트로 반환 (디버깅용)"""
        result = []
        for val in range(self.start, self.end + 1):
            result.extend([val] * self.count)
        return result

    def can_merge_with(self, other: 'Run') -> bool:
        """다른 런과 병합 가능한지 확인"""
        if self.count != other.count:
            return False
        return (self.end + 1 == other.start) or (other.end + 1 == self.start)

    def merge_with(self, other: 'Run') -> 'Run':
        """다른 런과 병합"""
        if not self.can_merge_with(other):
            raise ValueError("Cannot merge non-adjacent runs")

        new_start = min(self.start, other.start)
        new_end = max(self.end, other.end)
        return Run(new_start, new_end, self.count)


class CompressionStrategy(Enum):
    """압축 전략 종류"""
    RLE = "rle"              # 런-길이 인코딩
    DENSE_ARRAY = "dense"    # 밀집 배열
    SPARSE_MAP = "sparse"    # 희소 맵
    BIT_PACKING = "bitpack"  # 비트 패킹
    HYBRID = "hybrid"        # 혼합 전략


class COST:
    """
    압축 순서 통계 트리 (Compressed Order Statistics Tree)

    논문의 알고리즘 구현:
    - Algorithm 2: FIND_KTH - 압축된 k번째 찾기
    - Algorithm 3: INSERT - 런 병합을 통한 삽입
    - Algorithm 4: DELETE_KTH - 재압축을 통한 k번째 삭제
    """

    def __init__(self, compression_threshold: float = 0.5):
        self.runs: List[Run] = []  # 정렬된 런들의 배열
        self.total_elements = 0     # 총 원소 개수
        self.compression_threshold = compression_threshold
        self.stats = {
            'insertions': 0,
            'deletions': 0,
            'compressions': 0,
            'merges': 0
        }

    def __len__(self) -> int:
        """총 원소 개수 반환"""
        return self.total_elements

    def _maintain_sorted_order(self):
        """런들을 시작값 기준으로 정렬된 상태로 유지"""
        self.runs.sort(key=lambda r: r.start)

    def _recalculate_total(self):
        """총 원소 개수 재계산"""
        self.total_elements = sum(run.size() for run in self.runs)

    def find_kth(self, k: int) -> Optional[int]:
        """
        Algorithm 2: 압축된 k번째 찾기

        논문 알고리즘:
        function FIND_KTH(node, k):
            accumulated ← 0
            for each run in node.runs:
                run_size ← (run.end - run.start + 1) × run.count
                if accumulated + run_size ≥ k:
                    position ← k - accumulated - 1
                    index ← position / run.count
                    return run.start + index
                accumulated ← accumulated + run_size
            return NOT_FOUND
        """
        if k < 1 or k > self.total_elements:
            return None

        accumulated = 0

        for run in self.runs:
            run_size = run.size()

            if accumulated + run_size >= k:
                # k번째 원소가 이 런에 있음
                position = k - accumulated - 1
                index = position // run.count
                return run.start + index

            accumulated += run_size

        return None

    def _find_insertion_point(self, value: int) -> int:
        """값을 삽입할 위치 찾기"""
        left, right = 0, len(self.runs)

        while left < right:
            mid = (left + right) // 2
            if self.runs[mid].start <= value:
                left = mid + 1
            else:
                right = mid

        return left

    def insert(self, value: int):
        """
        Algorithm 3: 압축된 삽입

        논문 알고리즘:
        function INSERT(node, value):
            run_index ← BINARY_SEARCH(node.runs, value)
            if run_index found:
                node.runs[run_index].count++
            else:
                // 병합 기회 확인
                CHECK_MERGE_OPPORTUNITIES(node, value)
        """
        self.stats['insertions'] += 1

        # 기존 런에 값이 포함되는지 확인
        for i, run in enumerate(self.runs):
            if run.contains_value(value):
                # 기존 런에 포함됨 - count 증가
                self.runs[i] = Run(run.start, run.end, run.count + 1)
                self.total_elements += 1
                return

        # 새로운 값 - 병합 기회 확인
        self._insert_new_value(value)
        self.total_elements += 1

    def _insert_new_value(self, value: int):
        """새로운 값을 삽입하고 인접 런들과 병합 시도"""
        # 삽입 위치 찾기
        insertion_point = self._find_insertion_point(value)

        # 새 런 생성
        new_run = Run(value, value, 1)

        # 이전 런과 병합 가능한지 확인
        can_merge_prev = (insertion_point > 0 and
                         self.runs[insertion_point - 1].can_merge_with(new_run))

        # 다음 런과 병합 가능한지 확인
        can_merge_next = (insertion_point < len(self.runs) and
                         new_run.can_merge_with(self.runs[insertion_point]))

        if can_merge_prev and can_merge_next:
            # 양쪽 런과 모두 병합
            prev_run = self.runs[insertion_point - 1]
            next_run = self.runs[insertion_point]

            merged_run = Run(prev_run.start, next_run.end, prev_run.count)
            self.runs = (self.runs[:insertion_point - 1] +
                        [merged_run] +
                        self.runs[insertion_point + 1:])
            self.stats['merges'] += 2

        elif can_merge_prev:
            # 이전 런과 병합
            prev_run = self.runs[insertion_point - 1]
            merged_run = prev_run.merge_with(new_run)
            self.runs[insertion_point - 1] = merged_run
            self.stats['merges'] += 1

        elif can_merge_next:
            # 다음 런과 병합
            next_run = self.runs[insertion_point]
            merged_run = new_run.merge_with(next_run)
            self.runs[insertion_point] = merged_run
            self.stats['merges'] += 1

        else:
            # 병합 불가 - 새 런 삽입
            self.runs.insert(insertion_point, new_run)

    def delete_kth(self, k: int) -> Optional[int]:
        """
        Algorithm 4: 재압축을 통한 k번째 삭제

        function DELETE_KTH(node, k):
            value ← FIND_KTH(node, k)
            run_index ← BINARY_SEARCH(node.runs, value)
            node.runs[run_index].count--
            if node.runs[run_index].count = 0:
                REMOVE_RUN(node, run_index)
            return value
        """
        if k < 1 or k > self.total_elements:
            return None

        value = self.find_kth(k)
        if value is None:
            return None

        self.stats['deletions'] += 1

        # 정확한 k번째 원소를 찾아서 삭제
        accumulated = 0
        for i, run in enumerate(self.runs):
            run_size = run.size()

            if accumulated + run_size >= k:
                # k번째 원소가 이 런에 있음
                if run.count > 1:
                    # count 감소
                    self.runs[i] = Run(run.start, run.end, run.count - 1)
                else:
                    # count가 1이면 전체 런에서 특정 값만 제거해야 함
                    position = k - accumulated - 1
                    index = position // run.count
                    value_to_remove = run.start + index

                    # 런을 분할해야 할 수 있음
                    self._remove_value_from_run(i, value_to_remove)

                self.total_elements -= 1
                return value

            accumulated += run_size

        return None

    def _remove_value_from_run(self, run_index: int, value: int):
        """런에서 특정 값을 제거하고 필요시 런을 분할"""
        run = self.runs[run_index]

        if run.start == run.end:
            # 단일 값 런 - 완전 제거
            self.runs.pop(run_index)
        elif value == run.start:
            # 첫 번째 값 제거
            self.runs[run_index] = Run(run.start + 1, run.end, run.count)
        elif value == run.end:
            # 마지막 값 제거
            self.runs[run_index] = Run(run.start, run.end - 1, run.count)
        else:
            # 중간 값 제거 - 런을 두 개로 분할
            left_run = Run(run.start, value - 1, run.count)
            right_run = Run(value + 1, run.end, run.count)

            self.runs = (self.runs[:run_index] +
                        [left_run, right_run] +
                        self.runs[run_index + 1:])

    def get_all_elements(self) -> List[int]:
        """모든 원소를 정렬된 리스트로 반환 (디버깅/검증용)"""
        result = []
        for run in self.runs:
            result.extend(run.get_all_values())
        return result

    def get_compression_ratio(self) -> float:
        """압축률 계산 (원본 대비 런 개수)"""
        if self.total_elements == 0:
            return 0.0
        return (1.0 - len(self.runs) / self.total_elements) * 100

    def get_stats(self) -> Dict[str, Any]:
        """통계 정보 반환"""
        return {
            **self.stats,
            'total_elements': self.total_elements,
            'num_runs': len(self.runs),
            'compression_ratio': self.get_compression_ratio(),
            'avg_run_size': self.total_elements / len(self.runs) if self.runs else 0
        }

    def validate(self) -> bool:
        """트리 구조 검증"""
        # 런들이 정렬되어 있는지 확인
        for i in range(1, len(self.runs)):
            if self.runs[i - 1].start >= self.runs[i].start:
                return False

        # 총 원소 개수가 맞는지 확인
        calculated_total = sum(run.size() for run in self.runs)
        if calculated_total != self.total_elements:
            return False

        return True

    def __repr__(self) -> str:
        return f"COST(runs={len(self.runs)}, elements={self.total_elements}, compression={self.get_compression_ratio():.1f}%)"


def create_cost_from_data(data: List[int]) -> COST:
    """
    데이터 리스트로부터 COST 생성
    논문의 적응형 압축 전략을 사용하여 최적 압축 달성
    """
    cost = COST()

    if not data:
        return cost

    # 값별 개수 세기
    from collections import Counter
    value_counts = Counter(data)

    # 정렬된 고유 값들
    sorted_values = sorted(value_counts.keys())

    # 연속된 값들을 런으로 그룹화
    i = 0
    while i < len(sorted_values):
        current_start = sorted_values[i]
        current_end = current_start
        current_count = value_counts[current_start]

        # 같은 count를 가진 연속된 값들 찾기
        j = i + 1
        while (j < len(sorted_values) and
               sorted_values[j] == current_end + 1 and
               value_counts[sorted_values[j]] == current_count):
            current_end = sorted_values[j]
            j += 1

        # 런 생성
        cost.runs.append(Run(current_start, current_end, current_count))
        i = j

    cost._recalculate_total()
    return cost
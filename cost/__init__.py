"""
압축 순서 통계 트리 (COST) 라이브러리

논문: "압축 순서 통계 트리: 클러스터된 데이터의 동적 순위 연산을 위한 메모리 효율적 접간법"

주요 기능:
- 런-길이 인코딩으로 극적인 메모리 절약
- 압축된 데이터에서 직접 연산 수행
- 적응형 압축 전략 자동 선택
- O(log R) 복잡도 (R은 런 개수)
"""

from .core import COST, Run, CompressionStrategy, create_cost_from_data
from .compression import CompressionSelector, DataPatternAnalyzer

__version__ = "1.0.0"
__author__ = "COST Research Team"

__all__ = [
    'COST',
    'Run',
    'CompressionStrategy',
    'create_cost_from_data',
    'CompressionSelector',
    'DataPatternAnalyzer'
]
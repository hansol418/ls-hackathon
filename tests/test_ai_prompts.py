"""지시문에 꼭 있어야 하는 규칙(사라지면 채점에서 틀린 사례가 다시 생긴다). 실제 효과는 개발용 세트 채점으로 잰다."""

from engine.adapters.ai_prompts import MATCH_SYSTEM, PROMPT_VERSION


def test_match_prompt_pairs_a_test_row_that_cites_the_requirement_section():
    """C-DEV-03 3.6.1: 시험 행 DV-D13이 'SRS-D-31 Issue 2 3.6.1'을 적었는데 확신도 0.4로 짝이 안 됐다(2026-11-26)."""
    assert "절 번호" in MATCH_SYSTEM and "여러 요구" in MATCH_SYSTEM
    assert PROMPT_VERSION == "0.7.0"

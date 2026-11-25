"""신뢰구간: Wilson 95 % 구간과 검토 건 단위 부트스트랩 구간."""

import math
import random

Z_95 = 1.959963984540054
N_BOOTSTRAP = 2000
BOOTSTRAP_SEED = 20261125


def wilson_ci(successes, total, z=Z_95):
    """비율 successes/total의 Wilson 점수 구간 (하한, 상한). total이 0이면 None.

    표본이 작거나 비율이 0·1에 가까워도 구간이 [0, 1]을 벗어나지 않아 정답셋 규모(수십 건)에 맞다.
    """
    if total <= 0:
        return None
    if successes < 0 or successes > total:
        raise ValueError(f"successes={successes}는 0 이상 total={total} 이하여야 합니다")
    p_hat = successes / total
    z_sq = z * z
    denominator = 1 + z_sq / total
    center = (p_hat + z_sq / (2 * total)) / denominator
    half_width = z * math.sqrt(p_hat * (1 - p_hat) / total + z_sq / (4 * total * total)) / denominator
    # 0건·전부일 때 끝값은 수학적으로 정확히 0·1이다. 부동소수 오차로 0.9999…가 되지 않게 고정한다.
    low = 0.0 if successes == 0 else max(0.0, center - half_width)
    high = 1.0 if successes == total else min(1.0, center + half_width)
    return (low, high)


def ratio_of_sums(items):
    """(분자, 분모) 쌍 목록의 Σ분자 / Σ분모. 분모 합이 0이면 None."""
    numerator = sum(item[0] for item in items)
    denominator = sum(item[1] for item in items)
    if denominator == 0:
        return None
    return numerator / denominator


def bootstrap_ci(groups, statistic=ratio_of_sums, n_resamples=N_BOOTSTRAP, seed=BOOTSTRAP_SEED, alpha=0.05):
    """검토 건(case) 단위로 다시 뽑는 백분위 부트스트랩 구간.

    groups: {검토 건 ID: [항목, ...]}. 같은 검토 건의 요구끼리는 서로 닮았을 수 있어서
    요구가 아니라 검토 건을 통째로 다시 뽑는다(정답셋-모양 7절).
    검토 건이 2개 미만이면 다시 뽑아도 변화가 없으므로 None을 돌려준다.
    """
    case_ids = sorted(case_id for case_id, items in groups.items() if items)
    if len(case_ids) < 2:
        return None
    rng = random.Random(seed)
    estimates = []
    for _ in range(n_resamples):
        sample = []
        for _ in case_ids:
            sample.extend(groups[rng.choice(case_ids)])
        value = statistic(sample)
        if value is not None:
            estimates.append(value)
    if not estimates:
        return None
    estimates.sort()
    return (_percentile(estimates, alpha / 2), _percentile(estimates, 1 - alpha / 2))


def _percentile(sorted_values, quantile):
    """선형 보간 백분위수."""
    position = quantile * (len(sorted_values) - 1)
    lower = math.floor(position)
    upper = math.ceil(position)
    weight = position - lower
    return sorted_values[lower] * (1 - weight) + sorted_values[upper] * weight


def cohen_kappa(matrix, labels):
    """정사각 혼동행렬 {정답: {엔진: 개수}}의 Cohen's kappa. 정의되지 않으면 None."""
    total = sum(matrix[g][p] for g in labels for p in labels)
    if total == 0:
        return None
    observed = sum(matrix[label][label] for label in labels) / total
    expected = 0.0
    for label in labels:
        gold_share = sum(matrix[label][p] for p in labels) / total
        pred_share = sum(matrix[g][label] for g in labels) / total
        expected += gold_share * pred_share
    if expected >= 1.0:
        return None
    return (observed - expected) / (1 - expected)


def make_metric(key, name, items_by_case, kind="proportion"):
    """(분자, 분모) 항목을 검토 건별로 받아 값·Wilson 구간·부트스트랩 구간을 함께 낸다.

    kind="mean"(예: Jaccard 평균)은 0/1 시행이 아니므로 Wilson 구간을 내지 않는다.
    """
    flat = [item for items in items_by_case.values() for item in items]
    numerator = sum(item[0] for item in flat)
    denominator = sum(item[1] for item in flat)
    value = ratio_of_sums(flat)
    wilson = None
    if kind == "proportion" and denominator:
        wilson = wilson_ci(numerator, denominator)
    return {
        "key": key,
        "name": name,
        "kind": kind,
        "value": value,
        "numerator": numerator,
        "denominator": denominator,
        "wilson_ci": wilson,
        "bootstrap_ci": bootstrap_ci(dict(items_by_case), n_resamples=N_BOOTSTRAP, seed=BOOTSTRAP_SEED),
    }

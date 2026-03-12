from app.analysis.health_scorer import compute_health_score


def test_health_score_stays_high_for_good_metrics():
    score = compute_health_score(
        response_time_ms=150,
        error_rate_percent=0.2,
        cpu_percent=42,
        memory_percent=55,
        consecutive_failures=0,
    )
    assert score > 90


def test_health_score_drops_for_bad_metrics():
    score = compute_health_score(
        response_time_ms=2400,
        error_rate_percent=9.1,
        cpu_percent=96,
        memory_percent=99,
        consecutive_failures=4,
    )
    assert score < 30

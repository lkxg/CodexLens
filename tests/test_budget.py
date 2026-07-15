from codexlens.budget import estimate_token_budget


def test_estimate_token_budget_reports_savings() -> None:
    estimate = estimate_token_budget(["active code"], ["background code" * 20], compression=4)

    assert estimate.text_tokens > 0
    assert estimate.image_tokens > 0
    assert estimate.saved_tokens > 0
    assert 0 < estimate.savings_ratio < 1

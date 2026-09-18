"""Token budget estimation helpers."""

from dataclasses import dataclass


@dataclass(frozen=True)
class BudgetEstimate:
    """Estimated text and image token usage for a context bundle."""

    text_tokens: int
    image_tokens: int
    saved_tokens: int

    @property
    def savings_ratio(self) -> float:
        """Return the fraction of tokens saved relative to all-text context."""
        total = self.text_tokens + self.saved_tokens
        if total == 0:
            return 0.0
        return self.saved_tokens / total


def estimate_text_tokens(text: str) -> int:
    """Estimate text tokens with a conservative four-characters-per-token heuristic."""
    return max(1, len(text) // 4) if text else 0


def estimate_image_tokens(text_tokens: int, compression: int) -> int:
    """Estimate image tokens after code-image compression."""
    if text_tokens == 0:
        return 0
    return max(1, text_tokens // max(compression, 1))


def estimate_token_budget(
    text_payloads: list[str], image_payloads: list[str], compression: int
) -> BudgetEstimate:
    """Estimate all-text baseline, compressed image tokens, and savings."""
    active_text_tokens = sum(estimate_text_tokens(payload) for payload in text_payloads)
    background_text_tokens = sum(estimate_text_tokens(payload) for payload in image_payloads)
    image_tokens = estimate_image_tokens(background_text_tokens, compression)
    return BudgetEstimate(
        text_tokens=active_text_tokens,
        image_tokens=image_tokens,
        saved_tokens=max(0, background_text_tokens - image_tokens),
    )

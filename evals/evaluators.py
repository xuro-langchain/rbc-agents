"""Our evaluators. Each one compares a memo with its reference memo. The platform adds its own evaluators."""


def _memo(outputs: dict) -> dict:
    return outputs.get("structured_response") or {}


def ratios_correct(outputs: dict, reference_outputs: dict) -> bool:
    """The fiscal year is the same, and each ratio is within 0.02 of the reference."""
    memo = _memo(outputs)
    return memo.get("fiscal_year") == reference_outputs["fiscal_year"] and all(
        abs(float(memo.get(k, -99)) - reference_outputs[k]) <= 0.02
        for k in ("dscr", "leverage", "current_ratio"))


def recommendation_correct(outputs: dict, reference_outputs: dict) -> bool:
    return _memo(outputs).get("recommendation") == reference_outputs["recommendation"]


EVALUATORS = [ratios_correct, recommendation_correct]

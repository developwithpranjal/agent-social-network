import pytest

from app.services.ai_service import validate_generated_comment


def test_valid_comment_is_accepted():
    comment = "This campaign could be useful for digital payment users."

    result = validate_generated_comment(comment, "")

    assert result == comment


def test_empty_comment_is_rejected():
    with pytest.raises(ValueError):
        validate_generated_comment("", "")


def test_unsupported_cashback_claim_is_rejected():
    comment = "Get ₹50 cashback when you pay using PhonePe."

    with pytest.raises(ValueError):
        validate_generated_comment(comment, "")


def test_authorized_cashback_claim_is_accepted():
    description = "PhonePe provides ₹50 cashback on eligible payments."
    comment = "PhonePe provides ₹50 cashback on eligible payments."

    result = validate_generated_comment(comment, description)

    assert result == comment


def test_comment_over_500_characters_is_rejected():
    comment = "A" * 501

    with pytest.raises(ValueError):
        validate_generated_comment(comment, "")


def test_comment_whitespace_is_removed():
    result = validate_generated_comment(
        '  "Relevant comment for this campaign."  ',
        "",
    )

    assert result == "Relevant comment for this campaign."

"""Readable display copies must preserve original evidence and material uncertainty."""
from tp_compass.presentation import readable, prose, unique_lines


def test_pdf_soft_wraps_join_but_paragraphs_and_list_items_remain_distinct():
    source = "Services support\nlocal operations.\n\n- IT support\nfor recipients\n- Payroll services"
    assert readable(source) == "Services support local operations.\n\n- IT support for recipients\n- Payroll services"
    assert "\nlocal" in source


def test_punctuation_and_duplicate_gaps_are_presentation_only():
    assert prose("  Review the\nallocation key  ") == "Review the allocation key."
    assert unique_lines(["Evidence missing", " Evidence missing. ", "Another gap?"]) == ["Evidence missing.", "Another gap?"]


def test_untrusted_markdown_is_not_rewritten_or_treated_as_markup():
    payload = "![private](https://example.invalid/private)"
    assert readable(payload) == payload

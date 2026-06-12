import pytest
from app.preprocess import clean_text


def test_lowercase():
    assert clean_text("BREAKING NEWS") == "breaking news"


def test_remove_url():
    result = clean_text("Check https://example.com/news")
    assert "https" not in result
    assert "example" not in result


def test_remove_html():
    result = clean_text("<div>News</div>")
    assert "<div>" not in result
    assert "news" in result


def test_remove_punctuation():
    result = clean_text("Breaking!!! news???")
    assert "!!!" not in result
    assert "???" not in result


def test_remove_stopwords():
    result = clean_text("The news is very important")
    assert "the" not in result.split()
    assert "is" not in result.split()


def test_remove_numbers():
    result = clean_text("News 2024 update 123")
    assert "2024" not in result
    assert "123" not in result


def test_empty_input():
    assert clean_text("") == ""


def test_only_stopwords():
    result = clean_text("the a is and of")
    assert result == ""

import pytest
from app.integrity import generate_hash, verify_integrity


def test_generate_hash_consistent():
    text = "Breaking news today"
    h1 = generate_hash(text)
    h2 = generate_hash(text)
    assert h1 == h2
    assert len(h1) == 64


def test_different_text_different_hash():
    h1 = generate_hash("News A")
    h2 = generate_hash("News B")
    assert h1 != h2


def test_verify_integrity_valid():
    text = "Important news story"
    h = generate_hash(text)
    valid, current = verify_integrity(text, h)
    assert valid is True
    assert current == h


def test_verify_integrity_invalid():
    text = "Original news"
    h = generate_hash(text)
    valid, current = verify_integrity(text + " tampered", h)
    assert valid is False
    assert current != h


def test_empty_text():
    h = generate_hash("")
    assert len(h) == 64

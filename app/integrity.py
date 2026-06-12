import hashlib


def generate_hash(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def verify_integrity(text, stored_hash):
    current = generate_hash(text)
    return current == stored_hash, current

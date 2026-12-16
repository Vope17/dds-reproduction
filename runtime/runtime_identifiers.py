"""Safe local trial names, including original YouTube identifiers with hyphens."""
import re


def valid_identifier(value):
    return bool(re.fullmatch(r'[A-Za-z0-9_-]+', value))

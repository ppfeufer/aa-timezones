"""
Random generators.
"""

# Standard Library
import secrets


def random_id(n: int = 26) -> int:
    """
    Generate a random ID, used as EVE ID for testing purposes.

    :param n: Length of the ID
    :type n: int
    :return: A random ID
    :rtype: int
    """

    return secrets.randbits(n)

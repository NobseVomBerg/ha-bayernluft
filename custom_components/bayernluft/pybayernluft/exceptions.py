"""Exceptions raised by the Bayernluft client."""

from __future__ import annotations


class BayernluftError(Exception):
    """Base class for all errors of this library."""


class BayernluftConnectionError(BayernluftError):
    """The device could not be reached or the connection broke off."""


class BayernluftResponseError(BayernluftError):
    """The device answered with something this library does not understand."""


class BayernluftAuthError(BayernluftError):
    """The device asks for a password, or the given password was rejected."""

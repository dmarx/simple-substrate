"""Experimental configurable record SDK over Simple Substrate.

One implementation for native action invocation, views and portable review.
The legacy Luria adapter is optional; native profiles need no legacy reader.
"""
from .runtime import install, load, discover, invoke, preview, capture, review_amendment, amend
from .transport import snapshot, restore, contribution, revision_contribution, review, apply

__all__=["install","load","discover","invoke","preview","capture",
         "review_amendment","amend","snapshot","restore","contribution","revision_contribution","review","apply"]


from dataclasses import dataclass

from app.rag.models import DocumentMetadata


@dataclass(frozen=True)
class UserContext:
    user_id: str
    region: str
    allowed_products: frozenset[str]
    access_level: str


# Higher levels include permissions granted at lower levels.
ACCESS_LEVELS = {
    "public": 0,
    "internal": 1,
    "confidential": 2,
    "restricted": 3,
}


def is_authorized(
    user: UserContext,
    document: DocumentMetadata,
) -> bool:
    """Return whether the user may access this document."""

    user_level = ACCESS_LEVELS.get(user.access_level)
    document_level = ACCESS_LEVELS.get(document.access_level)

    # Unknown access levels must always be denied.
    if user_level is None or document_level is None:
        return False

    if user_level < document_level:
        return False

    # Product and region must match the user's permissions.
    if document.product not in user.allowed_products:
        return False

    if document.region != user.region and document.region != "GLOBAL":
        return False

    return True

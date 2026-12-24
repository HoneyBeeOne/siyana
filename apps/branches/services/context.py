from dataclasses import dataclass

from apps.branches.models import Branch
from apps.branches.selectors.branches import get_accessible_branch
from apps.organizations.services.context import OrganizationContext


@dataclass(frozen=True)
class BranchContext:
    """
    Validated branch context nested within an authorized organization context.

    This is an in-memory request/use-case value, not a persisted session object.
    """

    organization_context: OrganizationContext
    branch: Branch


def resolve_branch_context(
    *,
    organization_context: OrganizationContext,
    branch_id,
) -> BranchContext:
    """
    Resolve an accessible branch within an already-authorized organization.

    The branch ID is an identifier supplied by an external boundary, not proof
    of access. The selector revalidates current membership, branch scope,
    organization ownership, and active status before returning the branch.
    """
    branch = get_accessible_branch(
        context=organization_context,
        branch_id=branch_id,
    )

    return BranchContext(
        organization_context=organization_context,
        branch=branch,
    )

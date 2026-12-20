"""Closed switch shared by the pure render entry points."""
from ..model.errors import ModelError


def require_branding(value):
    """Only explicit booleans can enable or suppress the package attribution."""
    if type(value) is not bool:
        raise ModelError('render_branding_boolean_required', pointer='/branding')

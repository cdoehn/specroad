"""Resource options on the full native benchmark operations.

These select the existing soft-work policy and its measured consumption. They
are neither hard memory isolation nor a certificate of meeting resource targets.
"""
from .files import require


def profile_binding(operator, profile):
    require(profile in ('standard', 'constrained'), 'unknown_measurement_profile')
    return dict(requested_profile=profile, effective_profile=profile,
        transport='cli_resource_option', verified=True)


def resource_arguments(operator, profile):
    profile_binding(operator, profile)
    return ['--resource-profile', profile]

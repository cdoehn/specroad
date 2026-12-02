"""Declared resource options for the measured native operation contracts.

The full native validation and plan writer currently expose no resource-profile
option. Observe their complete behavior without inventing CLI support; a profile
acceptance remains unverified. A requested constrained run is never substituted.
"""
from .files import require


def profile_binding(operator, profile):
    require(profile in ('standard', 'constrained'), 'unknown_measurement_profile')
    unprofiled = operator[0] == 'validate' or operator[:2] == ['plan', 'update']
    return dict(requested_profile=profile, effective_profile=None if unprofiled else profile,
        transport='native_full_operation' if unprofiled else 'cli_resource_option',
        verified=not unprofiled)


def resource_arguments(operator, profile):
    binding = profile_binding(operator, profile)
    if binding['verified']:
        return ['--resource-profile', profile]
    require(profile == 'standard', 'resource_profile_not_supported')
    return []

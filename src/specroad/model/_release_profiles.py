"""Passive Release profile rules shared by CLI discovery and native evaluation."""

PROFILE_NAMES = ('solo', 'ai-assisted', 'regulated')
VERSION = '1.0.0'


def rules():
    return {
        'solo': dict(version=VERSION, required='self_review', exception_allowed=True),
        'ai-assisted': dict(version=VERSION, required='ai_review', exception_allowed=True),
        'regulated': dict(version=VERSION, required='independent_review', exception_allowed=False),
    }

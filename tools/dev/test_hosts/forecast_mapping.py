"""Bounded grouped forecasts with the established flat lookup interface."""
from collections.abc import Mapping
import math


def validate_groups(groups, identities, hosts):
    if type(groups) is not dict:
        raise ValueError('Invalid grouped runtime forecasts')
    for identity, values in groups.items():
        if identity not in identities or type(values) is not dict or not values:
            raise ValueError('Unbound grouped runtime forecast')
        for host, duration in values.items():
            if (host not in hosts or type(duration) not in (int, float)
                    or not math.isfinite(duration) or not 0 <= duration <= 259200):
                raise ValueError('Invalid grouped runtime forecast')


class Forecasts(Mapping):
    """Retain each identity once; construct only the requested flat key.

    No recursive decoding, external references or expanded dictionary. The
    profile reader bounds the complete retained JSON before constructing this
    view. Values and the public mapping interface are unchanged.
    """

    def __init__(self, groups, identities, hosts):
        validate_groups(groups, identities, hosts)
        self._groups = {identity: dict(values) for identity, values in groups.items()}
        self._count = sum(len(values) for values in groups.values())

    def validate(self, identities, hosts):
        validate_groups(self._groups, identities, hosts)

    def grouped(self):
        return {identity: dict(values) for identity, values in self._groups.items()}

    def __len__(self):
        return self._count

    def __getitem__(self, key):
        if not isinstance(key, str):
            raise KeyError(key)
        identity, separator, host = key.rpartition('\n')
        if not separator:
            raise KeyError(key)
        return self._groups[identity][host]

    def __iter__(self):
        for identity, values in self._groups.items():
            for host in values:
                yield identity + '\n' + host

    def items(self):
        for identity, values in self._groups.items():
            for host, duration in values.items():
                yield identity + '\n' + host, duration

    def __eq__(self, other):
        if not isinstance(other, Mapping):
            return NotImplemented
        return len(self) == len(other) and all(key in other and other[key] == value
                                              for key, value in self.items())

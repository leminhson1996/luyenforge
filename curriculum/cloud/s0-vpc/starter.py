"""S0 · Network design you won't regret.

Standard library only. Press ▶ Run tests to grade your work.
"""
from ipaddress import ip_address, ip_network
from itertools import combinations


def usable(cidr):
    """Usable addresses in an AWS subnet: the total minus the 5 AWS reserves."""
    raise NotImplementedError


def find_overlaps(vpcs):
    """Pairs of names whose ranges overlap.

    vpcs: {"name": "cidr"}. Return a list of (name1, name2) tuples with
    name1 < name2, sorted.
    """
    raise NotImplementedError


def plan_subnets(vpc, tiers, zones, prefix):
    """Allocate one subnet of size /prefix per tier per zone, lowest addresses first.

    Go tier by tier, and zone by zone inside each tier.
    Return {(tier, zone): "cidr"}. Raise ValueError if the VPC is too small.
    """
    raise NotImplementedError


def next_hop(routes, ip):
    """Target of the most specific route that contains ip, or None.

    routes: {"cidr": "target"}
    """
    raise NotImplementedError

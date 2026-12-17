import pytest

from solution import find_overlaps, next_hop, plan_subnets, usable


def test_usable():
    assert usable("10.0.0.0/24") == 251
    assert usable("10.0.0.0/28") == 11


def test_find_overlaps():
    vpcs = {"prod": "10.0.0.0/16", "dev": "10.1.0.0/16", "legacy": "10.0.128.0/20", "office": "192.168.0.0/16"}
    assert list(find_overlaps(vpcs)) == [("legacy", "prod")]
    assert list(find_overlaps({"b": "10.0.0.0/16", "a": "10.0.0.0/16", "c": "10.0.0.0/8"})) == [("a", "b"), ("a", "c"), ("b", "c")]


def test_plan_subnets_order():
    plan = plan_subnets("10.0.0.0/16", ["public", "app"], ["a", "b", "c"], 20)
    assert plan == {
        ("public", "a"): "10.0.0.0/20", ("public", "b"): "10.0.16.0/20", ("public", "c"): "10.0.32.0/20",
        ("app", "a"): "10.0.48.0/20", ("app", "b"): "10.0.64.0/20", ("app", "c"): "10.0.80.0/20",
    }


def test_plan_subnets_limits():
    assert len(plan_subnets("10.0.0.0/24", ["app", "data"], ["a", "b"], 26)) == 4, "an exact fit is fine"
    with pytest.raises(ValueError):
        plan_subnets("10.0.0.0/24", ["public", "app", "data"], ["a", "b"], 26)


def test_next_hop_longest_prefix():
    routes = {"0.0.0.0/0": "nat", "10.0.0.0/8": "tgw", "10.1.0.0/16": "local"}
    assert next_hop(routes, "10.1.2.3") == "local", "the most specific route wins"
    assert next_hop(routes, "10.9.9.9") == "tgw"
    assert next_hop(routes, "8.8.8.8") == "nat"
    assert next_hop({"10.0.0.0/16": "local"}, "8.8.8.8") is None

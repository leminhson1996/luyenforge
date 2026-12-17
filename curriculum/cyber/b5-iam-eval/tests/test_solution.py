from solution import (
    PRIVESC_PATHS,
    action_matches,
    find_privesc_paths,
    is_allowed,
    resource_matches,
)


def policy(*statements):
    return {"Version": "2012-10-17", "Statement": list(statements)}


def allow(action, resource="*"):
    return {"Effect": "Allow", "Action": action, "Resource": resource}


def deny(action, resource="*"):
    return {"Effect": "Deny", "Action": action, "Resource": resource}


OBJ = "arn:aws:s3:::data/report.csv"


# ---------- matching ----------

def test_action_wildcards():
    assert action_matches("s3:Get*", "s3:GetObject")
    assert not action_matches("s3:Get*", "s3:PutObject")
    assert action_matches("iam:*", "iam:PassRole")
    assert action_matches("*", "ec2:RunInstances")
    assert action_matches("s3:Get?bject", "s3:GetObject")
    assert not action_matches("s3:Get?bject", "s3:GetOObject")


def test_action_is_case_insensitive():
    assert action_matches("S3:getobject", "s3:GetObject")
    assert action_matches("IAM:pass*", "iam:PassRole")


def test_action_requires_full_match():
    assert not action_matches("s3:Get", "s3:GetObject")
    assert not action_matches("3:GetObject", "s3:GetObject")


def test_regex_characters_are_literal():
    assert not action_matches("s3:Get.bject", "s3:GetObject"), "'.' must only match a literal dot"
    assert not resource_matches("arn:aws:s3:::data/a+", "arn:aws:s3:::data/aaa")


def test_resource_is_case_sensitive():
    assert resource_matches("arn:aws:s3:::data/*", OBJ)
    assert not resource_matches("arn:aws:s3:::Data/*", OBJ)


def test_bucket_arn_is_not_an_object_arn():
    assert not resource_matches("arn:aws:s3:::data/*", "arn:aws:s3:::data")
    assert resource_matches("arn:aws:s3:::data*", "arn:aws:s3:::data")


def test_brackets_are_literal():
    arn = "arn:aws:s3:::data/[draft].txt"
    assert resource_matches(arn, arn), "[...] is not a character class in IAM"
    assert not resource_matches(arn, "arn:aws:s3:::data/d.txt")


# ---------- is_allowed ----------

def test_default_is_implicit_deny():
    assert is_allowed([], "s3:GetObject", OBJ) == "ImplicitDeny"
    assert is_allowed([policy(allow("s3:PutObject"))], "s3:GetObject", OBJ) == "ImplicitDeny"


def test_simple_allow():
    assert is_allowed([policy(allow("s3:GetObject", "arn:aws:s3:::data/*"))], "s3:GetObject", OBJ) == "Allow"


def test_action_and_resource_must_both_match():
    p = [policy(allow("s3:GetObject", "arn:aws:s3:::other/*"))]
    assert is_allowed(p, "s3:GetObject", OBJ) == "ImplicitDeny"


def test_explicit_deny_wins_in_any_order():
    a = policy(allow("s3:*"))
    d = policy(deny("s3:GetObject", "arn:aws:s3:::data/*"))
    assert is_allowed([a, d], "s3:GetObject", OBJ) == "ExplicitDeny"
    assert is_allowed([d, a], "s3:GetObject", OBJ) == "ExplicitDeny"
    assert is_allowed([policy(deny("s3:GetObject"), allow("*"))], "s3:GetObject", OBJ) == "ExplicitDeny"
    # the deny is scoped: other objects are still allowed
    assert is_allowed([a, d], "s3:GetObject", "arn:aws:s3:::public/x") == "Allow"


def test_deny_without_any_allow_is_still_explicit():
    assert is_allowed([policy(deny("s3:*"))], "s3:GetObject", OBJ) == "ExplicitDeny"


def test_flexible_shapes():
    single_statement = {"Version": "2012-10-17", "Statement": allow("s3:GetObject", OBJ)}
    assert is_allowed([single_statement], "s3:GetObject", OBJ) == "Allow"
    lists = policy(allow(["ec2:Describe*", "s3:Get*"], ["arn:aws:s3:::logs/*", "arn:aws:s3:::data/*"]))
    assert is_allowed([lists], "s3:GetObject", OBJ) == "Allow"
    assert is_allowed([lists], "s3:GetObject", "arn:aws:s3:::secret/x") == "ImplicitDeny"


# ---------- find_privesc_paths ----------

def test_admin_has_every_path():
    assert find_privesc_paths([policy(allow("*"))]) == set(PRIVESC_PATHS)


def test_no_permissions_no_paths():
    assert find_privesc_paths([]) == set()
    assert find_privesc_paths([policy(allow(["s3:Get*", "ec2:Describe*"]))]) == set()


def test_single_permission_path():
    assert find_privesc_paths([policy(allow("iam:CreatePolicyVersion"))]) == {"CreatePolicyVersion"}


def test_combination_paths_need_every_permission():
    partial = [policy(allow(["iam:PassRole", "lambda:CreateFunction"]))]
    assert find_privesc_paths(partial) == set()
    full = [policy(allow("iam:PassRole")), policy(allow("lambda:*"))]
    assert find_privesc_paths(full) == {"PassRole+Lambda"}


def test_explicit_deny_closes_paths():
    p = [policy(allow("iam:*")), policy(deny("iam:PassRole"))]
    assert find_privesc_paths(p) == {
        "CreatePolicyVersion",
        "SetDefaultPolicyVersion",
        "AttachUserPolicy",
        "PutUserPolicy",
        "AddUserToGroup",
        "CreateAccessKey",
        "UpdateLoginProfile",
    }


def test_resource_scoping_is_respected():
    scoped_to_target = [policy(allow("iam:CreateAccessKey", "arn:aws:iam::111122223333:user/target"))]
    assert find_privesc_paths(scoped_to_target) == {"CreateAccessKey"}
    scoped_elsewhere = [policy(allow("iam:CreateAccessKey", "arn:aws:iam::111122223333:user/ci-*"))]
    assert find_privesc_paths(scoped_elsewhere) == set()

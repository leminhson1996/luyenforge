"""B5 · Think like the IAM policy engine.

Build a small AWS IAM policy evaluator and a privilege-escalation scanner.
Standard library only. Ignore Condition / NotAction / NotResource.
"""
from __future__ import annotations

_ACCOUNT = "111122223333"
_USER = f"arn:aws:iam::{_ACCOUNT}:user/target"
_GROUP = f"arn:aws:iam::{_ACCOUNT}:group/target"
_ROLE = f"arn:aws:iam::{_ACCOUNT}:role/target"
_POLICY = f"arn:aws:iam::{_ACCOUNT}:policy/target"
_FUNCTION = f"arn:aws:lambda:us-east-1:{_ACCOUNT}:function:target"
_INSTANCE = f"arn:aws:ec2:us-east-1:{_ACCOUNT}:instance/*"

# path name -> every (action, probe_resource) that must be allowed for the path to work
PRIVESC_PATHS: dict[str, list[tuple[str, str]]] = {
    "CreatePolicyVersion": [("iam:CreatePolicyVersion", _POLICY)],
    "SetDefaultPolicyVersion": [("iam:SetDefaultPolicyVersion", _POLICY)],
    "AttachUserPolicy": [("iam:AttachUserPolicy", _USER)],
    "PutUserPolicy": [("iam:PutUserPolicy", _USER)],
    "AddUserToGroup": [("iam:AddUserToGroup", _GROUP)],
    "CreateAccessKey": [("iam:CreateAccessKey", _USER)],
    "UpdateLoginProfile": [("iam:UpdateLoginProfile", _USER)],
    "PassRole+Lambda": [
        ("iam:PassRole", _ROLE),
        ("lambda:CreateFunction", _FUNCTION),
        ("lambda:InvokeFunction", _FUNCTION),
    ],
    "PassRole+EC2": [("iam:PassRole", _ROLE), ("ec2:RunInstances", _INSTANCE)],
    "UpdateAssumeRolePolicy": [("iam:UpdateAssumeRolePolicy", _ROLE), ("sts:AssumeRole", _ROLE)],
}


def action_matches(pattern: str, action: str) -> bool:
    """True if an IAM action pattern (may contain * and ?) matches the action.

    Case-insensitive. The whole string must match.
    """
    raise NotImplementedError


def resource_matches(pattern: str, resource: str) -> bool:
    """True if a resource pattern (may contain * and ?) matches the ARN.

    Case-sensitive. The whole string must match. Only * and ? are special.
    """
    raise NotImplementedError


def is_allowed(policies: list[dict], action: str, resource: str) -> str:
    """Evaluate identity policies for one request.

    Returns "ExplicitDeny" if any matching statement has Effect Deny,
    otherwise "Allow" if any matching statement has Effect Allow,
    otherwise "ImplicitDeny".

    Each policy is a dict like {"Version": ..., "Statement": [...]}.
    Statement may be a dict or a list. Action and Resource may be a str or a list.
    """
    raise NotImplementedError


def find_privesc_paths(policies: list[dict]) -> set[str]:
    """Names of the PRIVESC_PATHS entries where every (action, probe) is "Allow"."""
    raise NotImplementedError

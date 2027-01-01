import os
import secrets
import time
from typing import Literal

import jwt
from fastapi import Header, HTTPException
from pydantic import BaseModel


class Login(BaseModel):
    role: Literal["buyer", "manager"]
    password: str


def login(data: Login):
    password = os.getenv(data.role.upper() + "_PASSWORD") or os.getenv(
        "DEMO_PASSWORD", "procure-demo"
    )
    if not password or not secrets.compare_digest(data.password.encode(), password.encode()):
        raise HTTPException(401, "Incorrect password")
    return {
        "token": jwt.encode(
            {"sub": data.role, "exp": int(time.time()) + 28800},
            os.environ["JWT_SECRET"],
            algorithm="HS256",
        ),
        "role": data.role,
    }


def actor(authorization: str = Header(default="")):
    try:
        return jwt.decode(
            authorization.removeprefix("Bearer "),
            os.environ["JWT_SECRET"],
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )["sub"]
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Sign in again")

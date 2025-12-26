# -*- coding: utf-8 -*-
import os.path

import requests

from api.config import GlobalConst as gc


def save_cookies(session: requests.Session):
    buffer=""
    with open(gc.COOKIES_PATH, "w") as f:
        for k, v in session.cookies.items():
            buffer += f"{k}={v};"
        buffer = buffer.removesuffix(";")
        f.write(buffer)


def use_cookies() -> dict:
    if not os.path.exists(gc.COOKIES_PATH):
        return {}

    cookies={}
    with open(gc.COOKIES_PATH, "r") as f:
        buffer = f.read().strip()
        for item in buffer.split(";"):
            if '=' in item:
                k, v = item.strip().split("=", 1)
                cookies[k] = v

    return cookies


def load_cookies_to_session(session: requests.Session, cookies_dict: dict):
    """Load cookies from dict to requests session"""
    for k, v in cookies_dict.items():
        session.cookies.set(k, v)

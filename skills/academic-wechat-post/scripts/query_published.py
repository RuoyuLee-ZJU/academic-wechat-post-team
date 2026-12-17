#!/usr/bin/env python3
"""Read published WeChat article titles and links using the official API."""

import argparse
import base64
import binascii
import getpass
import json
import re
import subprocess
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


KEYCHAIN_ITEM = [
    "-s", "academic-wechat-post.published-query",
    "-a", "wechat-official-account",
]
API_ROOT = "https://api.weixin.qq.com"


def keychain_value():
    result = subprocess.run(
        ["/usr/bin/security", "find-generic-password", *KEYCHAIN_ITEM, "-w"],
        capture_output=True, text=True,
    )
    if result.returncode:
        raise ValueError("无法读取钥匙串凭据。请用 --configure 配置，或解锁登录钥匙串。")
    return result.stdout.strip()


def prompt_credential(label, hidden=False, gui=False):
    if sys.stdin.isatty() and not gui:
        return (getpass.getpass(label + "：") if hidden else input(label + "：")).strip()
    hidden_answer = " with hidden answer" if hidden else ""
    script = (
        f'set reply to display dialog "{label}" default answer ""{hidden_answer} '
        'buttons {"取消", "继续"} default button "继续" cancel button "取消" '
        'with title "公众号只读查询配置" giving up after 180\n'
        'if gave up of reply then error number -128\n'
        'return text returned of reply'
    )
    result = subprocess.run(
        ["/usr/bin/osascript", "-e", script], capture_output=True, text=True,
    )
    if result.returncode:
        raise ValueError("未收到本机凭据输入，配置已结束。")
    return result.stdout.strip()


def configure(gui=False):
    appid = prompt_credential("输入要查询的公众号 AppID", gui=gui)
    if not re.fullmatch(r"wx[0-9a-fA-F]{16}", appid):
        raise ValueError("AppID 格式不正确。请使用公众号开发配置中的 AppID。")
    secret = prompt_credential("输入该公众号现有的 AppSecret", hidden=True, gui=gui)
    if not re.fullmatch(r"[0-9a-fA-F]{32}", secret):
        raise ValueError("AppSecret 格式不正确。请使用现有的 32 位开发密钥。")
    value = base64.b64encode(json.dumps([appid, secret]).encode()).decode("ascii")
    # Send the credential via standard input so it stays out of the process arguments.
    command = " ".join(["add-generic-password", *KEYCHAIN_ITEM, "-U", "-w", value])
    subprocess.run(
        ["/usr/bin/security", "-i"], input=command + "\n", text=True, capture_output=True,
    )
    if keychain_value() != value:
        raise ValueError("未能保存公众号凭据，请检查登录钥匙串是否已解锁。")


def read_credentials():
    try:
        appid, secret = json.loads(base64.b64decode(keychain_value(), validate=True))
    except (binascii.Error, json.JSONDecodeError, UnicodeError) as error:
        raise ValueError("钥匙串凭据格式不正确，请重新运行 --configure。") from error
    return appid, secret


def post(path, body):
    request = Request(
        API_ROOT + path,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=20) as response:
            result = json.load(response)
    except HTTPError as error:
        raise ValueError(f"微信 API 请求失败，HTTP {error.code}。") from error
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        raise ValueError("微信 API 请求失败，请检查网络连接后重试。") from error
    if code := result.get("errcode"):
        hint = {
            40125: "请核对 AppID 和 AppSecret 是否对应。",
            40164: "请在公众号后台核对调用端公网出口 IP 的白名单。",
            48001: "当前公众号没有此接口的调用权限，请在后台核对发布能力。",
        }.get(code, "请在微信开发者文档中核对该错误码。")
        raise ValueError(f"微信返回 {code}。{hint}")
    return result


def query_published(offset, count):
    appid, secret = read_credentials()
    credentials = post("/cgi-bin/stable_token", {
        "grant_type": "client_credential",
        "appid": appid,
        "secret": secret,
        "force_refresh": False,
    })
    token_query = urlencode({"access_token": credentials["access_token"]})
    result = post("/cgi-bin/freepublish/batchget?" + token_query, {
        "offset": offset, "count": count, "no_content": 0,
    })
    articles = [
        {"title": article["title"], "url": article["url"]}
        for item in result.get("item", [])
        for article in item.get("content", {}).get("news_item", [])
        if article.get("title") and article.get("url") and not article.get("is_deleted")
    ]
    return {
        "offset": offset,
        "item_count": result.get("item_count", 0),
        "total_count": result.get("total_count", 0),
        "articles": articles,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--configure", action="store_true", help="在本机输入并将凭据存入 macOS 钥匙串，随后试查")
    parser.add_argument("--gui", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--offset", type=int, default=0, help="查询起点，第一页为 0")
    parser.add_argument("--count", type=int, default=20, help="每页记录数，取值 1–20")
    args = parser.parse_args()
    if args.offset < 0 or not 1 <= args.count <= 20:
        parser.error("--offset 必须非负，--count 必须在 1–20 之间。")
    try:
        if args.configure:
            configure(gui=args.gui)
        result = query_published(args.offset, args.count)
    except (ValueError, KeyboardInterrupt) as error:
        parser.exit(1, f"{error or '查询已取消。'}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""掌瓦每日商店播报的 GitHub Actions 通知适配器。

支持通过 Secrets 配置任一或多个渠道：
FSKEY/FS_KEY（飞书群机器人）、QYWX_KEY（企业微信机器人）、
BARK_PUSH（Bark）、PUSH_PLUS_TOKEN（PushPlus）、
SERVERCHAN_KEY/PUSH_KEY（Server酱）、TG_BOT_TOKEN+TG_USER_ID（Telegram 文字）。
未配置渠道时仅跳过通知，不影响主任务。
"""
import os

import requests


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def send(title: str, body: str) -> bool:
    text = f"{title}\n\n{body}"
    configured = False
    sent_any = False

    fs = _env("FSKEY") or _env("FS_KEY") or _env("FEISHU_WEBHOOK")
    if fs:
        configured = True
        try:
            url = fs if fs.startswith("http") else f"https://open.feishu.cn/open-apis/bot/v2/hook/{fs}"
            r = requests.post(url, json={"msg_type": "text", "content": {"text": text}}, timeout=15)
            r.raise_for_status()
            sent_any = True
        except Exception as exc:
            print(f"[notify] 飞书推送失败: {type(exc).__name__}", flush=True)

    qw = _env("QYWX_KEY")
    if qw:
        configured = True
        try:
            r = requests.post(
                f"https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key={qw}",
                json={"msgtype": "text", "text": {"content": text}},
                timeout=15,
            )
            r.raise_for_status()
            sent_any = True
        except Exception as exc:
            print(f"[notify] 企业微信推送失败: {type(exc).__name__}", flush=True)

    bark = _env("BARK_PUSH")
    if bark:
        configured = True
        try:
            base = bark.rstrip("/")
            url = base if base.startswith("http") else f"https://api.day.app/{base}"
            r = requests.post(url, json={"title": title, "body": body, "group": "掌瓦每日商店"}, timeout=15)
            r.raise_for_status()
            sent_any = True
        except Exception as exc:
            print(f"[notify] Bark 推送失败: {type(exc).__name__}", flush=True)

    pp = _env("PUSH_PLUS_TOKEN")
    if pp:
        configured = True
        try:
            r = requests.post(
                "https://www.pushplus.plus/send",
                json={"token": pp, "title": title, "content": body.replace("\n", "<br>"), "template": "txt"},
                timeout=15,
            )
            r.raise_for_status()
            sent_any = True
        except Exception as exc:
            print(f"[notify] PushPlus 推送失败: {type(exc).__name__}", flush=True)

    sc = _env("SERVERCHAN_KEY") or _env("PUSH_KEY")
    if sc:
        configured = True
        try:
            r = requests.post(
                f"https://sctapi.ftqq.com/{sc}.send",
                data={"title": title, "desp": body},
                timeout=15,
            )
            r.raise_for_status()
            sent_any = True
        except Exception as exc:
            print(f"[notify] Server酱推送失败: {type(exc).__name__}", flush=True)

    tg_token = _env("TG_BOT_TOKEN")
    tg_user = _env("TG_USER_ID")
    if tg_token and tg_user:
        configured = True
        try:
            r = requests.post(
                f"https://api.telegram.org/bot{tg_token}/sendMessage",
                json={"chat_id": tg_user, "text": text[:4096]},
                timeout=15,
            )
            r.raise_for_status()
            sent_any = True
        except Exception as exc:
            print(f"[notify] Telegram 文字推送失败: {type(exc).__name__}", flush=True)

    if not configured:
        print("[notify] 未配置推送渠道，跳过通知（报告见 Actions 日志与 Job Summary）", flush=True)
        return True
    return sent_any

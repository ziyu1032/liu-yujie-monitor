#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
刘玉杰医生号源监控 · GitHub Actions 版
每 5 分钟查一次健康160接口，发现号源后通过 PushPlus 推送到微信。
纯标准库，无需安装依赖。
"""
import os
import json
import time
import urllib.request
import urllib.error
import datetime

API = "https://gate.91160.com/guahao/v1/pc/sch/doctor"
DOCID = "200700534"
UNIT = "240"
DEP = "200322848"
STATE_FILE = "state.json"
PUSHPLUS = "http://www.pushplus.plus/send"


def bj_today():
    tz = datetime.timezone(datetime.timedelta(hours=8))
    return datetime.datetime.now(tz).strftime("%Y-%m-%d")


def find_slots(sch):
    """递归找出所有 y_state==1 的号源"""
    out = []

    def walk(node, path):
        if not isinstance(node, dict):
            return
        if str(node.get("y_state")) == "1":
            out.append((path, node))
        for k, v in node.items():
            if isinstance(v, dict):
                walk(v, path + [k])

    walk(sch or {}, [])
    return out


def query():
    url = (f"{API}?docid={DOCID}&doc_id={DOCID}"
           f"&unit_id={UNIT}&dep_id={DEP}&date={bj_today()}&days=14")
    last_err = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data.get("sch", {}), None
        except Exception as e:
            last_err = str(e)
            time.sleep(2)
    return None, last_err


def load_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f).get("notified", []))
    except Exception:
        return set()


def save_state(notified):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({"notified": sorted(notified)}, f, ensure_ascii=False, indent=1)


def slot_key(path, info):
    day = ""
    half = ""
    for p in path:
        if len(p) == 10 and p[4] == "-" and p[7] == "-":
            day = p
        if p == "am":
            half = "上午"
        if p == "pm":
            half = "下午"
    sid = info.get("schedule_id", "")
    return f"{sid}|{day}|{half}", day, half


def make_link(info):
    sid = info.get("schedule_id", "")
    if not sid:
        return "https://www.91160.com/doctors/index/unit_id-240/dep_id-0/docid-200700534.html"
    u = info.get("unit_id", UNIT)
    d = info.get("dep_id", DEP)
    return f"https://www.91160.com/guahao/ystep1/uid-{u}/depid-{d}/schid-{sid}.html"


def push_wechat(token, title, html):
    if not token:
        print("[PushPlus] 未配置 token，跳过推送")
        return False
    body = json.dumps({
        "token": token,
        "title": title,
        "content": html,
        "template": "html",
    }).encode("utf-8")
    req = urllib.request.Request(
        PUSHPLUS, data=body,
        headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            result = json.loads(resp.read().decode("utf-8"))
        print(f"[PushPlus] 返回: {result}")
        return result.get("code") == 200
    except Exception as e:
        print(f"[PushPlus] 推送失败: {e}")
        return False


def main():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    print(f"=== 查号 {now.strftime('%Y-%m-%d %H:%M:%S')} (北京时间) ===")

    sch, err = query()
    if sch is None:
        print(f"查询失败: {err}")
        return

    slots = find_slots(sch)
    print(f"发现号源数量: {len(slots)}")

    if not slots:
        print("当前无号，本次不推送")
        return

    notified = load_state()
    fresh = []
    for path, info in slots:
        key, day, half = slot_key(path, info)
        if key not in notified:
            notified.add(key)
            fresh.append((day, half, info))

    if not fresh:
        print("号源已通知过，本次不重复推送")
        return

    # 组装推送内容
    rows = ""
    for day, half, info in fresh[:8]:
        label = info.get("schext_clinic_label", "")
        link = make_link(info)
        rows += (f'<div style="padding:10px;margin:6px 0;background:#fff3f4;'
                 f'border-radius:8px;font-size:15px;">'
                 f'{day} {half} {label}<br>'
                 f'<a href="{link}" style="color:#d81e3f;font-weight:bold;">'
                 f'👉 点此立即挂号</a></div>')

    html = (f'<div style="font-family:sans-serif;">'
            f'<h2 style="color:#d81e3f;">🎉 刘玉杰医生有号了！</h2>'
            f'<p>解放军总医院海南医院 · 骨科 · 发现 {len(fresh)} 个新号源</p>'
            f'{rows}'
            f'<p style="color:#888;font-size:12px;">号源以平台实时显示为准，请尽快挂号</p>'
            f'</div>')

    token = os.environ.get("PUSHPLUS_TOKEN", "")
    ok = push_wechat(token, "🎉 刘玉杰医生有号了！快挂号", html)
    if ok or not token:
        save_state(notified)
        print(f"已记录 {len(fresh)} 个号源为已通知")
    else:
        print("推送失败，本次不保存状态，下次重试")


if __name__ == "__main__":
    main()

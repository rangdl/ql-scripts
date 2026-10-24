#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
name: ikuuu签到
cron: 0 14 * * *

说明：
    ikuuu 登录页已启用 Geetest V4 人机验证，并叠加 TOTP / 邮箱验证码多阶段校验，
    纯脚本无法完成登录。因此本脚本改为「Cookie 直签」：

        GET  /user          探活（302 → /auth/login 即 Cookie 失效）
        POST /user/checkin  签到

环境变量：
    IKUUU_COOKIE   必填。浏览器登录后复制的完整 Cookie。
                   多账号用换行分隔（推荐）或 & 分隔。
                   登录时务必勾选 "Remember Me"，Cookie 有效期约 7 天。
    IKUUU_URL      可选。面板域名，留空则自动探测（默认优先 ikuuu.top）。
    MAX_RANDOM_DELAY  可选。随机延迟上限秒数，默认 3600。
    RANDOM_SIGNIN     可选。是否启用随机延迟，默认 true。
    PRIVACY_MODE      可选。通知中邮箱脱敏，默认 true。

Cookie 获取方法：
    1. 浏览器打开面板，勾选 "Remember Me" 登录
    2. F12 → Network → 刷新 → 点任意请求
    3. 复制 Request Headers 里的整行 Cookie 值

原始脚本来源: https://github.com/bighammer-link/jichang_dailycheckin
移植来源: https://github.com/agluo/ql-script-hub
"""

import os
import re
import json
import random
import time
from datetime import datetime
import sys
from pathlib import Path

import requests

sys.path.append(str(Path(__file__).parent.parent))

# ---------------- 统一通知模块加载 ----------------
hadsend = False
send = None
try:
    from notify import send
    hadsend = True
    print("✅ 已加载notify.py通知模块")
except ImportError:
    print("⚠️  未加载通知模块，跳过通知功能")


def send_notify(title, content):
    """统一通知函数"""
    if hadsend:
        try:
            send(title, content, BARK_GROUP="ikuuu签到")
            print(f"✅ 通知发送完成: {title}")
        except Exception as e:
            print(f"❌ 通知发送失败: {e}")
    else:
        print(f"📢 {title}\n📄 {content}")


# ---------------- 配置 ----------------
IKUUU_COOKIE = os.environ.get('IKUUU_COOKIE', '').strip()
IKUUU_URL = os.environ.get('IKUUU_URL', '').strip()
max_random_delay = int(os.getenv("MAX_RANDOM_DELAY", "3600"))
random_signin = os.getenv("RANDOM_SIGNIN", "true").lower() == "true"
privacy_mode = os.getenv("PRIVACY_MODE", "true").lower() == "true"

# 域名候选池：ikuuu 换域名频繁，按顺序探测，第一个可用即采用
CANDIDATE_DOMAINS = [
    'https://ikuuu.top',
    'https://ikuuu.win',
    'https://ikuuu.nl',
    'https://ikuuu.me',
    'https://ikuuu.de',
    'https://ikuuu.org',
    'https://ikuuu.cc',
    'https://ikuuu.vip',
    'https://ikuuu.la',
    'https://ikuuu.in',
    'https://ikuuu.co',
    'https://ikuuu.us',
    'https://ikuuu.pw',
    'https://ikuuu.app',
]

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')


def build_headers(base_url, cookie=''):
    """构造请求头"""
    headers = {
        'user-agent': UA,
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'referer': f'{base_url}/user',
        'origin': base_url,
        'x-requested-with': 'XMLHttpRequest',
    }
    if cookie:
        headers['cookie'] = cookie
    return headers


def mask_email(email):
    """邮箱脱敏处理"""
    if not email or '@' not in email:
        return email
    if privacy_mode:
        local, domain = email.split('@', 1)
        if len(local) <= 2:
            masked_local = '*' * len(local)
        else:
            masked_local = local[0] + '*' * (len(local) - 2) + local[-1]
        return f"{masked_local}@{domain}"
    return email


def format_time_remaining(seconds):
    """格式化时间显示"""
    if seconds <= 0:
        return "立即执行"
    hours, minutes = divmod(seconds, 3600)
    minutes, secs = divmod(minutes, 60)
    if hours > 0:
        return f"{hours}小时{minutes}分{secs}秒"
    elif minutes > 0:
        return f"{minutes}分{secs}秒"
    return f"{secs}秒"


def wait_with_countdown(delay_seconds, task_name):
    """带倒计时的随机延迟等待"""
    if delay_seconds <= 0:
        return
    print(f"{task_name} 需要等待 {format_time_remaining(delay_seconds)}")
    remaining = delay_seconds
    while remaining > 0:
        if remaining <= 10 or remaining % 10 == 0:
            print(f"{task_name} 倒计时: {format_time_remaining(remaining)}")
        sleep_time = 1 if remaining <= 10 else min(10, remaining)
        time.sleep(sleep_time)
        remaining -= sleep_time


def probe_domain(base_url, timeout=12):
    """
    探测域名是否为有效面板。

    判据：未登录访问 /user 会 302 跳转到 /auth/login。
    已登录/发布页/停放页都不会是这个组合，误判率极低。
    """
    try:
        resp = requests.get(
            f'{base_url}/user',
            headers=build_headers(base_url),
            timeout=timeout,
            allow_redirects=False,
        )
    except requests.exceptions.RequestException:
        return False

    if resp.status_code == 302:
        location = resp.headers.get('Location', '')
        return '/auth/login' in location
    # 200 也可能是面板（例如已有有效会话），但发布页/停放页同样是 200，
    # 无法区分，故只认 302 这个强特征。
    return False


def discover_base_url():
    """探测当前可用域名，失败返回 None"""
    # 1. 显式指定优先
    if IKUUU_URL:
        base = IKUUU_URL.rstrip('/')
        if not base.startswith(('http://', 'https://')):
            base = 'https://' + base
        print(f"🔎 尝试环境变量指定域名: {base}")
        if probe_domain(base):
            print(f"✅ 域名可用: {base}")
            return base
        print(f"⚠️  指定域名不可用，回退到自动探测")

    # 2. 候选池探测
    print(f"🔎 开始探测 {len(CANDIDATE_DOMAINS)} 个候选域名...")
    for base in CANDIDATE_DOMAINS:
        if probe_domain(base):
            print(f"✅ 探测到可用域名: {base}")
            return base
        print(f"   ✗ {base} 不可用")

    return None


def load_cookies():
    """解析多账号 Cookie"""
    raw = IKUUU_COOKIE
    if not raw:
        return []

    # 去掉可能误粘贴的前缀
    raw = re.sub(r'^\s*cookie\s*:\s*', '', raw, flags=re.I)

    # 优先按换行分隔；单行时才用 & 分隔
    if '\n' in raw:
        parts = raw.split('\n')
    else:
        parts = raw.split('&')

    return [p.strip() for p in parts if p.strip()]


def cookie_email(cookie):
    """从 Cookie 中提取 email，仅用于展示"""
    match = re.search(r'(?:^|;\s*)email=([^;]+)', cookie)
    if not match:
        return '未知账号'
    from urllib.parse import unquote
    return mask_email(unquote(match.group(1).strip()))


class IkuuuSigner:
    name = "ikuuu"

    def __init__(self, base_url, cookie, index=1):
        self.base_url = base_url
        self.cookie = cookie
        self.index = index
        self.email = cookie_email(cookie)

    def check_session(self):
        """
        探活：判断 Cookie 是否仍然有效。

        返回 (valid, message)
        """
        try:
            resp = requests.get(
                f'{self.base_url}/user',
                headers=build_headers(self.base_url, self.cookie),
                timeout=15,
                allow_redirects=False,
            )
        except requests.exceptions.Timeout:
            return None, "探活请求超时"
        except requests.exceptions.ConnectionError:
            return None, "探活网络连接错误"
        except Exception as e:
            return None, f"探活异常: {e}"

        if resp.status_code == 200:
            # 防御性检查：万一站点改成 200 返回登录页
            body = resp.text[:4000].lower()
            if 'id="password"' in body or "name='passwd'" in body:
                return False, "Cookie 已失效（返回登录页）"
            return True, "Cookie 有效"

        if resp.status_code == 302:
            location = resp.headers.get('Location', '')
            if '/auth/login' in location:
                return False, "Cookie 已失效（跳转登录页）"
            return False, f"Cookie 已失效（重定向到 {location}）"

        if resp.status_code in (401, 403):
            return False, f"Cookie 已失效（HTTP {resp.status_code}）"

        return None, f"探活返回异常状态码: {resp.status_code}"

    def checkin(self):
        """执行签到，返回 (success, message, kind)"""
        try:
            resp = requests.post(
                f'{self.base_url}/user/checkin',
                headers=build_headers(self.base_url, self.cookie),
                timeout=15,
                allow_redirects=False,
            )
        except requests.exceptions.Timeout:
            return False, "签到请求超时", "network"
        except requests.exceptions.ConnectionError:
            return False, "签到网络连接错误", "network"
        except Exception as e:
            return False, f"签到异常: {e}", "unknown"

        # 未登录会被重定向到登录页
        if resp.status_code == 302 and '/auth/login' in resp.headers.get('Location', ''):
            return False, "Cookie 已失效（签到被跳转登录页）", "cookie"

        if resp.status_code != 200:
            return False, f"签到请求失败，状态码: {resp.status_code}", "unknown"

        try:
            result = resp.json()
        except json.JSONDecodeError:
            snippet = resp.text[:150].replace('\n', ' ')
            return False, f"签到响应非 JSON（可能被风控拦截）: {snippet}", "blocked"

        print(f"🔍 签到响应: {result}")
        msg = result.get('msg', '签到完成')
        traffic = self.extract_traffic_reward(msg, result)

        if result.get('ret') == 1:
            text = "签到成功"
            text += f"，获得流量: {traffic}" if traffic else f"，{msg}"
            return True, text, "ok"

        if "已经签到" in msg or "已签到" in msg or "already" in msg.lower():
            return True, "今日已签到", "ok"

        if result.get('ret') == 0:
            return True, f"今日已签到: {msg}", "ok"

        return False, f"签到失败: {msg}", "blocked"

    @staticmethod
    def extract_traffic_reward(msg, result):
        """从签到响应中提取流量奖励信息"""
        patterns = [
            r'获得[了]?\s*(\d+(?:\.\d+)?)\s*([KMGT]?B)',
            r'奖励[了]?\s*(\d+(?:\.\d+)?)\s*([KMGT]?B)',
            r'增加[了]?\s*(\d+(?:\.\d+)?)\s*([KMGT]?B)',
            r'(\d+(?:\.\d+)?)\s*([KMGT]?B)',
        ]
        try:
            for pattern in patterns:
                match = re.search(pattern, msg, re.I)
                if match:
                    return f"{match.group(1)}{match.group(2)}"
            if isinstance(result, dict):
                for value in result.values():
                    if not isinstance(value, str):
                        continue
                    for pattern in patterns:
                        match = re.search(pattern, value, re.I)
                        if match:
                            return f"{match.group(1)}{match.group(2)}"
        except Exception:
            pass
        return None

    def run(self):
        """执行单个账号，返回 (success, report, kind)"""
        print(f"\n==== ikuuu账号{self.index} 开始签到 ====")
        print(f"👤 账号: {self.email}")
        print(f"🌐 域名: {self.base_url}")

        # 1. 探活
        valid, probe_msg = self.check_session()
        print(f"🩺 探活结果: {probe_msg}")

        if valid is False:
            return False, probe_msg, "cookie"

        if valid is None:
            # 探活本身失败（网络问题），不阻断签到，继续尝试
            print(f"⚠️  探活未能确认，继续尝试签到: {probe_msg}")

        # 2. 随机等待
        time.sleep(random.uniform(1, 3))

        # 3. 签到
        success, checkin_msg, kind = self.checkin()
        print(f"{'✅' if success else '❌'} {checkin_msg}")

        report = f"""👤 账号: {self.email}
🌐 域名: {self.base_url}
📝 结果: {checkin_msg}
⏰ 时间: {datetime.now().strftime('%m-%d %H:%M')}"""
        return success, report, kind


def cookie_invalid_hint():
    """Cookie 失效时的操作指引"""
    return """
🔧 Cookie 已失效，请重新获取：
1. 浏览器打开面板，勾选 "Remember Me" 后登录
2. F12 → Network → 刷新页面 → 点任意请求
3. 复制 Request Headers 中的整行 Cookie
4. 更新青龙环境变量 IKUUU_COOKIE
   （多账号用换行分隔）

⏳ 注意：勾选 Remember Me 后 Cookie 有效期约 7 天，
   请在此时间前更新，或按提示及时刷新。
"""


def main():
    """主程序入口"""
    print(f"==== ikuuu签到开始 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ====")
    print(f"🔒 隐私保护模式: {'已启用' if privacy_mode else '已禁用'}")

    # 1. 校验配置
    cookies = load_cookies()
    if not cookies:
        error_msg = f"""❌ 未配置 IKUUU_COOKIE 环境变量

🔧 说明：
ikuuu 登录页已启用 Geetest 人机验证 + TOTP/邮箱验证码，
脚本无法自动登录，必须使用 Cookie 直签。

获取方法：
1. 浏览器打开面板，勾选 "Remember Me" 后登录
2. F12 → Network → 刷新页面 → 点任意请求
3. 复制 Request Headers 中的整行 Cookie
4. 填入青龙环境变量 IKUUU_COOKIE（多账号用换行分隔）

⏳ Cookie 有效期约 7 天，需定期更新。"""
        print(error_msg)
        send_notify("ikuuu签到失败", error_msg)
        return

    print(f"📝 共发现 {len(cookies)} 个账号")

    # 2. 探测域名
    base_url = discover_base_url()
    if not base_url:
        error_msg = f"""❌ 未探测到任何可用域名

📊 已尝试 {len(CANDIDATE_DOMAINS)} 个候选域名均失败。

🔧 排查方向：
1. 站点是否已更换新域名（查看 https://ikuuu.nl 发布页）
2. 设置环境变量 IKUUU_URL 手动指定当前域名
3. 检查青龙容器网络是否能访问外网"""
        print(error_msg)
        send_notify("ikuuu签到失败", error_msg)
        return

    # 3. 随机延迟
    if random_signin:
        delay_seconds = random.randint(0, max_random_delay)
        if delay_seconds > 0:
            print(f"🎲 随机延迟: {format_time_remaining(delay_seconds)}")
            wait_with_countdown(delay_seconds, "ikuuu签到")

    # 4. 逐账号签到
    success_count = 0
    cookie_expired = False
    blocked = False
    reports = []

    for index, cookie in enumerate(cookies):
        if index > 0:
            delay = random.uniform(5, 15)
            print(f"⏱️  随机等待 {delay:.1f} 秒后处理下一个账号...")
            time.sleep(delay)

        signer = IkuuuSigner(base_url, cookie, index + 1)
        ok, report, kind = signer.run()
        if ok:
            success_count += 1
        elif kind == "cookie":
            cookie_expired = True
        elif kind == "blocked":
            blocked = True
        reports.append(report)

    # 5. 汇总通知
    total = len(cookies)
    summary = f"""🌟 ikuuu签到结果

🌐 域名: {base_url}
📊 成功: {success_count}/{total}

{chr(10).join(reports)}"""

    if cookie_expired:
        summary += "\n" + cookie_invalid_hint()
        send_notify("ikuuu签到 - Cookie已失效", summary)
    elif blocked:
        summary += """

⚠️ 签到被拒绝，可能是站点风控或账号异常。
   建议稍后重试，或检查账号是否正常。"""
        send_notify("ikuuu签到 - 被风控", summary)
    elif success_count == total:
        send_notify("ikuuu签到成功", summary)
    else:
        send_notify(f"ikuuu签到 - 部分失败({success_count}/{total})", summary)

    print(f"\n==== 完成: {success_count}/{total} ====")


if __name__ == '__main__':
    main()

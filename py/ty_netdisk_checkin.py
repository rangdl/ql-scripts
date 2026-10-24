#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
name: 天翼云盘签到
cron: 1 16 * * *

说明：
    使用账号密码登录（RSA 加密）后签到，与 cloud189_signer.py（accessToken 方式）
    调用同一个签到接口，请勿同时启用，避免重复签到触发风控。

环境变量：
    TY_USERNAME  必填。天翼云盘账号（手机号或邮箱），多账号用 & 分隔。
    TY_PASSWORD  必填。对应密码，顺序与 TY_USERNAME 一致，多账号用 & 分隔。
    MAX_RANDOM_DELAY  可选。随机延迟上限秒数，默认 3600。
    RANDOM_SIGNIN     可选。是否启用随机延迟，默认 true。
    PRIVACY_MODE      可选。通知中账号脱敏，默认 true。
    TY_USE_CACHE      可选。是否复用已保存的登录状态，默认 true。
    TY_COOKIE_FILE    可选。会话缓存文件路径。
                      默认 /ql/data/ty_netdisk_session.json（青龙）
                      或脚本同目录 ty_netdisk_session.json。

登录策略：
    优先复用本地缓存的 Cookie，用 getUserSizeInfo 只读接口探针校验；
    校验通过则跳过登录，否则重新登录并回写缓存。

改编自作者：https://www.52pojie.cn/thread-1231190-1-1.html
"""

import time
import re
import json
import base64
import hashlib
import urllib.parse
import hmac
import rsa
import requests
import random
import os
import sys
from datetime import datetime, timedelta
from http.cookiejar import Cookie
from pathlib import Path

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

# 随机延迟配置
max_random_delay = int(os.getenv("MAX_RANDOM_DELAY", "3600"))
random_signin = os.getenv("RANDOM_SIGNIN", "true").lower() == "true"
privacy_mode = os.getenv("PRIVACY_MODE", "true").lower() == "true"
use_cache = os.getenv("TY_USE_CACHE", "true").lower() == "true"


def default_cache_file():
    """青龙环境优先写到 /ql/data（拉库不会被覆盖）"""
    ql_data = Path('/ql/data')
    if ql_data.is_dir():
        return ql_data / 'ty_netdisk_session.json'
    return Path(__file__).parent / 'ty_netdisk_session.json'


cache_file = os.getenv("TY_COOKIE_FILE", "").strip() or str(default_cache_file())


def mask_account(account):
    """账号脱敏：手机号保留前3后4，邮箱保留首尾字符"""
    if not account:
        return account
    if not privacy_mode:
        return account
    if '@' in account:
        local, domain = account.split('@', 1)
        if len(local) <= 2:
            local = '*' * len(local)
        else:
            local = local[0] + '*' * (len(local) - 2) + local[-1]
        return f"{local}@{domain}"
    # 手机号等纯数字账号
    if len(account) >= 8:
        return account[:3] + '*' * (len(account) - 7) + account[-4:]
    return '*' * len(account)

def format_time_remaining(seconds):
    """格式化时间显示"""
    if seconds <= 0:
        return "立即执行"
    
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    
    if hours > 0:
        return f"{hours}小时{minutes}分{secs}秒"
    elif minutes > 0:
        return f"{minutes}分{secs}秒"
    else:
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

def notify_user(title, content):
    """统一通知函数"""
    if hadsend:
        try:
            send(title, content, BARK_GROUP="天翼云盘签到")
            print(f"✅ 通知发送完成: {title}")
        except Exception as e:
            print(f"❌ 通知发送失败: {e}")
    else:
        print(f"📢 {title}")
        print(f"📄 {content}")

# 常量定义
BI_RM = list("0123456789abcdefghijklmnopqrstuvwxyz")
B64MAP = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def jar_to_list(jar):
    """CookieJar -> 可序列化列表（保留 domain/path/expires）"""
    items = []
    for c in jar:
        items.append({
            'version': c.version,
            'name': c.name,
            'value': c.value,
            'port': c.port,
            'port_specified': c.port_specified,
            'domain': c.domain,
            'domain_specified': c.domain_specified,
            'domain_initial_dot': c.domain_initial_dot,
            'path': c.path,
            'path_specified': c.path_specified,
            'secure': c.secure,
            'expires': c.expires,
            'discard': c.discard,
            'comment': c.comment,
            'comment_url': c.comment_url,
            'rest': c._rest,
            'rfc2109': getattr(c, 'rfc2109', False),
        })
    return items


def list_to_jar(items):
    """可序列化列表 -> CookieJar"""
    jar = requests.cookies.RequestsCookieJar()
    for item in items or []:
        try:
            domain = item.get('domain') or ''
            jar.set_cookie(Cookie(
                version=item.get('version', 0),
                name=item['name'],
                value=item['value'],
                port=item.get('port'),
                port_specified=item.get('port_specified', False),
                domain=domain,
                domain_specified=item.get('domain_specified', bool(domain)),
                domain_initial_dot=item.get('domain_initial_dot', domain.startswith('.')),
                path=item.get('path') or '/',
                path_specified=item.get('path_specified', True),
                secure=item.get('secure', False),
                expires=item.get('expires'),
                discard=item.get('discard', False),
                comment=item.get('comment'),
                comment_url=item.get('comment_url'),
                rest=item.get('rest') or {},
                rfc2109=item.get('rfc2109', False),
            ))
        except Exception:
            continue
    return jar


class SessionStore:
    """登录状态缓存（按账号隔离，原子写入，权限 600）"""

    def __init__(self, path):
        self.path = Path(path)
        self.data = self._load()

    def _load(self):
        try:
            if self.path.exists():
                with open(self.path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception as e:
            print(f"⚠️  会话缓存读取失败，将重新登录: {e}")
        return {}

    def get(self, key):
        return self.data.get(key)

    def set(self, key, cookies):
        self.data[key] = cookies
        self._save()

    def remove(self, key):
        if key in self.data:
            del self.data[key]
            self._save()

    def _save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_name(self.path.name + '.tmp')
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.path)
            try:
                os.chmod(self.path, 0o600)
            except Exception:
                pass
        except Exception as e:
            print(f"⚠️  会话缓存写入失败: {e}")


class TianYiYunPan:
    def __init__(self, username, password, index, store=None):
        self.username = username
        self.password = password
        self.index = index
        self.display_name = mask_account(username)
        self.account_key = hashlib.sha256(username.encode('utf-8')).hexdigest()[:16]
        self.store = store
        self.session = requests.Session()
        
    def int2char(self, a):
        return BI_RM[a]

    def b64tohex(self, a):
        d = ""
        e = 0
        c = 0
        for i in range(len(a)):
            if list(a)[i] != "=":
                v = B64MAP.index(list(a)[i])
                if 0 == e:
                    e = 1
                    d += self.int2char(v >> 2)
                    c = 3 & v
                elif 1 == e:
                    e = 2
                    d += self.int2char(c << 2 | v >> 4)
                    c = 15 & v
                elif 2 == e:
                    e = 3
                    d += self.int2char(c)
                    d += self.int2char(v >> 2)
                    c = 3 & v
                else:
                    e = 0
                    d += self.int2char(c << 2 | v >> 4)
                    d += self.int2char(15 & v)
        if e == 1:
            d += self.int2char(c << 2)
        return d

    def rsa_encode(self, j_rsakey, string):
        rsa_key = f"-----BEGIN PUBLIC KEY-----\n{j_rsakey}\n-----END PUBLIC KEY-----"
        pubkey = rsa.PublicKey.load_pkcs1_openssl_pem(rsa_key.encode())
        result = self.b64tohex((base64.b64encode(rsa.encrypt(f'{string}'.encode(), pubkey))).decode())
        return result

    def login(self):
        """登录天翼云盘：兼容 2026 新版 wap 登录页"""
        try:
            import json
            import urllib.parse

            print(f"👤 账号{self.index}: 开始登录 {self.display_name}")

            headers = {
                "User-Agent": "Mozilla/5.0 (Linux; Android 12; Mobile) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9",
            }
            self.session.headers.update(headers)

            def add_param(url, key, value):
                if key + "=" in url:
                    return url
                sep = "&" if "?" in url else "?"
                return url + sep + key + "=" + urllib.parse.quote(str(value))

            def parse_json_or_jsonp(resp_text):
                txt = resp_text.strip()
                if txt.startswith("callbackMsg("):
                    txt = txt[len("callbackMsg("):]
                    if txt.endswith(");"):
                        txt = txt[:-2]
                    elif txt.endswith(")"):
                        txt = txt[:-1]
                return json.loads(txt)

            urlToken = "https://m.cloud.189.cn/udb/udb_login.jsp?pageId=1&pageKey=default&clientType=wap&redirectURL=https://m.cloud.189.cn/zhuanti/2021/shakeLottery/index.html"
            r = self.session.get(urlToken, headers=headers, timeout=15)

            match = re.search(r"https?://[^\s'\"]+", r.text)
            if not match:
                raise Exception("获取登录URL失败")

            auto_url = match.group()
            r = self.session.get(auto_url, headers={**headers, "Referer": urlToken}, timeout=15)

            if "/index.html" in r.url:
                login_page_url = r.url.replace("/index.html", "/login.html")
            else:
                login_page_url = r.url

            login_page_url = add_param(login_page_url, "protocol", "https")
            login_page_url = add_param(login_page_url, "showback", "true")

            r = self.session.get(
                login_page_url,
                headers={**headers, "Referer": auto_url},
                timeout=15
            )

            if "j_rsaKey" not in r.text:
                with open("/tmp/189_login_page_error.html", "w", encoding="utf-8") as f:
                    f.write(r.text)
                raise Exception("获取账号密码登录页失败，页面已保存到 /tmp/189_login_page_error.html")

            key_match = re.search(r'id=["\']j_rsaKey["\'][^>]*value=["\']([^"\']+)["\']', r.text)
            if not key_match:
                raise Exception("提取 j_rsaKey 失败")

            j_rsakey = key_match.group(1)

            query = urllib.parse.urlsplit(r.url).query
            conf_url = "https://open.e.189.cn/api/logbox/oauth2/wap/appConf.do?" + query

            rc = self.session.post(
                conf_url,
                headers={**headers, "Referer": r.url},
                timeout=15
            )

            conf = rc.json()
            if str(conf.get("result")) != "0":
                raise Exception(f"appConf 获取失败: {conf.get('msg', conf)}")

            data_conf = conf.get("data") or {}

            appKey = data_conf.get("appKey", "cloud")
            accountType = data_conf.get("accountType", "02")
            paramId = data_conf.get("paramId", "")
            lt = data_conf.get("lt", "")
            reqId = data_conf.get("reqId", "")
            state = data_conf.get("state", "")
            isOauth2 = str(data_conf.get("isOauth2", True)).lower()
            returnUrl = urllib.parse.quote(data_conf.get("returnUrl", ""), safe="")

            if not paramId or not lt or not reqId or not returnUrl:
                raise Exception("appConf 关键参数不完整")

            self.session.headers.update({"lt": lt})

            username_plain = self.username
            if str(data_conf.get("hasAt", "false")).lower() == "true" and "@" not in username_plain:
                username_plain = username_plain + "@189.cn"

            username_encrypted = self.rsa_encode(j_rsakey, username_plain)
            password_encrypted = self.rsa_encode(j_rsakey, self.password)

            login_url = "https://open.e.189.cn/api/logbox/oauth2/loginSubmit.do"

            params = {
                "apptype": "wap",
                "appKey": appKey,
                "accountType": accountType,
                "dynamicCheck": "false",
                "userName": "{RSA}" + username_encrypted,
                "epd": "{RSA}" + password_encrypted,
                "version": "v2.0",
                "returnUrl": returnUrl,
                "isConfigurable": "true",
                "isOauth2": isOauth2,
                "state": state,
                "paramId": paramId,
                "lt": lt,
                "REQID": reqId,
                "callbackMsg": "callbackMsg",
            }

            r = self.session.get(
                login_url,
                params=params,
                headers={
                    **headers,
                    "Referer": r.url,
                    "Accept": "*/*",
                },
                timeout=15
            )

            try:
                result = r.json()
            except Exception:
                result = parse_json_or_jsonp(r.text)

            if str(result.get("result")) == "0":
                print(f"✅ 账号{self.index}: 登录成功")
                redirect_url = result.get("toUrl")
                if redirect_url:
                    self.session.get(redirect_url, headers=headers, timeout=15)
                return True

            msg = result.get("msg") or result.get("message") or result
            print(f"❌ 账号{self.index}: 登录失败 - {msg}")
            return False

        except Exception as e:
            print(f"❌ 账号{self.index}: 登录异常 - {str(e)}")
            return False

    def check_session(self):
        """
        用只读接口校验当前会话是否仍然有效。

        getUserSizeInfo.action 未登录时返回：
            {"errorCode":"InvalidSessionKey","errorMsg":"cookieUserSession is null or invalid"}

        返回 (valid, message)，valid 为 None 表示无法判定（网络问题）。
        """
        try:
            resp = self.session.get(
                'https://cloud.189.cn/api/portal/getUserSizeInfo.action',
                timeout=15,
            )
        except requests.exceptions.Timeout:
            return None, "会话校验超时"
        except requests.exceptions.ConnectionError:
            return None, "会话校验网络错误"
        except Exception as e:
            return None, f"会话校验异常: {e}"

        text = resp.text or ''
        if 'InvalidSessionKey' in text or 'cookieUserSession' in text:
            return False, "会话已失效"
        if resp.status_code == 200:
            return True, "会话有效"
        return False, f"会话校验失败（HTTP {resp.status_code}）"

    def restore_session(self):
        """尝试复用本地缓存的登录状态，返回 (reused, message)"""
        if not use_cache or not self.store:
            return False, "已关闭会话缓存"

        cached = self.store.get(self.account_key)
        if not cached:
            return False, "无本地会话缓存"

        self.session.cookies.update(list_to_jar(cached))
        valid, msg = self.check_session()

        if valid:
            return True, msg

        # 缓存不可用（失效或无法判定），清理掉走完整登录
        self.store.remove(self.account_key)
        self.session.cookies.clear()
        return False, msg or "缓存会话不可用"

    def save_session(self):
        """登录成功后回写会话缓存"""
        if not use_cache or not self.store:
            return
        self.store.set(self.account_key, jar_to_list(self.session.cookies))

    def sign_in(self):
        """执行签到，返回 (success, message, kind)"""
        try:
            print(f"🎯 账号{self.index}: 开始签到")
            
            rand = str(round(time.time() * 1000))
            sign_url = f'https://api.cloud.189.cn/mkt/userSign.action?rand={rand}&clientType=TELEANDROID&version=8.6.3&model=SM-G930K'
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Linux; Android 5.1.1; SM-G930K Build/NRD90M; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/74.0.3729.136 Mobile Safari/537.36 Ecloud/8.6.3 Android/22 clientId/355325117317828 clientModel/SM-G930K imsi/460071114317824 clientChannelId/qq proVersion/1.0.6',
                "Referer": "https://m.cloud.189.cn/zhuanti/2016/sign/index.jsp?albumBackupOpened=1",
                "Host": "m.cloud.189.cn",
                "Accept-Encoding": "gzip, deflate",
            }
            
            response = self.session.get(sign_url, headers=headers, timeout=15)
            try:
                result = response.json()
            except Exception:
                snippet = (response.text or '')[:120].replace('\n', ' ')
                return False, f"签到响应非 JSON: {snippet}", "unknown"
            
            # 会话失效类错误
            if result.get('errorCode'):
                code = str(result.get('errorCode'))
                msg = result.get('errorMsg') or code
                if 'session' in code.lower() or 'NotLogin' in code:
                    return False, f"登录状态失效: {msg}", "auth"
                return False, f"签到失败: {msg}", "api"
            
            netdiskBonus = result.get('netdiskBonus', 0)
            isSign = result.get('isSign', 'true')
            
            if isSign == "false":
                status_msg = f"✅ 签到成功，获得 {netdiskBonus}M 空间"
                print(f"✅ 账号{self.index}: {status_msg}")
            else:
                status_msg = f"📅 今日已签到，获得 {netdiskBonus}M 空间"
                print(f"📅 账号{self.index}: {status_msg}")
            
            return True, status_msg, "ok"
            
        except Exception as e:
            error_msg = f"签到异常: {str(e)}"
            print(f"❌ 账号{self.index}: {error_msg}")
            return False, error_msg, "unknown"

    def main(self):
        """主执行函数"""
        try:
            print(f"\n==== 账号{self.index} 开始执行 ====")
            print(f"🕐 开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 1. 优先复用已缓存的登录状态
            reused, reason = self.restore_session()
            if reused:
                print(f"♻️  账号{self.index}: 复用本地登录状态（{reason}），跳过登录")
            else:
                print(f"🔐 账号{self.index}: {reason}，执行完整登录")
                if not self.login():
                    error_msg = f"❌ 账号{self.index}: {self.display_name}\n登录失败，无法完成签到"
                    print(error_msg)
                    return error_msg, False
                self.save_session()
                print(f"💾 账号{self.index}: 登录状态已缓存到 {cache_file}")
            
            # 2. 签到
            ok, sign_result, kind = self.sign_in()
            
            # 3. 缓存会话实际已失效时，重新登录并重试一次
            if not ok and kind == "auth" and reused:
                print(f"🔄 账号{self.index}: 缓存会话已失效，重新登录后重试签到")
                if self.store:
                    self.store.remove(self.account_key)
                self.session.cookies.clear()
                if self.login():
                    self.save_session()
                    ok, sign_result, kind = self.sign_in()
                else:
                    sign_result = "重新登录失败，无法完成签到"
            
            # 4. 格式化结果
            result_msg = f"""☁️ 天翼云盘签到结果

👤 账号信息: {self.display_name}
📊 签到状态: {sign_result}
🕐 完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""

            print(f"\n🎉 === 最终签到结果 ===")
            print(result_msg)
            print(f"==== 账号{self.index} 签到完成 ====\n")
            
            return result_msg, ok
            
        except Exception as e:
            error_msg = f"❌ 账号{self.index}: 执行异常 - {str(e)}"
            print(error_msg)
            return error_msg, False

def main():
    """主程序入口"""
    print(f"==== 天翼云盘签到开始 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ====")
    
    # 随机延迟
    if random_signin:
        delay_seconds = random.randint(0, max_random_delay)
        if delay_seconds > 0:
            signin_time = datetime.now() + timedelta(seconds=delay_seconds)
            print(f"🎲 随机模式: 延迟 {format_time_remaining(delay_seconds)} 后开始")
            print(f"⏰ 预计开始时间: {signin_time.strftime('%H:%M:%S')}")
            wait_with_countdown(delay_seconds, "天翼云盘签到")
    
    # 获取环境变量
    ty_username_env = os.getenv("TY_USERNAME", "")
    ty_password_env = os.getenv("TY_PASSWORD", "")
    
    if not ty_username_env or not ty_password_env:
        error_msg = "❌ 未找到TY_USERNAME或TY_PASSWORD环境变量"
        print(error_msg)
        notify_user("天翼云盘签到失败", error_msg)
        return
    
    # 解析多账号
    usernames = [u.strip() for u in ty_username_env.split('&') if u.strip()]
    passwords = [p.strip() for p in ty_password_env.split('&') if p.strip()]
    
    if len(usernames) != len(passwords):
        error_msg = "❌ 用户名和密码数量不匹配"
        print(error_msg)
        notify_user("天翼云盘签到失败", error_msg)
        return
    
    print(f"📝 共发现 {len(usernames)} 个账号")
    
    # 会话缓存
    store = SessionStore(cache_file) if use_cache else None
    if use_cache:
        print(f"💾 会话缓存文件: {cache_file}")
    else:
        print("💾 会话缓存已关闭（TY_USE_CACHE=false）")
    
    success_accounts = 0
    all_results = []
    
    for index, (username, password) in enumerate(zip(usernames, passwords)):
        try:
            # 账号间随机等待
            if index > 0:
                delay = random.uniform(10, 30)
                print(f"💤 随机等待 {delay:.1f} 秒后处理下一个账号...")
                time.sleep(delay)
            
            # 执行签到
            tianyi = TianYiYunPan(username, password, index + 1, store)
            result_msg, is_success = tianyi.main()
            all_results.append(result_msg)
            
            if is_success:
                success_accounts += 1
            
            # 发送单个账号通知
            title = f"天翼云盘账号{index + 1}签到{'成功' if is_success else '失败'}"
            notify_user(title, result_msg)
            
        except Exception as e:
            error_msg = f"❌ 账号{index + 1}: 处理异常 - {str(e)}"
            print(error_msg)
            all_results.append(error_msg)
            notify_user(f"天翼云盘账号{index + 1}签到失败", error_msg)
    
    # 发送汇总通知
    if len(usernames) > 1:
        summary_msg = f"""☁️ 天翼云盘签到汇总

📊 总计处理: {len(usernames)}个账号
✅ 成功账号: {success_accounts}个
❌ 失败账号: {len(usernames) - success_accounts}个
📅 执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

详细结果请查看各账号单独通知"""
        notify_user('天翼云盘签到汇总', summary_msg)
        print(f"\n📊 === 汇总统计 ===")
        print(summary_msg)
    
    print(f"\n==== 天翼云盘签到完成 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ====")

if __name__ == "__main__":
    main()

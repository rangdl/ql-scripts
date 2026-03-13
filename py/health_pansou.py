"""
name: 青龙盘搜健康检查脚本

cron: 50 1,18 * * *
"""
import json
import os
import random
import time
from datetime import datetime

import requests

# ==================== 配置区域 ====================
# API地址
API_URL = os.getenv("HEALTH_PS_URL", "")

# 请求超时时间（秒）
TIMEOUT = 30

# 通知标题
NOTIFY_TITLE = "盘搜健康检查"

# 是否在成功时也发送通知（True=总是通知，False=仅失败时通知）
NOTIFY_ON_SUCCESS = False

max_random_delay = int(os.getenv("MAX_RANDOM_DELAY", "3"))
random_signin = os.getenv("RANDOM_SIGNIN", "true").lower() == "true"

# ================================================

def log(msg):
    """简单日志函数，带时间戳"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{now}] {msg}")


def send_notify(title, content, status=0):
    """
    发送青龙通知
    青龙面板会自动注入 notify 模块，这里使用兼容方式
    """
    try:
        # 尝试使用青龙的 notify 模块
        from notify import send
        send(title, content)
        log(f"通知发送成功: {title}")
    except ImportError:
        # 如果没有 notify 模块（本地测试），打印通知内容
        log(f"[通知] {title}\n{content}")
    except Exception as e:
        log(f"发送通知失败: {e}")


def check_health():
    """检查API健康状态"""
    start_time = time.time()

    try:
        log(f"开始请求: {API_URL}")

        # 发送请求
        response = requests.get(
            API_URL,
            timeout=TIMEOUT,
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
        )

        elapsed = round((time.time() - start_time) * 1000)  # 耗时（毫秒）

        # 检查HTTP状态码
        if response.status_code == 200:
            data = response.json()

            # 从响应中提取关键信息
            status = data.get('status', 'unknown')
            channels_count = data.get('channels_count', 0)
            plugins_count = data.get('plugin_count', 0)
            auth_enabled = data.get('auth_enabled', False)
            plugins_enabled = data.get('plugins_enabled', False)

            # 取前几个频道作为示例
            channels = data.get('channels', [])
            sample_channels = channels[:5] if channels else []

            # 构建成功消息
            success_msg = (
                f"✅ 服务正常\n"
                f"状态: {status}\n"
                f"响应时间: {elapsed}ms\n"
                f"频道数: {channels_count}\n"
                f"插件数: {plugins_count}\n"
                f"认证: {'开启' if auth_enabled else '关闭'}\n"
                f"插件: {'开启' if plugins_enabled else '关闭'}"
            )

            if sample_channels:
                success_msg += f"\n频道示例: {', '.join(sample_channels)}"

            log(success_msg)

            # 根据配置决定是否发送通知
            if NOTIFY_ON_SUCCESS:
                send_notify(f"{NOTIFY_TITLE} - 正常", success_msg)

            return True

        else:
            # HTTP错误
            error_msg = f"❌ HTTP错误 {response.status_code}\n响应内容: {response.text[:200]}"
            log(error_msg)
            send_notify(f"{NOTIFY_TITLE} - 异常", error_msg, status=1)
            return False

    except requests.exceptions.Timeout:
        error_msg = f"❌ 请求超时 (超过 {TIMEOUT} 秒)"
        log(error_msg)
        send_notify(f"{NOTIFY_TITLE} - 超时", error_msg, status=1)
        return False

    except requests.exceptions.ConnectionError:
        error_msg = "❌ 网络连接错误，无法访问API"
        log(error_msg)
        send_notify(f"{NOTIFY_TITLE} - 连接失败", error_msg, status=1)
        return False

    except json.JSONDecodeError:
        error_msg = f"❌ 响应不是有效的JSON格式\n原始响应: {response.text[:200]}"
        log(error_msg)
        send_notify(f"{NOTIFY_TITLE} - 数据异常", error_msg, status=1)
        return False

    except Exception as e:
        error_msg = f"❌ 未知错误: {str(e)}"
        log(error_msg)
        send_notify(f"{NOTIFY_TITLE} - 错误", error_msg, status=1)
        return False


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


def main():
    """主函数"""
    log("=" * 40)
    log("盘搜健康检查脚本启动")
    if API_URL is None or API_URL == '':
        print(f"未配置 HEALTH_PS_URL 地址")
        return False
    # 随机延迟（整体延迟）
    if random_signin:
        delay_seconds = random.randint(0, max_random_delay)
        if delay_seconds > 0:
            print(f"🎲 随机延迟: {format_time_remaining(delay_seconds)}")
            wait_with_countdown(delay_seconds, "盘搜健康检查脚本启动")

    success = check_health()

    log(f"检查完成: {'成功' if success else '失败'}")
    log("=" * 40)

    # 返回状态码供青龙判断（可选）
    return 0 if success else 1


if __name__ == "__main__":
    main()

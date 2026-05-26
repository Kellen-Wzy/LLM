"""邮件发送测试脚本"""

import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header

# SMTP 配置
SMTP_SERVER = "smtp.qq.com"
SMTP_USER = "2629364694@qq.com"
SMTP_AUTH_CODE = "yelpnpfoozpodjhc"
FROM_NAME = "ResumeAgent招聘系统"

# 测试收件人
TO_EMAIL = "2629364694@qq.com"


def test_send_email_ssl():
    """测试 SSL 方式发送邮件 (端口 465)"""
    print("=" * 50)
    print("邮件发送测试 - SSL 方式 (端口 465)")
    print("=" * 50)

    try:
        # 创建 SSL 上下文
        context = ssl.create_default_context()
        context.set_ciphers('DEFAULT')

        print(f"\n[1/4] 连接 SMTP 服务器 {SMTP_SERVER}:465 (SSL)...")
        server = smtplib.SMTP_SSL(SMTP_SERVER, 465, timeout=30, context=context)
        server.set_debuglevel(1)  # 开启调试
        print("      连接成功")

        print(f"\n[2/4] 登录邮箱 {SMTP_USER}...")
        server.login(SMTP_USER, SMTP_AUTH_CODE)
        print("      登录成功")

        print(f"\n[3/4] 创建测试邮件...")
        msg = create_test_email()
        print("      邮件创建成功")

        print(f"\n[4/4] 发送邮件到 {TO_EMAIL}...")
        server.sendmail(SMTP_USER, [TO_EMAIL], msg.as_string())
        print("      邮件发送成功！")

        server.quit()
        return True

    except smtplib.SMTPAuthenticationError as e:
        print(f"\n[错误] 认证失败: {e}")
        print("      请检查授权码是否正确")
        return False
    except Exception as e:
        print(f"\n[错误] SSL 方式失败: {type(e).__name__}: {e}")
        return False


def test_send_email_starttls():
    """测试 STARTTLS 方式发送邮件 (端口 587)"""
    print("\n" + "=" * 50)
    print("邮件发送测试 - STARTTLS 方式 (端口 587)")
    print("=" * 50)

    try:
        print(f"\n[1/4] 连接 SMTP 服务器 {SMTP_SERVER}:587...")
        server = smtplib.SMTP(SMTP_SERVER, 587, timeout=30)
        server.set_debuglevel(1)  # 开启调试
        print("      连接成功")

        print(f"\n[2/4] 启动 TLS 加密...")
        context = ssl.create_default_context()
        server.starttls(context=context)
        print("      TLS 启动成功")

        print(f"\n[3/4] 登录邮箱 {SMTP_USER}...")
        server.login(SMTP_USER, SMTP_AUTH_CODE)
        print("      登录成功")

        print(f"\n[4/4] 创建并发送测试邮件...")
        msg = create_test_email()
        server.sendmail(SMTP_USER, [TO_EMAIL], msg.as_string())
        print("      邮件发送成功！")

        server.quit()
        return True

    except smtplib.SMTPAuthenticationError as e:
        print(f"\n[错误] 认证失败: {e}")
        print("      请检查授权码是否正确")
        return False
    except Exception as e:
        print(f"\n[错误] STARTTLS 方式失败: {type(e).__name__}: {e}")
        return False


def create_test_email():
    """创建测试邮件"""
    candidate_name = "测试候选人"
    job_position = "AI开发应用工程师"

    subject = f"Interview - {job_position}"
    body = f"""Dear {candidate_name},

Thank you for applying for the {job_position} position. After initial screening, your resume meets our requirements very well.

We sincerely invite you to attend an interview. Please add WeChat: 2629364694 for further communication, and we will arrange a specific interview time for you.

If you have any questions, please feel free to contact us.

Best regards,
ResumeAgent"""

    msg = MIMEMultipart()
    # QQ邮箱要求 From 必须是纯邮件地址格式
    msg['From'] = SMTP_USER
    msg['To'] = TO_EMAIL
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain', 'utf-8'))

    return msg


if __name__ == "__main__":
    print("QQ邮箱 SMTP 邮件发送测试")
    print(f"发件人: {SMTP_USER}")
    print(f"收件人: {TO_EMAIL}")
    print(f"授权码: {SMTP_AUTH_CODE[:4]}****{SMTP_AUTH_CODE[-4:]}")
    print()

    # 先尝试 SSL 方式
    if test_send_email_ssl():
        print("\n✓ 测试成功！")
    else:
        # 再尝试 STARTTLS 方式
        if test_send_email_starttls():
            print("\n✓ 测试成功！")
        else:
            print("\n✗ 两种方式都失败")
            print("\n可能的原因：")
            print("  1. 授权码不正确 - 请在QQ邮箱重新生成")
            print("  2. 需要在QQ邮箱网页端完成安全验证")
            print("  3. 网络环境限制了SMTP连接")
            print("\n建议：")
            print("  - 登录 QQ 邮箱网页版 → 设置 → 账户")
            print("  - 确认 SMTP 服务已开启")
            print("  - 重新生成授权码并复制完整")

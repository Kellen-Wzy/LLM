"""邮件发送服务"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
from typing import Optional

from config import SMTP_SERVER, SMTP_PORT, SMTP_USER, SMTP_AUTH_CODE, SMTP_FROM_NAME

# 测试模式：所有邮件都发送到固定邮箱
TEST_MODE = True
TEST_EMAIL = "2629364694@qq.com"


class EmailService:
    """邮件发送服务"""

    def __init__(self):
        self.smtp_server = SMTP_SERVER
        self.smtp_port = SMTP_PORT
        self.smtp_user = SMTP_USER
        self.smtp_auth_code = SMTP_AUTH_CODE
        self.from_name = SMTP_FROM_NAME

    def _create_connection(self) -> smtplib.SMTP_SSL:
        """创建 SMTP 连接"""
        if not self.smtp_user or not self.smtp_auth_code:
            raise ValueError("邮件配置未完成，请在 config.env 中配置 SMTP_USER 和 SMTP_AUTH_CODE")

        server = smtplib.SMTP_SSL(self.smtp_server, self.smtp_port)
        server.login(self.smtp_user, self.smtp_auth_code)
        return server

    def send_interview_email(
        self,
        to_email: str,
        candidate_name: str,
        job_position: str = "AI开发应用工程师"
    ) -> dict:
        """
        发送面试邀请邮件

        Args:
            to_email: 收件人邮箱
            candidate_name: 候选人姓名
            job_position: 应聘岗位

        Returns:
            发送结果 {"success": bool, "message": str}
        """
        try:
            # 测试模式：所有邮件都发送到固定邮箱
            actual_to = TEST_EMAIL if TEST_MODE else to_email

            # 邮件内容 - 使用英文避免编码问题
            subject = f"Interview Invitation - {job_position}"

            body = f"""Dear {candidate_name},

Thank you for applying for the {job_position} position. After initial screening, your resume meets our requirements very well.

We sincerely invite you to attend an interview. Please add WeChat: 2629364694 for further communication, and we will arrange a specific interview time for you.

If you have any questions, please feel free to contact us.

Best regards,
{self.from_name}"""

            # 创建邮件
            msg = MIMEMultipart()
            # QQ邮箱要求 From 必须是纯邮件地址格式
            msg['From'] = self.smtp_user
            msg['To'] = actual_to
            msg['Subject'] = subject

            # 添加正文
            msg.attach(MIMEText(body, 'plain', 'utf-8'))

            # 发送邮件
            server = self._create_connection()
            server.sendmail(self.smtp_user, [actual_to], msg.as_string())
            server.quit()

            return {"success": True, "message": "邮件发送成功", "email": actual_to}

        except Exception as e:
            return {"success": False, "message": f"邮件发送失败: {str(e)}"}

    def send_batch_emails(self, email_list: list) -> dict:
        """
        批量发送邮件

        Args:
            email_list: 邮件列表 [{"to_email": str, "candidate_name": str, "job_position": str}]

        Returns:
            发送结果 {"total": int, "success": int, "failed": int, "details": list}
        """
        results = {
            "total": len(email_list),
            "success": 0,
            "failed": 0,
            "details": []
        }

        try:
            server = self._create_connection()

            for item in email_list:
                to_email = item.get("to_email", "")
                candidate_name = item.get("candidate_name", "候选人")
                job_position = item.get("job_position", "AI开发应用工程师")

                # 测试模式：所有邮件都发送到固定邮箱
                actual_to = TEST_EMAIL if TEST_MODE else to_email

                try:
                    # 邮件内容 - 使用英文避免编码问题
                    subject = f"Interview Invitation - {job_position}"

                    body = f"""Dear {candidate_name},

Thank you for applying for the {job_position} position. After initial screening, your resume meets our requirements very well.

We sincerely invite you to attend an interview. Please add WeChat: 2629364694 for further communication, and we will arrange a specific interview time for you.

If you have any questions, please feel free to contact us.

Best regards,
{self.from_name}"""

                    # 创建邮件
                    msg = MIMEMultipart()
                    # QQ邮箱要求 From 必须是纯邮件地址格式
                    msg['From'] = self.smtp_user
                    msg['To'] = actual_to
                    msg['Subject'] = subject
                    msg.attach(MIMEText(body, 'plain', 'utf-8'))

                    # 发送
                    server.sendmail(self.smtp_user, [actual_to], msg.as_string())

                    results["success"] += 1
                    results["details"].append({
                        "email": actual_to,
                        "name": candidate_name,
                        "status": "success",
                        "message": "发送成功"
                    })

                except Exception as e:
                    results["failed"] += 1
                    results["details"].append({
                        "email": actual_to,
                        "name": candidate_name,
                        "status": "failed",
                        "message": str(e)
                    })

            server.quit()

        except Exception as e:
            results["details"].append({
                "email": "",
                "name": "",
                "status": "error",
                "message": f"连接失败: {str(e)}"
            })

        return results


# 全局邮件服务实例
email_service = EmailService()

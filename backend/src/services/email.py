import httpx
import structlog

from src.config import settings

logger = structlog.get_logger()


class EmailService:
    async def send_review_notification(
        self,
        to_email: str,
        pr_title: str,
        pr_number: int,
        repo_full_name: str,
        findings_by_severity: dict[str, int],
        pr_url: str,
    ) -> bool:
        if not settings.RESEND_API_KEY:
            return False

        severity_rows = "".join(
            f"<tr><td style='padding:4px 12px;color:#94a3b8;'>{sev}</td>"
            f"<td style='padding:4px 12px;color:#e2e8f0;font-weight:600;'>{count}</td></tr>"
            for sev, count in sorted(findings_by_severity.items())
        )

        total = sum(findings_by_severity.values())
        subject = f"[Code Review] {repo_full_name} PR #{pr_number}: {total} finding{'s' if total != 1 else ''}"

        html = f"""
        <div style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;max-width:600px;margin:0 auto;background:#0f172a;color:#e2e8f0;padding:32px;border-radius:12px;">
            <h2 style="color:#818cf8;margin:0 0 8px;">AI Code Review Complete</h2>
            <p style="color:#94a3b8;margin:0 0 24px;font-size:14px;">
                <strong>{repo_full_name}</strong> — PR #{pr_number}
            </p>
            <table style="width:100%;border-collapse:collapse;background:#1e293b;border-radius:8px;overflow:hidden;margin-bottom:24px;">
                <thead>
                    <tr style="border-bottom:1px solid #334155;">
                        <th style="padding:8px 12px;text-align:left;color:#64748b;font-size:12px;text-transform:uppercase;">Severity</th>
                        <th style="padding:8px 12px;text-align:left;color:#64748b;font-size:12px;text-transform:uppercase;">Count</th>
                    </tr>
                </thead>
                <tbody>{severity_rows}</tbody>
            </table>
            <a href="{pr_url}" style="display:inline-block;background:#6366f1;color:white;text-decoration:none;padding:10px 24px;border-radius:6px;font-size:14px;font-weight:500;">
                View Pull Request
            </a>
            <p style="color:#475569;font-size:12px;margin-top:24px;">
                Sent by Autonomous Code Review Agent
            </p>
        </div>
        """

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.resend.com/emails",
                    headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
                    json={
                        "from": settings.FROM_EMAIL,
                        "to": [to_email],
                        "subject": subject,
                        "html": html,
                    },
                    timeout=10.0,
                )
                if response.status_code >= 400:
                    logger.warning("email_send_failed", status=response.status_code, body=response.text[:200])
                    return False
                logger.info("email_sent", to=to_email, pr=pr_number)
                return True
        except Exception as e:
            logger.warning("email_send_error", error=str(e))
            return False

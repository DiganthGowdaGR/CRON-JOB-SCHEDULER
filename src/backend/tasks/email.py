import asyncio
import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any, List
from .base import BaseTaskHandler, TaskResult
from ..models import Job
from ..schemas import EmailConfig
from ..utils import create_job_log_file, write_job_log


class EmailHandler(BaseTaskHandler):
    """Handler for email sending tasks"""
    
    def __init__(self):
        super().__init__()
        self.task_type = "email_send"
    
    async def execute(self, job: Job) -> TaskResult:
        """Execute email sending task"""
        start_time = datetime.now()
        log_path = create_job_log_file(job.id)
        
        try:
            # Validate and parse configuration
            config = EmailConfig(**job.config)
            
            write_job_log(log_path, f"Starting email send to {len(config.to)} recipients")
            
            # Create email message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = config.subject
            msg['From'] = config.username
            msg['To'] = ', '.join(config.to)
            
            if config.cc:
                msg['Cc'] = ', '.join(config.cc)
            
            # Add email body
            if config.is_html:
                body_part = MIMEText(config.body, 'html')
            else:
                body_part = MIMEText(config.body, 'plain')
            
            msg.attach(body_part)
            
            # Prepare recipient list
            recipients = config.to.copy()
            if config.cc:
                recipients.extend(config.cc)
            if config.bcc:
                recipients.extend(config.bcc)
            
            write_job_log(log_path, f"Connecting to SMTP server: {config.smtp_host}:{config.smtp_port}")
            
            # Connect to SMTP server and send email
            with smtplib.SMTP(config.smtp_host, config.smtp_port) as server:
                server.starttls()  # Enable TLS encryption
                server.login(config.username, config.password)
                
                write_job_log(log_path, "SMTP authentication successful")
                
                # Send email
                server.send_message(msg, to_addrs=recipients)
                
                write_job_log(log_path, f"Email sent successfully to {len(recipients)} recipients")
            
            # Prepare result data
            result_data = {
                "recipients_count": len(recipients),
                "to": config.to,
                "cc": config.cc or [],
                "bcc": config.bcc or [],
                "subject": config.subject,
                "body_length": len(config.body),
                "is_html": config.is_html,
                "smtp_host": config.smtp_host,
                "smtp_port": config.smtp_port
            }
            
            # Calculate duration
            end_time = datetime.now()
            duration = self._calculate_duration(start_time, end_time)
            
            return self._create_success_result(
                result_data=result_data,
                duration=duration,
                log_path=log_path
            )
            
        except smtplib.SMTPAuthenticationError as e:
            error_msg = f"SMTP authentication failed: {str(e)}"
            write_job_log(log_path, f"ERROR: {error_msg}")
            
            end_time = datetime.now()
            duration = self._calculate_duration(start_time, end_time)
            
            return self._create_error_result(
                error_message=error_msg,
                duration=duration,
                log_path=log_path
            )
            
        except smtplib.SMTPConnectError as e:
            error_msg = f"SMTP connection failed: {str(e)}"
            write_job_log(log_path, f"ERROR: {error_msg}")
            
            end_time = datetime.now()
            duration = self._calculate_duration(start_time, end_time)
            
            return self._create_error_result(
                error_message=error_msg,
                duration=duration,
                log_path=log_path
            )
            
        except smtplib.SMTPException as e:
            error_msg = f"SMTP error: {str(e)}"
            write_job_log(log_path, f"ERROR: {error_msg}")
            
            end_time = datetime.now()
            duration = self._calculate_duration(start_time, end_time)
            
            return self._create_error_result(
                error_message=error_msg,
                duration=duration,
                log_path=log_path
            )
            
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            write_job_log(log_path, f"ERROR: {error_msg}")
            
            end_time = datetime.now()
            duration = self._calculate_duration(start_time, end_time)
            
            return self._create_error_result(
                error_message=error_msg,
                duration=duration,
                log_path=log_path
            )
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate email configuration"""
        try:
            # Use Pydantic model for validation
            email_config = EmailConfig(**config)
            
            # Additional validation
            if not email_config.smtp_host:
                raise ValueError("SMTP host is required")
            
            if not email_config.username:
                raise ValueError("SMTP username is required")
            
            if not email_config.password:
                raise ValueError("SMTP password is required")
            
            if not email_config.to:
                raise ValueError("At least one recipient email is required")
            
            # Validate email addresses format (basic validation)
            import re
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            
            for email in email_config.to:
                if not re.match(email_pattern, email):
                    raise ValueError(f"Invalid email address: {email}")
            
            if email_config.cc:
                for email in email_config.cc:
                    if not re.match(email_pattern, email):
                        raise ValueError(f"Invalid CC email address: {email}")
            
            if email_config.bcc:
                for email in email_config.bcc:
                    if not re.match(email_pattern, email):
                        raise ValueError(f"Invalid BCC email address: {email}")
            
            if not email_config.subject.strip():
                raise ValueError("Email subject cannot be empty")
            
            if not email_config.body.strip():
                raise ValueError("Email body cannot be empty")
            
            return True
            
        except Exception as e:
            raise ValueError(f"Invalid email configuration: {str(e)}")
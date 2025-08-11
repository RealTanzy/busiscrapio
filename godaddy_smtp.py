"""
GoDaddy SMTP Email Utility
Provides email sending functionality using GoDaddy's SMTP servers.
"""

import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Optional
import logging
from config import config_manager

logger = logging.getLogger(__name__)


class GoDaddySMTPClient:
    """GoDaddy SMTP client for sending emails."""
    
    def __init__(self):
        """Initialize the GoDaddy SMTP client with configuration."""
        self.config = config_manager.get_godaddy_smtp_config()
        self.smtp_server = self.config.smtp_server
        self.port = self.config.smtp_port
        self.sender_email = self.config.sender_email
        self.password = self.config.sender_password
        self.sender_name = self.config.sender_name
        self.use_ssl = self.config.use_ssl
    
    def send_email(
        self,
        recipient_email: str,
        subject: str,
        body: str,
        is_html: bool = False,
        cc_emails: Optional[List[str]] = None,
        bcc_emails: Optional[List[str]] = None
    ) -> bool:
        """
        Send an email using GoDaddy SMTP.
        
        Args:
            recipient_email: Primary recipient email address
            subject: Email subject
            body: Email body content
            is_html: Whether the body is HTML format
            cc_emails: List of CC email addresses
            bcc_emails: List of BCC email addresses
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            if not self._is_configured():
                logger.error("GoDaddy SMTP is not properly configured")
                return False
            
            # Create message
            message = MIMEMultipart()
            message["From"] = f"{self.sender_name} <{self.sender_email}>"
            message["To"] = recipient_email
            message["Subject"] = subject
            
            # Add CC recipients
            if cc_emails:
                message["Cc"] = ", ".join(cc_emails)
            
            # Attach body
            if is_html:
                message.attach(MIMEText(body, "html"))
            else:
                message.attach(MIMEText(body, "plain"))
            
            # Prepare recipient list
            recipients = [recipient_email]
            if cc_emails:
                recipients.extend(cc_emails)
            if bcc_emails:
                recipients.extend(bcc_emails)
            
            # Send email
            return self._send_message(message, recipients)
            
        except Exception as e:
            logger.error(f"Error sending email: {str(e)}")
            return False
    
    def _send_message(self, message: MIMEMultipart, recipients: List[str]) -> bool:
        """
        Send the email message using appropriate SMTP method.
        
        Args:
            message: The email message to send
            recipients: List of recipient email addresses
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            if self.use_ssl:
                # Use SSL (port 465)
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(self.smtp_server, self.port, context=context) as server:
                    server.login(self.sender_email, self.password)
                    server.sendmail(self.sender_email, recipients, message.as_string())
            else:
                # Use TLS (port 587)
                with smtplib.SMTP(self.smtp_server, self.port) as server:
                    server.starttls(context=ssl.create_default_context())
                    server.login(self.sender_email, self.password)
                    server.sendmail(self.sender_email, recipients, message.as_string())
            
            logger.info(f"Email sent successfully to {len(recipients)} recipients")
            return True
            
        except smtplib.SMTPAuthenticationError:
            logger.error("SMTP Authentication failed. Check email and password.")
            return False
        except smtplib.SMTPRecipientsRefused:
            logger.error("SMTP Recipients refused. Check recipient email addresses.")
            return False
        except smtplib.SMTPServerDisconnected:
            logger.error("SMTP Server disconnected. Check server settings.")
            return False
        except Exception as e:
            logger.error(f"SMTP Error: {str(e)}")
            return False
    
    def _is_configured(self) -> bool:
        """Check if GoDaddy SMTP is properly configured."""
        return bool(
            self.sender_email and 
            self.password and 
            self.smtp_server and 
            self.port
        )
    
    def test_connection(self) -> bool:
        """
        Test the SMTP connection and authentication.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            if not self._is_configured():
                logger.error("GoDaddy SMTP is not properly configured")
                return False
            
            if self.use_ssl:
                # Test SSL connection
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(self.smtp_server, self.port, context=context) as server:
                    server.login(self.sender_email, self.password)
            else:
                # Test TLS connection
                with smtplib.SMTP(self.smtp_server, self.port) as server:
                    server.starttls(context=ssl.create_default_context())
                    server.login(self.sender_email, self.password)
            
            logger.info("GoDaddy SMTP connection test successful")
            return True
            
        except Exception as e:
            logger.error(f"GoDaddy SMTP connection test failed: {str(e)}")
            return False


# Global instance
godaddy_smtp_client = GoDaddySMTPClient()


def send_godaddy_email(
    recipient_email: str,
    subject: str,
    body: str,
    is_html: bool = False,
    cc_emails: Optional[List[str]] = None,
    bcc_emails: Optional[List[str]] = None
) -> bool:
    """
    Convenience function to send email using GoDaddy SMTP.
    
    Args:
        recipient_email: Primary recipient email address
        subject: Email subject
        body: Email body content
        is_html: Whether the body is HTML format
        cc_emails: List of CC email addresses
        bcc_emails: List of BCC email addresses
        
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    return godaddy_smtp_client.send_email(
        recipient_email=recipient_email,
        subject=subject,
        body=body,
        is_html=is_html,
        cc_emails=cc_emails,
        bcc_emails=bcc_emails
    )


def test_godaddy_smtp_connection() -> bool:
    """
    Test the GoDaddy SMTP connection.
    
    Returns:
        bool: True if connection successful, False otherwise
    """
    return godaddy_smtp_client.test_connection()

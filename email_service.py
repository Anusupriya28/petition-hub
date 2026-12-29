
import os
import json
import uuid
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from email.utils import formataddr
from db_connection import get_user_by_id

# Free Gmail Configuration (No hosting required)
SENDER_EMAIL = "anusupriya.m@gmail.com" # Your free Gmail
SENDER_PASSWORD = "ljgs lrck ohyb phyo" # 16-character app password
#import os

#SENDER_EMAIL = "anusupriya.m@gmail.com"
#SENDER_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
SENDER_NAME = "Legal Solver"
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 465 # SSL port

# Load department emails from JSON file
def load_department_emails():
    """Load department email IDs from JSON file"""
    try:
        with open("department_emails.json", "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        print("Department emails file not found")
        # Create default department emails file
        default_departments = [
            {"department": "Women Protection Cell", "email": "wpc-department@gmail.com"},
            {"department": "Cyber Crime", "email": "cybercrime-department@gmail.com"},
            {"department": "Anti-Corruption Bureau", "email": "acb-department@gmail.com"},
            {"department": "Narcotics Control Bureau", "email": "ncb-department@gmail.com"}
        ]
        with open("department_emails.json", "w", encoding="utf-8") as file:
            json.dump(default_departments, file, indent=4)
        print("Created default department_emails.json file")
        return default_departments

def get_department_email(department_name):
    """Get email ID for a specific department"""
    departments = load_department_emails()
    for dept in departments:
        if dept["department"] == department_name:
            return dept["email"]
    return None

def send_email_gmail(recipient_email, subject, body, attachment_path=None):
    """Send email using free Gmail SMTP"""
    
    # Create message
    message = MIMEMultipart()
    message["From"] = formataddr((SENDER_NAME, SENDER_EMAIL))
    message["To"] = recipient_email
    message["Subject"] = subject
    message["Reply-To"] = SENDER_EMAIL
    
    # Attach HTML body
    message.attach(MIMEText(body, "html"))
    
    # Attach file if provided
    if attachment_path and os.path.exists(attachment_path):
        try:
            with open(attachment_path, "rb") as file:
                part = MIMEApplication(file.read(), Name=os.path.basename(attachment_path))
                part["Content-Disposition"] = f'attachment; filename="{os.path.basename(attachment_path)}"'
                message.attach(part)
                print(f"Attachment added: {os.path.basename(attachment_path)}")
        except Exception as e:
            print(f"Warning: Could not attach file - {e}")
    
    # Create secure SSL context
    context = ssl.create_default_context()
    
    try:
        # Connect to Gmail SMTP server
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT, context=context) as server:
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(message)
            print(f"✅ Email sent to {recipient_email}")
            return True
    except smtplib.SMTPAuthenticationError:
        print("❌ Authentication failed. Make sure:")
        print(" 1. You enabled 2-Step Verification in Google Account")
        print(" 2. You generated an App Password (not your regular password)")
        print(" 3. You're using the correct App Password")
        return False
    except Exception as e:
        print(f"❌ Error sending email: {str(e)}")
        return False

# [Keep all the create_email_body functions same as before]
def create_department_email_body(user_name, document_name, analysis_results, department, referral_id):
    """Create email body for department notification"""
    relevant_sections = [section for section in analysis_results if section.get("department") == department]
    
    html = f"""
    <html>
    <head><style>body {{ font-family: Arial; line-height: 1.6; }}</style></head>
    <body>
        <h2>New Legal Document - {department}</h2>
        <p>Document: <b>{document_name}</b></p>
        <p>Submitted by: <b>{user_name}</b></p>
        <p>Referral ID: <code>{referral_id}</code></p>
        
        <h3>Relevant IPC Sections:</h3>
    """
    
    for section in relevant_sections:
        description = section.get("display_description", section.get("description", {}).get("en", ""))
        html += f"""
        <div style="border-left: 3px solid #4b6cb7; padding-left: 10px; margin: 10px 0;">
            <h4>Section {section.get('section')} ({section.get('priority')})</h4>
            <p>{description}</p>
            <p><b>Action:</b> {section.get('suggestion', 'Review document')}</p>
        </div>
        """
    
    html += """
        <hr>
        <p><small>Automated email from Legal Solver System</small></p>
    </body>
    </html>
    """
    
    return html

def create_user_acknowledgment_email(user_name, document_name, departments, referral_id):
    """Create email body for user acknowledgment"""
    dept_list = "".join([f"<li>{dept}</li>" for dept in departments])
    
    html = f"""
    <html>
    <body>
        <h2>Document Submission Confirmation</h2>
        <p>Dear {user_name},</p>
        <p>Your document <b>"{document_name}"</b> has been submitted successfully.</p>
        
        <p><b>Forwarded to:</b></p>
        <ul>{dept_list}</ul>
        
        <p><b>Reference ID:</b> <code>{referral_id}</code></p>
        <p>Keep this ID for future reference.</p>
        
        <hr>
        <p><small>Legal Solver System - Automated Email</small></p>
    </body>
    </html>
    """
    
    return html

def send_emails_for_analysis(user_id, document_name, file_path, analysis_results):
    """Main function to send emails"""
    print(f"\n📧 Starting email process for: {document_name}")
    
    # Parse analysis results if needed
    if isinstance(analysis_results, str):
        try:
            analysis_results = json.loads(analysis_results)
        except:
            print("❌ Invalid analysis results format")
            return False, []
    
    # Generate referral ID
    referral_id = str(uuid.uuid4())[:8].upper()
    print(f"Referral ID: {referral_id}")
    
    # Get departments
    departments = set(section.get("department") for section in analysis_results if section.get("department"))
    print(f"Departments found: {list(departments)}")
    
    if not departments:
        print("⚠️ No departments detected")
        return False, []
    
    # Get user info
    user = get_user_by_id(user_id)
    if not user:
        print("❌ User not found")
        return False, []
    
    user_name = user.get("full_name") or user.get("name") or "User"
    user_email = user.get("email")
    
    sent_departments = []
    
    # Send to departments
    for dept in departments:
        dept_email = get_department_email(dept)
        if not dept_email:
            print(f"⚠️ No email for {dept}")
            continue
            
        body = create_department_email_body(user_name, document_name, analysis_results, dept, referral_id)
        subject = f"Legal Document - {referral_id} - {dept}"
        
        if send_email_gmail(dept_email, subject, body, file_path):
            sent_departments.append(dept)
    
    # Send acknowledgment to user
    if user_email and sent_departments:
        body = create_user_acknowledgment_email(user_name, document_name, sent_departments, referral_id)
        subject = f"Document Submission Confirmation - {referral_id}"
        send_email_gmail(user_email, subject, body)
    
    print(f"✅ Process complete. Sent to {len(sent_departments)} departments")
    return bool(sent_departments), sent_departments


# ============================================
# SETUP INSTRUCTIONS FOR FREE GMAIL
# ============================================
"""
HOW TO SET UP FREE GMAIL:

1. CREATE A FREE GMAIL ACCOUNT:
   - Go to gmail.com
   - Create new account: legal.solver.notifications@gmail.com

2. ENABLE 2-STEP VERIFICATION:
   - Login to Google Account
   - Security → 2-Step Verification → Turn ON

3. GENERATE APP PASSWORD:
   - Go to: myaccount.google.com/apppasswords
   - Select "Mail" and "Other (Custom name)"
   - Name: "Legal Solver App"
   - Click Generate
   - Copy the 16-character password

4. UPDATE CONFIGURATION:
   SENDER_EMAIL = "legal.solver.notifications@gmail.com"
   SENDER_PASSWORD = "your-16-char-app-password" # From step 3

5. TEST:
   Run: python test_email.py
"""

# Test script
if __name__ == "__main__":
    # Quick test
    test_body = """
    <html>
    <body>
        <h2>Test Email</h2>
        <p>Legal Solver email system is working!</p>
    </body>
    </html>
    """
    
    # Test without attachment
    success = send_email_gmail(
        recipient_email="anusupriya28@gmail.com",
        subject="Legal Solver Test",
        body=test_body
    )
    
    if success:
        print("🎉 Email system is working!")
    else:
        print("❌ Check configuration")

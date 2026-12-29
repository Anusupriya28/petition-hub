
import smtplib
import ssl


email = "anusupriya.m@gmail.com"
password = "ljgs lrck ohyb phyo"
if not password:
    print("GMAIL_APP_PASSWORD is missing")
    raise SystemExit

server = None

try:
    print("Connecting to Gmail...")

    server = smtplib.SMTP("smtp.gmail.com", 587, timeout=30)
    server.set_debuglevel(1)

    print("Connection established")

    server.ehlo()
    server.starttls(context=ssl.create_default_context())
    server.ehlo()

    print("TLS successful")
    print("Attempting Gmail authentication...")

    result = server.login(email, password)

    print("LOGIN SUCCESSFUL:", result)

except Exception as e:
    print("ERROR TYPE:", type(e).__name__)
    print("ERROR DETAILS:", str(e))

finally:
    if server:
        try:
            server.close()
        except Exception:
            pass

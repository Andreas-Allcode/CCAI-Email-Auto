#!/usr/bin/env python3
"""
AI-powered email sender using LinkedIn data and CCAI API.
"""

import asyncio
import os
import aiohttp
from datetime import datetime, timedelta
import pytz
from dotenv import load_dotenv
from linkedin_scraper import Person
from linkedin_mcp_server.error_handler import safe_get_driver

load_dotenv()


class AIEmailSender:
    def __init__(self):
        self.api_key = os.getenv("CCAI_API_KEY")
        self.client_id = os.getenv("CCAI_CLIENT_ID", "1231")
        self.email_url = os.getenv(
            "CCAI_EMAIL_URL", "https://email-campaigns-test-cloudcontactai.allcode.com"
        )

        if not self.api_key:
            raise ValueError("CCAI_API_KEY must be set in .env file")

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "*/*",
            "clientId": self.client_id,
            "accountId": "1223",
        }

    def generate_ai_email(self, profile_data, recipient_name):
        """Generate AI-customized email based on LinkedIn profile."""
        company = profile_data.get("company", "your company")
        title = profile_data.get("job_title", "your role")
        first_name = recipient_name.split()[0]

        if any(role in title.upper() for role in ["CEO", "FOUNDER", "CTO"]):
            subject = f"Quick question about {company}'s infrastructure"
            content = f"""<p>Hi {first_name},</p>

<p>I came across your profile and was impressed by your leadership at {company}.</p>

<p>As {title}, you probably understand the challenges of scaling technology infrastructure while maintaining operational efficiency.</p>

<p>We've helped companies like {company} streamline their cloud architecture and reduce operational costs by up to 40%.</p>

<p>Would you be open to a brief 15-minute call to discuss how we might help {company} with your technology initiatives?</p>

<p>Best regards,<br>
Andreas Garcia<br>
AllCode<br>
andreas@allcode.com<br>
(415) 890-6431</p>"""
        else:
            subject = f"Your work at {company}"
            content = f"""<p>Hi {first_name},</p>

<p>I noticed your experience as {title} at {company} and wanted to reach out.</p>

<p>Given your background in technology, you'd probably appreciate our approach to cloud-native architecture and DevOps automation.</p>

<p>We specialize in helping companies like {company} build more scalable, reliable infrastructure.</p>

<p>Would you have 15 minutes to discuss some of the technical challenges you're facing?</p>

<p>Best regards,<br>
Andreas Garcia<br>
AllCode<br>
andreas@allcode.com<br>
(415) 890-6431</p>"""

        return subject, content

    async def send_email(self, first_name, last_name, to_email, subject, message):
        """Send email via CCAI API."""
        try:
            pst = pytz.timezone("America/Los_Angeles")
            now = datetime.now(pst)
            scheduled_time = now + timedelta(minutes=2)

            campaign = {
                "subject": subject,
                "title": f"AI Email - {first_name}",
                "message": message,
                "senderEmail": os.getenv("SENDER_EMAIL", "andreas@allcode.com"),
                "replyEmail": os.getenv("SENDER_EMAIL", "andreas@allcode.com"),
                "senderName": os.getenv("SENDER_NAME", "Andreas Garcia"),
                "scheduledTimestamp": scheduled_time.isoformat(),
                "scheduledTimezone": "America/Los_Angeles",
                "accounts": [
                    {
                        "firstName": first_name,
                        "lastName": last_name,
                        "email": to_email,
                        "phone": "",
                    }
                ],
                "campaignType": "EMAIL",
                "addToList": "noList",
                "contactInput": "accounts",
                "fromType": "single",
                "senders": [],
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.email_url}/api/v1/campaigns",
                    headers=self.headers,
                    json=campaign,
                ) as response:
                    result = await response.json()
                    return {
                        "success": response.status in [200, 201],
                        "status_code": response.status,
                        "response": result,
                    }
        except Exception as e:
            return {"success": False, "error": str(e)}


async def send_ai_email(name, email, linkedin_url):
    """Send a single AI-generated email."""
    print(f"📤 Processing {name} ({email})")
    print(f"🔗 LinkedIn: {linkedin_url}")

    try:
        # Get LinkedIn profile
        print("📊 Scraping LinkedIn profile...")
        driver = safe_get_driver()
        person = Person(linkedin_url, driver=driver, close_on_complete=False)

        profile_data = {
            "name": person.name,
            "company": person.company,
            "job_title": person.job_title,
            "about": person.about,
        }

        print(
            f"✅ Profile: {profile_data.get('name', 'Unknown')} at {profile_data.get('company', 'Unknown')}"
        )

        # Generate AI email
        sender = AIEmailSender()
        subject, content = sender.generate_ai_email(profile_data, name)

        # Parse name
        name_parts = name.split()
        first_name = name_parts[0]
        last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""

        # Send email
        print("📧 Sending AI-generated email...")
        result = await sender.send_email(first_name, last_name, email, subject, content)

        if result["success"]:
            print("✅ Email sent successfully!")
            print(f"📧 Subject: {subject}")
        else:
            print(f"❌ Email failed: {result}")

    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    # Test with your own email
    asyncio.run(
        send_ai_email(
            name="Andreas Garcia",
            email="andreas@allcode.com",
            linkedin_url="https://www.linkedin.com/in/andreas-garcia-0a7963139",
        )
    )

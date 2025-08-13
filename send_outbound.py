#!/usr/bin/env python3
"""
Send outbound messages using CCAI with environment variables.
"""

import asyncio
import json
import os
import aiohttp
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class CCAPIClient:
    """Client for CCAI API integration."""
    
    def __init__(self):
        self.api_key = os.getenv("CCAI_API_KEY")
        self.client_id = os.getenv("CCAI_CLIENT_ID")
        self.email_url = os.getenv("CCAI_EMAIL_URL")
        self.core_url = os.getenv("CCAI_CORE_URL")
        
        if not self.api_key or not self.client_id:
            raise ValueError("CCAI_API_KEY and CCAI_CLIENT_ID must be set in .env file")
        
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "*/*",
            "clientId": self.client_id,
            "accountId": "1223"
        }
    
    async def send_email(self, first_name: str, last_name: str, to_email: str, subject: str, message: str, sender_email: str = None, reply_email: str = None, sender_name: str = None, title: str = None):
        """Send email via CCAI campaigns API."""
        try:
            from datetime import datetime, timedelta
            import pytz
            
            # Schedule for 4:30 PM PST tomorrow
            pst = pytz.timezone('America/Los_Angeles')
            tomorrow = datetime.now(pst) + timedelta(days=1)
            scheduled_time = tomorrow.replace(hour=16, minute=30, second=0, microsecond=0)
            
            campaign = {
                "subject": subject,
                "title": title or f"Email to {first_name}",
                "message": message,
                "senderEmail": sender_email or os.getenv("SENDER_EMAIL"),
                "replyEmail": reply_email or os.getenv("SENDER_EMAIL"),
                "senderName": sender_name or os.getenv("SENDER_NAME"),
                "scheduledTimestamp": scheduled_time.isoformat(),
                "scheduledTimezone": "America/Los_Angeles",
                "accounts": [{
                    "firstName": first_name,
                    "lastName": last_name,
                    "email": to_email,
                    "phone": ""
                }],
                "campaignType": "EMAIL",
                "addToList": "noList",
                "contactInput": "accounts",
                "fromType": "single",
                "senders": []
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.email_url}/api/v1/campaigns",
                    headers=self.headers,
                    json=campaign
                ) as response:
                    result = await response.json()
                    return {
                        "success": response.status in [200, 201],
                        "status_code": response.status,
                        "response": result
                    }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def send_sms(self, to_phone: str, message: str, from_phone: str = None):
        """Send SMS via CCAI."""
        try:
            payload = {
                "to": to_phone,
                "message": message,
                "from_phone": from_phone or os.getenv("SENDER_PHONE")
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.core_url}/api/v1/sms/send",
                    headers=self.headers,
                    json=payload
                ) as response:
                    result = await response.json()
                    return {
                        "success": response.status in [200, 201],
                        "status_code": response.status,
                        "response": result
                    }
        except Exception as e:
            return {"success": False, "error": str(e)}

async def send_batch_messages():
    """Send messages from outbound_results.json via CCAI."""
    
    # Load results
    results_file = "outbound_results.json"
    if not Path(results_file).exists():
        print(f"❌ Results file not found: {results_file}")
        print("Run batch_outbound.py first to generate messages")
        return
    
    with open(results_file, 'r', encoding='utf-8') as f:
        contacts = json.load(f)
    
    if not contacts:
        print("❌ No contacts found in results file")
        return
    
    print(f"📧 Sending messages for {len(contacts)} contacts via CCAI...")
    
    ccai_client = CCAPIClient()
    sent_emails = 0
    sent_sms = 0
    errors = []
    
    for i, contact in enumerate(contacts, 1):
        csv_data = contact["csv_data"]
        email_content = contact["generated_email"]
        sms_content = contact["generated_sms"]
        
        print(f"\n📤 Sending to {csv_data['name']} ({i}/{len(contacts)})")
        
        # Send email
        if csv_data.get("email"):
            try:
                # Extract subject and body from email content
                lines = email_content.split('\n')
                subject = lines[0].replace("Subject: ", "")
                body = '\n'.join(lines[2:])  # Skip subject and empty line
                
                # Parse name
                name_parts = csv_data["name"].split()
                first_name = name_parts[0] if name_parts else "Friend"
                last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""
                
                email_result = await ccai_client.send_email(
                    first_name=first_name,
                    last_name=last_name,
                    to_email=csv_data["email"],
                    subject=subject,
                    message=body,
                    title=f"Outbound Campaign - {first_name}"
                )
                
                if email_result["success"]:
                    print(f"✅ Email sent successfully")
                    sent_emails += 1
                else:
                    print(f"❌ Email failed: {email_result}")
                    errors.append(f"Email to {csv_data['name']}: {email_result}")
                    
            except Exception as e:
                print(f"❌ Email error: {e}")
                errors.append(f"Email to {csv_data['name']}: {e}")
        
        # Send SMS
        if csv_data.get("phone"):
            try:
                sms_result = await ccai_client.send_sms(
                    to_phone=csv_data["phone"],
                    message=sms_content
                )
                
                if sms_result["success"]:
                    print(f"✅ SMS sent successfully")
                    sent_sms += 1
                else:
                    print(f"❌ SMS failed: {sms_result}")
                    errors.append(f"SMS to {csv_data['name']}: {sms_result}")
                    
            except Exception as e:
                print(f"❌ SMS error: {e}")
                errors.append(f"SMS to {csv_data['name']}: {e}")
        
        # Small delay between contacts
        await asyncio.sleep(1)
    
    print(f"\n🎉 Campaign completed!")
    print(f"📧 Emails sent: {sent_emails}")
    print(f"📱 SMS sent: {sent_sms}")
    
    if errors:
        print(f"⚠️  Errors: {len(errors)}")
        for error in errors[:5]:  # Show first 5 errors
            print(f"   {error}")

if __name__ == "__main__":
    print("🚀 CCAI Message Sender")
    print("=" * 30)
    asyncio.run(send_batch_messages())
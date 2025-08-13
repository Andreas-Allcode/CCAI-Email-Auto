#!/usr/bin/env python3
"""Firefox LinkedIn + Bedrock Nova campaign system."""

import asyncio
import json
import os
import aiohttp
import time
from datetime import datetime, timedelta
import pytz
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.common.by import By
from ai_email_generator import AIEmailGenerator

load_dotenv()

class CCAPIClient:
    def __init__(self):
        self.api_key = os.getenv("CCAI_API_KEY")
        self.client_id = os.getenv("CCAI_CLIENT_ID")
        self.email_url = os.getenv("CCAI_EMAIL_URL")
        
        if not self.api_key or not self.client_id:
            raise ValueError("CCAI_API_KEY and CCAI_CLIENT_ID must be set in .env file")
        
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "*/*",
            "clientId": self.client_id,
            "accountId": "1223"
        }
    
    async def send_campaign_email(self, first_name, last_name, to_email, subject, message):
        try:
            pst = pytz.timezone('America/Los_Angeles')
            now = datetime.now(pst)
            scheduled_time = now + timedelta(minutes=2)
            
            campaign = {
                "subject": subject,
                "title": f"LinkedIn Campaign - {first_name}",
                "message": message,
                "senderEmail": os.getenv("SENDER_EMAIL", "andreas@allcode.com"),
                "replyEmail": os.getenv("SENDER_EMAIL", "andreas@allcode.com"),
                "senderName": os.getenv("SENDER_NAME", "Andreas Garcia"),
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

def scrape_linkedin_firefox(driver, linkedin_url):
    """Scrape LinkedIn profile using Firefox."""
    
    print(f"🔍 Scraping: {linkedin_url}")
    driver.get(linkedin_url)
    time.sleep(5)
    
    profile_data = {}
    
    # Get name
    try:
        h1_elements = driver.find_elements(By.TAG_NAME, "h1")
        for h1 in h1_elements:
            text = h1.text.strip()
            if text and len(text) > 2 and text != "LinkedIn":
                profile_data['name'] = text
                break
    except:
        profile_data['name'] = "Name not found"
    
    # Get headline/title - look for elements containing " at "
    try:
        # Find all elements with text containing " at "
        all_elements = driver.find_elements(By.XPATH, "//*[contains(text(), ' at ')]")
        
        for elem in all_elements:
            try:
                text = elem.text.strip()
                # Look for job title format like "Software Engineer at AllCode"
                if (" at " in text and 
                    len(text) < 100 and 
                    len(text) > 10 and
                    "Someone at" not in text and
                    "View" not in text):
                    profile_data['job_title'] = text
                    print(f"✅ Found job title: {text}")
                    break
            except:
                continue
        
        if 'job_title' not in profile_data:
            profile_data['job_title'] = "Title not found"
            
    except:
        profile_data['job_title'] = "Title not found"
    
    # Extract company from title
    try:
        title = profile_data.get('job_title', '')
        if " at " in title:
            profile_data['company'] = title.split(" at ")[-1].strip()
        elif " @ " in title:
            profile_data['company'] = title.split(" @ ")[-1].strip()
        else:
            profile_data['company'] = "Company not found"
    except:
        profile_data['company'] = "Company not found"
    
    profile_data['about'] = f"Professional at {profile_data.get('company', 'their company')}"
    
    return profile_data

async def run_firefox_campaign():
    """Run LinkedIn scraping + Bedrock Nova campaign with Firefox."""
    
    print("🦊 Firefox LinkedIn + Bedrock Nova Campaign")
    print("=" * 60)
    
    # Add your LinkedIn profiles and emails here
    campaign_contacts = [
        {
            "linkedin_url": "https://www.linkedin.com/in/andreas-garcia-0a7963139/",
            "email": "andreas@allcode.com"
        },
        {
            "linkedin_url": "https://www.linkedin.com/in/joelgarcia/",
            "email": "joel@allcode.com"
        }
        # Add more contacts here
    ]
    
    try:
        print("🦊 Starting Firefox...")
        options = Options()
        driver = webdriver.Firefox(options=options)
        
        print("🔐 Please log in to LinkedIn in Firefox...")
        driver.get("https://www.linkedin.com")
        input("Press Enter after logging in...")
        
        ccai_client = CCAPIClient()
        ai_generator = AIEmailGenerator()
        
        successful_emails = 0
        failed_emails = 0
        
        for i, contact in enumerate(campaign_contacts, 1):
            print(f"\n📤 Contact {i}/{len(campaign_contacts)}: {contact['linkedin_url']}")
            
            try:
                # Scrape LinkedIn profile
                profile_data = scrape_linkedin_firefox(driver, contact['linkedin_url'])
                print(f"✅ Scraped: {profile_data.get('name')} at {profile_data.get('company')}")
                
                # Generate AI email
                print("🤖 Generating Bedrock Nova email...")
                profile_info = ai_generator.format_profile_for_ai(profile_data)
                first_name = profile_data.get('name', 'Friend').split()[0]
                ai_email = await ai_generator.generate_ai_email(profile_info, first_name)
                
                # Parse email content
                lines = ai_email.split('\n')
                subject = lines[0].replace("Subject: ", "").replace("**", "")
                
                body_start = 1
                while body_start < len(lines) and not lines[body_start].strip():
                    body_start += 1
                
                body = '\n'.join(lines[body_start:])
                
                # Parse name for email
                name_parts = profile_data.get('name', 'Friend Friend').split()
                first_name_email = name_parts[0]
                last_name_email = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""
                
                # Send email
                print("📧 Sending email via CCAI...")
                result = await ccai_client.send_campaign_email(
                    first_name=first_name_email,
                    last_name=last_name_email,
                    to_email=contact["email"],
                    subject=subject,
                    message=body
                )
                
                if result["success"]:
                    print(f"✅ Email scheduled successfully!")
                    successful_emails += 1
                else:
                    print(f"❌ Email failed: {result}")
                    failed_emails += 1
                    
            except Exception as e:
                print(f"❌ Error processing contact: {e}")
                failed_emails += 1
            
            # Delay between contacts
            if i < len(campaign_contacts):
                print("⏳ Waiting 5 seconds before next contact...")
                await asyncio.sleep(5)
        
        print(f"\n🎉 Campaign completed!")
        print(f"✅ Successful emails: {successful_emails}")
        print(f"❌ Failed emails: {failed_emails}")
        print(f"📧 Check inboxes in about 2 minutes")
        
        input("Press Enter to close Firefox...")
        driver.quit()
        
    except Exception as e:
        print(f"❌ Campaign error: {e}")

if __name__ == "__main__":
    asyncio.run(run_firefox_campaign())
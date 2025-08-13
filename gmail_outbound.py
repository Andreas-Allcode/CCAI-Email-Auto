#!/usr/bin/env python3
"""
Gmail-style personalized outbound email generator using LinkedIn data.
Creates clean, personalized emails that look like they're coming from Gmail.
"""

import asyncio
import csv
import json
import random
from pathlib import Path
from linkedin_scraper import Person
from linkedin_mcp_server.error_handler import safe_get_driver

async def generate_gmail_outbound(limit=10):
    """Generate Gmail-style personalized emails using LinkedIn data."""
    
    # Find CSV file
    csv_files = list(Path(".").glob("AllCode*.csv"))
    if not csv_files:
        print("❌ No AllCode CSV file found")
        return
    
    csv_file = csv_files[0]
    print(f"📁 Processing: {csv_file}")
    
    driver = safe_get_driver()
    results = []
    
    with open(csv_file, 'r', encoding='utf-8', errors='ignore') as file:
        reader = csv.DictReader(file)
        all_rows = list(reader)
        
        # Filter contacts with LinkedIn profiles and emails
        valid_rows = [row for row in all_rows 
                     if row.get("Person Linkedin Url", "").strip() 
                     and row.get("Email", "").strip()]
        
        # Randomly select from valid contacts
        selected_rows = random.sample(valid_rows, min(limit, len(valid_rows)))
        print(f"📊 Found {len(valid_rows)} valid contacts, selecting {len(selected_rows)}")
        
        for row_num, row in enumerate(selected_rows, 1):
            linkedin_url = row.get("Person Linkedin Url", "").strip()
            first_name = row.get("First Name", "")
            last_name = row.get("Last Name", "")
            title = row.get("Title", "")
            email = row.get("Email", "")
            company = row.get("Company", "")
            
            full_name = f"{first_name} {last_name}".strip()
            
            print(f"\n👤 Contact {row_num}: {full_name} at {company}")
            
            try:
                # Check cache first
                cache_file = f"cache_{linkedin_url.split('/')[-2]}.json"
                if Path(cache_file).exists():
                    print("📋 Using cached profile...")
                    with open(cache_file, 'r') as f:
                        cached_data = json.load(f)
                    person_data = cached_data
                else:
                    print("🔍 Scraping LinkedIn profile...")
                    person = Person(linkedin_url, driver=driver, close_on_complete=False)
                    
                    # Get recent activity/posts
                    recent_activity = ""
                    try:
                        print("📝 Checking recent activity...")
                        driver.get(linkedin_url + "recent-activity/all/")
                        import time
                        time.sleep(3)
                        
                        # Look for recent posts or activities
                        activities = driver.find_elements("css selector", "[data-id*='urn:li:activity']")[:2]
                        if activities:
                            for activity in activities:
                                try:
                                    text_elem = activity.find_element("css selector", ".feed-shared-text")
                                    if text_elem and text_elem.text:
                                        recent_activity = text_elem.text[:150] + "..."
                                        break
                                except:
                                    continue
                    except Exception as e:
                        print(f"⚠️ Could not fetch recent activity: {e}")
                    
                    # Cache the profile data
                    person_data = {
                        'name': person.name,
                        'company': person.company,
                        'job_title': person.job_title,
                        'about': person.about[:300] if person.about else "",
                        'recent_activity': recent_activity,
                        'experiences': [
                            {
                                'position_title': exp.position_title,
                                'institution_name': exp.institution_name,
                                'duration': exp.duration
                            } for exp in person.experiences[:2]
                        ] if person.experiences else []
                    }
                    
                    with open(cache_file, 'w') as f:
                        json.dump(person_data, f, indent=2)
                
                # Generate personalized Gmail-style email
                email_content = generate_personalized_email(
                    person_data, first_name, company, title
                )
                
                contact_result = {
                    "row_number": row_num,
                    "contact_info": {
                        "name": full_name,
                        "email": email,
                        "company": company,
                        "title": title
                    },
                    "linkedin_data": person_data,
                    "gmail_email": email_content
                }
                
                results.append(contact_result)
                print(f"✅ Email generated successfully!")
                
            except Exception as e:
                print(f"❌ Error processing {linkedin_url}: {e}")
                continue
    
    # Save results
    output_file = "gmail_outbound_results.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\n🎉 Gmail outbound generation complete!")
    print(f"📊 Generated {len(results)} personalized emails")
    print(f"💾 Results saved to: {output_file}")
    
    # Display sample email
    if results:
        print(f"\n📧 Sample Email for {results[0]['contact_info']['name']}:")
        print("=" * 80)
        print(results[0]['gmail_email'])
        print("=" * 80)
    
    return results

def generate_personalized_email(person_data, first_name, company, title):
    """Generate a personalized Gmail-style email based on LinkedIn data."""
    
    name = person_data.get('name', first_name)
    linkedin_company = person_data.get('company', company)
    job_title = person_data.get('job_title', title)
    about = person_data.get('about', '')
    recent_activity = person_data.get('recent_activity', '')
    experiences = person_data.get('experiences', [])
    
    # Create personalization hooks
    personalization_hooks = []
    
    # Hook 1: Recent activity
    if recent_activity:
        personalization_hooks.append(f"I saw your recent post about {recent_activity.lower()}")
    
    # Hook 2: About section insights
    if about:
        if 'aws' in about.lower() or 'cloud' in about.lower():
            personalization_hooks.append(f"I noticed your experience with cloud technologies")
        elif 'security' in about.lower():
            personalization_hooks.append(f"I see you're focused on security solutions")
        elif 'engineering' in about.lower() or 'development' in about.lower():
            personalization_hooks.append(f"I'm impressed by your engineering background")
    
    # Hook 3: Job title/role
    if job_title:
        if 'ceo' in job_title.lower() or 'founder' in job_title.lower():
            personalization_hooks.append(f"As a {job_title.lower()}, you probably understand the challenges of scaling technology")
        elif 'engineering' in job_title.lower():
            personalization_hooks.append(f"Given your role as {job_title}, you likely deal with complex technical challenges")
        elif 'manager' in job_title.lower() or 'director' in job_title.lower():
            personalization_hooks.append(f"In your role as {job_title}, you're probably looking for ways to optimize your team's efficiency")
    
    # Hook 4: Company context
    if linkedin_company and linkedin_company != company:
        personalization_hooks.append(f"I see you're at {linkedin_company}")
    
    # Select the best personalization hook
    opening_line = random.choice(personalization_hooks) if personalization_hooks else f"I came across your profile at {company}"
    
    # Generate subject line variations
    subject_options = [
        f"Quick question about {company}'s tech stack",
        f"AWS solutions for {company}",
        f"{name} - potential collaboration?",
        f"Helping {company} with cloud infrastructure",
        f"Quick chat about your AWS needs?"
    ]
    
    subject = random.choice(subject_options)
    
    # Generate email body with natural personalization
    email_templates = [
        f"""Subject: {subject}

Hi {name},

{opening_line} and thought you might be interested in what we're doing at AllCode.

We specialize in AWS cloud solutions and have helped companies like {company} streamline their infrastructure and reduce costs by up to 40%.

Would you be open to a brief 15-minute call to discuss how we might be able to help {company} with your cloud initiatives?

Best regards,
Andreas Garcia
AllCode
andreas@allcode.com
(415) 890-6431""",

        f"""Subject: {subject}

Hi {name},

Hope you're doing well! {opening_line} and wanted to reach out.

At AllCode, we've been helping companies in your space optimize their AWS infrastructure. Given what {company} is doing, I think there could be some interesting opportunities to collaborate.

Would you have 15 minutes this week for a quick call?

Thanks,
Andreas Garcia
AllCode
andreas@allcode.com
(415) 890-6431""",

        f"""Subject: {subject}

{name},

{opening_line} and was impressed by what you're building at {company}.

I'm Andreas from AllCode - we specialize in AWS cloud solutions and have worked with several companies in your industry to help them scale more efficiently.

Worth a quick conversation to see if there's a fit?

Best,
Andreas Garcia
AllCode
andreas@allcode.com
(415) 890-6431"""
    ]
    
    return random.choice(email_templates)

if __name__ == "__main__":
    print("🚀 Gmail-Style LinkedIn Outbound Generator")
    print("=" * 50)
    
    # Generate personalized emails for 10 contacts
    asyncio.run(generate_gmail_outbound(limit=10))
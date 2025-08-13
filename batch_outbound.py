#!/usr/bin/env python3
"""
Complete batch outbound automation for AllCode CSV.
"""

import asyncio
import csv
import json
import random
from pathlib import Path
from linkedin_scraper import Person
from linkedin_mcp_server.error_handler import safe_get_driver

async def process_batch_outbound(limit=5):
    """Process multiple contacts from CSV and generate outbound messages."""
    
    # Find CSV file
    csv_files = list(Path(".").glob("AllCode*.csv"))
    if not csv_files:
        print("❌ No AllCode CSV file found")
        return
    
    csv_file = csv_files[0]
    print(f"📁 Processing: {csv_file}")
    
    driver = safe_get_driver()
    results = []
    updated_rows = []
    
    with open(csv_file, 'r', encoding='utf-8', errors='ignore') as file:
        reader = csv.DictReader(file)
        all_rows = list(reader)
        
        # Filter contacts with LinkedIn profiles first
        linkedin_rows = [row for row in all_rows if row.get("Person Linkedin Url", "").strip()]
        
        # Randomly select from contacts with LinkedIn profiles
        selected_rows = random.sample(linkedin_rows, min(limit, len(linkedin_rows)))
        print(f"📊 Found {len(linkedin_rows)} contacts with LinkedIn profiles, selecting {len(selected_rows)}")
        
        for row_num, row in enumerate(selected_rows, 1):
                
            linkedin_url = row.get("Person Linkedin Url", "").strip()
            first_name = row.get("First Name", "")
            last_name = row.get("Last Name", "")
            title = row.get("Title", "")
            email = row.get("Email", "")
            phone = row.get("Work Direct Phone", "")
            company = row.get("Company", "")
            
            full_name = f"{first_name} {last_name}".strip()
            
            print(f"\n👤 Contact {row_num}: {full_name} at {company}")
            
            # Skip if no LinkedIn URL (shouldn't happen with filtered selection)
            if not linkedin_url:
                print("⚠️  No LinkedIn URL - skipping")
                continue
                
            try:
                # Check cache first
                cache_file = f"cache_{linkedin_url.split('/')[-2]}.json"
                if Path(cache_file).exists():
                    print("📋 Using cached profile...")
                    with open(cache_file, 'r') as f:
                        cached_data = json.load(f)
                    person = type('Person', (), cached_data)()
                else:
                    print("🔍 Scraping LinkedIn profile...")
                    person = Person(linkedin_url, driver=driver, close_on_complete=False)
                    
                    # Get recent post
                    recent_post = ""
                    try:
                        print("📝 Fetching recent post...")
                        driver.get(linkedin_url + "recent-activity/all/")
                        import time
                        time.sleep(3)
                        posts = driver.find_elements("css selector", "[data-id*='urn:li:activity']")[:1]
                        if posts:
                            post_text = posts[0].find_element("css selector", ".feed-shared-text").text[:200]
                            recent_post = post_text
                    except:
                        recent_post = ""
                    
                    # Cache the profile
                    cache_data = {
                        'name': person.name,
                        'company': person.company,
                        'job_title': person.job_title,
                        'about': person.about,
                        'recent_post': recent_post,
                        'experiences': [{'position_title': exp.position_title, 'institution_name': exp.institution_name} for exp in person.experiences[:3]] if person.experiences else []
                    }
                    with open(cache_file, 'w') as f:
                        json.dump(cache_data, f)
                    person.recent_post = recent_post
                
                # Generate personalized HTML email based on recent post
                recent_exp = f"your role as {title} at {company}" if title else f"your work at {company}"
                
                # Use recent post for personalization
                post_reference = ""
                aws_connection = ""
                if hasattr(person, 'recent_post') and person.recent_post:
                    post_reference = f"I noticed your recent post about {person.recent_post[:100]}..."
                    aws_connection = "Given your insights, I think you'd be interested in how AllCode's AWS solutions could amplify your impact."
                else:
                    post_reference = f"I came across your profile and was impressed by {recent_exp if recent_exp else f'your work at {person.company or company}'}."
                    aws_connection = "I believe there might be some interesting synergies between what you're doing and our AWS cloud initiatives."
                
                email_content = f"""Subject: Your recent insights + AWS opportunities

<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
        .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
        .highlight {{ color: #667eea; font-weight: bold; }}
        .signature {{ margin-top: 30px; padding-top: 20px; border-top: 2px solid #eee; }}
        .logo {{ font-size: 24px; font-weight: bold; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="logo">AllCode</div>
            <p>AWS Cloud Solutions & Development</p>
        </div>
        <div class="content">
            <p>Hi <span class="highlight">{person.name or full_name}</span>,</p>
            
            <p>{post_reference}</p>
            
            <p>I'm <strong>Andreas</strong> from <strong>AllCode</strong>. {aws_connection}</p>
            
            <p>Would you be open to a brief conversation to explore potential collaboration opportunities?</p>
            
            <div class="signature">
                <p><strong>Thanks,</strong></p>
                <p><strong>Andreas Garcia</strong><br>
                Account Executive<br>
                <a href="https://allcode.com" style="color: #667eea;">AllCode</a><br>
                <a href="https://linkedin.com/in/andreas-garcia" style="color: #667eea;">LinkedIn Profile</a><br>
                <a href="tel:+14158906431" style="color: #667eea;">(415) 890-6431</a><br>
                <a href="mailto:andreas@allcode.com" style="color: #667eea;">andreas@allcode.com</a><br>
                101 Montgomery Street<br>
                San Francisco, CA 94104</p>
            </div>
        </div>
    </div>
</body>
</html>"""

                # Generate SMS
                sms_content = f"Hi {person.name or first_name}, Andreas from AllCode. Saw your profile at {company} - would love to connect about potential AWS cloud synergies. Worth a quick chat?"
                
                contact_result = {
                    "row_number": row_num,
                    "csv_data": {
                        "name": full_name,
                        "email": email,
                        "phone": phone,
                        "company": company
                    },
                    "linkedin_profile": {
                        "name": person.name,
                        "company": person.company,
                        "title": title,
                        "about": person.about[:200] if person.about else "",
                        "url": linkedin_url
                    },
                    "generated_email": email_content,
                    "generated_sms": sms_content
                }
                
                results.append(contact_result)
                updated_rows.append(row)
                print(f"✅ Profile processed successfully!")
                
            except Exception as e:
                print(f"❌ Error processing {linkedin_url}: {e}")
                # Still add to updated rows if we found a LinkedIn URL
                if "Person Linkedin Url" in row and row["Person Linkedin Url"]:
                    updated_rows.append(row)
                continue
    
    # Save results
    output_file = "outbound_results.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    # Save updated CSV with found LinkedIn profiles
    if updated_rows:
        updated_csv = "updated_contacts.csv"
        with open(updated_csv, 'w', newline='', encoding='utf-8') as f:
            if updated_rows:
                writer = csv.DictWriter(f, fieldnames=updated_rows[0].keys())
                writer.writeheader()
                writer.writerows(updated_rows)
        print(f"📄 Updated CSV saved to: {updated_csv}")
    
    print(f"\n🎉 Batch processing complete!")
    print(f"📊 Processed {len(results)} contacts successfully")
    print(f"💾 Results saved to: {output_file}")
    print(f"🔗 LinkedIn profiles found for {len(updated_rows)} contacts")
    
    # Display sample results
    if results:
        print(f"\n📧 Sample Email for {results[0]['linkedin_profile']['name']}:")
        print("=" * 60)
        print(results[0]['generated_email'])
        print("=" * 60)
        
        print(f"\n📱 Sample SMS:")
        print(results[0]['generated_sms'])
    
    return results

if __name__ == "__main__":
    print("🚀 AllCode Batch Outbound Automation")
    print("=" * 50)
    
    # Process 10 random contacts
    asyncio.run(process_batch_outbound(limit=10))
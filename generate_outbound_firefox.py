#!/usr/bin/env python3
"""Generate AI outbound emails using Firefox LinkedIn scraping + Bedrock Nova."""

import asyncio
import json
import csv
import time
import random
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.common.by import By
from ai_email_generator import AIEmailGenerator
from ccai_contacts import CCAIContactsFetcher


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
                profile_data["name"] = text
                break
    except Exception:
        profile_data["name"] = "Name not found"

    # Get headline/title
    try:
        all_elements = driver.find_elements(By.XPATH, "//*[contains(text(), ' at ')]")

        for elem in all_elements:
            try:
                text = elem.text.strip()
                if (
                    " at " in text
                    and len(text) < 100
                    and len(text) > 10
                    and "Someone at" not in text
                    and "View" not in text
                ):
                    profile_data["job_title"] = text
                    break
            except Exception:
                continue

        if "job_title" not in profile_data:
            profile_data["job_title"] = "Title not found"

    except Exception:
        profile_data["job_title"] = "Title not found"

    # Extract company
    try:
        title = profile_data.get("job_title", "")
        if " at " in title:
            profile_data["company"] = title.split(" at ")[-1].strip()
        elif " @ " in title:
            profile_data["company"] = title.split(" @ ")[-1].strip()
        else:
            profile_data["company"] = "Company not found"
    except Exception:
        profile_data["company"] = "Company not found"

    profile_data["about"] = (
        f"Professional at {profile_data.get('company', 'their company')}"
    )

    return profile_data


def load_contacts(source):
    """Load contacts from CSV file or CCAI."""
    if source.lower() == "ccai":
        print("📡 Fetching contacts from CCAI...")
        fetcher = CCAIContactsFetcher()
        contacts = fetcher.get_contacts()
        if not contacts:
            raise Exception("No contacts found in CCAI")
        return contacts
    else:
        # Load from CSV file
        contacts = []
        encodings = ["utf-8", "latin-1", "cp1252", "iso-8859-1"]

        for encoding in encodings:
            try:
                with open(source, "r", encoding=encoding) as f:
                    reader = csv.DictReader(f)
                    contacts = list(reader)
                    print(f"✅ Successfully read CSV with {encoding} encoding")
                    break
            except UnicodeDecodeError:
                continue

        if not contacts:
            raise Exception("Could not read CSV with any encoding")
        return contacts


async def generate_outbound_emails(source, min_successful=3):
    """Generate AI outbound emails from CSV or CCAI using Firefox + Bedrock Nova."""

    print("🦊 Firefox LinkedIn + Bedrock Nova Email Generator")
    print("=" * 60)

    # Load contacts
    try:
        contacts = load_contacts(source)

        # Shuffle contacts to get random selection
        random.shuffle(contacts)
        print(f"📊 Loaded {len(contacts)} contacts from {source}")
        print(f"🎯 Target: Find at least {min_successful} successful LinkedIn profiles")

    except Exception as e:
        print(f"❌ Error loading contacts: {e}")
        return

    # Start Firefox
    try:
        print("🦊 Starting Firefox...")
        options = Options()
        driver = webdriver.Firefox(options=options)

        print("🔐 Please log in to LinkedIn in Firefox...")
        driver.get("https://www.linkedin.com")
        input("Press Enter after logging in...")

        ai_generator = AIEmailGenerator()
        results = []
        processed_count = 0

        for contact in contacts:
            processed_count += 1
            print(
                f"\n📤 Contact {processed_count}: {contact.get('First Name', 'Unknown')} (Success: {len(results)}/{min_successful})"
            )

            try:
                # Get LinkedIn URL from contact
                linkedin_url = contact.get("Person Linkedin Url", "").strip()
                if not linkedin_url:
                    print("❌ No LinkedIn URL found, skipping LinkedIn scraping")
                    # Generate email without LinkedIn data
                    profile_data = {
                        "name": f"{contact.get('First Name', '')} {contact.get('Last Name', '')}".strip(),
                        "company": contact.get("Company", "their company"),
                        "job_title": contact.get("Title", "Professional"),
                        "about": f"Professional at {contact.get('Company', 'their company')}",
                    }
                else:
                    # Scrape LinkedIn profile
                    profile_data = scrape_linkedin_firefox(driver, linkedin_url)

                    # Check if scraping was successful
                    if (
                        profile_data.get("name") == "Name not found"
                        or profile_data.get("company") == "Company not found"
                        or profile_data.get("job_title") == "Title not found"
                    ):
                        print("⚠️ LinkedIn scraping failed, using contact data")
                        profile_data = {
                            "name": f"{contact.get('First Name', '')} {contact.get('Last Name', '')}".strip(),
                            "company": contact.get("Company", "their company"),
                            "job_title": contact.get("Title", "Professional"),
                            "about": f"Professional at {contact.get('Company', 'their company')}",
                        }
                    else:
                        print(
                            f"✅ Scraped: {profile_data.get('name')} at {profile_data.get('company')}"
                        )

                # Generate AI email
                print("🤖 Generating Bedrock Nova email...")
                profile_info = ai_generator.format_profile_for_ai(profile_data, contact)
                first_name = contact.get(
                    "First Name", profile_data.get("name", "Friend").split()[0]
                )
                ai_email = await ai_generator.generate_ai_email(
                    profile_info, first_name
                )

                # Store result
                result = {
                    "contact_info": {
                        "name": f"{contact.get('First Name', '')} {contact.get('Last Name', '')}".strip(),
                        "email": contact.get("Email", ""),
                        "company": profile_data.get(
                            "company", contact.get("Company", "")
                        ),
                        "title": profile_data.get(
                            "job_title", contact.get("Title", "")
                        ),
                        "linkedin_url": linkedin_url,
                    },
                    "ai_generated_email": ai_email,
                    "profile_data": profile_data,
                }

                results.append(result)
                print(f"✅ Generated email for {result['contact_info']['name']}")

                # Check if we've reached our target
                if len(results) >= min_successful:
                    print(
                        f"🎯 Target reached! Found {len(results)} successful profiles"
                    )
                    break

            except Exception as e:
                print(f"❌ Error processing contact: {e}")

            # Delay between contacts
            print("⏳ Waiting 3 seconds...")
            await asyncio.sleep(3)

            # Safety check to avoid infinite loop
            if processed_count >= len(contacts):
                print(f"⚠️ Reached end of CSV with {len(results)} successful profiles")
                break

        # Save results
        output_file = "ai_gmail_outbound_results.json"
        with open(output_file, "w") as f:
            json.dump(results, f, indent=2)

        print("\n🎉 Email generation completed!")
        print(
            f"✅ Generated {len(results)} emails from {processed_count} contacts processed"
        )
        print(f"💾 Saved to: {output_file}")
        print("📧 Run: uv run send_outbound_emails.py to send them")

        input("Press Enter to close Firefox...")
        driver.quit()

    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python generate_outbound_firefox.py <source> [limit]")
        print("Examples:")
        print("  python generate_outbound_firefox.py contacts.csv 10")
        print("  python generate_outbound_firefox.py ccai 5")
        sys.exit(1)

    source = sys.argv[1]
    min_successful = int(sys.argv[2]) if len(sys.argv) > 2 else 3

    asyncio.run(generate_outbound_emails(source, min_successful))

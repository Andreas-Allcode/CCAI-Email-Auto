# src/linkedin_mcp_server/tools/outbound.py
"""
Cold outbound automation tool for LinkedIn contacts.

Processes CSV files, scrapes LinkedIn profiles, and generates personalized
email and SMS messages for outbound campaigns.
"""

import csv
import logging
from typing import Any, Dict, List, Optional
from pathlib import Path

from fastmcp import FastMCP
from linkedin_scraper import Person

from linkedin_mcp_server.error_handler import handle_tool_error, safe_get_driver
from linkedin_mcp_server.ccai_integration import CCAPIClient

logger = logging.getLogger(__name__)


def register_outbound_tools(mcp: FastMCP) -> None:
    """
    Register outbound automation tools with the MCP server.

    Args:
        mcp (FastMCP): The MCP server instance
    """

    @mcp.tool()
    async def process_contacts_csv(
        csv_file_path: str,
        linkedin_column: str = "linkedin_url",
        name_column: str = "name",
        email_column: str = "email",
        phone_column: str = "phone",
        company_column: str = "company",
        limit: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Process contacts from CSV file and scrape LinkedIn profiles.

        Args:
            csv_file_path (str): Path to CSV file containing contacts
            linkedin_column (str): Column name containing LinkedIn URLs/usernames
            name_column (str): Column name containing contact names
            email_column (str): Column name containing email addresses
            phone_column (str): Column name containing phone numbers
            company_column (str): Column name containing company names
            limit (Optional[int]): Maximum number of contacts to process

        Returns:
            Dict[str, Any]: Processing results with scraped profiles and errors
        """
        try:
            csv_path = Path(csv_file_path)
            if not csv_path.exists():
                return {"error": f"CSV file not found: {csv_file_path}"}

            driver = safe_get_driver()
            results = []
            errors = []
            processed_count = 0

            with open(csv_path, 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                
                for row_num, row in enumerate(reader, 1):
                    if limit and processed_count >= limit:
                        break
                    
                    try:
                        # Extract contact info from CSV
                        linkedin_info = row.get(linkedin_column, "").strip()
                        if not linkedin_info:
                            errors.append(f"Row {row_num}: Missing LinkedIn URL/username")
                            continue

                        # Clean LinkedIn URL/username
                        if linkedin_info.startswith("https://www.linkedin.com/in/"):
                            username = linkedin_info.split("/in/")[1].rstrip("/")
                        elif linkedin_info.startswith("linkedin.com/in/"):
                            username = linkedin_info.split("/in/")[1].rstrip("/")
                        else:
                            username = linkedin_info

                        # Scrape LinkedIn profile
                        linkedin_url = f"https://www.linkedin.com/in/{username}/"
                        logger.info(f"Processing contact {processed_count + 1}: {linkedin_url}")
                        
                        person = Person(linkedin_url, driver=driver, close_on_complete=False)
                        
                        # Structure profile data
                        profile_data = {
                            "csv_row": row_num,
                            "csv_data": {
                                "name": row.get(name_column, ""),
                                "email": row.get(email_column, ""),
                                "phone": row.get(phone_column, ""),
                                "company": row.get(company_column, "")
                            },
                            "linkedin_profile": {
                                "name": person.name,
                                "about": person.about,
                                "company": person.company,
                                "job_title": person.job_title,
                                "experiences": [
                                    {
                                        "position_title": exp.position_title,
                                        "company": exp.institution_name,
                                        "from_date": exp.from_date,
                                        "to_date": exp.to_date,
                                        "duration": exp.duration,
                                        "location": exp.location,
                                        "description": exp.description,
                                    }
                                    for exp in person.experiences[:3]  # Limit to recent experiences
                                ],
                                "educations": [
                                    {
                                        "institution": edu.institution_name,
                                        "degree": edu.degree,
                                        "from_date": edu.from_date,
                                        "to_date": edu.to_date,
                                    }
                                    for edu in person.educations[:2]  # Limit to recent education
                                ],
                                "linkedin_url": linkedin_url
                            }
                        }
                        
                        results.append(profile_data)
                        processed_count += 1
                        
                    except Exception as e:
                        error_msg = f"Row {row_num}: Failed to process {linkedin_info} - {str(e)}"
                        errors.append(error_msg)
                        logger.error(error_msg)

            return {
                "success": True,
                "processed_count": processed_count,
                "total_contacts": len(results),
                "contacts": results,
                "errors": errors
            }

        except Exception as e:
            return handle_tool_error(e, "process_contacts_csv")

    @mcp.tool()
    async def generate_cold_email(
        contact_data: Dict[str, Any],
        sender_name: str,
        sender_company: str,
        email_template: str = "professional",
        custom_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate personalized cold outbound email.

        Args:
            contact_data (Dict[str, Any]): Contact data from process_contacts_csv
            sender_name (str): Your name
            sender_company (str): Your company name
            email_template (str): Template type (professional, casual, sales)
            custom_message (Optional[str]): Custom message to include

        Returns:
            Dict[str, Any]: Generated email content
        """
        try:
            csv_data = contact_data.get("csv_data", {})
            profile = contact_data.get("linkedin_profile", {})
            
            recipient_name = profile.get("name") or csv_data.get("name", "there")
            recipient_company = profile.get("company") or csv_data.get("company", "")
            recipient_title = profile.get("job_title", "")
            
            # Get recent experience for personalization
            recent_exp = ""
            experiences = profile.get("experiences", [])
            if experiences:
                exp = experiences[0]
                recent_exp = f"your role as {exp.get('position_title', '')} at {exp.get('company', '')}"

            # Template selection
            templates = {
                "professional": f"""Subject: Quick connection regarding {recipient_company}

Hi {recipient_name},

I came across your profile and was impressed by {recent_exp if recent_exp else f'your work at {recipient_company}'}. 

I'm {sender_name} from {sender_company}, and I believe there might be some interesting synergies between what you're doing and our work.

{custom_message or 'Would you be open to a brief conversation to explore potential collaboration opportunities?'}

Best regards,
{sender_name}
{sender_company}""",

                "casual": f"""Subject: Loved your background at {recipient_company}

Hey {recipient_name},

Hope you're doing well! I stumbled upon your LinkedIn profile and was really impressed by {recent_exp if recent_exp else f'your journey at {recipient_company}'}.

I'm {sender_name} from {sender_company}. {custom_message or 'Would love to connect and learn more about what you\'re working on.'}

Cheers,
{sender_name}""",

                "sales": f"""Subject: {recipient_company} + {sender_company} Partnership Opportunity

Hi {recipient_name},

I noticed {recent_exp if recent_exp else f'your leadership role at {recipient_company}'} and thought you might be interested in how {sender_company} is helping companies like yours.

{custom_message or 'Would you have 15 minutes for a quick call to discuss how we might be able to help you achieve your goals?'}

Best,
{sender_name}
{sender_company}"""
            }

            email_content = templates.get(email_template, templates["professional"])

            return {
                "success": True,
                "recipient_email": csv_data.get("email", ""),
                "subject": email_content.split('\n')[0].replace("Subject: ", ""),
                "body": '\n'.join(email_content.split('\n')[2:]),
                "full_email": email_content,
                "personalization_data": {
                    "recipient_name": recipient_name,
                    "recipient_company": recipient_company,
                    "recipient_title": recipient_title,
                    "recent_experience": recent_exp
                }
            }

        except Exception as e:
            return handle_tool_error(e, "generate_cold_email")

    @mcp.tool()
    async def generate_cold_sms(
        contact_data: Dict[str, Any],
        sender_name: str,
        sender_company: str,
        sms_template: str = "brief",
        custom_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate personalized cold outbound SMS.

        Args:
            contact_data (Dict[str, Any]): Contact data from process_contacts_csv
            sender_name (str): Your name
            sender_company (str): Your company name
            sms_template (str): Template type (brief, intro, meeting)
            custom_message (Optional[str]): Custom message to include

        Returns:
            Dict[str, Any]: Generated SMS content
        """
        try:
            csv_data = contact_data.get("csv_data", {})
            profile = contact_data.get("linkedin_profile", {})
            
            recipient_name = profile.get("name") or csv_data.get("name", "")
            recipient_company = profile.get("company") or csv_data.get("company", "")
            
            templates = {
                "brief": f"""Hi {recipient_name}, {sender_name} from {sender_company}. {custom_message or f'Saw your profile at {recipient_company} - would love to connect about potential synergies. Worth a quick chat?'}""",

                "intro": f"""Hi {recipient_name}! I'm {sender_name} from {sender_company}. {custom_message or f'Really impressed by your work at {recipient_company}. Would you be open to a brief conversation?'}""",

                "meeting": f"""Hi {recipient_name}, {sender_name} here from {sender_company}. {custom_message or f'I think there could be great opportunities between {recipient_company} and us. Free for a 15min call this week?'}"""
            }

            sms_content = templates.get(sms_template, templates["brief"])

            return {
                "success": True,
                "recipient_phone": csv_data.get("phone", ""),
                "message": sms_content,
                "character_count": len(sms_content),
                "personalization_data": {
                    "recipient_name": recipient_name,
                    "recipient_company": recipient_company
                }
            }

        except Exception as e:
            return handle_tool_error(e, "generate_cold_sms")

    @mcp.tool()
    async def batch_generate_outbound(
        contacts_data: List[Dict[str, Any]],
        sender_name: str,
        sender_company: str,
        email_template: str = "professional",
        sms_template: str = "brief",
        custom_email_message: Optional[str] = None,
        custom_sms_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate both email and SMS for multiple contacts.

        Args:
            contacts_data (List[Dict[str, Any]]): List of contact data from process_contacts_csv
            sender_name (str): Your name
            sender_company (str): Your company name
            email_template (str): Email template type
            sms_template (str): SMS template type
            custom_email_message (Optional[str]): Custom email message
            custom_sms_message (Optional[str]): Custom SMS message

        Returns:
            Dict[str, Any]: Batch generated messages
        """
        try:
            results = []
            errors = []

            for i, contact in enumerate(contacts_data):
                try:
                    # Generate email
                    email_result = await generate_cold_email(
                        contact, sender_name, sender_company, 
                        email_template, custom_email_message
                    )
                    
                    # Generate SMS
                    sms_result = await generate_cold_sms(
                        contact, sender_name, sender_company,
                        sms_template, custom_sms_message
                    )

                    results.append({
                        "contact_index": i,
                        "csv_row": contact.get("csv_row"),
                        "recipient_name": contact.get("linkedin_profile", {}).get("name", ""),
                        "email": email_result,
                        "sms": sms_result
                    })

                except Exception as e:
                    errors.append(f"Contact {i}: {str(e)}")

            return {
                "success": True,
                "generated_count": len(results),
                "messages": results,
                "errors": errors
            }

        except Exception as e:
            return handle_tool_error(e, "batch_generate_outbound")

    @mcp.tool()
    async def send_outbound_messages(
        messages_data: List[Dict[str, Any]],
        ccai_api_key: str,
        ccai_base_url: str = "https://api.ccai.com",
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
        from_phone: Optional[str] = None,
        send_emails: bool = True,
        send_sms: bool = True
    ) -> Dict[str, Any]:
        """
        Send generated outbound messages via CCAI.

        Args:
            messages_data (List[Dict[str, Any]]): Messages from batch_generate_outbound
            ccai_api_key (str): CCAI API key
            ccai_base_url (str): CCAI API base URL
            from_email (Optional[str]): Sender email address
            from_name (Optional[str]): Sender name
            from_phone (Optional[str]): Sender phone number
            send_emails (bool): Whether to send emails
            send_sms (bool): Whether to send SMS messages

        Returns:
            Dict[str, Any]: Sending results
        """
        try:
            ccai_client = CCAPIClient(ccai_api_key, ccai_base_url)
            results = []
            errors = []

            for message_data in messages_data:
                contact_result = {
                    "contact_index": message_data.get("contact_index"),
                    "recipient_name": message_data.get("recipient_name"),
                    "email_sent": False,
                    "sms_sent": False,
                    "email_result": None,
                    "sms_result": None
                }

                # Send email
                if send_emails and message_data.get("email", {}).get("recipient_email"):
                    try:
                        email_data = message_data["email"]
                        personalization = email_data.get("personalization_data", {})
                        first_name = personalization.get("recipient_name", "").split()[0] if personalization.get("recipient_name") else "Friend"
                        last_name = " ".join(personalization.get("recipient_name", "").split()[1:]) if len(personalization.get("recipient_name", "").split()) > 1 else ""
                        
                        email_result = await ccai_client.send_email(
                            first_name=first_name,
                            last_name=last_name,
                            to_email=email_data["recipient_email"],
                            subject=email_data["subject"],
                            message=email_data["body"],
                            sender_email=from_email or "noreply@allcode.com",
                            reply_email=from_email or "support@allcode.com",
                            sender_name=from_name or "AllCode Team",
                            title=f"Outbound Campaign - {first_name}"
                        )
                        contact_result["email_sent"] = email_result["success"]
                        contact_result["email_result"] = email_result
                    except Exception as e:
                        errors.append(f"Email failed for contact {message_data.get('contact_index')}: {str(e)}")

                # Send SMS
                if send_sms and message_data.get("sms", {}).get("recipient_phone"):
                    try:
                        sms_data = message_data["sms"]
                        personalization = sms_data.get("personalization_data", {})
                        first_name = personalization.get("recipient_name", "").split()[0] if personalization.get("recipient_name") else "Friend"
                        last_name = " ".join(personalization.get("recipient_name", "").split()[1:]) if len(personalization.get("recipient_name", "").split()) > 1 else ""
                        
                        sms_result = await ccai_client.send_sms(
                            first_name=first_name,
                            last_name=last_name,
                            to_phone=sms_data["recipient_phone"],
                            message=sms_data["message"],
                            sender_name=from_name or "AllCode",
                            title=f"SMS Campaign - {first_name}"
                        )
                        contact_result["sms_sent"] = sms_result["success"]
                        contact_result["sms_result"] = sms_result
                    except Exception as e:
                        errors.append(f"SMS failed for contact {message_data.get('contact_index')}: {str(e)}")

                results.append(contact_result)

            # Calculate summary stats
            emails_sent = sum(1 for r in results if r["email_sent"])
            sms_sent = sum(1 for r in results if r["sms_sent"])

            return {
                "success": True,
                "total_contacts": len(results),
                "emails_sent": emails_sent,
                "sms_sent": sms_sent,
                "results": results,
                "errors": errors
            }

        except Exception as e:
            return handle_tool_error(e, "send_outbound_messages")

    @mcp.tool()
    async def run_full_outbound_campaign(
        csv_file_path: str,
        sender_name: str,
        sender_company: str,
        ccai_api_key: str,
        linkedin_column: str = "linkedin_url",
        name_column: str = "name",
        email_column: str = "email",
        phone_column: str = "phone",
        company_column: str = "company",
        email_template: str = "professional",
        sms_template: str = "brief",
        custom_email_message: Optional[str] = None,
        custom_sms_message: Optional[str] = None,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
        from_phone: Optional[str] = None,
        send_emails: bool = True,
        send_sms: bool = True,
        limit: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Run complete outbound campaign: CSV processing, LinkedIn scraping, message generation, and sending.

        Args:
            csv_file_path (str): Path to CSV file
            sender_name (str): Your name
            sender_company (str): Your company
            ccai_api_key (str): CCAI API key
            linkedin_column (str): LinkedIn URL column name
            name_column (str): Name column name
            email_column (str): Email column name
            phone_column (str): Phone column name
            company_column (str): Company column name
            email_template (str): Email template type
            sms_template (str): SMS template type
            custom_email_message (Optional[str]): Custom email message
            custom_sms_message (Optional[str]): Custom SMS message
            from_email (Optional[str]): Sender email
            from_name (Optional[str]): Sender name
            from_phone (Optional[str]): Sender phone
            send_emails (bool): Send emails
            send_sms (bool): Send SMS
            limit (Optional[int]): Max contacts to process

        Returns:
            Dict[str, Any]: Complete campaign results
        """
        try:
            # Step 1: Process CSV and scrape LinkedIn profiles
            logger.info("Step 1: Processing CSV and scraping LinkedIn profiles...")
            contacts_result = await process_contacts_csv(
                csv_file_path, linkedin_column, name_column, 
                email_column, phone_column, company_column, limit
            )
            
            if not contacts_result.get("success"):
                return contacts_result

            # Step 2: Generate outbound messages
            logger.info("Step 2: Generating outbound messages...")
            messages_result = await batch_generate_outbound(
                contacts_result["contacts"],
                sender_name, sender_company,
                email_template, sms_template,
                custom_email_message, custom_sms_message
            )
            
            if not messages_result.get("success"):
                return messages_result

            # Step 3: Send messages via CCAI
            logger.info("Step 3: Sending messages via CCAI...")
            send_result = await send_outbound_messages(
                messages_result["messages"],
                ccai_api_key, "https://email-campaigns-test-cloudcontactai.allcode.com",
                from_email, from_name, from_phone,
                send_emails, send_sms
            )

            return {
                "success": True,
                "campaign_summary": {
                    "contacts_processed": contacts_result["processed_count"],
                    "messages_generated": messages_result["generated_count"],
                    "emails_sent": send_result.get("emails_sent", 0),
                    "sms_sent": send_result.get("sms_sent", 0)
                },
                "contacts_data": contacts_result,
                "messages_data": messages_result,
                "send_results": send_result
            }

        except Exception as e:
            return handle_tool_error(e, "run_full_outbound_campaign")
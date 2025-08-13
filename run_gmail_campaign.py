#!/usr/bin/env python3
"""
Complete Gmail-style outbound campaign workflow.
Generates and sends personalized emails based on LinkedIn data.
"""

import asyncio
import sys
from pathlib import Path

async def run_basic_campaign(limit=10):
    """Run basic Gmail-style campaign."""
    print("🚀 Running Basic Gmail Campaign")
    print("=" * 40)
    
    # Step 1: Generate basic Gmail emails
    print("Step 1: Generating basic Gmail-style emails...")
    from gmail_outbound import generate_gmail_outbound
    await generate_gmail_outbound(limit=limit)
    
    # Step 2: Preview emails
    print("\nStep 2: Previewing generated emails...")
    from send_gmail_outbound import preview_emails
    await preview_emails()
    
    # Step 3: Ask for confirmation
    response = input("\n📧 Send these emails? (y/N): ").strip().lower()
    if response == 'y':
        print("\nStep 3: Sending emails...")
        from send_gmail_outbound import send_gmail_batch
        await send_gmail_batch()
    else:
        print("❌ Campaign cancelled")

async def run_enhanced_campaign(limit=10):
    """Run enhanced Gmail-style campaign with deep personalization."""
    print("🚀 Running Enhanced Gmail Campaign")
    print("=" * 40)
    
    # Step 1: Generate enhanced personalized emails
    print("Step 1: Generating enhanced personalized emails...")
    from enhanced_gmail_outbound import generate_enhanced_gmail_outbound
    await generate_enhanced_gmail_outbound(limit=limit)
    
    # Step 2: Show personalization stats
    print("\nStep 2: Analyzing personalization...")
    from send_enhanced_gmail import analyze_personalization_stats
    await analyze_personalization_stats()
    
    # Step 3: Preview emails
    print("\nStep 3: Previewing generated emails...")
    from send_enhanced_gmail import preview_enhanced_emails
    await preview_enhanced_emails()
    
    # Step 4: Ask for confirmation
    response = input("\n📧 Send these personalized emails? (y/N): ").strip().lower()
    if response == 'y':
        print("\nStep 4: Sending emails...")
        from send_enhanced_gmail import send_enhanced_batch
        await send_enhanced_batch()
    else:
        print("❌ Campaign cancelled")

async def run_ai_campaign(limit=10):
    """Run AI-powered Gmail campaign using structured prompts."""
    print("🤖 Running AI-Powered Gmail Campaign")
    print("=" * 40)
    
    # Step 1: Generate AI-powered emails
    print("Step 1: Generating AI-powered emails...")
    from ai_gmail_outbound import generate_ai_gmail_outbound
    await generate_ai_gmail_outbound(limit=limit)
    
    # Step 2: Preview emails
    print("\nStep 2: Previewing AI-generated emails...")
    from send_ai_gmail import preview_ai_emails
    await preview_ai_emails()
    
    # Step 3: Ask for confirmation
    response = input("\n📧 Send these AI-generated emails? (y/N): ").strip().lower()
    if response == 'y':
        print("\nStep 3: Sending emails...")
        from send_ai_gmail import send_ai_batch
        await send_ai_batch()
    else:
        print("❌ Campaign cancelled")

def show_help():
    """Show help information."""
    print("""
🚀 Gmail-Style Outbound Campaign Runner

Usage:
    python run_gmail_campaign.py [command] [options]

Commands:
    basic [limit]     - Run basic Gmail-style campaign (default: 10 contacts)
    enhanced [limit]  - Run enhanced personalized campaign (default: 10 contacts)
    ai [limit]        - Run AI-powered campaign (default: 10 contacts)
    preview-basic     - Preview basic Gmail emails only
    preview-enhanced  - Preview enhanced emails only
    preview-ai        - Preview AI-generated emails only
    stats             - Show personalization statistics
    help              - Show this help

Examples:
    python run_gmail_campaign.py ai 5           # AI campaign for 5 contacts
    python run_gmail_campaign.py enhanced 5     # Enhanced campaign for 5 contacts
    python run_gmail_campaign.py basic 20       # Basic campaign for 20 contacts
    python run_gmail_campaign.py preview-ai     # Just preview AI emails
    python run_gmail_campaign.py stats          # Show personalization stats

Features:
    📧 Basic Campaign:
       - Clean Gmail-style emails
       - Basic LinkedIn personalization
       - Simple, professional tone

    🧠 Enhanced Campaign:
       - Deep LinkedIn profile analysis
       - Industry-specific insights
       - Role-based pain points
       - Tech stack awareness
       - Recent activity hooks

    🤖 AI-Powered Campaign:
       - Uses OpenAI/Claude for unique emails
       - Structured prompt engineering
       - Under 150 words, highly personalized
       - References specific profile details
       - Natural, conversational tone

Requirements:
    - AllCode CSV file in current directory
    - LinkedIn MCP server configured
    - CCAI API credentials in .env file
    """)

async def main():
    """Main campaign runner."""
    
    if len(sys.argv) < 2:
        print("🚀 Gmail-Style Outbound Campaign")
        print("=" * 35)
        print("Choose campaign type:")
        print("1. Basic Gmail-style (simple personalization)")
        print("2. Enhanced personalized (deep LinkedIn analysis)")
        print("3. AI-powered (uses OpenAI/Claude for unique emails)")
        print("4. Preview only")
        print("5. Help")
        
        choice = input("\nEnter choice (1-5): ").strip()
        
        if choice == "1":
            limit = int(input("Number of contacts (default 10): ") or "10")
            await run_basic_campaign(limit)
        elif choice == "2":
            limit = int(input("Number of contacts (default 10): ") or "10")
            await run_enhanced_campaign(limit)
        elif choice == "3":
            limit = int(input("Number of contacts (default 10): ") or "10")
            await run_ai_campaign(limit)
        elif choice == "4":
            print("Preview options:")
            print("1. Basic emails")
            print("2. Enhanced emails")
            print("3. AI-generated emails")
            preview_choice = input("Enter choice (1-3): ").strip()
            if preview_choice == "1":
                from send_gmail_outbound import preview_emails
                await preview_emails()
            elif preview_choice == "2":
                from send_enhanced_gmail import preview_enhanced_emails
                await preview_enhanced_emails()
            elif preview_choice == "3":
                from send_ai_gmail import preview_ai_emails
                await preview_ai_emails()
        elif choice == "5":
            show_help()
        else:
            print("❌ Invalid choice")
        return
    
    command = sys.argv[1].lower()
    limit = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 10
    
    if command == "basic":
        await run_basic_campaign(limit)
    elif command == "enhanced":
        await run_enhanced_campaign(limit)
    elif command == "ai":
        await run_ai_campaign(limit)
    elif command == "preview-basic":
        from send_gmail_outbound import preview_emails
        await preview_emails()
    elif command == "preview-enhanced":
        from send_enhanced_gmail import preview_enhanced_emails
        await preview_enhanced_emails()
    elif command == "preview-ai":
        from send_ai_gmail import preview_ai_emails
        await preview_ai_emails()
    elif command == "stats":
        from send_enhanced_gmail import analyze_personalization_stats
        await analyze_personalization_stats()
    elif command == "help":
        show_help()
    else:
        print(f"❌ Unknown command: {command}")
        print("Use 'python run_gmail_campaign.py help' for usage information")

if __name__ == "__main__":
    asyncio.run(main())
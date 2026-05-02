import json
import re
import time
import logging
from datetime import datetime, date
from typing import Optional

import requests
from playwright.sync_api import sync_playwright
from apscheduler.schedulers.blocking import BlockingScheduler

BOOKING_URL = "https://mississaugafootclinic.janeapp.com/locations/mississauga-foot-clinic/book/month"
DISCORD_WEBHOOK_URL = "https://discordapp.com/api/webhooks/1494749356702826536/cs2DARetKa0nXuy9H3mZfkt0SZ_xldViiEzxabEzNjqNwGdkv-WpBfxOk4lvnTRfLoNP"
TARGET_DAYS = {3, 4, 5} # target_days[3] = Thursday, [4] = Friday, [5] = Saturday
CHECK_INTERVAL = 30
alerted_slots: set[str] = set()

def get_available_slots():
    """ gets the available slots from the calendar"""
    available = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(BOOKING_URL, wait_until = "networkidle")
        page.wait_for_selector("a.list-group-item")
        time.sleep(3)

        # finds slots
        slots = page.locator("a.list-group-item").all()

        for available_slots in slots:
            href = available_slots.get_attribute("href")

            if "staff_member/10" not in href:
                continue

            href_info = href.split("/")
            date_str = href_info[-1]

            parsed_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            
            if parsed_date <= datetime.today().date():
                continue
            today = datetime.today().date()

            if parsed_date.month != today.month or parsed_date.year != today.year:
                continue

            if parsed_date.weekday() in TARGET_DAYS:
                available.append(date_str)

        browser.close()
    return available

def send_discord_notif(slots):
    timestamp = datetime.now().strftime("%b %d %Y at %I:%M %p")

    if len(slots) == 0:
        description = "No availability found"
        colour = 0xFF4444
    else:
        description = ""
        for slot in slots:
            description += f"📅 {slot}\n"
        description += f"\n\nBook here: {BOOKING_URL}"
        colour = 0x00FF00
    
    payload = {
        "username": "appointment_bot", 
        "embeds": [
            {
            "title": "🦶 Mississauga Foot Clinic Availability",
            "description": description, 
            "color": colour, 
            "footer": {"text": f"Checked at {timestamp}"}
            }
        ]
    }

    requests.post(DISCORD_WEBHOOK_URL, json=payload)

def run_check():
    res = get_available_slots()
    new_slots = [slots for slots in res if slots not in alerted_slots]
    
    if len(new_slots) != 0:
        send_discord_notif(new_slots)
        for slot in new_slots:
            alerted_slots.add(slot)
    
    send_discord_notif(res)

def main():
    run_check()
    scheduler = BlockingScheduler()

    scheduler.add_job(run_check, 'interval', minutes=CHECK_INTERVAL)

    try:
        scheduler.start()
    except(KeyboardInterrupt, SystemExit):
        scheduler.shutdown()



if __name__ == "__main__":
    main()






"""Seed the SupportOps database with realistic fake data using Faker.

Usage:
    uv run python scripts/seed_data.py
    uv run python scripts/seed_data.py --seed 123 --reset
"""

import argparse
import asyncio
import hashlib
import random
import sys
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from faker import Faker
from sqlalchemy import delete, func

# Ensure project root is on sys.path when executed as `python scripts/seed_data.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.db import async_session_factory, engine
from app.core.security import hash_password
from app.services.ingest_service import generate_chunks, generate_embeddings
from app.models import (
    AuditLog,
    Conversation,
    Customer,
    Invoice,
    KBChunk,
    KBDocument,
    Message,
    Order,
    OrderItem,
    Payment,
    Plan,
    Product,
    Refund,
    Subscription,
    SupportAgent,
    Ticket,
    TicketMessage,
)

BATCH_SIZE = 100

FAILURE_REASONS = [
    ("card_declined", "Your card was declined by the issuing bank."),
    (
        "insufficient_funds",
        "Your card has insufficient funds to complete this payment.",
    ),
    ("expired_card", "Your card has expired. Please update your payment method."),
    (
        "authentication_required",
        "3D Secure authentication was not completed by the cardholder.",
    ),
    (
        "processing_error",
        "An error occurred while processing your card with the payment gateway.",
    ),
]


PRODUCTS_CATALOG = [
    (
        "SKU-0001",
        "Standard with Ads Streaming Plan",
        "Lowest-priced membership. Full HD 1080p streaming on 2 supported devices at a time with a few short, non-skippable ad breaks per hour. Includes offline downloads on 2 devices (up to 15 downloads per device each calendar month). Kids profiles never show ads.",
        "Ad-Supported Tier",
        True,
    ),
    (
        "SKU-0002",
        "Standard Ad-Free Streaming Plan",
        "Unlimited ad-free movies, series, and mobile games in 1080p Full HD on 2 simultaneous screens. Offline downloads on 2 devices (up to 100 active downloads per device) and the option to add 1 Extra Member slot.",
        "Streaming Plans",
        True,
    ),
    (
        "SKU-0003",
        "Premium 4K Ultra HD + Spatial Audio",
        "Flagship ad-free plan with 4K Ultra HD, HDR/Dolby Vision, Spatial Audio, 4 simultaneous screens, downloads on up to 6 devices, and up to 2 Extra Member slots.",
        "4K & Spatial Audio",
        True,
    ),
    (
        "SKU-0004",
        "Extra Member Slot (Ad-Free)",
        "Add one person outside your Household with their own login, profile, and recommendations, watching without ads in 1080p on 1 device at a time. Requires an ad-free Standard or Premium plan.",
        "Extra Member Add-ons",
        True,
    ),
    (
        "SKU-0005",
        "Extra Member Slot (With Ads)",
        "Lower-cost add-on seat for one person outside your Household who watches with a few short ads. Billed to the account owner and requires an ad-free Standard or Premium plan. Not available on ad-supported or partner-billed accounts.",
        "Extra Member Add-ons",
        True,
    ),
    (
        "SKU-0006",
        "Mobile Only Streaming Pass",
        "Ad-free streaming in 480p standard definition on 1 smartphone or tablet at a time, with downloads on that device. No casting or mirroring to a TV. Requires Android 7+, Fire OS 6+, or iOS/iPadOS 12+.",
        "Mobile & Offline",
        True,
    ),
    (
        "SKU-0007",
        "Spatial Audio & Dolby Atmos Upgrade",
        "Add-on for immersive audio: Spatial Audio on any supported device with stereo speakers or headphones, and Dolby Atmos on compatible Smart TVs, soundbars, and headphones. Works with titles that carry a spatial audio or Atmos label.",
        "4K & Spatial Audio",
        True,
    ),
    (
        "SKU-0008",
        "Offline Travel Download Pack",
        "Expanded offline quota of up to 100 active downloads per device across up to 6 mobile devices, built for flights and travel. Downloads expire after a set window and some titles have yearly renewal limits.",
        "Mobile & Offline",
        True,
    ),
    (
        "SKU-0009",
        "Annual Streaming Gift Card ($100)",
        "Prepaid digital gift card worth $100 that never expires and has no fees. Redeemable toward a streaming membership. Non-refundable and cannot be reloaded.",
        "Gift Cards & Bundles",
        True,
    ),
    (
        "SKU-0010",
        "Family Fiber & Streaming Bundle",
        "Partner-billed bundle combining home fiber internet with a Standard Ad-Free streaming subscription. Billing, plan changes, and cancellation are handled by the partner. No longer sold to new customers.",
        "Gift Cards & Bundles",
        False,
    ),
]

TICKET_TEMPLATES = [
    (
        "Monthly membership payment failed on renewal",
        "billing",
        "high",
        "My membership was put on hold because my card failed during monthly renewal. Can you check why the charge was declined?",
        "Subscriber experienced a failed recurring membership payment.",
        "Verified payment failure code with gateway and guided subscriber to update payment method to resume streaming.",
    ),
    (
        "Household verification blocking TV login",
        "account_access",
        "high",
        "My living room Smart TV says it's not part of my Household and asks for a temporary travel code every few days.",
        "Household primary Wi-Fi mismatch triggered device verification prompt.",
        "Walked member through updating their primary Household location on the home TV and re-verifying devices.",
    ),
    (
        "Requesting refund for duplicate membership charge",
        "refund",
        "medium",
        "I see two identical monthly charges on my card statement for the Premium 4K plan. Please refund the duplicate.",
        "Member reported duplicate billing for a single billing cycle.",
        "Confirmed duplicate transaction and issued a full refund to the original payment method.",
    ),
    (
        "Downgrade from Premium 4K to Standard with Ads",
        "subscription",
        "low",
        "We no longer need 4K Ultra HD or 4 simultaneous screens. Can we switch to the Standard with Ads plan for the next cycle?",
        "Member requested plan downgrade effective at next billing date.",
        "Scheduled plan downgrade for the end of the current billing period so 4K remains active until then.",
    ),
    (
        "Constant buffering and Error UI-800-3 on Smart TV",
        "playback",
        "urgent",
        "Shows keep buffering at 25% and then crash with Error Code UI-800-3 on my Samsung Smart TV even though my fiber speed is 200 Mbps.",
        "Smart TV app cache corruption or DNS routing issue causing UI-800-3 playback failure.",
        "Guided member through signing out of all devices, clearing TV app cache, and restarting router.",
    ),
    (
        "4K HDR titles only playing in 1080p HD",
        "playback",
        "medium",
        "I'm on the Premium Ultra HD plan, but movies are only streaming in 1080p instead of 4K Dolby Vision on my monitor.",
        "Playback quality capped at 1080p due to HDCP 2.2 or browser DRM limitation.",
        "Confirmed playback settings were set to High and advised switching to supported browser/app with HDCP 2.2.",
    ),
    (
        "Unable to add an Extra Member slot",
        "subscription",
        "medium",
        "I tried adding an Extra Member for my sister, but the option is greyed out on my Account page.",
        "Extra Member add-on unavailable due to third-party partner billing or Standard with Ads tier.",
        "Explained plan eligibility for Extra Member slots and helped transfer billing from partner bundle to direct.",
    ),
    (
        "Offline downloads expired while traveling",
        "playback",
        "low",
        "My downloaded episodes on iPad say 'Expired' even though I haven't watched them yet.",
        "Offline download license expired or reached per-title annual download limit.",
        "Explained 7-day / 48-hour offline license windows and showed how to renew downloads over Wi-Fi.",
    ),
]

GENERAL_KB_TEMPLATES = [
    (
        "Fixing Failed Membership Payments & Account Holds",
        "troubleshooting",
        "billing",
        (
            "## Why Your Account Is On Hold\n"
            "If a monthly renewal charge fails due to an expired card, insufficient funds, or bank decline, streaming is paused until billing succeeds.\n\n"
            "## How to Resume Streaming\n"
            "1. Go to Account > Membership & Billing > Manage Payment Info.\n"
            "2. Check the failure reason and confirm your card expiration date and security code.\n"
            "3. Complete any 3D Secure prompt from your bank or add a backup payment method (card, UPI, or gift card)."
        ),
    ),
    (
        "How Membership Refunds and Duplicate Charges Work",
        "faq",
        "refund",
        (
            "## Refund Eligibility & Timelines\n"
            "Duplicate charges or accidental renewals reported promptly are eligible for a full refund to your original payment method.\n"
            "- Card refunds typically settle within 5–10 business days.\n"
            "- UPI and bank transfers settle within 2–4 business days.\n\n"
            "## Canceled Mid-Cycle\n"
            "When you cancel a streaming plan, you keep full access until the end of your current billing period."
        ),
    ),
    (
        "Managing Your Household & Traveling With Your Account",
        "doc",
        "account_access",
        (
            "## What Is a Household?\n"
            "A Household is a collection of devices connected to the internet at your primary viewing location.\n\n"
            "## Setting or Updating Your Household\n"
            "1. Open the app on your primary TV while connected to home Wi-Fi.\n"
            "2. Select Get Help > Manage Household > Confirm Household.\n"
            "3. When traveling, select 'I'm Traveling' to receive a 14-day temporary verification code via email or SMS."
        ),
    ),
    (
        "Upgrading, Downgrading, or Pausing Your Streaming Plan",
        "faq",
        "subscription",
        (
            "## Changing Your Plan\n"
            "- **Upgrades** (e.g., Standard to Premium 4K Ultra HD) take effect immediately so you get 4K HDR and Spatial Audio right away.\n"
            "- **Downgrades** (e.g., Premium to Standard with Ads) take effect on your next billing date.\n\n"
            "## Extra Member Slots\n"
            "Standard and Premium plans billed directly can add Extra Member slots for someone outside your Household."
        ),
    ),
    (
        "Resolving Buffering, Low Quality, and Error UI-800-3",
        "troubleshooting",
        "playback",
        (
            "## Recommended Internet Speeds\n"
            "- **HD (1080p):** 5 Mbps or higher\n"
            "- **4K Ultra HD / HDR:** 15 Mbps or higher\n\n"
            "## Fixing Error UI-800-3 & Playback Drops\n"
            "1. Restart your Smart TV or streaming stick (unplug for 30 seconds).\n"
            "2. Sign out of the app and sign back in to refresh your device token.\n"
            "3. Ensure HDMI cables and displays support HDCP 2.2 for 4K playback."
        ),
    ),
]

PRODUCT_KB_TEMPLATES = [
    (
        "SKU-0001",
        "Standard with Ads Plan: Features, Ads, Limits and Eligibility",
        "doc",
        "Ad-Supported Tier",
        (
            "## Standard with Ads – Overview\n"
            "Standard with Ads is the lowest-priced membership. It streams in 1080p Full HD on up to 2 supported devices at the same time and includes offline downloads on 2 devices. In return, a few short ads play each hour.\n\n"
            "## Standard with Ads – How ads work\n"
            "- Expect a few short ads per hour, placed mostly at natural plot breaks before and during titles. Some new releases only show ads before the movie starts.\n"
            "- Ads cannot be skipped or fast-forwarded, but playback can be paused during an ad.\n"
            "- Pausing shows where ad breaks fall on the progress bar; the number of ads in a break appears in the upper-right corner when it starts.\n"
            "- Kids profiles never show ads.\n\n"
            "## Standard with Ads – Limits compared with ad-free plans\n"
            "- Downloads are capped at 15 per device per calendar month (ad-free plans allow up to 100 active downloads per device).\n"
            "- No 4K, HDR, or spatial audio.\n"
            "- A small number of titles are unavailable because of licensing and show a lock icon.\n"
            "- Casting from a phone to a TV is not available.\n"
            "- Extra Member slots cannot be added to an ad-supported account.\n\n"
            "## Standard with Ads – Eligibility and availability\n"
            "The plan is not offered in every country, and it may be missing if the account is billed through a third party or comes with a partner package or bundle. A small share of older devices and TVs cannot run the ad-supported app version; Get Help > Plan Compatibility in the app shows whether a device works. After choosing this plan the account owner is asked for date of birth and gender.\n\n"
            "## Standard with Ads – Common issues\n"
            "- Plan option not shown: check country, billing partner, and device compatibility.\n"
            "- Title shows a lock icon: it is not licensed for ad-supported viewing; moving to an ad-free plan unlocks it.\n"
            "- Cannot cast to TV: switch to an ad-free plan.\n"
            "- Changing plans: upgrades to an ad-free plan apply immediately; downgrades apply on the next billing date."
        ),
    ),
    (
        "SKU-0002",
        "Standard Ad-Free Plan: Features, Limits and Add-ons",
        "doc",
        "Streaming Plans",
        (
            "## Standard Ad-Free – Overview\n"
            "Standard Ad-Free gives unlimited movies, series, and mobile games with no ad breaks, in 1080p Full HD on 2 supported devices at the same time. It is the middle tier between Standard with Ads and Premium 4K.\n\n"
            "## Standard Ad-Free – What is included\n"
            "- 1080p Full HD video on up to 2 simultaneous screens.\n"
            "- Offline downloads on 2 supported devices, with up to 100 active downloads per device.\n"
            "- Option to add 1 Extra Member slot for someone outside your Household.\n"
            "- Casting from a phone to a TV is supported.\n\n"
            "## Standard Ad-Free – What is not included\n"
            "4K Ultra HD, HDR, and Spatial Audio require the Premium 4K plan. A third simultaneous stream is not possible on this plan; the member sees a streaming-limit message instead.\n\n"
            "## Standard Ad-Free – Changing plans\n"
            "Upgrading to Premium 4K takes effect immediately. Downgrading to Standard with Ads takes effect on the next billing date, and ad-free access continues until then. Plan changes are made under Account > Plan Details.\n\n"
            "## Standard Ad-Free – Common issues\n"
            "- 'Too many people are watching' message: more than 2 devices are streaming at once; stop one stream or move to Premium 4K.\n"
            "- Video stuck at 1080p: expected on this plan; 4K needs Premium.\n"
            "- Extra Member option greyed out: the account may be partner-billed, or a slot limit has been reached."
        ),
    ),
    (
        "SKU-0003",
        "Premium 4K Ultra HD Plan: Requirements, Quality and Troubleshooting",
        "doc",
        "4K & Spatial Audio",
        (
            "## Premium 4K – Overview\n"
            "Premium is the top-tier ad-free plan. It adds 4K Ultra HD with HDR (including Dolby Vision where the title supports it), Spatial Audio, 4 simultaneous screens, downloads on up to 6 devices, and up to 2 Extra Member slots.\n\n"
            "## Premium 4K – What you need to actually get 4K\n"
            "- A 4K-capable TV or monitor and an app or device that supports 4K.\n"
            "- At least 15 Mbps of internet speed (1080p needs about 5 Mbps, 720p about 3 Mbps, 480p about 1 Mbps).\n"
            "- Video quality set to Auto or High in playback settings.\n"
            "- A High Speed or Ultra High Speed HDMI cable and an HDCP 2.2 compatible HDMI port.\n"
            "- A title that is actually available in 4K; not every title is.\n\n"
            "## Premium 4K – Why a Premium member sees only 1080p\n"
            "The most common causes are playback quality set to Medium or Low, a slow or unstable connection, an older HDMI cable or port without HDCP 2.2, a browser or app that does not support 4K, or a display set to a lower resolution. Check the plan, then the network, then the cable and port, then the playback setting.\n\n"
            "## Premium 4K – Extra Members and downloads\n"
            "Premium allows up to 2 Extra Member slots. Extra Members always watch in 1080p on one device with no spatial audio, regardless of the owner's plan. Downloads are allowed on up to 6 devices at a time.\n\n"
            "## Premium 4K – Plan changes\n"
            "Moving up to Premium applies immediately. Moving down to Standard or Standard with Ads applies on the next billing date, so 4K stays active until then."
        ),
    ),
    (
        "SKU-0004",
        "Extra Member Slot (Ad-Free): Setup, Limits and Management",
        "doc",
        "Extra Member Add-ons",
        (
            "## Extra Member Ad-Free – Overview\n"
            "An Extra Member slot lets the account owner share the service with one person outside their Household. The extra member gets their own login, password, profile, and recommendations, and the account owner pays for the slot.\n\n"
            "## Extra Member Ad-Free – Eligibility\n"
            "- The account owner must be on an ad-free Standard (1 slot) or Premium (up to 2 slots) plan.\n"
            "- The extra member must be in the same country where the account was created.\n"
            "- Not available on ad-supported plans, third-party billed accounts, or some partner packages.\n"
            "- The ad-free slot must be bought in a web browser; the TV app only offers the with-ads slot.\n\n"
            "## Extra Member Ad-Free – What the extra member gets\n"
            "Unlimited ad-free viewing in 1080p Full HD, usable outside the owner's home. Limits: 1 supported device at a time, 1 download device, and no spatial audio, even if the owner has Premium.\n\n"
            "## Extra Member Ad-Free – Setup steps\n"
            "1. The owner opens Account and chooses Buy an extra member slot.\n"
            "2. The owner enters the extra member's name and email, and confirms the new monthly amount.\n"
            "3. The extra member receives an invitation link, creates an account, and names a profile.\n"
            "4. Optionally the owner transfers an existing profile (main, Kids, and PIN-protected profiles cannot be transferred).\n\n"
            "## Extra Member Ad-Free – Managing and cancelling\n"
            "- The owner can change the extra member up to 2 times per calendar month; the previous person loses access immediately.\n"
            "- Cancelling a slot lets the extra member keep watching until the end of the billing period, and the slot can be restarted before then.\n"
            "- Switching between an ad-free slot and a with-ads slot requires cancelling and buying a new slot.\n"
            "- Buying a slot can shift the billing date or create a prorated charge."
        ),
    ),
    (
        "SKU-0005",
        "Extra Member Slot (With Ads): Costs, Limits and Eligibility",
        "faq",
        "Extra Member Add-ons",
        (
            "## Extra Member With Ads – Overview\n"
            "The with-ads slot is the cheaper way to add one person outside the Household. The extra member sees a few short ads per hour; the account owner's own viewing is not affected. The owner is billed for the slot.\n\n"
            "## Extra Member With Ads – Who can buy it\n"
            "The owner must be on an ad-free Standard or Premium plan. The slot cannot be added to a Standard with Ads account, to third-party or partner-billed accounts, or to some partner packages. If the option is greyed out, check these conditions first.\n\n"
            "## Extra Member With Ads – Limits for the extra member\n"
            "- 1080p Full HD only, no spatial audio.\n"
            "- 1 device streaming at a time and 1 download device, with up to 15 downloads per calendar month.\n"
            "- Only 1 profile, and it cannot be a Kids profile.\n"
            "- Date of birth and gender are collected to serve ads.\n\n"
            "## Extra Member With Ads – Frequently asked questions\n"
            "- Can I upgrade the slot to ad-free later? Cancel the with-ads slot and buy an ad-free slot in a web browser.\n"
            "- Can the extra member pay themselves? No, the account owner pays and manages the slot.\n"
            "- Can the extra member use a different country? No, the slot must be activated in the owner's country.\n"
            "- What happens if I move the account to a partner bundle? Slots beyond what the plan allows are cancelled, and some bundles allow none."
        ),
    ),
    (
        "SKU-0006",
        "Mobile Only Streaming Pass: Features, Device Requirements and Errors",
        "doc",
        "Mobile & Offline",
        (
            "## Mobile Only – Overview\n"
            "The Mobile Only pass is a low-cost, ad-free plan built for phones and tablets. It streams in 480p standard definition, on 1 phone or tablet at a time, with downloads on that same single device.\n\n"
            "## Mobile Only – Device requirements\n"
            "- Android 7 or later, Fire OS 6 or later, or iOS/iPadOS 12 or later.\n"
            "- TVs, game consoles, and computers are not supported on this plan.\n"
            "- Casting or screen mirroring from a mobile device to a TV is not supported.\n\n"
            "## Mobile Only – Limits\n"
            "480p only, 1 stream at a time, no 4K, HDR, or spatial audio, and no Extra Member slots. Because video is standard definition, it uses less mobile data than HD plans, which suits metered connections.\n\n"
            "## Mobile Only – Common issues\n"
            "- Error 12002 ('could not reach the service') on Android: the OS is too old for this plan; update Android to version 7 or later or change plan.\n"
            "- TV login fails: the plan does not allow TVs; upgrade to Standard or Premium.\n"
            "- Cast button missing: casting is not supported on this plan.\n\n"
            "## Mobile Only – Changing plans\n"
            "Members can switch plan any time under Account > Plan Details. Upgrades apply immediately; downgrades apply on the next billing date. Availability and price vary by country."
        ),
    ),
    (
        "SKU-0007",
        "Spatial Audio and Dolby Atmos: Requirements and Troubleshooting",
        "troubleshooting",
        "4K & Spatial Audio",
        (
            "## Spatial Audio & Atmos – Overview\n"
            "Spatial Audio adds a surround-like effect using ordinary stereo speakers or compatible headphones, with no home theater gear. Dolby Atmos is a separate, true 3D surround format for compatible TVs, soundbars, and headphones. Which one plays depends on the plan, the device, and the title.\n\n"
            "## Spatial Audio & Atmos – What you need\n"
            "- Spatial Audio: an eligible plan (Premium includes it), a supported device, and, for head tracking, compatible earbuds or a headset.\n"
            "- Dolby Atmos: a plan that streams in Ultra HD, a device that can play Atmos, an Atmos-capable audio system, and video quality set to Auto or High.\n"
            "- A title that supports the format. Search 'spatial audio' in the app to find labelled titles; Atmos titles show an Atmos icon.\n\n"
            "## Spatial Audio & Atmos – Why it is not playing\n"
            "- The title or episode does not support it, or not in the chosen language.\n"
            "- A TV or soundbar set to 5.1 or Atmos output plays that format instead; switching the output to stereo can enable Spatial Audio.\n"
            "- Downloaded titles do not play in 5.1 surround.\n"
            "- Extra Members do not receive spatial audio.\n"
            "- On Windows, 5.1 and Atmos need Windows 10 or later with the Edge browser or the Windows app, and the Dolby Atmos option enabled in system sound settings.\n\n"
            "## Spatial Audio & Atmos – Step-by-step fix\n"
            "1. Confirm the plan and that the account is not an Extra Member.\n"
            "2. Set playback quality to Auto or High.\n"
            "3. Search 'spatial audio' and test with a labelled title.\n"
            "4. Switch the TV or soundbar audio output to stereo, then retest.\n"
            "5. Restart the app and the device, and check for updates."
        ),
    ),
    (
        "SKU-0008",
        "Offline Travel Download Pack: Quotas, Expiry and Fixes",
        "troubleshooting",
        "Mobile & Offline",
        (
            "## Offline Downloads – Overview\n"
            "The Offline Travel Download Pack raises the download quota to up to 100 active downloads per device across up to 6 mobile devices, which suits flights and trips. Downloads work on Android phones and tablets, iPhone and iPad, Fire tablets, Chromebooks, and the Windows app.\n\n"
            "## Offline Downloads – Rules to know\n"
            "- The member must stay signed in for downloads to play.\n"
            "- Downloads play on the device that saved them, from any profile on the account.\n"
            "- Downloads are deleted if the account is cancelled and must be downloaded again after restarting.\n"
            "- Kids profiles may not be able to play downloads with higher maturity ratings.\n"
            "- Not every title can be downloaded.\n"
            "- Using Wi-Fi to download avoids mobile data charges.\n\n"
            "## Offline Downloads – Expiry and renewal limits\n"
            "Every download expires after a title-specific window, often a few days and sometimes as short as 48 hours after pressing play. Some titles can only be renewed a limited number of times per year because of studio rules. A download can be watched as many times as wanted before it expires, and the time left is shown on the Downloads page.\n\n"
            "## Offline Downloads – Fixing an 'Expired' download\n"
            "1. Connect to the internet.\n"
            "2. Open Downloads, tap the status icon beside the title, and choose Delete Download (or Renew Download in the Windows app).\n"
            "3. Download the title again.\n"
            "4. On iPhone or iPad, check that date and time are set automatically.\n"
            "5. If it still fails, the title may have hit its yearly download limit; stream it instead.\n\n"
            "## Offline Downloads – Ad-supported accounts\n"
            "Standard with Ads accounts are limited to 15 downloads per device per calendar month, so this pack's 100-download quota applies to ad-free plans only."
        ),
    ),
    (
        "SKU-0009",
        "Streaming Gift Card ($100): Redemption, Balance and Rules",
        "faq",
        "Gift Cards & Bundles",
        (
            "## Gift Card – Overview\n"
            "The $100 gift card is prepaid credit toward a streaming membership. It never expires and carries no fees. It can be bought online or from retailers, or received as an email or text-message code.\n\n"
            "## Gift Card – How to redeem\n"
            "1. Open the redeem page and find the code (scratch off the foil gently on a physical card, or look in the email or receipt for a digital one).\n"
            "2. Enter the code and the email address on the account, or create a new account.\n"
            "3. Choose a plan if starting a new membership.\n"
            "4. Confirm; the balance is added and the next payment draws from it.\n\n"
            "## Gift Card – Balance rules\n"
            "- Multiple cards can be redeemed and the balance adds up, up to a maximum account balance.\n"
            "- Cards are used one at a time in the order redeemed, so a month can show two gift-card charges.\n"
            "- If the balance does not cover a full month, service is prorated for the days it covers.\n"
            "- An email reminder is sent 7 days before the balance runs out; add another card or a payment method to continue.\n"
            "- Changing plan changes how fast the balance is used.\n\n"
            "## Gift Card – Restrictions\n"
            "Gift cards are non-refundable, cannot be reloaded, resold, or exchanged for cash, and cannot buy other gift cards. The card currency must match the account's billing currency. Accounts billed through app-store billing or tied to a partner bundle usually cannot redeem a card until that billing ends. Never share the code with anyone except the intended recipient.\n\n"
            "## Gift Card – Troubleshooting\n"
            "- 'Code invalid': re-check characters and region or currency, and confirm the card was activated at the till.\n"
            "- Account on hold: redeem the card first; a hold can take up to 60 minutes to clear.\n"
            "- Cancelled account: the member keeps access until the balance is used, then it closes.\n"
            "- Damaged card or repeated failure: contact support with the card details and receipt."
        ),
    ),
    (
        "SKU-0010",
        "Family Fiber & Streaming Bundle: Partner Billing and Account Rules",
        "faq",
        "Gift Cards & Bundles",
        (
            "## Fiber Bundle – Overview\n"
            "This bundle combined home fiber internet with a Standard Ad-Free streaming subscription, billed by the internet partner rather than directly. It is no longer sold to new customers, but existing bundle subscribers continue to be supported.\n\n"
            "## Fiber Bundle – Who handles what\n"
            "- Billing, invoices, refunds, and payment-method changes are handled by the partner, not by the streaming service.\n"
            "- Streaming content, device support, playback problems, and profiles are handled by streaming support.\n"
            "- Cancelling the partner's internet or bundle plan can end the included streaming access.\n\n"
            "## Fiber Bundle – Plan and feature limits\n"
            "- The ad-supported plan may not be offered through the partner.\n"
            "- Extra Member slots may be unavailable; any slots over the allowed number are cancelled when the account is linked to the bundle.\n"
            "- Gift cards cannot be redeemed while the account is linked; keep the card and redeem it after leaving the bundle, or use it on a different account.\n"
            "- Plan upgrades beyond the bundled tier are usually charged through the partner's invoice.\n\n"
            "## Fiber Bundle – Leaving the bundle\n"
            "To move to direct billing, end the bundle with the partner first, then add a payment method on the streaming account. After the next billing period begins, the member can choose any plan, including the ad-supported plan, and can add Extra Members if the plan allows.\n\n"
            "## Fiber Bundle – Common issues\n"
            "- 'Extra Member unavailable': the bundle does not include extra slots; leave the bundle or contact the partner.\n"
            "- Charged twice: one charge may come from the partner invoice and one directly; check the billing source on the Account page.\n"
            "- Account asks for payment: the bundle link may have lapsed; confirm status with the partner."
        ),
    ),
]

KB_TEMPLATES = [(None, *t) for t in GENERAL_KB_TEMPLATES] + PRODUCT_KB_TEMPLATES


def _q(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"))


async def _add_in_batches(session, instances: list[Any]) -> None:
    for i in range(0, len(instances), BATCH_SIZE):
        session.add_all(instances[i : i + BATCH_SIZE])
        await session.flush()


async def reset_database(session) -> None:
    """Clear all tables in reverse foreign-key dependency order."""
    tables_in_reverse_order = [
        AuditLog,
        KBChunk,
        KBDocument,
        Message,
        Conversation,
        TicketMessage,
        Ticket,
        SupportAgent,
        Refund,
        Payment,
        Invoice,
        OrderItem,
        Order,
        Subscription,
        Plan,
        Product,
        Customer,
    ]
    for model in tables_in_reverse_order:
        await session.execute(delete(model))
    await session.flush()


async def seed_database(seed: int, reset: bool) -> dict[str, int]:
    random.seed(seed)
    fake = Faker()
    Faker.seed(seed)

    now = datetime.now(timezone.utc)
    counts: dict[str, int] = {}

    async with async_session_factory() as session:
        async with session.begin():
            if reset:
                await reset_database(session)

            # 1. Customers (100)
            customers: list[Customer] = []
            used_emails: set[str] = set()
            for idx in range(100):
                email = fake.unique.email()
                while email in used_emails:
                    email = f"user{idx}.{fake.unique.email()}"
                used_emails.add(email)

                created_at = now - timedelta(days=random.randint(15, 365))
                updated_at = created_at + timedelta(days=random.randint(0, 14))
                status = random.choices(
                    ["active", "suspended", "closed"], weights=[85, 10, 5], k=1
                )[0]
                customers.append(
                    Customer(
                        id=uuid.uuid4(),
                        email=email,
                        password_hash=hash_password("Test@123"),
                        full_name=fake.name(),
                        phone=fake.phone_number()[:50],
                        company_name=fake.company() if random.random() < 0.8 else None,
                        country=fake.country()[:100],
                        timezone=fake.timezone(),
                        status=status,
                        external_id=f"cus_{fake.lexify(text='??????????????')}",
                        created_at=created_at,
                        updated_at=updated_at,
                    )
                )
            await _add_in_batches(session, customers)
            counts["customers"] = len(customers)

            # 2. Products (10 meaningful streaming products for similarity search)
            products: list[Product] = []
            for sku, name, description, category, is_active in PRODUCTS_CATALOG:
                created_at = now - timedelta(days=random.randint(90, 400))
                products.append(
                    Product(
                        id=uuid.uuid4(),
                        sku=sku,
                        name=name,
                        description=description,
                        category=category,
                        is_active=is_active,
                        created_at=created_at,
                        updated_at=created_at + timedelta(days=random.randint(0, 30)),
                    )
                )
            await _add_in_batches(session, products)
            counts["products"] = len(products)
            product_id_by_sku = {p.sku: p.id for p in products}
            # 3. Plans (1-2 per product)
            plans: list[Plan] = []
            for prod in products:
                intervals = ["month"] if random.random() < 0.4 else ["month", "year"]
                base_monthly = Decimal(random.choice([19, 29, 49, 99, 199]))
                for interval in intervals:
                    price = (
                        base_monthly
                        if interval == "month"
                        else _q(base_monthly * Decimal("10"))
                    )
                    plans.append(
                        Plan(
                            id=uuid.uuid4(),
                            product_id=prod.id,
                            name=f"{prod.name} ({interval.capitalize()}ly)",
                            billing_interval=interval,
                            price_amount=price,
                            currency="USD",
                            features={
                                "seats": random.choice([5, 15, 50, 200]),
                                "api_access": True,
                                "priority_support": interval == "year",
                            },
                            is_active=prod.is_active,
                            created_at=prod.created_at,
                            updated_at=prod.updated_at,
                        )
                    )
            await _add_in_batches(session, plans)
            counts["plans"] = len(plans)

            # 4. Subscriptions (~1 per customer)
            subscriptions: list[Subscription] = []
            subs_by_customer: dict[uuid.UUID, list[Subscription]] = {}
            for cust in customers:
                plan = random.choice(plans)
                status = random.choices(
                    ["active", "trialing", "past_due", "paused", "canceled"],
                    weights=[65, 12, 10, 5, 8],
                    k=1,
                )[0]
                started_at = cust.created_at + timedelta(days=random.randint(1, 10))
                trial_ends_at = (
                    started_at + timedelta(days=14) if random.random() < 0.6 else None
                )
                period_days = 30 if plan.billing_interval == "month" else 365
                current_period_start = max(
                    started_at, now - timedelta(days=random.randint(1, 25))
                )
                current_period_end = current_period_start + timedelta(days=period_days)

                canceled_at = None
                cancel_reason = None
                cancel_at_period_end = False
                if status == "canceled":
                    canceled_at = current_period_start + timedelta(
                        days=random.randint(1, 10)
                    )
                    cancel_reason = random.choice(
                        [
                            "Too expensive",
                            "Switched provider",
                            "No longer needed",
                            "Missing feature",
                        ]
                    )
                elif status == "active" and random.random() < 0.1:
                    cancel_at_period_end = True

                sub = Subscription(
                    id=uuid.uuid4(),
                    customer_id=cust.id,
                    plan_id=plan.id,
                    status=status,
                    started_at=started_at,
                    trial_ends_at=trial_ends_at,
                    current_period_start=current_period_start,
                    current_period_end=current_period_end,
                    cancel_at_period_end=cancel_at_period_end,
                    canceled_at=canceled_at,
                    cancel_reason=cancel_reason,
                    created_at=started_at,
                    updated_at=canceled_at or current_period_start,
                )
                subscriptions.append(sub)
                subs_by_customer.setdefault(cust.id, []).append(sub)
            await _add_in_batches(session, subscriptions)
            counts["subscriptions"] = len(subscriptions)

            # 5. Orders (2-4 per customer) & OrderItems
            orders: list[Order] = []
            order_items: list[OrderItem] = []
            orders_by_customer: dict[uuid.UUID, list[Order]] = {}
            order_seq = 1000
            for cust in customers:
                num_orders = random.randint(2, 4)
                for _ in range(num_orders):
                    order_seq += 1
                    placed_at = cust.created_at + timedelta(days=random.randint(1, 120))
                    if placed_at > now:
                        placed_at = now - timedelta(days=random.randint(1, 10))
                    status = random.choices(
                        ["fulfilled", "paid", "pending", "cancelled", "refunded"],
                        weights=[50, 25, 10, 8, 7],
                        k=1,
                    )[0]

                    order_id = uuid.uuid4()
                    subtotal = Decimal("0.00")
                    num_items = random.randint(1, 3)
                    for _item_idx in range(num_items):
                        prod = random.choice(products)
                        qty = random.randint(1, 3)
                        unit_price = _q(Decimal(random.uniform(15.0, 250.0)))
                        line_total = _q(unit_price * qty)
                        subtotal += line_total
                        order_items.append(
                            OrderItem(
                                id=uuid.uuid4(),
                                order_id=order_id,
                                product_id=prod.id,
                                plan_id=None,
                                quantity=qty,
                                unit_price=unit_price,
                                line_total=line_total,
                                created_at=placed_at,
                                updated_at=placed_at,
                            )
                        )

                    tax = _q(subtotal * Decimal("0.08"))
                    discount = (
                        _q(subtotal * Decimal("0.10"))
                        if random.random() < 0.25
                        else Decimal("0.00")
                    )
                    total = _q(subtotal + tax - discount)

                    fulfilled_at = (
                        placed_at + timedelta(days=random.randint(1, 5))
                        if status in ("fulfilled", "refunded")
                        else None
                    )
                    cancelled_at = (
                        placed_at + timedelta(hours=random.randint(1, 48))
                        if status == "cancelled"
                        else None
                    )
                    updated_at = fulfilled_at or cancelled_at or placed_at

                    order = Order(
                        id=order_id,
                        order_number=f"ORD-{order_seq}",
                        customer_id=cust.id,
                        status=status,
                        currency="USD",
                        subtotal=subtotal,
                        tax=tax,
                        discount=discount,
                        total=total,
                        external_id=f"ord_{fake.lexify(text='????????????')}",
                        placed_at=placed_at,
                        fulfilled_at=fulfilled_at,
                        cancelled_at=cancelled_at,
                        created_at=placed_at,
                        updated_at=updated_at,
                    )
                    orders.append(order)
                    orders_by_customer.setdefault(cust.id, []).append(order)
            await _add_in_batches(session, orders)
            await _add_in_batches(session, order_items)
            counts["orders"] = len(orders)
            counts["order_items"] = len(order_items)

            # 6. Invoices (for orders + subscription renewals)
            invoices: list[Invoice] = []
            inv_seq = 5000
            for order in orders:
                inv_seq += 1
                if order.status in ("paid", "fulfilled", "refunded"):
                    inv_status = "paid"
                    amount_paid = order.total
                    paid_at = order.placed_at + timedelta(minutes=random.randint(1, 30))
                elif order.status == "cancelled":
                    inv_status = "void"
                    amount_paid = Decimal("0.00")
                    paid_at = None
                else:
                    inv_status = "open"
                    amount_paid = Decimal("0.00")
                    paid_at = None

                invoices.append(
                    Invoice(
                        id=uuid.uuid4(),
                        invoice_number=f"INV-{inv_seq}",
                        customer_id=order.customer_id,
                        subscription_id=None,
                        order_id=order.id,
                        status=inv_status,
                        amount_due=order.total,
                        amount_paid=amount_paid,
                        currency=order.currency,
                        issued_at=order.placed_at,
                        due_date=order.placed_at + timedelta(days=14),
                        paid_at=paid_at,
                        created_at=order.placed_at,
                        updated_at=paid_at or order.updated_at,
                    )
                )

            plan_by_id = {p.id: p for p in plans}
            for sub in subscriptions:
                if sub.status == "trialing":
                    continue
                inv_seq += 1
                plan = plan_by_id[sub.plan_id]
                if sub.status == "active":
                    inv_status = "paid"
                    amount_paid = plan.price_amount
                    paid_at = sub.current_period_start + timedelta(minutes=5)
                elif sub.status == "past_due":
                    inv_status = "open"
                    amount_paid = Decimal("0.00")
                    paid_at = None
                else:
                    inv_status = random.choice(["void", "uncollectible"])
                    amount_paid = Decimal("0.00")
                    paid_at = None

                invoices.append(
                    Invoice(
                        id=uuid.uuid4(),
                        invoice_number=f"INV-{inv_seq}",
                        customer_id=sub.customer_id,
                        subscription_id=sub.id,
                        order_id=None,
                        status=inv_status,
                        amount_due=plan.price_amount,
                        amount_paid=amount_paid,
                        currency=plan.currency,
                        issued_at=sub.current_period_start,
                        due_date=sub.current_period_start + timedelta(days=7),
                        paid_at=paid_at,
                        created_at=sub.current_period_start,
                        updated_at=paid_at or sub.updated_at,
                    )
                )
            await _add_in_batches(session, invoices)
            counts["invoices"] = len(invoices)

            # 7. Payments
            payments: list[Payment] = []
            payments_by_customer: dict[uuid.UUID, list[Payment]] = {}
            succeeded_payments: list[Payment] = []
            for inv in invoices:
                if inv.status == "void":
                    continue
                if inv.status == "paid":
                    pay_status = "succeeded"
                    failure_code = None
                    failure_message = None
                    attempted_at = inv.paid_at or inv.issued_at
                elif inv.status in ("open", "uncollectible"):
                    pay_status = random.choices(
                        ["failed", "pending"], weights=[75, 25], k=1
                    )[0]
                    if pay_status == "failed":
                        failure_code, failure_message = random.choice(FAILURE_REASONS)
                    else:
                        failure_code, failure_message = None, None
                    attempted_at = inv.issued_at + timedelta(
                        hours=random.randint(1, 24)
                    )
                else:
                    continue

                provider = random.choice(["stripe", "razorpay"])
                method = random.choice(["card", "upi", "bank_transfer"])
                pay = Payment(
                    id=uuid.uuid4(),
                    customer_id=inv.customer_id,
                    invoice_id=inv.id,
                    order_id=inv.order_id,
                    amount=inv.amount_due,
                    currency=inv.currency,
                    status=pay_status,
                    method=method,
                    provider=provider,
                    provider_txn_id=f"{provider[:3]}_{fake.lexify(text='????????????????')}",
                    external_id=f"pay_{fake.lexify(text='????????????')}",
                    failure_code=failure_code,
                    failure_message=failure_message,
                    attempted_at=attempted_at,
                    created_at=attempted_at,
                    updated_at=attempted_at,
                )
                payments.append(pay)
                payments_by_customer.setdefault(inv.customer_id, []).append(pay)
                if pay_status == "succeeded":
                    succeeded_payments.append(pay)
            await _add_in_batches(session, payments)
            counts["payments"] = len(payments)

            # 8. Refunds (only on succeeded payments)
            refunds: list[Refund] = []
            refund_candidates = random.sample(
                succeeded_payments, k=min(25, len(succeeded_payments))
            )
            for pay in refund_candidates:
                requested_at = pay.attempted_at + timedelta(days=random.randint(1, 10))
                ref_status = random.choices(
                    ["succeeded", "pending", "failed", "canceled"],
                    weights=[75, 15, 5, 5],
                    k=1,
                )[0]
                is_full = random.random() < 0.7
                refund_amount = (
                    pay.amount if is_full else _q(pay.amount * Decimal("0.5"))
                )
                processed_at = (
                    requested_at + timedelta(hours=random.randint(2, 48))
                    if ref_status == "succeeded"
                    else None
                )
                if ref_status == "succeeded" and is_full:
                    pay.status = "refunded"
                    pay.updated_at = processed_at or requested_at

                refunds.append(
                    Refund(
                        id=uuid.uuid4(),
                        payment_id=pay.id,
                        amount=refund_amount,
                        currency=pay.currency,
                        reason=random.choice(
                            [
                                "Duplicate charge",
                                "Customer requested cancellation",
                                "Service outage credit",
                                "Accidental purchase",
                            ]
                        ),
                        status=ref_status,
                        requested_at=requested_at,
                        processed_at=processed_at,
                        created_at=requested_at,
                        updated_at=processed_at or requested_at,
                    )
                )
            await _add_in_batches(session, refunds)
            counts["refunds"] = len(refunds)

            # 9. Support Agents (10)
            agents: list[SupportAgent] = []
            roles = ["L1 Support", "L2 Technical", "Billing Specialist", "Support Lead"]
            teams = ["Billing", "Technical", "Enterprise", "General"]
            for i in range(10):
                created_at = now - timedelta(days=random.randint(60, 300))
                agents.append(
                    SupportAgent(
                        id=uuid.uuid4(),
                        name=fake.name(),
                        email=f"agent{i+1}@supportops.local",
                        role=random.choice(roles),
                        team=random.choice(teams),
                        is_active=i < 9,
                        created_at=created_at,
                        updated_at=created_at,
                    )
                )
            await _add_in_batches(session, agents)
            counts["support_agents"] = len(agents)

            # 10. Tickets (35) & TicketMessages
            tickets: list[Ticket] = []
            ticket_messages: list[TicketMessage] = []
            resolved_tickets: list[Ticket] = []
            for idx in range(1, 36):
                cust = random.choice(customers)
                subj, category, priority, desc, ai_sum, res_sum = random.choice(
                    TICKET_TEMPLATES
                )
                status = random.choices(
                    ["open", "pending", "in_progress", "resolved", "closed"],
                    weights=[20, 15, 20, 30, 15],
                    k=1,
                )[0]
                channel = random.choice(["chat", "email", "web"])
                created_by_type = random.choices(
                    ["customer", "ai_agent", "human"], weights=[70, 20, 10], k=1
                )[0]
                assignee = (
                    random.choice(agents)
                    if status != "open" or random.random() < 0.5
                    else None
                )

                cust_orders = orders_by_customer.get(cust.id, [])
                cust_subs = subs_by_customer.get(cust.id, [])
                cust_pays = payments_by_customer.get(cust.id, [])

                created_at = max(
                    cust.created_at, now - timedelta(days=random.randint(1, 45))
                )
                first_response_at = (
                    created_at + timedelta(minutes=random.randint(5, 120))
                    if status != "open"
                    else None
                )
                resolved_at = (
                    (first_response_at or created_at)
                    + timedelta(hours=random.randint(1, 48))
                    if status in ("resolved", "closed")
                    else None
                )
                updated_at = resolved_at or first_response_at or created_at

                t_id = uuid.uuid4()
                ticket = Ticket(
                    id=t_id,
                    ticket_number=f"TKT-{1000 + idx}",
                    customer_id=cust.id,
                    subject=f"{subj} (#{1000 + idx})",
                    description=desc,
                    category=category,
                    priority=priority,
                    status=status,
                    channel=channel,
                    created_by_type=created_by_type,
                    assigned_to=assignee.id if assignee else None,
                    order_id=(
                        random.choice(cust_orders).id
                        if cust_orders and random.random() < 0.5
                        else None
                    ),
                    subscription_id=(
                        cust_subs[0].id if cust_subs and random.random() < 0.5 else None
                    ),
                    payment_id=(
                        random.choice(cust_pays).id
                        if cust_pays and category in ("billing", "refund")
                        else None
                    ),
                    ai_summary=ai_sum,
                    ai_findings={
                        "intent": category,
                        "confidence": round(random.uniform(0.78, 0.98), 2),
                        "suggested_action": (
                            "escalate" if priority == "urgent" else "resolve"
                        ),
                    },
                    resolution_summary=(
                        res_sum if status in ("resolved", "closed") else None
                    ),
                    first_response_at=first_response_at,
                    resolved_at=resolved_at,
                    created_at=created_at,
                    updated_at=updated_at,
                )
                tickets.append(ticket)
                if status in ("resolved", "closed"):
                    resolved_tickets.append(ticket)

                # Initial customer message
                ticket_messages.append(
                    TicketMessage(
                        id=uuid.uuid4(),
                        ticket_id=t_id,
                        author_type="customer",
                        author_id=cust.id,
                        body=desc,
                        is_internal=False,
                        created_at=created_at,
                        updated_at=created_at,
                    )
                )
                if first_response_at:
                    ticket_messages.append(
                        TicketMessage(
                            id=uuid.uuid4(),
                            ticket_id=t_id,
                            author_type="ai",
                            author_id=None,
                            body=f"Automated triage summary: {ai_sum}",
                            is_internal=True,
                            created_at=first_response_at,
                            updated_at=first_response_at,
                        )
                    )
                if assignee and first_response_at:
                    reply_at = first_response_at + timedelta(
                        minutes=random.randint(5, 60)
                    )
                    ticket_messages.append(
                        TicketMessage(
                            id=uuid.uuid4(),
                            ticket_id=t_id,
                            author_type="human",
                            author_id=assignee.id,
                            body=(
                                res_sum
                                if resolved_at
                                else "Looking into this for you now and checking gateway logs."
                            ),
                            is_internal=False,
                            created_at=reply_at,
                            updated_at=reply_at,
                        )
                    )
            await _add_in_batches(session, tickets)
            await _add_in_batches(session, ticket_messages)
            counts["tickets"] = len(tickets)
            counts["ticket_messages"] = len(ticket_messages)

            # 11. Conversations (25) & Messages
            conversations: list[Conversation] = []
            messages: list[Message] = []
            for idx in range(25):
                linked_ticket = (
                    tickets[idx]
                    if idx < len(tickets) and random.random() < 0.7
                    else None
                )
                cust_id = (
                    linked_ticket.customer_id
                    if linked_ticket
                    else (
                        random.choice(customers).id if random.random() < 0.85 else None
                    )
                )
                started_at = (
                    linked_ticket.created_at - timedelta(minutes=10)
                    if linked_ticket
                    else now - timedelta(days=random.randint(1, 30))
                )
                is_closed = linked_ticket is not None or random.random() < 0.6
                ended_at = (
                    started_at + timedelta(minutes=random.randint(5, 25))
                    if is_closed
                    else None
                )
                conv_id = uuid.uuid4()
                conversations.append(
                    Conversation(
                        id=conv_id,
                        customer_id=cust_id,
                        channel=random.choice(["chat", "web"]),
                        status="closed" if is_closed else "active",
                        ticket_id=linked_ticket.id if linked_ticket else None,
                        started_at=started_at,
                        ended_at=ended_at,
                        created_at=started_at,
                        updated_at=ended_at or started_at,
                    )
                )

                chat_turns = [
                    (
                        "user",
                        (
                            linked_ticket.description
                            if linked_ticket
                            else "Hi, I need help with my latest invoice."
                        ),
                    ),
                    (
                        "assistant",
                        "I can help with that. Let me check your account and recent billing records.",
                    ),
                    ("tool", '{"tool": "lookup_customer_billing", "status": "ok"}'),
                    (
                        "assistant",
                        (
                            linked_ticket.resolution_summary
                            if linked_ticket and linked_ticket.resolution_summary
                            else "I found your recent record and have escalated this to a specialist."
                        ),
                    ),
                ]
                for turn_idx, (role, content) in enumerate(chat_turns):
                    msg_time = started_at + timedelta(minutes=turn_idx + 1)
                    messages.append(
                        Message(
                            id=uuid.uuid4(),
                            conversation_id=conv_id,
                            role=role,
                            content=content,
                            metadata_={"turn": turn_idx + 1},
                            created_at=msg_time,
                            updated_at=msg_time,
                        )
                    )
            await _add_in_batches(session, conversations)
            await _add_in_batches(session, messages)
            counts["conversations"] = len(conversations)
            counts["messages"] = len(messages)

            # 12. KB Documents (20) & KB Chunks (with embeddings + search_vector)
            kb_documents: list[KBDocument] = []
            kb_chunks: list[KBChunk] = []
            chunk_embed_inputs: list[str] = []
            for idx in range(20):
                if idx < len(KB_TEMPLATES):
                    sku, title, source_type, category, body = KB_TEMPLATES[idx]
                    ticket_ref = None
                    prod_ref = product_id_by_sku.get(sku)  # None for general docs
                elif resolved_tickets and idx < len(KB_TEMPLATES) + len(
                    resolved_tickets
                ):
                    t = resolved_tickets[idx - len(KB_TEMPLATES)]
                    title = f"Resolved Case: {t.subject}"
                    source_type = "resolved_ticket"
                    category = t.category or "general"
                    body = f"## Problem\n{t.description}\n\n## Investigation\n{t.ai_summary}\n\n## Resolution\n{t.resolution_summary}"
                    ticket_ref = t.id
                    prod_ref = None
                else:
                    prod = random.choice(products)
                    title = f"{prod.name} Getting Started Guide"
                    source_type = random.choice(["doc", "faq", "troubleshooting"])
                    category = prod.category or "general"
                    body = (
                        f"## {prod.name}\n{prod.description}\n\n"
                        "## Common Questions\n"
                        "Ensure your API key is active and your subscription status is `active`."
                    )
                    ticket_ref = None
                    prod_ref = prod.id

                slug = f"{title.lower().replace(' ', '-').replace(':', '').replace('#', '').replace('/', '-')[:60]}-{idx+1}"
                content_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
                doc_created = now - timedelta(days=random.randint(5, 180))
                doc_id = uuid.uuid4()
                kb_documents.append(
                    KBDocument(
                        id=doc_id,
                        title=title[:255],
                        slug=slug,
                        source_type=source_type,
                        product_id=prod_ref,
                        category=category,
                        content=body,
                        url=f"https://docs.supportops.local/kb/{slug}",
                        version=1,
                        status="published" if idx < 18 else "draft",
                        content_hash=content_hash,
                        ticket_id=ticket_ref,
                        created_at=doc_created,
                        updated_at=doc_created,
                    )
                )

                chunk_docs = generate_chunks(body)
                for c_idx, chunk_doc in enumerate(chunk_docs):
                    chunk_text = chunk_doc.page_content
                    chunk_embed_inputs.append(
                        f"{title[:255]} ({category})\n\n{chunk_text}"
                    )
                    kb_chunks.append(
                        KBChunk(
                            id=uuid.uuid4(),
                            document_id=doc_id,
                            chunk_index=c_idx,
                            content=chunk_text,
                            token_count=max(5, len(chunk_text.split())),
                            embedding=None,
                            search_vector=func.to_tsvector("english", chunk_text),
                            metadata_={
                                "source_type": source_type,
                                "category": category,
                                **chunk_doc.metadata,
                            },
                            created_at=doc_created,
                            updated_at=doc_created,
                        )
                    )

            vectors = await generate_embeddings(chunk_embed_inputs)
            for chunk, vec in zip(kb_chunks, vectors):
                chunk.embedding = vec

            await _add_in_batches(session, kb_documents)
            await _add_in_batches(session, kb_chunks)
            counts["kb_documents"] = len(kb_documents)
            counts["kb_chunks"] = len(kb_chunks)

            # 13. Audit Logs (~50)
            audit_logs: list[AuditLog] = []
            for t in tickets[:30]:
                audit_logs.append(
                    AuditLog(
                        id=uuid.uuid4(),
                        actor_type="ai_agent",
                        actor_id=None,
                        action="ticket.triaged",
                        entity_type="ticket",
                        entity_id=t.id,
                        payload={
                            "ticket_number": t.ticket_number,
                            "priority": t.priority,
                        },
                        created_at=t.created_at,
                        updated_at=t.created_at,
                    )
                )
            for ref in refunds[:20]:
                audit_logs.append(
                    AuditLog(
                        id=uuid.uuid4(),
                        actor_type="human",
                        actor_id=random.choice(agents).id,
                        action="refund.requested",
                        entity_type="refund",
                        entity_id=ref.id,
                        payload={
                            "amount": str(ref.amount),
                            "currency": ref.currency,
                            "status": ref.status,
                        },
                        created_at=ref.requested_at,
                        updated_at=ref.requested_at,
                    )
                )
            await _add_in_batches(session, audit_logs)
            counts["audit_logs"] = len(audit_logs)

    return counts


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Seed SupportOps PostgreSQL database with Faker data."
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random/Faker seed for reproducibility (default: 42).",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear all existing rows in reverse dependency order before seeding.",
    )
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    try:
        counts = await seed_database(seed=args.seed, reset=args.reset)
    finally:
        await engine.dispose()

    print("\nSeeded SupportOps database successfully:")
    print("-" * 36)
    total = 0
    for table_name, count in counts.items():
        print(f"  {table_name:<20} {count:>6}")
        total += count
    print("-" * 36)
    print(f"  {'TOTAL':<20} {total:>6}")


if __name__ == "__main__":
    asyncio.run(main())

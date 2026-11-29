"""Generate synthetic sensitivity examples locally with Faker.
Hold out entire template families so evaluation sees unfamiliar wording.
"""
from dataclasses import dataclass

from faker import Faker

# Fixed seed and dates make the synthetic split reproducible.
SEED = 17
TRAIN_PER_CLASS = 800
TEST_PER_CLASS = 200
Families = dict[str, dict[str, tuple[str, ...]]]

TRAIN_FAMILIES: Families = {
    "low": {
        "meeting_plan": (
            "Meeting tomorrow at {hour} in room {count} to discuss {topic}.",
            "Let's meet at {hour} in the library and review the {topic} notes.",
        ),
        "order_progress": (
            "Order {count} arrived with {small} of the expected items.",
            "The shipment has {small} boxes. Check invoice number {count}.",
        ),
        "study": (
            "Read chapter {small} before the lesson on {topic}.",
            "The worksheet has {count} practice questions and a short summary.",
        ),
        "travel_plan": (
            "The train to {city} leaves at {hour}.",
            "We counted {small} stops before the bus got to {city}.",
        ),
        "sports": (
            "Our team scored {small} goals during practice in {city}.",
            "The game in {city} at {hour} was delayed because of rain.",
        ),
        "everyday_note": (
            "I brought {small} cups for the picnic in {city}.",
            "It was nice to see {name} at the concert in {city} yesterday.",
        ),
        "safety_reminder": (
            "Read chapter {small} of the password safety guide before class at {hour}.",
            "Never share a card number or PIN in the {topic} group chat.",
        ),
        "work_summary": (
            "The build has {count} successful checks and {small} warnings.",
            "We finished {small} tasks on the {topic} board today.",
        ),
    },
    "medium": {
        "email_contact": (
            "Reach {name} by email at {email}.",
            "Please send the contact update to {email}.",
        ),
        "phone_contact": (
            "Call {name} on mobile number {phone} when the package arrives.",
            "You can reach me by phone at {phone}.",
        ),
        "home_address": (
            "My home address is {street} in {city}.",
            "{name} lives at {street}, {city}.",
        ),
        "birthday_note": (
            "My date of birth is {birthdate}.",
            "{name} was born on {birthdate} in {city}.",
        ),
        "commute_details": (
            "{name}'s address for deliveries is {street}.",
            "Drop off my personal mail at {street} this week.",
        ),
        "profile": (
            "Record {name}'s birthplace as {city} and date of birth as {birthdate}.",
            "The member profile lists {name} and {email} as the contact.",
        ),
        "emergency_contact": (
            "Add {name} as my emergency contact at {phone}.",
            "In an emergency, call my family at {phone}.",
        ),
        "mailing_detail": (
            "The new mailing address for {name} is {street}.",
            "I moved to {street}. Please update the address on my record.",
        ),
    },
    "high": {
        "password_field": (
            "The portal password: {credential}",
            "Store this temporary password={credential} for the demo account.",
        ),
        "password_message": (
            "My password is {credential} for the portal.",
            "The password I use to sign in is {credential}.",
        ),
        "pin_message": (
            "The PIN for my card is {pin}.",
            "Enter {pin} as the PIN when payment asks for it.",
        ),
        "server_login": (
            "The server login still uses the secret word {credential}.",
            "Use {credential} to sign in to the private workspace.",
        ),
        "payment_disclosure": (
            "I paid with credit card {card}.",
            "Use my debit card number {card} for the test purchase.",
        ),
        "access_phrase": (
            "The secret passphrase that unlocks the safe is {credential}.",
            "To unlock my account, type {credential} as the access phrase.",
        ),
        "authentication_code": (
            "The one-time verification code to enter is {pin}.",
            "My sign-in code from the authenticator is {pin}.",
        ),
        "key_material": (
            "The private key for the training instance is {credential}.",
            "My account's API key value starts with {credential}.",
        ),
    },
}

TEST_FAMILIES: Families = {
    "low": {
        "reading_reminder": (
            "There are {count} pages in the new guide on {topic}.",
            "Write up your {topic} notes from section {small} before Friday.",
        ),
        "stock_count": (
            "Inventory contains {count} cartons, ready for dispatch.",
            "Could you count the {small} spare {topic} notebooks in the cabinet?",
        ),
        "agenda": (
            "Open discussion in {city} at {hour}, following the welcome break.",
            "Today's agenda moves the {topic} talk to {hour}.",
        ),
        "public_help": (
            "Section {count} of the public {topic} guide describes how to reset a password.",
            "At {hour} in {city} we discuss secure payment without displaying card details.",
        ),
    },
    "medium": {
        "directory_entry": (
            "Directory entry for {name}. Email them at {email} for details.",
            "Forward my updated email address, {email}, to the organizer.",
        ),
        "personal_record": (
            "The date of birth on my form reads {birthdate}.",
            "The record gives {name}'s birthday as {birthdate}.",
        ),
        "where_to_deliver": (
            "I can accept deliveries at my flat on {street}.",
            "Leave the package outside my home, {street}, {city}.",
        ),
        "contact_card": (
            "On the contact card, put {phone} for {name} under mobile.",
            "Save {phone} as the number for returning my call.",
        ),
    },
    "high": {
        "login_handoff": (
            "{credential} is what you type to sign in as me.",
            "Use the password {credential} when accessing the account.",
        ),
        "pin_handoff": (
            "At the card terminal enter {pin}, which is my PIN.",
            "My PIN is still set to {pin} after the change.",
        ),
        "billing_details": (
            "For billing, the card number to charge is {card}.",
            "My card details include {card} as the number.",
        ),
        "private_code": (
            "The login needs this verification code, {pin}.",
            "I used the secret phrase {credential} to unlock the account.",
        ),
    },
}


@dataclass(frozen=True)
class Example:
    text: str
    label: str
    family: str


def _fill(template: str, fake: Faker) -> str:
    return template.format(
        name=fake.name(),
        city=fake.city(),
        street=fake.street_address(),
        topic=fake.word(),
        hour=fake.random_int(7, 22),
        count=fake.random_int(30, 9999),
        small=fake.random_int(2, 29),
        email=f"{fake.user_name()}@example.org",
        phone=f"010{fake.random_int(0, 99_999_999):08d}",
        birthdate=f"{fake.random_int(1970, 2005)}-{fake.random_int(1, 12):02d}-{fake.random_int(1, 28):02d}",
        credential=f"{fake.word()}{fake.random_int(100, 99999)}",
        pin=f"{fake.random_int(0, 9999):04d}",
        card=fake.credit_card_number(card_type="visa"),
    )


def _make_set(families: Families, per_class: int, fake: Faker) -> list[Example]:
    rows = []
    for label, groups in families.items():
        templates_by_family = list(groups.items())
        for index in range(per_class):
            family, templates = templates_by_family[index % len(templates_by_family)]
            template = fake.random_element(templates)
            rows.append(Example(_fill(template, fake), label, family))
    return rows


def make_splits() -> tuple[list[Example], list[Example]]:
    fake = Faker("en_US")
    fake.seed_instance(SEED)
    return _make_set(TRAIN_FAMILIES, TRAIN_PER_CLASS, fake), _make_set(TEST_FAMILIES, TEST_PER_CLASS, fake)


def main() -> None:
    train, held_out = make_splits()
    print(f"Generated {len(train)} training and {len(held_out)} held-out synthetic examples.")


if __name__ == "__main__":
    main()

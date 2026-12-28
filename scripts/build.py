#!/usr/bin/env python3
"""
PetRadius static site builder.

Edit the PETS / RESOURCES data below, then run from the repo root:

    python3 scripts/build.py

Every page is written as  <folder>/index.html  so URLs stay clean
(e.g. /about/ instead of /about.html). All links are relative, so the
site works on a GitHub Pages user site (name.github.io) or a project
site (name.github.io/repo/).
"""
import html
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_NAME = "PetRadius"
# Live site address, e.g. "https://username.github.io/petradius". Social sites (Facebook, iMessage,
# Slack, X) need a full URL for the share thumbnail; leave empty to use a relative path.
SITE_URL = "https://petradius.org"
EMAIL = "petradius.official@gmail.com"
INSTAGRAM_HANDLE = "petradiusofficial"
INSTAGRAM_URL = "https://www.instagram.com/petradiusofficial/"
TAGLINE = "Connecting loving families with pets in need of a forever home."

# ----------------------------------------------------------------------
# DATA
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# PETS — loaded from scripts/data/pets.csv (export of the "Pets" sheet)
# Photos: put a square image at assets/img/pets/<slug>.webp (or .jpg/.png)
# and it will be used automatically; otherwise a placeholder is shown.
# ----------------------------------------------------------------------
import csv
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from guides import GUIDES, STAGES as GUIDE_STAGES, BODIES as GUIDE_BODIES
import re

PETS_CSV = os.path.join(ROOT, "scripts", "data", "pets.csv")

SHELTERS = {
    "irvine animal care center": {"name": "Irvine Animal Care Center", "location": "Irvine, CA",
                                  "url": "https://cityofirvine.gov/irvine-animal-care-center/adopt-pet"},
    "no stray left behind": {"name": "No Stray Left Behind", "location": "Tustin, CA",
                             "url": "https://www.nostrayleftbehind.com/adopt-a-dog.html"},
    "oc animal care": {"name": "OC Animal Care", "location": "Tustin, CA", "url": "https://www.ocpetinfo.com/adopt"},
    "laguna beach": {"name": "Laguna Beach Animal Shelter", "location": "Laguna Beach, CA",
                     "url": "https://www.petfinder.com/member/us/ca/laguna-beach/laguna-beach-animal-shelter-ca25"},
    "la animal services": {"name": "LA Animal Services", "location": "Los Angeles, CA",
                           "url": "https://www.laanimalservices.com/adopt"},
    "pets in need": {"name": "Pets In Need", "location": "Redwood City, CA", "url": "https://www.petsinneed.org"},
    "pasedena humane": {"name": "Pasadena Humane", "location": "Pasadena, CA", "url": "https://pasadenahumane.org"},
    "pasadena humane": {"name": "Pasadena Humane", "location": "Pasadena, CA", "url": "https://pasadenahumane.org"},
    "best friends animal sanctuary": {"name": "Best Friends Animal Sanctuary", "location": "Kanab, UT",
                                      "url": "https://bestfriends.org/adopt/adopt-our-sanctuary/dogs"},
    "wags and walks": {"name": "Wags and Walks", "location": "Los Angeles, CA",
                       "url": "https://www.wagsandwalks.org/available-dogs-la"},
    "bradshaw animal shelter": {"name": "Bradshaw Animal Shelter", "location": "Sacramento, CA",
                                "url": "https://24petconnect.com/SacramentoCountyAdoptablePets?at=DOG"},
    "eastwood ranch foundation": {"name": "Eastwood Ranch Foundation", "location": "Agoura Hills, CA",
                                  "url": "https://eastwoodranch.org/adoptable-pets/"},
    "pet orphans of southern california": {"name": "Pet Orphans of Southern California", "location": "Van Nuys, CA",
                                           "url": "https://petorphans.org/adoptions/"},
    "seaaca": {"name": "SEAACA", "location": "Downey, CA",
               "url": "https://www.seaaca.org/adoptions/view-our-animals"},
}

# Small clean-ups for typos / missing columns in the sheet
BREED_FIXES = {"Skey Terrier": "Skye Terrier", "German Shephard Mix": "German Shepherd Mix",
               "Staffordshire Bull terrier": "Staffordshire Bull Terrier", "Jack Russell Terrier mix": "Jack Russell Terrier Mix",
               "Poodle mix": "Poodle Mix", "Chihuahua / Mixed Breed (Medium)": "Chihuahua / Mixed Breed"}
NAME_OVERRIDES = {
    # Breed, age and gender come from Mimi's story ("10-year-old Pit Bull mix", "her")
    "Mimi": {"breed": "Pit Bull Mix", "age": "Senior", "gender": "Female"},
    # Bonded pair: Remi is female, Harley is male
    "Harley AND Remi": {"name": "Harley & Remi", "gender": "Male & Female"},
}
# Breed words that mark a pet as a cat (everything else is listed as a dog)
CAT_BREED_WORDS = ("shorthair", "short hair", "longhair", "medium hair", "himalayan", "siamese", "bobtail")
FEATURED = ["aj", "rollie-pollie", "lili", "peppa-pug"]
# Status column (optional, last column of the sheet): Available, Pending, Adopted, Unavailable...
STATUS_ORDER = ["Available", "Pending", "Adopted", "Unavailable"]
EMPTY_NOTES = ("reference: story", "detailed personality story isn")


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("&", "and")).strip("-")


def clean(text):
    return re.sub(r"[ \t]+", " ", (text or "").replace("\r", "")).strip()


def parse_medical(text):
    out = {}
    # Labels need a colon ("Medical:") so words like "medical records" aren't split; "Weight 9 lbs" is allowed
    parts = re.split(r"\b(Medical|Meical|Color)\s*:|\b(?:(Weight)\s*:|(Weight)(?=\s+\d))", text or "", flags=re.I)
    parts = [x for x in parts if x is not None]
    for i in range(1, len(parts) - 1, 2):
        key = parts[i].lower().replace("meical", "medical")
        val = clean(parts[i + 1]).strip(" .")
        if val.startswith("(") and val.endswith(")"):
            val = val[1:-1].strip()
        if not val or val.lower().startswith("not listed"):
            continue
        if key == "weight":
            val = re.sub(r"\s*(lbs?|pounds)\b\.?", " lbs", val, flags=re.I).strip()
            val = re.sub(r"(\d)\s*-\s*(\d)", "\\1\u2013\\2", val)
            if re.fullmatch(r"[\d.]+", val):
                val += " lbs"
        out[key] = val[0].upper() + val[1:]
    return out


def find_photo(slug):
    for ext in ("webp", "jpg", "jpeg", "png"):
        if os.path.exists(os.path.join(ROOT, "assets", "img", "pets", f"{slug}.{ext}")):
            return f"assets/img/pets/{slug}.{ext}"
    return None


def load_pets():
    pets, seen = [], set()
    with open(PETS_CSV, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.reader(fh))
    for row in rows[1:]:
        status = clean(row[11]).title() if len(row) > 11 else ""
        status = status or "Available"
        row = (row + [""] * 11)[:11]
        name, breed, age, gender, story, _img, medical, traits, shelter, hours, link = row
        # The "Image URL" column holds a link to the pet's own page on the shelter's site, when known
        link = link.strip() if link.strip().startswith("http") else ""
        name = clean(name)
        if not name:
            continue
        ov = NAME_OVERRIDES.get(name, {})
        breed = ov.get("breed") or clean(re.sub(r"\s*\n\s*", " ", breed))
        breed = BREED_FIXES.get(breed, breed)
        age = (ov.get("age") or clean(age)).title()
        gender = (ov.get("gender") or clean(gender)).title().replace("And", "&")
        story = (story or "").replace("\r", "").strip()
        traits = clean(traits)
        if traits.lower().startswith(EMPTY_NOTES):
            traits = ""
        if len(traits) > 140:          # long first-person bios live in the traits column
            story = (story + "\n\n" + traits).strip() if story else traits
            traits = ""
        sh = SHELTERS.get(clean(shelter).lower(), {"name": clean(shelter), "location": "", "url": ""})
        pet_type = "Cat" if any(k in breed.lower() for k in CAT_BREED_WORDS) else "Dog"
        slug = slugify(ov.get("name", name))
        if slug in seen:
            slug = f"{slug}-{slugify(sh['name'])}"
        base, n = slug, 2
        while slug in seen:
            slug, n = f"{base}-{n}", n + 1
        seen.add(slug)
        med = parse_medical(medical)
        pets.append({
            "slug": slug, "name": ov.get("name", name), "type": pet_type, "breed": breed or "Mixed breed",
            "age": age, "sex": gender, "location": sh["location"],
            "medical": med.get("medical", ""), "color": med.get("color", ""), "weight": med.get("weight", ""),
            "characteristics": traits, "story": story,
            "shelter": sh["name"], "shelter_location": sh["location"], "shelter_url": sh["url"], "listing_url": link,
            "hours": clean(hours),
            "photo": find_photo(slug),
            "status": status,
            "featured": slug in FEATURED and status == "Available",
        })
    # Available pets first; within each group, pets with photos first, then sheet order
    pets.sort(key=lambda x: (0 if x["status"] == "Available" else 1, 0 if x["photo"] else 1))
    return pets


def pet_img(pet):
    if pet["photo"]:
        return pet["photo"]
    # Pets no longer listed get a "Photo unavailable" image instead of "Photo coming soon"
    suffix = "" if pet["status"] == "Available" else "-unavailable"
    return f"assets/img/pets/placeholder-{pet['type'].lower()}{suffix}.webp"


PETS = load_pets()

# Pet product recommendations for beginners: (category key, name, why we like it, Amazon link)
# Links with /dp/ go to a specific product. Links with /s?k= open an Amazon search for that product —
# swap in a /dp/ link whenever you pick the exact listing you want to recommend.
PRODUCT_CATEGORIES = [
    ("feeding", "\U0001F37D️", "Feeding", "Bowls, food and feeders for healthy mealtimes."),
    ("walking", "\U0001F9AE", "Walking & ID", "Everything for safe, comfortable walks."),
    ("home", "\U0001F6CF️", "Home & comfort", "A safe, cozy space for your new pet to settle in."),
    ("grooming", "✂️", "Grooming", "Basics to keep coats, nails and skin healthy at home."),
    ("toys", "\U0001F9F8", "Toys & enrichment", "Mental stimulation that tires dogs out and prevents boredom."),
    ("training", "\U0001F9B4", "Training & clean-up", "Rewards for good behavior and help with accidents."),
    ("travel", "\U0001F697", "Car & travel", "Safe, clean rides to the vet, the park and beyond."),
    ("cats", "\U0001F431", "For cats", "Essentials for welcoming a new cat home."),
]
PRODUCTS = [
    ("feeding", "Large-Breed Puppy Food with DHA", "Puppy formula with DHA for brain and vision development and calcium for strong bones and teeth.", "https://www.amazon.com/dp/B002OY0Q9K"),
    ("feeding", "Stainless Steel Food & Water Bowls", "Durable, dishwasher-safe and doesn’t hold odors — the bowl type our budget guide recommends.", "https://www.amazon.com/s?k=stainless+steel+dog+bowls+non+slip"),
    ("feeding", "Outward Hound Slow Feeder", "Makes mealtime last longer for dogs that eat too quickly.", "https://www.amazon.com/s?k=Outward+Hound+Fun+Feeder"),
    ("feeding", "Portable Dog Water Bottle", "Convenient for walks, hikes, and trips.", "https://www.amazon.com/s?k=portable+dog+water+bottle"),
    ("walking", "6-Foot Dog Leash", "A standard leash for daily walks and training.", "https://www.amazon.com/s?k=6+foot+durable+dog+leash"),
    ("walking", "Rabbitgoo Adjustable Dog Harness", "Comfortable harness for everyday walks.", "https://www.amazon.com/s?k=Rabbitgoo+adjustable+dog+harness"),
    ("walking", "Personalized ID Tag", "Your phone number on the collar is the fastest way home if your pet slips out.", "https://www.amazon.com/s?k=personalized+dog+id+tag"),
    ("walking", "Earth Rated Poop Bags", "Thick waste bags with convenient dispensers.", "https://www.amazon.com/s?k=Earth+Rated+dog+poop+bags"),
    ("home", "Washable Dog Bed", "Comfortable resting space with removable, washable covers.", "https://www.amazon.com/s?k=washable+orthopedic+dog+bed"),
    ("home", "Wire Dog Crate with Divider", "A safe den for crate training; the divider lets the crate grow with a puppy.", "https://www.amazon.com/s?k=wire+dog+crate+with+divider"),
    ("home", "Pet Gate", "Keeps a new pet in a safe “quiet zone” during the first week.", "https://www.amazon.com/s?k=pet+gate+for+doorways"),
    ("grooming", "Hertzko Self-Cleaning Brush", "Grooming brush with retractable bristles for easier cleaning.", "https://www.amazon.com/s?k=Hertzko+self+cleaning+dog+brush"),
    ("grooming", "KONG ZoomGroom Brush", "Rubber grooming brush that helps remove loose fur.", "https://www.amazon.com/s?k=KONG+ZoomGroom"),
    ("grooming", "Dog Nail Clippers with Safety Guard", "The guard helps you avoid cutting too short while you build confidence.", "https://www.amazon.com/s?k=dog+nail+clippers+safety+guard"),
    ("grooming", "Gentle Oatmeal Dog Shampoo", "Soap-free and soothing for sensitive or itchy skin.", "https://www.amazon.com/s?k=oatmeal+dog+shampoo"),
    ("toys", "KONG Classic", "Stuff it with food and freeze it — our Essential Blueprint’s favorite boredom buster.", "https://www.amazon.com/s?k=KONG+Classic+dog+toy"),
    ("toys", "Snuffle Mat", "Sniffing is tiring work: 15 minutes of sniffing equals about an hour of running.", "https://www.amazon.com/s?k=snuffle+mat+for+dogs"),
    ("toys", "Outward Hound Puzzle Toy", "Interactive toy that encourages problem-solving.", "https://www.amazon.com/s?k=Outward+Hound+dog+puzzle+toy"),
    ("toys", "Chuckit! Ultra Ball", "Durable fetch ball for outdoor play.", "https://www.amazon.com/s?k=Chuckit+Ultra+Ball"),
    ("training", "Small Soft Training Treats", "Tiny, low-calorie rewards you can give often during short training sessions.", "https://www.amazon.com/s?k=small+soft+dog+training+treats"),
    ("training", "Treat Pouch", "Keeps treats handy so you can reward good behavior within 1–2 seconds.", "https://www.amazon.com/s?k=dog+treat+training+pouch"),
    ("training", "Nature’s Miracle Stain & Odor Remover", "Helps clean up pet accidents and odors.", "https://www.amazon.com/s?k=Natures+Miracle+dog+stain+odor+remover"),
    ("travel", "Waterproof Dog Car Seat Cover", "Protects your car seats from dirt and fur.", "https://www.amazon.com/s?k=waterproof+dog+car+seat+cover"),
    ("travel", "Crash-Tested Dog Car Harness", "A restraint option for safer car travel. Check vehicle compatibility and independent crash-testing information.", "https://www.amazon.com/s?k=crash+tested+dog+car+harness"),
    ("cats", "Large Litter Box", "Remember the N + 1 rule: one box per cat, plus one.", "https://www.amazon.com/s?k=large+cat+litter+box"),
    ("cats", "Sisal Scratching Post", "Gives claws a better target than your furniture — tall enough for a full stretch.", "https://www.amazon.com/s?k=tall+sisal+cat+scratching+post"),
    ("cats", "Wand Toy", "Lets you play without using your hands as toys.", "https://www.amazon.com/s?k=cat+wand+toy+feather"),
    ("cats", "Cat Water Fountain", "Cats prefer moving water; a fountain helps them drink more.", "https://www.amazon.com/s?k=cat+water+fountain"),
    ("cats", "Hard-Sided Cat Carrier", "For safe trips to the vet and the ride home from the shelter.", "https://www.amazon.com/s?k=hard+sided+cat+carrier"),
]

# Homepage FAQ: (category, [(question, answer), ...]). Each category is a tab; its first question starts open.
FAQS = [
    ("General", [
        ("What is PetRadius?",
         "PetRadius is a platform that connects potential adopters with local animal shelters and rescue organizations. We make finding adoptable pets easier through detailed pet profiles, stories, and search tools."),
        ("Is PetRadius free to use?",
         "Yes! PetRadius is completely free for people looking to discover adoptable pets and learn more about animal adoption."),
        ("Does PetRadius operate as an animal shelter?",
         "No. PetRadius is an online platform that helps connect people with shelters and rescue organizations. All adoptions are handled directly through the respective organizations."),
        ("Where does PetRadius get its pet listings?",
         "Our listings come from animal shelters and rescue organizations. We work to share accurate and updated information about available pets."),
    ]),
    ("Adoption", [
        ("How do I adopt a pet I find on PetRadius?",
         "Once you find a pet you’re interested in, visit the associated shelter’s profile or website to learn about its adoption process and submit an application."),
        ("Can I meet a pet before adopting it?",
         "Yes! Most shelters allow potential adopters to schedule a meeting with an animal before making an adoption decision. Contact the shelter directly for details."),
        ("What should I consider before adopting a pet?",
         "Consider your lifestyle, living situation, available time, financial responsibilities, and the long-term commitment of caring for an animal."),
        ("Are all pets listed on PetRadius still available?",
         "Availability can change quickly as pets get adopted or placed on hold. We recommend contacting the shelter directly to confirm a pet’s current availability."),
        ("Can I adopt a pet from a shelter outside my area?",
         "Adoption policies vary by organization. Some shelters accept applications from people outside their local area, while others have geographic restrictions."),
    ]),
    ("Shelters & Rescues", [
        ("Can my animal shelter partner with PetRadius?",
         "Absolutely! We welcome partnerships with animal shelters and rescue organizations interested in increasing their visibility and helping more animals find homes."),
        ("Does PetRadius charge shelters to be featured?",
         "No. Our goal is to provide shelters with free promotional opportunities and help increase exposure for their adoptable animals."),
        ("How can my shelter submit pets to PetRadius?",
         "Shelters interested in being featured can contact our team to discuss partnership opportunities and the process of submitting pet profiles."),
        ("Can shelters request specific animals to be featured?",
         "Yes! We especially encourage shelters to share animals that have been waiting longer for adoption or need additional visibility."),
    ]),
    ("Website & Features", [
        ("How can I search for specific pets?",
         "You can use our search filters to narrow down available pets based on factors such as location, breed, age, and size."),
        ("Why does PetRadius include individual pet stories?",
         "We believe every animal has a unique personality and background. Sharing their stories helps potential adopters connect with pets beyond their basic information."),
        ("What should I do if I notice incorrect information on a pet profile?",
         "Please contact us with the pet’s name and the information that needs updating so we can look into it."),
    ]),
]


def share_btn(path, title, label=True, cls=""):
    """Share button. path is relative to the site root, e.g. 'pets/pet/?id=aj'.
    Desktop: copies the link. Phones: opens the phone's share sheet. Handled in main.js."""
    text = '<span>Share</span>' if label else ''
    return (f'<button class="share-btn{" icon-only" if not label else ""}{(" " + cls) if cls else ""}" type="button" '
            f'data-share="{e(path)}" data-share-title="{e(title)}" aria-label="Share {e(title)}">{icon("share")}{text}</button>')


RESOURCES = [
    # (section, title, description, image, url) — websites and videos.
    # Guides live in scripts/guides.py and products in PRODUCTS below.
    # Keep this list in the order resources were added (oldest first, newest last).
    # The Resources page shows each section newest-first.
    ("website", "AAHA Canine Vaccination Guidelines", "These Guidelines empower veterinarians to make the best possible personalized recommendations for their patients by determining which vaccines are essential for each individual dog.",
     "aaha-vaccination-guidelines", "https://www.aaha.org/resources/2022-aaha-canine-vaccination-guidelines/"),
    ("website", "How To Groom Your Dog Like a Pro", "A practical guide for dog owners who want to keep their pup looking and feeling great without the salon appointment.",
     "dog-grooming", "https://www.igroomhub.com.au/blog/how-to-groom-a-dog"),
    ("website", "Pet Age Calculator", "Ever wonder how old your dog is in human years?",
     "pet-age-calculator", "https://www.pedigree.com/age-calculator"),
    ("website", "ASPCA Pet Care", "The ASPCA\u2019s pet care hub, with guides for dogs, cats and horses, poison control advice, pet planning and seasonal safety tips.",
     "aspca-pet-care", "https://www.aspca.org/pet-care"),
    ("website", "Humane World Animal Care Resources", "Expert-curated guides from Humane World for Animals on adoption, health, behavior and living humanely alongside pets and wildlife.",
     "humane-world-care-resources", "https://www.humaneworld.org/en/animal-care-resources"),
    ("website", "Best Friends Pet Care Resources", "A free library from Best Friends Animal Society on pet health, training, behavior, adoption and rescue, written by vets and behavior specialists.",
     "best-friends-pet-care", "https://bestfriends.org/pet-care-resources"),
    ("website", "Canine Separation Anxiety: Strategies for Treatment and Management", "A veterinary research review on why some dogs struggle when left alone, and the training approaches that help them cope with gradually longer absences.",
     "canine-separation-anxiety", "https://pmc.ncbi.nlm.nih.gov/articles/PMC7521022/"),
    ("video", "How To Teach Your Dog The Basics", "Training your dog is important, and there are some basics every dog should know. In this video I show you how to train your dog the basic commands.",
     "dog-training-basics", "https://www.youtube.com/watch?v=lUzcA9qa_P8"),
    ("video", "New Dog Owner Guide", "A starting point from Primal Canine for anyone who has just adopted a dog, covering what to focus on as your new companion settles in.",
     "new-dog-owner-guide", "https://www.youtube.com/watch?v=OS7rLp_8NQc"),
    ("video", "New Puppy Survival Guide: The First 24 Hours", "Trainer Zak George brings home a new puppy and walks through the first day together, the opening episode of a series built on positive-reinforcement training.",
     "new-puppy-first-24-hours", "https://www.youtube.com/watch?v=zt3AVydlc2g"),
    ("video", "Rescue Dog\u2019s First Day & First Week: What No One Tells You", "A day-by-day look from Rescue Dogs 101 at the first seven days with a newly adopted rescue dog, with tips to make the move into a new home calmer and safer.",
     "rescue-dog-first-week", "https://www.youtube.com/watch?v=MxDI2Le13WQ"),
]

# ----------------------------------------------------------------------
# ICONS (inline SVG, lucide-style)
# ----------------------------------------------------------------------
def icon(name, extra=""):
    paths = {
        "arrow-right": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
        "arrow-left": '<path d="m12 19-7-7 7-7"/><path d="M19 12H5"/>',
        "chevron-right": '<path d="m9 18 6-6-6-6"/>',
        "chevron-down": '<path d="m6 9 6 6 6-6"/>',
        "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
        "heart": '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
        "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
        "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
        "leaf": '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/><path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/>',
        "home": '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 0 0 1 1h4v-6h4v6h4a1 1 0 0 0 1-1V9.5"/>',
        "globe": '<circle cx="12" cy="12" r="10"/><path d="M21.54 15H17a2 2 0 0 0-2 2v4.54"/><path d="M7 3.34V5a3 3 0 0 0 3 3a2 2 0 0 1 2 2c0 1.1.9 2 2 2a2 2 0 0 0 2-2c0-1.1.9-2 2-2h3.17"/><path d="M11 21.95V18a2 2 0 0 0-2-2a2 2 0 0 1-2-2v-1a2 2 0 0 0-2-2H2.05"/>',
        "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h18"/>',
        "gender": '<circle cx="10" cy="14" r="5"/><path d="M13.5 10.5 20 4"/><path d="M15 4h5v5"/>',
        "pin": '<path d="M20 10c0 4.99-5.54 10.19-7.4 11.8a1 1 0 0 1-1.2 0C9.54 20.19 4 14.99 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
        "send": '<path d="M14.54 21.69a.5.5 0 0 0 .94-.03l6.5-19a.5.5 0 0 0-.64-.64l-19 6.5a.5.5 0 0 0-.03.94l7.93 3.18a2 2 0 0 1 1.11 1.11z"/><path d="m21.85 2.15-10.94 10.94"/>',
        "clipboard": '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="m9 14 2 2 4-4"/>',
        "book": '<path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/>',
        "paw": '<circle cx="11" cy="4" r="2"/><circle cx="18" cy="8" r="2"/><circle cx="20" cy="16" r="2"/><path d="M9 10a5 5 0 0 1 5 5v3.5a3.5 3.5 0 0 1-6.84 1.045Q6.52 17.48 4.46 16.84A3.5 3.5 0 0 1 5.5 10Z"/>',
        "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
        "logout": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m16 17 5-5-5-5"/><path d="M21 12H9"/>',
        "eye": '<path d="M2.06 12.35a1 1 0 0 1 0-.7 10.75 10.75 0 0 1 19.88 0 1 1 0 0 1 0 .7 10.75 10.75 0 0 1-19.88 0"/><circle cx="12" cy="12" r="3"/>',
        "mail": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
        "lock": '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
        "instagram": '<rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r=".6" fill="currentColor"/>',
        "share": '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.59 13.51 6.83 3.98"/><path d="m15.41 6.51-6.82 3.98"/>',
        "x": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
        "download": '<path d="M12 15V3"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/>',
        "external": '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
    }
    # width/height are a fallback so icons stay small even if a stylesheet fails to load (CSS sets the real size)
    return ('<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.6" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"%s>%s</svg>') % (extra, paths[name])

e = html.escape

# ----------------------------------------------------------------------
# LAYOUT
# ----------------------------------------------------------------------
NAV = [("about", "About"), ("pets", "Pet Profiles"), ("resources", "Resources"), ("quiz", "Quiz"), ("contact", "Contact")]
# Where a nav item links to when it isn't its own folder (Resources opens on the Guides tab)
NAV_HREF = {"resources": "guides"}


def layout(path, title, description, body, active="", extra_head="", extra_scripts="", body_class="", page=""):
    depth = len([p for p in path.split("/") if p])
    p = "../" * depth or "./"

    def nav_items(cls_icon=False):
        out = []
        for slug, label in NAV:
            cur = ' aria-current="page"' if slug == active else ""
            chev = icon("chevron-right") if cls_icon else ""
            out.append(f'<li><a href="{p}{NAV_HREF.get(slug, slug)}/"{cur}>{label}{chev}</a></li>')
        return "\n          ".join(out)

    full_title = f"{title} | {SITE_NAME}" if title != SITE_NAME else f"{SITE_NAME} — Every Pet Deserves a Loving Home"
    cls = f' class="{body_class}"' if body_class else ""
    cls += f' data-base="{p}"' + (f' data-page="{page}"' if page else "")
    page_url = (SITE_URL.rstrip("/") + "/" + (path.strip("/") + "/" if path.strip("/") else "")) if SITE_URL else ""
    page_url_tags = (f'\n  <meta property="og:url" content="{page_url}">\n  <link rel="canonical" href="{page_url}">') if page_url else ""
    og_img = (SITE_URL.rstrip("/") + "/" if SITE_URL else p) + "assets/img/og-image.jpg"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(full_title)}</title>
  <meta name="description" content="{e(description)}">
  <meta name="theme-color" content="#ffffff">
  <meta property="og:title" content="{e(full_title)}">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{SITE_NAME}">{page_url_tags}
  <meta property="og:image" content="{og_img}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="PetRadius homepage: Every Pet Deserves a Loving Home">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{e(full_title)}">
  <meta name="twitter:description" content="{e(description)}">
  <meta name="twitter:image" content="{og_img}">
  <link rel="icon" href="{p}assets/img/favicon-32.png" type="image/png" sizes="32x32">
  <link rel="icon" href="{p}assets/img/favicon.png" type="image/png" sizes="64x64">
  <link rel="apple-touch-icon" href="{p}assets/img/apple-touch-icon.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Figtree:ital,wght@0,300..900;1,300..900&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{p}assets/css/style.css">{extra_head}
</head>
<body{cls}>
  <a class="skip-link" href="#main">Skip to content</a>

  <header class="site-header">
    <div class="container header-inner">
      <a class="brand" href="{p}" aria-label="{SITE_NAME} home">
        <img src="{p}assets/img/logo.webp" alt="" width="36" height="36">
        <span>{SITE_NAME}</span>
      </a>
      <nav class="main-nav" aria-label="Main">
        <ul>
          {nav_items()}
        </ul>
      </nav>
      <div class="header-actions" data-auth="out">
        <a class="btn btn-outline" href="{p}signup/">Sign Up</a>
        <a class="btn btn-primary" href="{p}login/">Login</a>
      </div>
      <div class="account-menu" data-auth="in" hidden>
        <button class="avatar-btn" type="button" aria-haspopup="true" aria-expanded="false" aria-label="Account menu">
          <span class="avatar" data-user-avatar>{icon('user')}</span>
          <span class="account-name" data-user-first>Account</span>
          {icon('chevron-down')}
        </button>
        <div class="account-dropdown" hidden>
          <div class="account-who"><span class="avatar avatar-sm" data-user-avatar>{icon('user')}</span><span><strong data-user-name>My account</strong><small data-user-email></small></span></div>
          <a href="{p}profile/">{icon('user')}My profile</a>
          <a href="{p}profile/#favorites">{icon('heart')}Favorite pets</a>
          <a href="{p}profile/#quizzes">{icon('clipboard')}Quiz history</a>
          <button type="button" data-signout>{icon('logout')}Log out</button>
        </div>
      </div>
      <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="mobile-menu" aria-label="Open menu">
        <span class="bars"><span></span><span></span><span></span></span>
      </button>
    </div>
  </header>

  <div class="mobile-menu" id="mobile-menu" aria-hidden="true">
    <nav aria-label="Mobile">
      <ul>
          {nav_items(True)}
      </ul>
    </nav>
    <div class="mobile-actions" data-auth="out">
      <a class="btn btn-outline" href="{p}signup/">Sign Up</a>
      <a class="btn btn-primary" href="{p}login/">Login</a>
    </div>
    <div class="mobile-account" data-auth="in" hidden>
      <a class="mobile-account-card" href="{p}profile/">
        <span class="avatar" data-user-avatar>{icon('user')}</span>
        <span><strong data-user-name>My account</strong><small data-user-email></small></span>
        {icon('chevron-right')}
      </a>
      <button class="btn btn-outline btn-block mobile-logout" type="button" data-signout>Log out</button>
    </div>
    <p class="mobile-contact">Questions? <a href="mailto:{EMAIL}">{EMAIL}</a></p>
  </div>

  <main id="main">
{body}
  </main>

  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div class="footer-brand">
          <a class="brand" href="{p}">
            <img src="{p}assets/img/logo.webp" alt="" width="36" height="36">
            <span>{SITE_NAME}</span>
          </a>
          <p>{TAGLINE}</p>
        </div>
        <div>
          <h3>Explore</h3>
          <ul>
            {"".join(f'<li><a href="{p}{NAV_HREF.get(s, s)}/">{l}</a></li>' for s, l in NAV)}
          </ul>
        </div>
        <div>
          <h3 class="caps">Contact</h3>
          <ul class="footer-contact">
            <li><a href="mailto:{EMAIL}">{icon('mail')}<span>{EMAIL}</span></a></li>
            <li><a href="{INSTAGRAM_URL}" target="_blank" rel="noopener">{icon('instagram')}<span>@{INSTAGRAM_HANDLE}</span></a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <p class="copyright">&copy; {SITE_NAME}. All Rights Reserved.</p>
        <nav class="legal-links" aria-label="Legal"><a href="{p}privacy/">Privacy Policy</a><a href="{p}terms/">Terms of Service</a></nav>
      </div>
    </div>
  </footer>

  <script src="{p}assets/js/main.js"></script>{extra_scripts}
  <script type="module" src="{p}assets/js/account.js"></script>
</body>
</html>
"""


def status_badge(pet):
    if pet["status"] == "Available":
        return ""
    return f'<span class="status-badge status-{slugify(pet["status"])}">{e(pet["status"])}</span>'


# City -> region, for the location filter on the Pet Profiles page. Add new cities here.
REGIONS = {
    "Tustin, CA": "Orange County", "Irvine, CA": "Orange County", "Laguna Beach, CA": "Orange County",
    "Los Angeles, CA": "Los Angeles County", "Downey, CA": "Los Angeles County", "Agoura Hills, CA": "Los Angeles County", "Van Nuys, CA": "Los Angeles County", "Sacramento, CA": "Sacramento County", "Pasadena, CA": "Los Angeles County",
    "Redwood City, CA": "Bay Area",
    "Kanab, UT": "Utah",
}


def region_of(location):
    return REGIONS.get(location, "Other")


def pet_card(pet, p):
    search = " ".join([pet["name"], pet["breed"], pet["type"], pet["age"], pet["sex"], pet["characteristics"],
                       pet["shelter"], pet["location"], pet["color"]]).lower()
    meta = " · ".join(x for x in [pet["age"], pet["sex"], pet["location"]] if x)
    return f"""        <div class="pet-card-wrap{'' if pet['status'] == 'Available' else ' is-unavailable'}" data-search="{e(search)}" data-type="{pet['type'].lower()}" data-age="{e(pet['age'].lower())}" data-shelter="{slugify(pet['shelter'])}" data-region="{slugify(region_of(pet['location']))}" data-city="{slugify(pet['location'])}" data-status="{slugify(pet['status'])}">
        <a class="pet-card" href="{p}pets/pet/?id={pet['slug']}">
          <div class="thumb"><img src="{p}{pet_img(pet)}" alt="{e(pet['name'])}, {e(pet['breed'])}" loading="lazy" width="577" height="577">{status_badge(pet)}</div>
          <div class="body">
            <div class="row"><h3>{e(pet['name'])}</h3><span class="tag">{e(pet['type'])}</span></div>
            <p class="breed">{e(pet['breed'])}</p>
            <p class="pet-meta">{e(meta)}</p>
          </div>
        </a>
        <button class="card-fav" type="button" data-fav="{pet['slug']}" data-name="{e(pet['name'])}" aria-pressed="false" aria-label="Save {e(pet['name'])} to favorites">{icon('heart')}</button>
        </div>"""


_asset_versions = {}


def _versioned(m):
    """Add ?v=<content hash> to local CSS/JS links so browsers always load the latest file after an update."""
    url = m.group(2)
    rel = re.sub(r"^(\./|\.\./)+", "", url)
    f = os.path.join(ROOT, rel)
    if rel not in _asset_versions and os.path.isfile(f):
        import hashlib
        with open(f, "rb") as fh:
            _asset_versions[rel] = hashlib.sha256(fh.read()).hexdigest()[:8]
    v = _asset_versions.get(rel)
    return f'{m.group(1)}"{url}?v={v}"' if v else m.group(0)


def write(path, content):
    content = re.sub(r'((?:href|src)=)"((?:\./|\.\./)*assets/(?:css|js)/[\w.-]+\.(?:css|js))"', _versioned, content)
    out = os.path.join(ROOT, path, "index.html") if path else os.path.join(ROOT, "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(content)
    print("wrote", os.path.relpath(out, ROOT))


# ----------------------------------------------------------------------
# PAGES
# ----------------------------------------------------------------------
def home():
    p = "./"
    featured = "\n".join(pet_card(x, p) for x in PETS if x.get("featured"))
    # Counted from the site's own data, so the numbers stay accurate as pets/resources are added
    n_shelters = len({x["shelter"] for x in PETS if x["shelter"]})
    n_resources = len(GUIDES) + len(RESOURCES)  # guides + websites + videos (products not counted)
    faq_tabs, faq_panels = [], []
    for ci, (cat, items) in enumerate(FAQS):
        key = slugify(cat)
        on = ci == 0
        faq_tabs.append(f'<button type="button" class="filter-chip" role="tab" id="faq-t-{key}" aria-controls="faq-p-{key}" '
                        f'aria-selected="{"true" if on else "false"}"{"" if on else " tabindex=" + chr(34) + "-1" + chr(34)}>{e(cat)}</button>')
        qs = "\n".join(
            f"""            <details class="faq-item"{' open' if i == 0 else ''}>
              <summary>{e(q)}{icon('chevron-down')}</summary>
              <div class="faq-answer"><p>{e(a)}</p></div>
            </details>""" for i, (q, a) in enumerate(items))
        faq_panels.append(f"""          <div class="faq-list" role="tabpanel" id="faq-p-{key}" aria-labelledby="faq-t-{key}"{'' if on else ' hidden'}>
{qs}
          </div>""")
    faq_items = (f'        <div class="faq-tabs" role="tablist" aria-label="FAQ categories">{"".join(faq_tabs)}</div>\n'
                 + "\n".join(faq_panels))
    body = f"""    <section class="hero" style="background-image:url('assets/img/hero.webp')">
      <div class="container">
        <img class="hero-logo" src="assets/img/logo.webp" alt="" width="44" height="44">
        <h1>Every Pet Deserves a Loving Home</h1>
        <p>Browse pet profiles from local shelters, read their stories, and find your perfect companion.</p>
        <div class="hero-actions">
          <a class="btn btn-primary" href="pets/">Meet our pets {icon('arrow-right')}</a>
          <a class="btn btn-outline-light" href="about/">Learn more</a>
        </div>
      </div>
    </section>

    <section class="stats" aria-label="PetRadius in numbers">
      <div class="container stats-grid">
        <div class="stat">{icon('home')}<strong data-countup="{n_shelters}">{n_shelters}</strong><span>Partner Shelters</span></div>
        <div class="stat">{icon('heart')}<strong data-countup="{len(PETS)}">{len(PETS)}</strong><span>Pet Profiles</span></div>
        <div class="stat">{icon('book')}<strong data-countup="{n_resources}">{n_resources}</strong><span>Resources</span></div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <h2>Featured Pets</h2>
          <p>Meet some of the wonderful animals waiting to meet you.</p>
        </div>
        <div class="pet-grid">
{featured}
        </div>
        <div class="center mt-32">
          <a class="btn btn-ghost" href="pets/">View all pets {icon('arrow-right')}</a>
        </div>
      </div>
    </section>

    <section class="section faq" aria-labelledby="faq-title">
      <div class="container">
        <div class="section-head">
          <h2 id="faq-title">Frequently Asked Questions</h2>
          <p>Answers to common questions about PetRadius and adopting a pet.</p>
        </div>
{faq_items}
      </div>
    </section>

    <section class="cta">
      <div class="container">
        <h2>Ready to Change a Life?</h2>
        <p>Whether you are looking to adopt, foster, or volunteer, there is a place for you in our community.</p>
        <div class="cta-actions">
          <a class="btn btn-light" href="contact/">Get in touch</a>
          <a class="btn btn-outline-light" href="guides/">Adoption Guides</a>
        </div>
      </div>
    </section>"""
    write("", layout("", SITE_NAME, "Browse pet profiles from local shelters, read their stories, and find your perfect companion.", body))


def about():
    p = "../"
    values = [
        ("heart", "Compassion First", "Every animal deserves dignity, care, and love. We put the wellbeing of pets at the center of everything we do."),
        ("shield", "Trust & Transparency", "We believe in honest communication between shelters and adopters. No hidden details, no surprises."),
        ("users", "Community Driven", "Our platform is built by animal lovers, for animal lovers. Together we create a stronger network of care."),
        ("leaf", "Sustainable Impact", "We work toward reducing shelter overcrowding and promoting responsible, lifelong pet ownership."),
    ]
    cards = "\n".join(f'          <div class="value-card">{icon(i)}<h3>{t}</h3><p>{d}</p></div>' for i, t, d in values)
    body = f"""    <section class="page-hero wide">
      <div class="container">
        <h1>Our Mission</h1>
        <p>PetRadius was born from a simple belief: every pet deserves a loving home, and every home deserves a loving pet. We partner with local shelters to showcase their wonderful animals, share their unique stories, and make the adoption process as warm and welcoming as possible.</p>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-head">
          <h2>What We Stand For</h2>
          <p>The values that guide our work every single day.</p>
        </div>
        <div class="values-grid">
{cards}
        </div>
      </div>
    </section>

    <section class="section band">
      <div class="container">
        <div class="section-head"><h2 style="font-size:clamp(28px,4.4vw,36px)">Our Team</h2></div>
        <article class="team-card">
          <div class="person">
            <img src="{p}assets/img/avatar.webp" alt="Ryan Choi" width="130" height="130" loading="lazy">
            <h3>Ryan Choi</h3>
            <span>Founder &amp; CEO</span>
          </div>
          <p class="bio">Growing up, I always loved animals, so adopting a dog was something my family had always wanted to do. When we decided to adopt our dog from Korea, I realized how difficult and confusing the process could be. Information about shelters, available pets, and adoption requirements was often scattered across different websites, making it hard to find trustworthy and up-to-date information. That experience inspired me to create PetRadius, a website designed to make pet adoption easier by connecting people with shelters and adoptable pets in one place. My goal is to help more animals find loving homes while making the adoption process simpler, faster, and more accessible for families everywhere.</p>
        </article>
      </div>
    </section>"""
    write("about", layout("about", "About", "Our mission: every pet deserves a loving home, and every home deserves a loving pet.", body, active="about"))


def pets_index():
    p = "../"
    cards = "\n".join(pet_card(x, p) for x in PETS)
    ages = [a for a in ["Puppy", "Kitten", "Young", "Adult", "Senior"] if any(x["age"] == a for x in PETS)]
    shelters = sorted({x["shelter"] for x in PETS if x["shelter"]})
    age_opts = "".join(f'<option value="{a.lower()}">{a}</option>' for a in ages)
    sh_opts = "".join(f'<option value="{slugify(n)}">{e(n)}</option>' for n in shelters)
    # Location filter: each region, then its cities
    loc_opts = []
    regions = {}
    for x in PETS:
        if x["location"]:
            regions.setdefault(region_of(x["location"]), set()).add(x["location"])
    for reg in sorted(regions, key=lambda r: (r == "Other", r)):
        cities = sorted(regions[reg])
        loc_opts.append(f'<optgroup label="{e(reg)}"><option value="r:{slugify(reg)}">All {e(reg)}</option>'
                        + "".join(f'<option value="c:{slugify(c)}">{e(c.replace(", CA", ""))}</option>' for c in cities) + '</optgroup>')
    loc_opts = "".join(loc_opts)
    present = [st for st in STATUS_ORDER if any(x["status"] == st for x in PETS)]
    present += sorted({x["status"] for x in PETS} - set(STATUS_ORDER))
    st_opts = "".join(f'<option value="{slugify(st)}"{" selected" if st == "Available" else ""}>{e(st)}</option>' for st in present)
    n_dogs = sum(1 for x in PETS if x["type"] == "Dog")
    n_cats = len(PETS) - n_dogs
    body = f"""    <section class="page-hero">
      <div class="container">
        <h1>Pet Profiles</h1>
        <p>Meet the wonderful animals waiting to find their forever families.</p>
        <form class="search" id="pet-search" role="search">
          <label class="visually-hidden" for="pet-q">Search pets</label>
          <input id="pet-q" type="search" placeholder="Search name, breed or personality" autocomplete="off">
          <button type="submit" aria-label="Search">{icon('search')}</button>
        </form>
      </div>
    </section>

    <section class="section pets-section">
      <div class="container">
        <div class="pet-filters" id="pet-filters">
          <div class="type-chips" role="group" aria-label="Filter by type">
            <button type="button" class="filter-chip" data-type-filter="" aria-pressed="true">All <span data-count-type="">{len(PETS)}</span></button>
            <button type="button" class="filter-chip" data-type-filter="dog" aria-pressed="false">Dogs <span data-count-type="dog">{n_dogs}</span></button>
            <button type="button" class="filter-chip" data-type-filter="cat" aria-pressed="false">Cats <span data-count-type="cat">{n_cats}</span></button>
          </div>
          <div class="filter-selects">
            <label class="visually-hidden" for="f-status">Status</label>
            <select id="f-status"><option value="">All statuses</option>{st_opts}</select>
            <label class="visually-hidden" for="f-loc">Location</label>
            <select id="f-loc"><option value="">All locations</option>{loc_opts}</select>
            <label class="visually-hidden" for="f-age">Age</label>
            <select id="f-age"><option value="">Any age</option>{age_opts}</select>
            <label class="visually-hidden" for="f-shelter">Shelter</label>
            <select id="f-shelter"><option value="">All shelters</option>{sh_opts}</select>
          </div>
        </div>
        <p class="results-count" id="results-count" aria-live="polite">Showing {len(PETS)} pets</p>
        <div class="pet-grid">
{cards}
        </div>
        <script>/* Show pets in a new random order on every visit */(function(){{var g=document.currentScript.previousElementSibling,c=Array.prototype.slice.call(g.children);for(var i=c.length-1;i>0;i--){{var j=Math.floor(Math.random()*(i+1)),t=c[i];c[i]=c[j];c[j]=t;}}c.forEach(function(x){{g.appendChild(x);}});}})();</script>
        <div class="show-more-wrap">
          <button type="button" class="btn btn-ghost show-more" id="show-more" hidden>Show more pets {icon('chevron-down')}</button>
        </div>
        <div class="empty-state" id="no-results" role="status">
          <p>No pets match those filters.</p>
          <button type="button" class="btn btn-ghost" id="clear-filters">Clear filters</button>
        </div>
      </div>
    </section>"""
    write("pets", layout("pets", "Pet Profiles", "Meet the wonderful animals waiting to find their forever families.", body, active="pets"))


def story_html(text):
    paras = [x.strip() for x in re.split(r"\n\s*\n", text or "") if x.strip()]
    return "".join("<p>" + "<br>".join(e(line.strip()) for line in para.split("\n") if line.strip()) + "</p>" for para in paras)


def pet_article(pet):
    """HTML for one pet. Rendered into pets/pet/ by assets/js/pet.js (that page sits 2 folders deep)."""
    p = "../../"
    chips = []
    if pet["age"]: chips.append(f'<span class="chip">{icon("calendar")}{e(pet["age"])}</span>')
    if pet["sex"]: chips.append(f'<span class="chip">{icon("gender")}{e(pet["sex"])}</span>')
    if pet["location"]: chips.append(f'<span class="chip">{icon("pin")}{e(pet["location"])}</span>')
    chips_html = f'<div class="chips">{"".join(chips)}</div>' if chips else '<div style="height:4px"></div>'

    info = [("Breed", pet["breed"]), ("Medical", pet["medical"]), ("Color", pet["color"]), ("Weight", pet["weight"])]
    info_html = "".join(f"<li><b>{k}:</b> {e(v)}</li>" for k, v in info if v)

    blocks = f'<div class="block"><h2>Medical Information</h2><ul>{info_html}</ul></div>'
    if pet["characteristics"]:
        blocks += f'<div class="block"><h2>Characteristics</h2><p>{e(pet["characteristics"])}</p></div>'
    story = story_html(pet["story"]) or f'<p>Contact {e(pet["shelter"] or "the shelter")} to learn more about {e(pet["name"])}.</p>'
    blocks += f'<div class="block story"><h2>Story</h2>{story}</div>'

    if pet["shelter"]:
        hours = f'<p>{e(pet["hours"])}</p>' if pet["hours"] else ""
        blocks += (f'<div class="shelter-box"><h2>Currently at</h2><p>{e(pet["shelter"])}</p>'
                   f'<p>{e(pet["shelter_location"])}</p>{hours}</div>')
    status_html = ""
    if pet["status"] != "Available":
        msg = {"Adopted": f"Good news \u2014 {e(pet['name'])} has been adopted!",
               "Pending": f"{e(pet['name'])}\u2019s adoption is pending."}.get(
            pet["status"], f"{e(pet['name'])} is no longer listed as available by {e(pet['shelter'] or 'the shelter')}. Contact the shelter to check, or meet other pets looking for homes.")
        status_html = (f'<div class="status-note status-{slugify(pet["status"])}"><strong>{e(pet["status"])}</strong>'
                       f'<span>{msg}</span><a href="{p}pets/">See available pets</a></div>')
    if pet.get("listing_url") or pet["shelter_url"]:
        cta = f'<a class="btn btn-primary btn-block" href="{e(pet.get("listing_url") or pet["shelter_url"])}" target="_blank" rel="noopener">Visit shelter</a>'
    else:
        cta = f'<a class="btn btn-primary btn-block" href="{p}contact/">Ask about {e(pet["name"])}</a>'

    body = f"""    <div class="container">
      <a class="back-link" href="{p}pets/">{icon('arrow-left')}Back to all pets</a>
      <article class="pet-detail">
        <div class="photo{' no-photo' if not pet['photo'] else ''}"><img src="{p}{pet_img(pet)}" alt="{e(pet['name'])}, {e(pet['breed'])}" width="800" height="800"></div>
        <div>
          <span class="tag">{e(pet['type'])}</span>{'' if pet['status'] == 'Available' else ' <span class="tag tag-status">' + e(pet['status']) + '</span>'}
          <div class="pet-title">
            <h1>{e(pet['name'])}</h1>
            <div class="pet-actions">
              {share_btn("pets/pet/?id=" + pet['slug'], "Meet " + pet['name'] + " on PetRadius", label=False)}
              <button class="fav-btn" type="button" data-fav="{pet['slug']}" data-name="{e(pet['name'])}" aria-pressed="false" aria-label="Save {e(pet['name'])} to favorites">{icon('heart')}</button>
            </div>
          </div>
          {status_html}
          {chips_html}
          {blocks}
          {cta}
        </div>
      </article>
    </div>"""
    return body


def pet_page():
    """One page for every pet: pets/pet/?id=<slug>. Pet details live in assets/js/pet-data.js."""
    import json
    data = {}
    for pet in PETS:
        data[pet["slug"]] = {
            "name": pet["name"],
            "desc": f"Meet {pet['name']}, a {pet['breed']} at {pet['shelter'] or 'a local shelter'} looking for a forever home.",
            "html": re.sub(r">\n\s*<", "><", pet_article(pet)),
        }
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    with open(os.path.join(ROOT, "assets", "js", "pet-data.js"), "w", encoding="utf-8") as f:
        f.write("/* Generated by scripts/build.py from scripts/data/pets.csv — do not edit by hand. */\n")
        f.write("window.PET_PAGES=" + js + ";\n")
    print("wrote assets/js/pet-data.js")
    p = "../../"
    body = f"""    <div id="pet-root">
      <div class="container"><a class="back-link" href="{p}pets/">{icon('arrow-left')}Back to all pets</a>
        <noscript><p>Please turn on JavaScript to see this pet’s profile.</p></noscript>
      </div>
    </div>"""
    scripts = f'\n  <script src="{p}assets/js/pet-data.js"></script>\n  <script src="{p}assets/js/pet.js"></script>'
    write("pets/pet", layout("pets/pet", "Pet Profile", "Meet a pet looking for a forever home.", body,
                             active="pets", body_class="pet-detail-page", extra_scripts=scripts))


def res_tabs(active, p):
    """Sub-navigation shared by Guides, Products and Websites & Videos (all under Resources)."""
    tabs = [("guides", "Guides", "book"), ("products", "Products", "heart"), ("resources", "Websites & Videos", "globe")]
    out = []
    for slug, label, ic in tabs:
        cur = ' aria-current="page"' if slug == active else ""
        out.append(f'<a href="{p}{slug}/"{cur}>{icon(ic)}<span>{label}</span></a>')
    return f'<nav class="res-tabs" aria-label="Resources sections"><div class="container"><div class="res-tabs-inner">{"".join(out)}</div></div></nav>'


def resources():
    p = "../"
    sections = [("website", "Websites"), ("video", "Videos")]
    out = []
    for key, label in sections:
        cards = []
        # Newest first: add new resources at the END of RESOURCES and they appear at the top
        for sec, title, desc, img, url in reversed(RESOURCES):
            if sec != key:
                continue
            cards.append(f"""          <div class="res-item" id="r-{img}">
          <a class="res-card" href="{e(url)}" target="_blank" rel="noopener">
            <div class="thumb"><img src="{p}assets/img/resources/{img}.webp" alt="" loading="lazy" width="780" height="512"></div>
            <div class="body">
              <h3>{e(title)}</h3>
              <p>{e(desc)}</p>
              <span class="read-more">Read more {icon('arrow-right')}</span>
            </div>
          </a>
          {share_btn("resources/?r=" + img, title, label=False, cls="res-share")}
          </div>""")
        out.append(f"""        <section class="res-section" aria-labelledby="res-{key}">
          <h2 id="res-{key}">{label}</h2>
          <div class="res-grid">
{chr(10).join(cards)}
          </div>
        </section>""")
    body = f"""    <section class="page-hero">
      <div class="container">
        <h1>Resources</h1>
        <p>Trusted websites and videos to help you give your companion the best life possible.</p>
      </div>
    </section>
    {res_tabs("resources", p)}

    <div class="section filters-top">
      <div class="container">
{chr(10).join(out)}
      </div>
    </div>"""
    guide_slugs = ",".join(g["slug"] for g in GUIDES)
    write("resources", layout("resources", "Websites & Videos", "Trusted websites and videos to help you give your companion the best life possible.", body, active="resources",
                              extra_head=f'\n  <link rel="stylesheet" href="{p}assets/css/guides.css">',
                              extra_scripts=f'\n  <script src="{p}assets/js/resources.js" data-guides="{guide_slugs}"></script>'))


SPECIES_LABEL = {"dog": "Dogs", "cat": "Cats", "dog cat": "Dogs & cats"}


def guide_card(g, p, head="h2"):
    """Vertical guide tile (same style as the quiz page)."""
    n = [x["slug"] for x in GUIDES].index(g["slug"]) + 1
    return f"""          <a class="guide-tile" href="{p}guides/{g['slug']}/" data-stage="{g['stage']}" data-species="{g['species']}">
            <span class="tile-icon">{icon(g['icon'])}<b>{n}</b></span>
            <div class="tile-body">
              <span class="meta">{e(g['tag'])} \u00b7 {SPECIES_LABEL[g['species']]} \u00b7 {g['minutes']} min</span>
              <{head}>{e(g['title'])}</{head}>
              <p>{e(g['short'])}</p>
            </div>
            <span class="tile-cta">Open guide {icon('arrow-right')}</span>
          </a>"""


def guides_index():
    p = "../"
    groups = []
    for key, label in GUIDE_STAGES:
        tiles = "\n".join(guide_card(g, p) for g in GUIDES if g["stage"] == key)
        groups.append(f"""        <section class="guide-group" data-group="{key}" aria-labelledby="gg-{key}">
          <h2 class="guide-group-title" id="gg-{key}">{e(label)}</h2>
          <div class="guide-list">
{tiles}
          </div>
        </section>""")
    stage_chips = '<button type="button" class="filter-chip" data-gfilter-stage="" aria-pressed="true">All guides</button>' + "".join(
        f'<button type="button" class="filter-chip" data-gfilter-stage="{k}" aria-pressed="false">{e(l)}</button>' for k, l in GUIDE_STAGES)
    body = f"""    <section class="page-hero">
      <div class="container">
        <h1>Guides</h1>
        <p>Interactive guides for new and future pet parents \u2014 checklists you can tick off, calculators and quick references, in the order you\u2019ll need them.</p>
      </div>
    </section>
    {res_tabs("guides", p)}

    <div class="section filters-top">
      <div class="container guide-index">
        <div class="guide-filters" id="guide-filters">
          <div class="guide-chips" role="group" aria-label="Filter by stage">{stage_chips}</div>
        </div>
{chr(10).join(groups)}
      </div>
    </div>"""
    write("guides", layout("guides", "Guides", "Interactive PetRadius guides: readiness checklist, budget calculator, first week checklist, essential tips, nutrition, health and behavior.", body,
                           active="resources", extra_head=f'\n  <link rel="stylesheet" href="{p}assets/css/guides.css">',
                           extra_scripts=f'\n  <script src="{p}assets/js/guides.js"></script>'))


def guide_page(g):
    path = f"guides/{g['slug']}"
    p = "../../"
    content = GUIDE_BODIES[g["slug"]](e, icon)
    pdf = f"{p}assets/docs/{g['slug']}.pdf"
    # Page images: shown in the popup on phones that can't display PDFs inline (Android)
    pages = "".join(
        f'<img src="{p}assets/img/guides/{g["slug"]}-{i}.webp" alt="{e(g["title"])}, page {i}" loading="lazy" width="1100" height="1555">'
        for i in range(1, g["pages"] + 1))
    idx = [x["slug"] for x in GUIDES].index(g["slug"])
    more = [GUIDES[(idx + k) % len(GUIDES)] for k in (1, 2)]
    more_html = "\n".join(guide_card(x, p, head="h3") for x in more)
    body = f"""    <section class="page-hero compact guide-hero">
      <div class="container">
        <span class="guide-kicker">{icon(g['icon'])}{e(g['tag'])} · {g['minutes']} min read</span>
        <h1>{e(g['title'])}</h1>
        <p>{e(g['intro'])}</p>
      </div>
    </section>
    {res_tabs("guides", p)}

    <div class="section guide-section">
      <div class="container">
        <div class="guide-toolbar">
          <a class="back-link" href="{p}guides/">{icon('arrow-left')}All guides</a>
          <div class="guide-toolbar-actions">
            <a class="share-btn" href="{pdf}" target="_blank" rel="noopener" data-original>{icon('eye')}<span>View original</span></a>
            {share_btn(path + "/", g['title'] + " | PetRadius guide")}
          </div>
        </div>
        <div class="guide-content">
{content}
        </div>

        <section class="more-guides" aria-labelledby="more-title">
          <h2 id="more-title">Up next</h2>
          <div class="guide-list">
{more_html}
          </div>
        </section>
      </div>
    </div>

    <dialog class="orig-modal" id="orig-modal" aria-labelledby="orig-title">
      <div class="orig-head">
        <h2 id="orig-title">{e(g['title'])}</h2>
        <div class="orig-tools">
          <a class="icon-btn" href="{pdf}" target="_blank" rel="noopener" aria-label="Open in a new tab">{icon('external')}</a>
          <a class="icon-btn" href="{pdf}" download aria-label="Download PDF">{icon('download')}</a>
          <button class="icon-btn" type="button" data-close aria-label="Close">{icon('x')}</button>
        </div>
      </div>
      <div class="orig-body">
        <iframe title="{e(g['title'])} (PDF)" data-src="{pdf}#view=FitH" hidden></iframe>
        <div class="orig-images" hidden>{pages}</div>
      </div>
    </dialog>"""
    write(path, layout(path, g["title"], g["short"], body, active="resources", body_class="guide-page",
                       extra_head=f'\n  <link rel="stylesheet" href="{p}assets/css/guides.css">',
                       extra_scripts=f'\n  <script src="{p}assets/js/guides.js"></script>'))


def products():
    p = "../"
    chips = "".join(f'<a class="filter-chip" href="#{k}">{em} {e(n)}</a>' for k, em, n, _ in PRODUCT_CATEGORIES)
    sections = []
    for key, emoji, name, lead in PRODUCT_CATEGORIES:
        cards = []
        for _, pname, why, url in [x for x in PRODUCTS if x[0] == key]:
            label = "View on Amazon" if "/dp/" in url else "Find on Amazon"
            cards.append(f"""            <div class="product-card">
              <span class="product-emoji" aria-hidden="true">{emoji}</span>
              <h3>{e(pname)}</h3>
              <p>{e(why)}</p>
              <a class="btn btn-ghost product-btn" href="{e(url)}" target="_blank" rel="noopener">{label} {icon('external')}</a>
            </div>""")
        sections.append(f"""        <section class="product-section" id="{key}" aria-labelledby="pc-{key}">
          <div class="product-section-head"><h2 id="pc-{key}"><span aria-hidden="true">{emoji}</span> {e(name)}</h2><p>{e(lead)}</p></div>
          <div class="product-grid">
{chr(10).join(cards)}
          </div>
        </section>""")
    body = f"""    <section class="page-hero">
      <div class="container">
        <h1>Recommended Products</h1>
        <p>The beginner essentials we recommend for bringing a new dog or cat home, grouped by what you’ll need them for.</p>
      </div>
    </section>
    {res_tabs("products", p)}

    <div class="section products-page filters-top">
      <div class="container">
        <div class="product-jump" role="navigation" aria-label="Product categories">{chips}</div>
{chr(10).join(sections)}
        <p class="product-note">Links open Amazon in a new tab. Prices and availability change often, so check details before you buy. New pet? Start with our <a href="{p}guides/first-week-checklist/">First Week Checklist</a> and <a href="{p}guides/dog-adoption-budget-breakdown/">budget calculator</a>.</p>
      </div>
    </div>"""
    write("products", layout("products", "Recommended Products", "Beginner pet product recommendations from PetRadius: feeding, walking, home, grooming, toys, training, car travel and cat essentials.", body,
                             active="resources", extra_head=f'\n  <link rel="stylesheet" href="{p}assets/css/guides.css">'))



QUIZZES = [
    {"slug": "are-you-ready", "key": "readiness", "icon": "clipboard", "short": "Dog Readiness",
     "title": "Are You Ready for a Dog?",
     "intro": "Are you ready for a dog? Let\u2019s find out",
     "blurb": "Test whether you\u2019re prepared for the time, money and care that come with owning a dog.",
     "meta": "15 questions \u00b7 about 3 min"},
    {"slug": "pet-care-knowledge", "key": "pet-care", "icon": "book", "short": "Pet Care Knowledge",
     "title": "Pet Care Knowledge Quiz",
     "intro": "How much do you know about keeping pets healthy and happy?",
     "blurb": "Exercise, nutrition, vaccines, dental care and body language \u2014 see how your pet-care knowledge stacks up.",
     "meta": "10 questions \u00b7 about 2 min"},
    {"slug": "breed-match", "key": "breed-match", "icon": "paw", "short": "Breed Match",
     "title": "Which Dog Breed Matches Your Personality?",
     "intro": "Choose the answer that sounds most like you \u2014 we\u2019ll tally up your match.",
     "blurb": "A just-for-fun personality quiz that pairs you with a breed that shares your energy and style.",
     "meta": "10 questions \u00b7 just for fun"},
]


def quiz_hub():
    p = "../"
    tiles = "\n".join(f"""          <a class="quiz-tile" href="{q['slug']}/">
            <span class="tile-icon">{icon(q['icon'])}</span>
            <div class="tile-body">
              <span class="meta">{e(q['meta'])}</span>
              <h2>{e(q['title'])}</h2>
              <p>{e(q['blurb'])}</p>
            </div>
            <span class="tile-cta">Start quiz {icon('arrow-right')}</span>
          </a>""" for q in QUIZZES)
    body = f"""    <section class="page-hero">
      <div class="container">
        <h1>Quiz</h1>
        <p>Are you ready for a dog? Test your pet-care knowledge or find the breed that matches your personality.</p>
      </div>
    </section>

    <section class="quiz-section">
      <div class="container">
        <div class="quiz-hub">
{tiles}
        </div>
      </div>
    </section>"""
    write("quiz", layout("quiz", "Quiz", "Three PetRadius quizzes: dog readiness, pet care knowledge, and which breed matches your personality.", body,
                         active="quiz", extra_head=f'\n  <link rel="stylesheet" href="{p}assets/css/quiz.css">'))


def quiz_page(q):
    path = f"quiz/{q['slug']}"
    p = "../../"
    body = f"""    <section class="page-hero compact">
      <div class="container">
        <h1>{e(q['title'])}</h1>
        <p>{e(q['intro'])}</p>
      </div>
    </section>

    <section class="quiz-section has-back">
      <div class="container">
        <div class="quiz-wrap quiz-back"><a class="back-link" href="{p}quiz/">{icon('arrow-left')}All quizzes</a>{share_btn("quiz/" + q['slug'] + "/", q['title'] + " | PetRadius quiz")}</div>
        <div id="petradius-quiz-widget" data-quiz="{q['key']}" data-slug="{q['slug']}" data-title="{e(q['title'])}" data-base="{p}">
          <div class="quiz-card" id="quizCard">
            <div class="progress-bar-container"><div class="progress-bar" id="progressBar"></div></div>
            <div class="question-counter" id="questionCounter" aria-live="polite">Question 1</div>
            <div class="question-title" id="questionTitle" tabindex="-1">Loading question...</div>
            <div class="options-list" id="optionsList"></div>
            <div class="quiz-footer">
              <button class="next-btn" id="nextBtn" type="button">Next Question</button>
            </div>
            <noscript><p>Please turn on JavaScript to take this quiz.</p></noscript>
          </div>
          <div class="quiz-card results-container" id="resultsContainer" tabindex="-1" aria-live="polite">
            <h2>Quiz Complete! \U0001F389</h2>
            <div class="results-score" id="resultsScore"></div>
            <p class="results-message" id="resultsMessage"></p>
            <div id="resultsExtra"></div>
            <p class="results-saved" id="resultsSaved" aria-live="polite"></p>
            <div class="quiz-actions">
              <button class="btn-solid" id="restartBtn" type="button">Retake Quiz</button>
              {share_btn("quiz/" + q['slug'] + "/", q['title'] + " | PetRadius quiz", cls="share-quiz")}
              <a class="btn-link" href="{p}quiz/">Try another quiz</a>
            </div>
          </div>
        </div>
      </div>
    </section>"""
    write(path, layout(path, q["title"], q["blurb"], body, active="quiz",
                       extra_head=f'\n  <link rel="stylesheet" href="{p}assets/css/quiz.css">',
                       extra_scripts=f'\n  <script src="{p}assets/js/quizzes.js"></script>\n  <script src="{p}assets/js/quiz.js"></script>'))


def contact():
    body = f"""    <section class="page-hero">
      <div class="container">
        <h1>Contact</h1>
        <p>Have questions about a pet, want to volunteer, or just want to say hello? We would love to hear from you.</p>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <form class="form-card" id="contact-form" data-public-email="{EMAIL}" novalidate>
          <h2>Send a message</h2>
          <div class="form-grid">
            <div class="field"><label for="c-name">Name</label><input id="c-name" name="name" type="text" autocomplete="name" required></div>
            <div class="field"><label for="c-email">Email</label><input id="c-email" name="email" type="email" autocomplete="email" required></div>
            <div class="field full"><label for="c-subject">Subject</label><input id="c-subject" name="subject" type="text" required></div>
            <div class="field full"><label for="c-message">Message</label><textarea id="c-message" name="message" rows="5" required></textarea></div>
            <input type="text" name="_honey" tabindex="-1" autocomplete="off" aria-hidden="true" class="visually-hidden">
          </div>
          <button class="btn btn-primary btn-block" type="submit">Send message {icon('send')}</button>
          <p class="form-note" id="contact-note" role="status"></p>
          <p class="form-alt">Or email us at <a href="mailto:{EMAIL}">{EMAIL}</a></p>
        </form>
      </div>
    </section>"""
    write("contact", layout("contact", "Contact", "Questions about a pet, volunteering, or just want to say hello? Get in touch with PetRadius.", body, active="contact"))


GOOGLE_G = ('<svg viewBox="0 0 48 48" aria-hidden="true" width="18" height="18">'
            '<path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"/>'
            '<path fill="#FF3D00" d="m6.3 14.7 6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/>'
            '<path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/>'
            '<path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z"/></svg>')

PREVIEW_NOTE = ('<p class="preview-note" data-preview-note hidden>'
                '<strong>Preview mode.</strong> Firebase isn’t connected yet, so accounts are saved only in this browser.</p>')


def auth(kind):
    p = "../"
    is_login = kind == "login"
    title = "Login" if is_login else "Sign Up"
    if is_login:
        heading, sub = "Welcome back", "Log in to your PetRadius account."
        fields = f"""
            <div class="field"><label for="a-email">Email</label>
              <div class="input-icon">{icon('mail')}<input id="a-email" name="email" type="email" autocomplete="email" placeholder="you@example.com" required></div></div>
            <div class="field">
              <div class="label-row"><label for="a-pass">Password</label><button class="link-btn" id="forgot-btn" type="button">Forgot password?</button></div>
              <div class="input-icon has-toggle">{icon('lock')}<input id="a-pass" name="password" type="password" autocomplete="current-password" placeholder="Your password" required>
                <button class="pw-toggle" type="button" aria-label="Show password" aria-pressed="false">{icon('eye')}</button></div></div>"""
        alt = f'New to PetRadius? <a href="{p}signup/">Create an account</a>'
        legal = f'<p class="auth-legal">By continuing you agree to our <a href="{p}terms/">Terms of Service</a> and <a href="{p}privacy/">Privacy Policy</a>.</p>'
        demo = ('\n            <div class="demo-box" data-preview-note hidden>'
                '<div><strong>Demo account</strong><span>demo@petradius.com &middot; demo1234</span></div>'
                '<button class="btn btn-outline" id="demo-btn" type="button">Use demo account</button></div>')
    else:
        demo = ""
        heading, sub = "Create your account", "Join PetRadius to save pets and track your quizzes."
        fields = f"""
            <div class="field"><label for="a-name">Full name</label>
              <div class="input-icon">{icon('user')}<input id="a-name" name="name" type="text" autocomplete="name" placeholder="Your name" required></div></div>
            <div class="field"><label for="a-email">Email</label>
              <div class="input-icon">{icon('mail')}<input id="a-email" name="email" type="email" autocomplete="email" placeholder="you@example.com" required></div></div>
            <div class="field"><label for="a-pass">Password</label>
              <div class="input-icon has-toggle">{icon('lock')}<input id="a-pass" name="password" type="password" autocomplete="new-password" placeholder="At least 6 characters" minlength="6" required>
                <button class="pw-toggle" type="button" aria-label="Show password" aria-pressed="false">{icon('eye')}</button></div></div>"""
        alt = f'Already have an account? <a href="{p}login/">Log in</a>'
        legal = f'<p class="auth-legal">By creating an account you agree to our <a href="{p}terms/">Terms of Service</a> and <a href="{p}privacy/">Privacy Policy</a>.</p>'

    body = f"""    <section class="auth-page">
      <div class="container">
        <div class="auth-shell">
          <div class="auth-panel">
            <img class="auth-logo" src="{p}assets/img/logo.webp" alt="" width="52" height="52">
            <h1>{heading}</h1>
            <p class="auth-sub">{sub}</p>
            {PREVIEW_NOTE}{demo}
            <button class="btn-google" id="google-btn" type="button">{GOOGLE_G}<span>Continue with Google</span></button>
            <div class="auth-divider"><span>or</span></div>
            <form id="auth-form" class="auth-form" novalidate>{fields}
              <button class="btn btn-primary btn-block" type="submit">{title}</button>
              <p class="form-note" id="auth-note" role="status"></p>
            </form>
            {legal}
            <p class="form-alt">{alt}</p>
          </div>
        </div>
      </div>
    </section>"""
    write(kind, layout(kind, title, f"{title} to PetRadius to save favorite pets and track your quiz results.", body, page=kind))


def profile():
    p = "../"
    body = f"""    <section class="section profile-gate" id="profile-gate">
      <div class="container">
        <div class="gate-card">
          <span class="gate-icon">{icon('user')}</span>
          <h1>Your PetRadius profile</h1>
          <p>Log in to edit your details, see your favorite pets and review your quiz results.</p>
          <div class="gate-actions">
            <a class="btn btn-primary" id="gate-login" href="{p}login/">Log in</a>
            <a class="btn btn-outline" href="{p}signup/">Create an account</a>
          </div>
        </div>
      </div>
    </section>

    <div id="profile-app" hidden>
      <section class="profile-hero">
        <div class="container profile-head">
          <span class="avatar avatar-xl" id="pf-avatar">{icon('user')}</span>
          <div class="profile-id">
            <h1 id="pf-name">Welcome!</h1>
            <p id="pf-email"></p>
            <div class="profile-chips"><span class="chip" id="pf-provider"></span><span class="chip" id="pf-since"></span></div>
          </div>
          <button class="btn btn-ghost profile-signout" type="button" data-signout>{icon('logout')}Log out</button>
        </div>
      </section>

      <section class="profile-body">
        <div class="container">
          {PREVIEW_NOTE}
          <div class="tabs" role="tablist" aria-label="Profile sections">
            <button class="tab" role="tab" id="t-info" aria-controls="tab-info" data-tab="info" aria-selected="true">Profile</button>
            <button class="tab" role="tab" id="t-favorites" aria-controls="tab-favorites" data-tab="favorites" aria-selected="false" tabindex="-1">Favorites <span class="count" data-count="favorites">0</span></button>
            <button class="tab" role="tab" id="t-quizzes" aria-controls="tab-quizzes" data-tab="quizzes" aria-selected="false" tabindex="-1">Quiz history <span class="count" data-count="quizzes">0</span></button>
          </div>

          <div class="tab-panel" id="tab-info" role="tabpanel" aria-labelledby="t-info">
            <form class="profile-card" id="profile-form" novalidate>
              <div class="profile-card-head"><h2>Basic info</h2><p>This helps shelters get to know you when you reach out about a pet.</p></div>
              <div class="form-grid">
                <div class="field"><label for="pf-displayName">Full name</label><input id="pf-displayName" name="displayName" type="text" autocomplete="name" maxlength="120" required></div>
                <div class="field"><label for="pf-email-input">Email</label><input id="pf-email-input" name="email" type="email" readonly aria-describedby="email-hint"><small class="hint" id="email-hint">Your sign-in email can’t be changed here.</small></div>
                <div class="field"><label for="pf-location">Location</label><input id="pf-location" name="location" type="text" autocomplete="address-level2" placeholder="City, State" maxlength="120"></div>
                <div class="field"><label for="pf-phone">Phone <span class="optional">(optional)</span></label><input id="pf-phone" name="phone" type="tel" autocomplete="tel" maxlength="40"></div>
                <div class="field full"><label for="pf-bio">About me</label><textarea id="pf-bio" name="bio" rows="4" maxlength="600" placeholder="Your home, schedule, experience with pets…"></textarea><small class="hint"><span id="bio-count">0</span>/600</small></div>
              </div>
              <div class="pw-row" id="pw-row"><div><strong>Password</strong><span>We’ll email you a secure link to change it.</span></div><button class="btn btn-ghost" id="pf-reset" type="button">Change password</button></div>
              <div class="profile-actions">
                <p class="form-note" id="profile-note" role="status"></p>
                <button class="btn btn-primary" type="submit">Save changes</button>
              </div>
            </form>
          </div>

          <div class="tab-panel" id="tab-favorites" role="tabpanel" aria-labelledby="t-favorites" hidden>
            <div class="pet-grid" id="fav-grid"></div>
            <div class="empty-card" id="fav-empty" hidden>
              <span class="gate-icon">{icon('heart')}</span>
              <h2>No favorites yet</h2>
              <p>Tap the heart on any pet to save them here.</p>
              <a class="btn btn-primary" href="{p}pets/">Browse pets</a>
            </div>
          </div>

          <div class="tab-panel" id="tab-quizzes" role="tabpanel" aria-labelledby="t-quizzes" hidden>
            <div class="summary-grid" id="quiz-summary"></div>
            <h2 class="panel-title">History</h2>
            <ul class="history-list" id="quiz-list"></ul>
            <div class="empty-card" id="quiz-empty" hidden>
              <span class="gate-icon">{icon('clipboard')}</span>
              <h2>No quiz results yet</h2>
              <p>Finish a quiz while logged in and your results will appear here.</p>
              <a class="btn btn-primary" href="{p}quiz/">Take a quiz</a>
            </div>
          </div>
        </div>
      </section>
    </div>"""
    write("profile", layout("profile", "My Profile", "Your PetRadius profile, favorite pets and quiz history.", body, page="profile"))


LEGAL_UPDATED = "November 9, 2026"


def legal_page(slug, title, intro, sections):
    toc = "".join(f'<li><a href="#{sid}">{e(h)}</a></li>' for sid, h, _ in sections)
    body_html = "".join(f'<section id="{sid}"><h2>{e(h)}</h2>{content}</section>' for sid, h, content in sections)
    body = f"""    <section class="page-hero">
      <div class="container">
        <h1>{e(title)}</h1>
        <p>Last updated: {LEGAL_UPDATED}</p>
      </div>
    </section>

    <section class="section">
      <div class="container legal">
        <p class="legal-intro">{intro}</p>
        <nav class="legal-toc" aria-label="On this page"><h2>On this page</h2><ol>{toc}</ol></nav>
        {body_html}
      </div>
    </section>"""
    write(slug, layout(slug, title, f"PetRadius {title}.", body))


def privacy():
    m = f'<a href="mailto:{EMAIL}">{EMAIL}</a>'
    sections = [
        ("who", "Who we are", f"""<p>PetRadius (“PetRadius,” “we,” “us”) is a website that helps people discover adoptable pets listed by animal shelters and rescues and learn about responsible pet ownership. You can contact us at {m}.</p>"""),
        ("collect", "Information we collect", """<p><strong>Information you give us.</strong></p>
<ul>
<li><strong>Account details:</strong> when you create an account with email and password, we collect your name, email address and password. Passwords are handled by Firebase Authentication and are never visible to us.</li>
<li><strong>Profile details (optional):</strong> location, phone number and an “About me” description, if you choose to add them.</li>
<li><strong>Activity you save:</strong> the pets you mark as favorites and the results of quizzes you complete while logged in.</li>
<li><strong>Contact form messages:</strong> your name, email address, subject and message when you contact us.</li>
</ul>
<p><strong>Information from Google Sign-In.</strong> If you choose “Continue with Google,” Google shares your <strong>name, email address and profile picture</strong> with us, as shown on Google’s consent screen. We do not request access to your contacts, Gmail, Google Drive, calendar or any other Google data.</p>
<p><strong>Information stored on your device.</strong> We use your browser’s local storage to remember basic settings, such as whether you are signed in. Firebase Authentication may also store sign-in information on your device. We do not use advertising or tracking cookies.</p>"""),
        ("use", "How we use your information", """<ul>
<li>To create and manage your account and let you sign in.</li>
<li>To show your profile, saved favorite pets and quiz history back to you.</li>
<li>To respond to messages you send through our contact form.</li>
<li>To keep the website secure and prevent abuse.</li>
</ul>
<p>We do <strong>not</strong> sell your personal information, use it for advertising, or share it with shelters or other third parties for marketing.</p>"""),
        ("google", "Google user data", """<p>PetRadius’s use of information received from Google APIs adheres to the <a href="https://developers.google.com/terms/api-services-user-data-policy" target="_blank" rel="noopener">Google API Services User Data Policy</a>, including the Limited Use requirements.</p>
<ul>
<li>We use your Google name, email address and profile picture only to create your PetRadius account, sign you in and display your name and picture on your profile.</li>
<li>We do not transfer Google user data to others except as needed to provide the service (our hosting and database provider, Firebase), to comply with the law, or with your permission.</li>
<li>We do not use Google user data for advertising, and we do not allow humans to read it except with your permission, for security purposes, or to comply with the law.</li>
</ul>"""),
        ("share", "How information is shared", """<p>We share information only with the service providers that help us run PetRadius:</p>
<ul>
<li><strong>Google Firebase</strong> (Authentication and Cloud Firestore) stores account, profile, favorites and quiz data. See <a href="https://firebase.google.com/support/privacy" target="_blank" rel="noopener">Firebase’s privacy information</a>.</li>
<li><strong>FormSubmit</strong> delivers contact form messages to our inbox. See <a href="https://formsubmit.co/privacy.html" target="_blank" rel="noopener">FormSubmit’s privacy policy</a>.</li>
<li><strong>GitHub Pages</strong> hosts the website and <strong>Google Fonts</strong> provides its typeface; like most web services, they may receive your IP address and basic browser information when pages load.</li>
</ul>
<p>We may also disclose information if required by law or to protect the safety of our users or the public.</p>
<p>When you click “Visit shelter” or other outside links, you leave PetRadius. Those websites have their own privacy policies, and we are not responsible for them.</p>"""),
        ("security", "Storage and security", """<p>Your account data is stored with Google Firebase. Database security rules allow each signed-in user to read and change only their own data. No method of transmission or storage is completely secure, but we take reasonable steps to protect your information.</p>"""),
        ("retention", "Keeping and deleting your data", f"""<p>We keep your account information for as long as your account exists. You can edit your profile details at any time on your profile page and remove favorites whenever you like.</p>
<p>To delete your account and all associated data (profile, favorites and quiz history), email us at {m} from the address linked to your account. We will delete it within 30 days. Contact form messages are kept only as long as needed to respond to you.</p>
<p>If you signed in with Google, you can also remove PetRadius’s access at any time from your <a href="https://myaccount.google.com/permissions" target="_blank" rel="noopener">Google Account permissions</a>.</p>"""),
        ("rights", "Your choices and rights", f"""<p>You can ask to access, correct or delete your personal information by emailing {m}. Depending on where you live, you may have additional rights under local privacy laws, and we will honor requests as required by applicable law.</p>"""),
        ("children", "Children’s privacy", f"""<p>PetRadius is not directed to children under 13, and we do not knowingly collect personal information from children under 13. If you believe a child has given us personal information, please contact us at {m} and we will delete it.</p>"""),
        ("changes", "Changes to this policy", """<p>We may update this Privacy Policy from time to time. When we do, we will change the “Last updated” date at the top of this page. Significant changes will be highlighted on the website.</p>"""),
        ("contact", "Contact us", f"""<p>If you have questions about this Privacy Policy or your data, email us at {m}.</p>"""),
    ]
    legal_page("privacy", "Privacy Policy",
               "This Privacy Policy explains what information PetRadius collects, how we use it, and the choices you have. By using PetRadius, you agree to this policy.",
               sections)


def terms():
    m = f'<a href="mailto:{EMAIL}">{EMAIL}</a>'
    sections = [
        ("agreement", "Agreement to these terms", """<p>By accessing or using PetRadius (the “Service”), you agree to these Terms of Service and our <a href="../privacy/">Privacy Policy</a>. If you do not agree, please do not use the Service.</p>"""),
        ("service", "What PetRadius does", """<p>PetRadius showcases pets listed by independent animal shelters and rescue organizations and provides educational resources and quizzes about pet ownership. <strong>PetRadius is not an animal shelter or rescue and does not own, house or adopt out any animals.</strong> All adoptions are handled directly by the listing shelter or rescue under its own policies, fees and requirements.</p>"""),
        ("listings", "Pet listings and information", """<p>Pet profiles are based on information provided by shelters and rescues and may change or become outdated at any time. A pet shown on PetRadius may already be adopted or unavailable. We do our best to keep listings accurate but cannot guarantee the accuracy, completeness or availability of any listing, including a pet’s health, behavior or history. Please confirm all details directly with the shelter before making any decision.</p>
<p>Resources and quizzes are for general educational purposes only and are not veterinary, behavioral or professional advice. Breed-match quiz results are just for fun.</p>"""),
        ("accounts", "Your account", """<p>You may create an account with an email address and password or by signing in with Google. You agree to provide accurate information, keep your password secure, and are responsible for activity on your account. Please tell us promptly if you believe your account has been used without permission.</p>"""),
        ("conduct", "Acceptable use", """<p>You agree not to:</p>
<ul>
<li>use the Service for any unlawful, harmful or fraudulent purpose;</li>
<li>submit false, misleading, abusive or spam messages through the contact form;</li>
<li>attempt to access other users’ accounts or data, or interfere with the Service’s security or operation;</li>
<li>copy, scrape or redistribute the Service’s content for commercial purposes without our permission.</li>
</ul>"""),
        ("content", "Content and intellectual property", """<p>The PetRadius name, logo, design and original content belong to PetRadius. Pet photos and descriptions may belong to the shelters and rescues that provided them. Linked third-party resources belong to their respective owners. You may view and share the Service for personal, non-commercial use.</p>"""),
        ("links", "Third-party websites", """<p>The Service links to outside websites, including shelter pages, product listings and educational resources. We do not control and are not responsible for those websites, their content, products or practices. Product links are provided for convenience and are not endorsements.</p>"""),
        ("disclaimer", "Disclaimers", """<p>The Service is provided “as is” and “as available,” without warranties of any kind, express or implied. We do not guarantee that the Service will be uninterrupted, error-free or secure, or that any pet will be suitable for you or your household.</p>"""),
        ("liability", "Limitation of liability", """<p>To the fullest extent permitted by law, PetRadius and its team will not be liable for any indirect, incidental or consequential damages, or for any loss arising from your use of the Service, your reliance on listing information, or your dealings with any shelter, rescue or third party, including any adoption.</p>"""),
        ("termination", "Suspension and termination", f"""<p>We may suspend or close accounts that violate these terms or misuse the Service. You may stop using the Service at any time and may request deletion of your account by emailing {m}.</p>"""),
        ("changes", "Changes to these terms", """<p>We may update these Terms from time to time. When we do, we will change the “Last updated” date at the top of this page. Continuing to use the Service after changes take effect means you accept the updated Terms.</p>"""),
        ("contact", "Contact us", f"""<p>Questions about these Terms? Email us at {m}.</p>"""),
    ]
    legal_page("terms", "Terms of Service",
               "These Terms of Service govern your use of the PetRadius website. Please read them carefully.",
               sections)




def site_data():
    import json
    pets = [{"slug": x["slug"], "name": x["name"], "breed": x["breed"], "type": x["type"], "img": pet_img(x), "status": x["status"],
             "meta": " \u00b7 ".join(v for v in [x["age"], x["sex"], x["location"]] if v)} for x in PETS]
    quizzes = []
    for q in QUIZZES:
        quizzes.append({"key": q["key"], "slug": q["slug"], "title": q["title"], "short": q["short"],
                        "type": "personality" if q["key"] == "breed-match" else "scored",
                        "total": 15 if q["key"] == "readiness" else 10})
    out = os.path.join(ROOT, "assets", "js", "site-data.js")
    with open(out, "w", encoding="utf-8") as f:
        f.write("/* Generated by scripts/build.py — do not edit by hand. */\n")
        f.write("export const PETS = " + json.dumps(pets, ensure_ascii=False, indent=2) + ";\n")
        f.write("export const QUIZ_META = " + json.dumps(quizzes, ensure_ascii=False, indent=2) + ";\n")
    print("wrote assets/js/site-data.js")


if __name__ == "__main__":
    home()
    about()
    pets_index()
    pet_page()
    resources()
    guides_index()
    for g in GUIDES:
        guide_page(g)
    products()
    quiz_hub()
    for q in QUIZZES:
        quiz_page(q)
    contact()
    auth("login")
    auth("signup")
    profile()
    privacy()
    terms()
    site_data()
    # GitHub Pages custom domain
    if SITE_URL:
        from urllib.parse import urlparse
        with open(os.path.join(ROOT, "CNAME"), "w") as f:
            f.write(urlparse(SITE_URL).netloc + "\n")

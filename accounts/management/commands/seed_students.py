"""
Management command: seed_students
Creates 50 realistic dummy students for SWAPO demo/testing.

Usage:
    python manage.py seed_students
    python manage.py seed_students --clear   # wipe existing non-superuser accounts first
"""

import random
from django.core.management.base import BaseCommand
from django.db import transaction
from accounts.models import User
from profiles.models import StudentProfile, TeachingSkill, LearningInterest

# ---------------------------------------------------------------------------
# Name pools – mix of Muslim and Hindu names, male and female
# ---------------------------------------------------------------------------
MUSLIM_MALE = [
    "Aryan Khan", "Zaid Ahmed", "Farhan Shaikh", "Bilal Qureshi",
    "Imran Siddiqui", "Omar Farouk", "Amir Hussain", "Nasir Momin",
    "Rayyan Malik", "Kabir Patel", "Hasan Ali", "Yusuf Ansari",
]
MUSLIM_FEMALE = [
    "Aisha Begum", "Fatima Shaikh", "Zara Malik", "Noor Hussain",
    "Mariam Qureshi", "Rukhsar Ahmed", "Sana Siddiqui", "Hira Khan",
    "Aliza Farouk", "Sadia Ansari",
]
HINDU_MALE = [
    "Arjun Sharma", "Rohan Verma", "Dev Patel", "Karan Mehta",
    "Vivek Nair", "Rahul Gupta", "Aditya Singh", "Pranav Reddy",
    "Nikhil Joshi", "Siddharth Pillai", "Ankit Rao", "Dhruv Kapoor",
    "Mohit Tiwari", "Ritesh Mishra",
]
HINDU_FEMALE = [
    "Priya Sharma", "Anjali Verma", "Sneha Patel", "Pooja Reddy",
    "Riya Nair", "Kavya Singh", "Divya Mehta", "Tanvi Gupta",
    "Ishaan Joshi", "Meera Kapoor", "Sakshi Rao", "Diya Pillai",
    "Nandini Mishra",
]

ALL_NAMES = MUSLIM_MALE + MUSLIM_FEMALE + HINDU_MALE + HINDU_FEMALE

# ---------------------------------------------------------------------------
# Skill pools
# ---------------------------------------------------------------------------
ALL_SKILLS = [
    "Python", "C Programming", "Java", "Web Development", "Graphic Design",
    "UI/UX Design", "Video Editing", "Photography", "Public Speaking",
    "Mathematics", "Digital Marketing", "Content Writing",
    "Presentation Skills", "Data Analysis", "Excel",
    "Machine Learning", "SQL", "Figma", "Canva", "Arduino",
    "Photoshop", "Illustrator", "3D Modelling", "English Writing",
    "Financial Modelling", "Research Skills", "Legal Drafting",
    "Event Management", "Leadership", "Sketch",
]

INTEREST_POOL = [
    "Artificial Intelligence", "Entrepreneurship", "Design Thinking",
    "Robotics", "Finance", "Sustainability", "Sports Analytics",
    "Photography", "Music", "Creative Writing", "Debate",
    "Open Source", "Gaming", "Mental Health Awareness", "Travel",
    "Cooking", "Film Making", "Yoga", "Blockchain", "Space Science",
]

# ---------------------------------------------------------------------------
# Degree distribution
# 40% B.Tech (20), 25% BBA (12-13), rest in MBA/B.Des/BCA/BBA LLB/Other
# ---------------------------------------------------------------------------
DEGREES = (
    ["B.Tech"] * 20
    + ["BBA"] * 13
    + ["MBA"] * 7
    + ["B.Des"] * 5
    + ["BCA"] * 3
    + ["BBA LLB"] * 2
)
# exactly 50 entries
assert len(DEGREES) == 50, f"Got {len(DEGREES)} degree entries"

YEARS = [
    "First Year", "Second Year", "Third Year", "Fourth Year",
]

BIO_TEMPLATES = [
    "Passionate about learning and sharing knowledge with fellow students.",
    "Love exploring new technologies and helping peers grow.",
    "Creative thinker with a knack for problem solving and design.",
    "Aspiring entrepreneur always on the lookout for collaborations.",
    "Data enthusiast who enjoys turning numbers into insights.",
    "Firm believer that every skill shared is a community strengthened.",
    "Detail-oriented and always curious about how things work.",
    "Enthusiastic about connecting ideas across disciplines.",
    "Motivated by impact — love mentoring and being mentored.",
    "Team player with a passion for innovation and university life.",
    "Always up for a good challenge and a great discussion.",
    "Combining creativity and logic to build meaningful things.",
]


class Command(BaseCommand):
    help = "Seed the database with 50 realistic dummy SWAPO students."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete all non-superuser accounts before seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["clear"]:
            deleted, _ = User.objects.filter(is_superuser=False).delete()
            self.stdout.write(self.style.WARNING(f"Cleared {deleted} existing user records."))

        # Shuffle name pool and pick 50 unique names
        names = ALL_NAMES.copy()
        random.shuffle(names)
        # Extend if pool is smaller than 50 (it has 51, so fine)
        if len(names) < 50:
            names = (names * 2)[:50]
        names = names[:50]

        random.shuffle(DEGREES)
        degrees = DEGREES[:]

        created = 0
        skipped = 0

        for i, full_name in enumerate(names):
            # Build a clean email slug from name
            slug = full_name.lower().replace(" ", ".").replace("'", "")
            email = f"{slug}.{i+1:02d}@woxsen.edu.in"

            if User.objects.filter(email=email).exists():
                skipped += 1
                continue

            # Create User
            user = User.objects.create_user(
                email=email,
                password="Woxsen@2025",  # same password for all demo accounts
            )
            user.is_active = True
            user.is_email_verified = True
            user.save()

            degree = degrees[i]
            year = random.choice(YEARS)
            bio = random.choice(BIO_TEMPLATES)
            interests = ", ".join(random.sample(INTEREST_POOL, k=random.randint(2, 4)))

            profile = StudentProfile.objects.create(
                user=user,
                full_name=full_name,
                degree=degree,
                academic_year=year,
                bio=bio,
                interests=interests,
                onboarding_completed=True,
            )

            # Teaching skills: 2-4 random skills
            teach_skills = random.sample(ALL_SKILLS, k=random.randint(2, 4))
            for skill_name in teach_skills:
                TeachingSkill.objects.get_or_create(
                    profile=profile,
                    normalized_name=skill_name.lower(),
                    defaults={"name": skill_name},
                )

            # Learning interests: 2-4 skills different from teaching
            remaining = [s for s in ALL_SKILLS if s not in teach_skills]
            learn_skills = random.sample(remaining, k=random.randint(2, 4))
            for skill_name in learn_skills:
                LearningInterest.objects.get_or_create(
                    profile=profile,
                    normalized_name=skill_name.lower(),
                    defaults={"name": skill_name},
                )

            created += 1
            self.stdout.write(
                f"  [{i+1:02d}] {full_name:<28} | {degree:<8} | {year} | "
                f"teaches: {', '.join(teach_skills)}"
            )

        self.stdout.write(self.style.SUCCESS(
            f"\n✅  Done! Created {created} students. Skipped {skipped} duplicates."
        ))
        self.stdout.write(
            "    Default password for all demo accounts: Woxsen@2025"
        )

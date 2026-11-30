from django.core import mail
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import WOXSEN_DOMAIN_ERROR, EmailVerificationToken, User
from learning_sessions.models import LearningSession
from messaging.models import Conversation, Message
from profiles.models import LearningInterest, StudentProfile, TeachingSkill


class SwapoEndToEndTests(TestCase):
    """Comprehensive tests for SWAPO authentication, onboarding, matching, chat, and sessions."""

    def setUp(self):
        self.client = Client()

    def _create_verified_student(
        self,
        email: str,
        full_name: str,
        degree: str = "B.Tech",
        year: str = "Second Year",
        teach: list[str] | None = None,
        learn: list[str] | None = None,
        password: str = "StrongPass!2026",
    ) -> User:
        user = User.objects.create_user(
            email=email,
            password=password,
            is_active=True,
            is_email_verified=True,
        )
        profile = StudentProfile.objects.create(
            user=user,
            full_name=full_name,
            degree=degree,
            academic_year=year,
            bio=f"Hi, I am {full_name}.",
            onboarding_completed=True,
        )
        for s in teach or []:
            TeachingSkill.objects.create(profile=profile, name=s)
        for s in learn or []:
            LearningInterest.objects.create(profile=profile, name=s)
        return user

    def test_domain_restriction_rejects_non_woxsen_emails(self):
        for bad_email in ("student@gmail.com", "student@outlook.com", "user@woxsen.com"):
            resp = self.client.post(
                reverse("accounts:register"),
                {
                    "email": bad_email,
                    "password": "StrongPass!2026",
                    "confirm_password": "StrongPass!2026",
                },
            )
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, WOXSEN_DOMAIN_ERROR)
            self.assertFalse(User.objects.filter(email=bad_email).exists())

    def test_full_registration_onboarding_journey(self):
        # 1. Register with valid @woxsen.edu.in email -> active immediately and redirected to onboarding
        resp = self.client.post(
            reverse("accounts:register"),
            {
                "email": "aarav.sharma@woxsen.edu.in",
                "password": "StrongPass!2026",
                "confirm_password": "StrongPass!2026",
            },
        )
        self.assertRedirects(resp, reverse("profiles:onboarding"))
        user = User.objects.get(email="aarav.sharma@woxsen.edu.in")
        self.assertTrue(user.is_active)
        self.assertTrue(user.is_email_verified)

        # 4. Complete 4-step onboarding
        r1 = self.client.post(
            reverse("profiles:onboarding") + "?step=1",
            {
                "current_step": "1",
                "action": "continue",
                "full_name": "Aarav Sharma",
                "degree": "B.Tech",
                "academic_year": "Second Year",
                "bio": "CS student passionate about Python.",
            },
        )
        self.assertRedirects(r1, reverse("profiles:onboarding") + "?step=2")

        r2 = self.client.post(
            reverse("profiles:onboarding") + "?step=2",
            {
                "current_step": "2",
                "action": "continue",
                "suggested": ["Python", "C Programming"],
                "custom_skills": "Django",
            },
        )
        self.assertRedirects(r2, reverse("profiles:onboarding") + "?step=3")

        r3 = self.client.post(
            reverse("profiles:onboarding") + "?step=3",
            {
                "current_step": "3",
                "action": "continue",
                "suggested": ["Graphic Design", "UI/UX Design"],
                "custom_skills": "",
            },
        )
        self.assertRedirects(r3, reverse("profiles:onboarding") + "?step=4")

        r4 = self.client.post(
            reverse("profiles:onboarding") + "?step=4",
            {
                "current_step": "4",
                "action": "finish",
                "interests": "AI, Photography",
            },
        )
        self.assertRedirects(r4, reverse("matching:dashboard"))
        user.profile.refresh_from_db()
        self.assertTrue(user.profile.onboarding_completed)

        # 5. Dashboard shows zero sessions and real skill counts
        dash = self.client.get(reverse("matching:dashboard"))
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, "Welcome back, Aarav Sharma!")
        self.assertEqual(dash.context["learning_sessions_attended"], 0)
        self.assertEqual(dash.context["teaching_sessions_completed"], 0)
        self.assertEqual(dash.context["skills_offering_count"], 3)
        self.assertEqual(dash.context["skills_learning_count"], 2)

    def test_matching_prioritisation_and_filters(self):
        alice = self._create_verified_student(
            "alice@woxsen.edu.in",
            "Alice",
            teach=["Python", "C Programming"],
            learn=["Graphic Design", "Video Editing"],
        )
        bob_mutual = self._create_verified_student(
            "bob@woxsen.edu.in",
            "Bob Mutual",
            teach=["Graphic Design", "Video Editing"],
            learn=["Python"],
        )
        carol_oneway = self._create_verified_student(
            "carol@woxsen.edu.in",
            "Carol OneWay",
            teach=["Graphic Design"],
            learn=["Public Speaking"],
        )
        dave_nomatch = self._create_verified_student(
            "dave@woxsen.edu.in",
            "Dave Other",
            teach=["Excel"],
            learn=["Mathematics"],
        )

        self.client.force_login(alice)
        resp = self.client.get(reverse("matching:matches"))
        self.assertEqual(resp.status_code, 200)
        matches = resp.context["matches"]

        # Alice herself must not appear; Bob (mutual) must be first
        match_emails = [m.profile.user.email for m in matches]
        self.assertNotIn("alice@woxsen.edu.in", match_emails)
        self.assertEqual(match_emails[0], bob_mutual.email)
        self.assertEqual(matches[0].match_label, "Mutual Match")
        self.assertEqual(match_emails[1], carol_oneway.email)
        self.assertEqual(match_emails[2], dave_nomatch.email)

        # Filter by offered skill
        filtered = self.client.get(reverse("matching:matches"), {"offer": "Excel"})
        self.assertEqual(len(filtered.context["matches"]), 1)
        self.assertEqual(filtered.context["matches"][0].profile.user.email, dave_nomatch.email)

    def test_conversation_privacy_and_dual_session_confirmation(self):
        alice = self._create_verified_student(
            "alice2@woxsen.edu.in", "Alice Two", teach=["Python"], learn=["Graphic Design"]
        )
        bob = self._create_verified_student(
            "bob2@woxsen.edu.in", "Bob Two", teach=["Graphic Design"], learn=["Python"]
        )
        intruder = self._create_verified_student(
            "intruder@woxsen.edu.in", "Intruder", teach=["Java"], learn=["Excel"]
        )

        # Start chat twice -> only 1 conversation created (no duplicates)
        self.client.force_login(alice)
        self.client.get(reverse("messaging:start_chat", args=[bob.id]))
        self.client.force_login(bob)
        self.client.get(reverse("messaging:start_chat", args=[alice.id]))
        self.assertEqual(Conversation.objects.count(), 1)
        conv = Conversation.objects.first()

        # Alice sends a message
        self.client.force_login(alice)
        self.client.post(
            reverse("messaging:send_message", args=[conv.id]),
            {"content": "Hey Bob, want to swap Python for Graphic Design?"},
        )
        self.assertEqual(Message.objects.filter(conversation=conv).count(), 1)

        # Intruder cannot view or send to this conversation
        self.client.force_login(intruder)
        self.assertEqual(
            self.client.get(reverse("messaging:conversation_detail", args=[conv.id])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse("messaging:send_message", args=[conv.id]), {"content": "Hack"}
            ).status_code,
            403,
        )

        # Alice records a session where she taught Python
        self.client.force_login(alice)
        self.client.post(
            reverse("learning_sessions:record", args=[conv.id]),
            {
                "role": "taught",
                "skill_name": "Python",
                "session_date": timezone.localdate().isoformat(),
            },
        )
        session = LearningSession.objects.get(conversation=conv)
        self.assertEqual(session.status, LearningSession.STATUS_PENDING)

        # Duplicate confirmation by Alice does NOT complete the session
        self.client.post(reverse("learning_sessions:confirm", args=[session.id]))
        session.refresh_from_db()
        self.assertEqual(session.status, LearningSession.STATUS_PENDING)

        # Dashboard stats are still 0 before Bob confirms
        dash_alice = self.client.get(reverse("matching:dashboard"))
        self.assertEqual(dash_alice.context["teaching_sessions_completed"], 0)

        # Bob confirms -> session completes and stats update for both
        self.client.force_login(bob)
        self.client.post(reverse("learning_sessions:confirm", args=[session.id]))
        session.refresh_from_db()
        self.assertEqual(session.status, LearningSession.STATUS_COMPLETED)

        dash_bob = self.client.get(reverse("matching:dashboard"))
        self.assertEqual(dash_bob.context["learning_sessions_attended"], 1)

        self.client.force_login(alice)
        dash_alice_after = self.client.get(reverse("matching:dashboard"))
        self.assertEqual(dash_alice_after.context["teaching_sessions_completed"], 1)
        self.assertEqual(dash_alice_after.context["most_shared_skills"][0]["skill_name"], "Python")

    def test_profile_edit_and_skill_management(self):
        student = self._create_verified_student(
            "edit@woxsen.edu.in", "Edit Student", teach=["Python"], learn=["Excel"]
        )
        self.client.force_login(student)

        # Edit profile
        resp = self.client.post(
            reverse("profiles:my_profile"),
            {
                "save_profile": "1",
                "full_name": "Edited Name",
                "degree": "BBA",
                "academic_year": "Third Year",
                "bio": "Updated bio.",
                "interests": "Finance, Chess",
            },
        )
        self.assertRedirects(resp, reverse("profiles:my_profile"))
        student.profile.refresh_from_db()
        self.assertEqual(student.profile.full_name, "Edited Name")
        self.assertEqual(student.profile.degree, "BBA")

        # Add and remove teaching skill
        self.client.post(
            reverse("profiles:add_teaching_skill"),
            {"teach-skill_name": "Public Speaking"},
        )
        self.assertTrue(
            student.profile.teaching_skills.filter(normalized_name="public speaking").exists()
        )
        skill = student.profile.teaching_skills.get(normalized_name="public speaking")
        self.client.post(reverse("profiles:remove_teaching_skill", args=[skill.id]))
        self.assertFalse(
            student.profile.teaching_skills.filter(normalized_name="public speaking").exists()
        )

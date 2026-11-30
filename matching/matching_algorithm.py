from dataclasses import dataclass

from profiles.models import StudentProfile


@dataclass
class MatchResult:
    """Scored match representation for a candidate student profile."""

    profile: StudentProfile
    score: int
    they_teach_me: list[str]
    i_teach_them: list[str]
    match_label: str


def rank_student_matches(
    current_profile: StudentProfile,
    candidates,
) -> list[MatchResult]:
    """
    Rank candidate StudentProfile objects by complementary skill overlap.
    Mutual matches (both students can teach each other something) rank highest.
    """
    my_teach = {
        s.normalized_name: s.name for s in current_profile.teaching_skills.all()
    }
    my_learn = {
        s.normalized_name: s.name for s in current_profile.learning_interests.all()
    }

    results: list[MatchResult] = []
    seen_user_ids: set[int] = set()

    for candidate in candidates:
        if candidate.user_id == current_profile.user_id:
            continue
        if candidate.user_id in seen_user_ids:
            continue
        seen_user_ids.add(candidate.user_id)

        cand_teach = {
            s.normalized_name: s.name for s in candidate.teaching_skills.all()
        }
        cand_learn = {
            s.normalized_name: s.name for s in candidate.learning_interests.all()
        }

        they_teach_keys = set(cand_teach.keys()) & set(my_learn.keys())
        i_teach_keys = set(my_teach.keys()) & set(cand_learn.keys())

        they_teach_me = sorted(cand_teach[k] for k in they_teach_keys)
        i_teach_them = sorted(my_teach[k] for k in i_teach_keys)

        if they_teach_me and i_teach_them:
            score = 100 + 10 * len(they_teach_me) + 10 * len(i_teach_them)
            label = "Mutual Match"
        elif they_teach_me:
            score = 30 + 10 * len(they_teach_me)
            label = "Can Teach You"
        elif i_teach_them:
            score = 20 + 10 * len(i_teach_them)
            label = "Wants Your Skill"
        else:
            score = 0
            label = ""

        results.append(
            MatchResult(
                profile=candidate,
                score=score,
                they_teach_me=they_teach_me,
                i_teach_them=i_teach_them,
                match_label=label,
            )
        )

    results.sort(key=lambda r: (-r.score, r.profile.full_name.lower()))
    return results

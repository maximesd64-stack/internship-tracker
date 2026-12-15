import pytest

from tracker.matching import cosine_similarity, extract_skills, match

CV = """Étudiant en Bachelor IA. Projets : API REST en Python avec FastAPI, tests unitaires
avec pytest, intégration continue GitHub Actions, Docker. Machine learning avec scikit-learn
et pandas. Anglais courant."""

OFFER = """Stage développeur : Python, FastAPI, SQL (PostgreSQL), Docker, tests unitaires, Git.
Une expérience en apprentissage automatique est un plus."""


def test_french_and_english_aliases_map_to_one_skill():
    assert extract_skills("apprentissage automatique") == {"Machine learning"}
    assert extract_skills("Machine Learning") == {"Machine learning"}
    assert extract_skills("Anglais courant") == {"English"}


@pytest.mark.parametrize(
    "text,expected",
    [
        ("JavaScript", {"JavaScript"}),  # not Java
        ("Java 17", {"Java"}),
        ("C++ et C#", {"C++", "C#"}),
        ("Node.js", {"Node.js"}),  # the ".js" is not JavaScript
        ("ASP.NET", {".NET"}),
        ("réactif et rigoureux", set()),  # "réactif" is not React
        ("PostgreSQL", {"PostgreSQL"}),
    ],
)
def test_word_boundaries(text, expected):
    assert extract_skills(text) == expected


def test_match_explains_its_score():
    result = match(CV, OFFER)
    assert {"Python", "FastAPI", "Docker", "Testing", "Machine learning"} <= set(result.matched)
    assert {"SQL", "PostgreSQL"} <= set(result.missing)
    assert "English" in result.extra
    assert 50 <= result.score <= 90
    assert any("SQL" in tip for tip in result.suggestions)


def test_identical_texts_score_100():
    assert match(OFFER, OFFER).score == 100


def test_unrelated_cv_scores_low():
    result = match("Pâtisserie, service en salle, gestion de caisse.", OFFER)
    assert result.score < 20 and not result.matched


def test_cosine_similarity_bounds():
    assert cosine_similarity("python docker", "python docker") == pytest.approx(1.0)
    assert cosine_similarity("python", "cuisine") == 0.0
    assert cosine_similarity("", "python") == 0.0

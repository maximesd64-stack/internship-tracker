"""CV / job offer matching, fully explainable.

1. Skills are extracted from both texts with a taxonomy of canonical skills and
   their aliases (French and English: "apprentissage automatique" = machine learning).
2. The score is mostly the share of the offer's skills found in the CV (80 %),
   plus the cosine similarity of the two texts (20 %) for everything the
   taxonomy does not list.

Every point of the score can be traced back to a skill, which a black-box
embedding score could not offer.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from functools import cache

from tracker.models import MatchResult

SKILLS: dict[str, tuple[str, ...]] = {
    # Languages
    "Python": ("python",),
    "Java": ("java",),
    "JavaScript": ("javascript", "js", "ecmascript"),
    "TypeScript": ("typescript", "ts"),
    "C++": ("c++", "cpp"),
    "C#": ("c#", "csharp"),
    "Go": ("golang",),
    "Rust": ("rust",),
    "PHP": ("php",),
    "SQL": ("sql",),
    "HTML/CSS": ("html", "css", "html5", "css3"),
    # Frameworks and libraries
    "React": ("react", "reactjs", "react.js"),
    "Vue.js": ("vue", "vuejs", "vue.js"),
    "Angular": ("angular",),
    "Node.js": ("node", "nodejs", "node.js"),
    "Django": ("django",),
    "Flask": ("flask",),
    "FastAPI": ("fastapi",),
    "Spring": ("spring", "spring boot"),
    ".NET": (".net", "dotnet", "asp.net"),
    # Data and AI
    "Machine learning": ("machine learning", "apprentissage automatique", "ml"),
    "Deep learning": ("deep learning", "apprentissage profond", "reseaux de neurones"),
    "NLP": ("nlp", "traitement du langage", "natural language processing"),
    "Computer vision": ("computer vision", "vision par ordinateur"),
    "LLM": ("llm", "llms", "large language model", "ia generative", "generative ai", "genai"),
    "RAG": ("rag", "retrieval augmented generation"),
    "PyTorch": ("pytorch", "torch"),
    "TensorFlow": ("tensorflow", "keras"),
    "scikit-learn": ("scikit-learn", "sklearn", "scikit learn"),
    "pandas": ("pandas",),
    "NumPy": ("numpy",),
    "Spark": ("spark", "pyspark"),
    "Data visualisation": ("power bi", "data visualisation", "data visualization", "dataviz"),
    "Statistics": ("statistiques", "statistics", "statistique"),
    # Databases
    "PostgreSQL": ("postgresql", "postgres"),
    "MySQL": ("mysql", "mariadb"),
    "MongoDB": ("mongodb", "mongo"),
    "Redis": ("redis",),
    # DevOps and cloud
    "Git": ("git", "github", "gitlab"),
    "Docker": ("docker", "conteneurs", "containers"),
    "Kubernetes": ("kubernetes", "k8s"),
    "CI/CD": ("ci/cd", "integration continue", "continuous integration", "github actions"),
    "Linux": ("linux", "unix", "bash"),
    "AWS": ("aws", "amazon web services"),
    "Azure": ("azure",),
    "GCP": ("gcp", "google cloud"),
    "REST API": ("api rest", "rest api", "api", "apis", "restful"),
    "GraphQL": ("graphql",),
    # Practices
    "Testing": ("tests unitaires", "unit tests", "unit testing", "pytest", "jest", "tdd"),
    "Agile": ("agile", "scrum", "kanban"),
    "English": ("anglais", "english"),
}

_STOPWORDS = frozenset(
    [
        "a",
        "au",
        "aux",
        "avec",
        "ce",
        "ces",
        "dans",
        "de",
        "des",
        "du",
        "elle",
        "en",
        "et",
        "etre",
        "il",
        "ils",
        "je",
        "la",
        "le",
        "les",
        "leur",
        "mais",
        "me",
        "nous",
        "on",
        "ou",
        "par",
        "pas",
        "pour",
        "qu",
        "que",
        "qui",
        "sa",
        "se",
        "ses",
        "son",
        "sur",
        "ta",
        "te",
        "tu",
        "un",
        "une",
        "vos",
        "votre",
        "vous",
        "est",
        "sont",
        "avoir",
        "sera",
        "serez",
        "etes",
        "notre",
        "nos",
        "mes",
        "mon",
        "ma",
        "the",
        "and",
        "or",
        "of",
        "to",
        "in",
        "on",
        "for",
        "with",
        "is",
        "are",
        "be",
        "as",
        "at",
        "by",
        "an",
        "this",
        "that",
        "you",
        "we",
        "our",
        "your",
        "will",
    ]
)
_WORD = re.compile(r"[a-z0-9][a-z0-9+#.]*")


def normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


@cache
def _alias_pattern(alias: str) -> re.Pattern[str]:
    # Custom boundaries: "c++" or ".net" must not be glued to other word characters.
    return re.compile(rf"(?<![\w+#.]){re.escape(alias)}(?![\w+#])")


def extract_skills(text: str) -> set[str]:
    normalized = normalize(text)
    return {
        skill
        for skill, aliases in SKILLS.items()
        if any(_alias_pattern(alias).search(normalized) for alias in aliases)
    }


def _vector(text: str) -> Counter[str]:
    return Counter(w.strip(".") for w in _WORD.findall(normalize(text)) if w not in _STOPWORDS)


def cosine_similarity(a: str, b: str) -> float:
    va, vb = _vector(a), _vector(b)
    dot = sum(va[w] * vb[w] for w in va.keys() & vb.keys())
    norm = math.sqrt(sum(v * v for v in va.values())) * math.sqrt(sum(v * v for v in vb.values()))
    return dot / norm if norm else 0.0


def _suggestions(score: int, missing: list[str], matched: list[str]) -> list[str]:
    tips = []
    if missing:
        listed = ", ".join(missing[:5])
        tips.append(
            f"L'offre demande {listed}, absent(s) de ton CV : mentionne-les si tu les as "
            "pratiqués (cours, projet personnel), sinon montre que tu peux les apprendre vite."
        )
    if matched:
        tips.append(
            f"Mets en avant {', '.join(matched[:3])} en haut du CV et dans la lettre, "
            "avec un projet concret pour chacun."
        )
    if score >= 75:
        tips.append("Très bon alignement : candidate rapidement.")
    elif score < 40:
        tips.append("Alignement faible : adapte le CV à cette offre avant d'envoyer.")
    return tips


def match(cv_text: str, offer_text: str) -> MatchResult:
    cv_skills, offer_skills = extract_skills(cv_text), extract_skills(offer_text)
    similarity = cosine_similarity(cv_text, offer_text)
    matched = sorted(cv_skills & offer_skills)
    missing = sorted(offer_skills - cv_skills)
    if offer_skills:
        score = 0.8 * len(matched) / len(offer_skills) + 0.2 * similarity
    else:
        score = similarity
    final = round(100 * score)
    return MatchResult(
        score=final,
        matched=matched,
        missing=missing,
        extra=sorted(cv_skills - offer_skills),
        text_similarity=round(similarity, 3),
        suggestions=_suggestions(final, missing, matched),
    )

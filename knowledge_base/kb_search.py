"""
Self-Service Knowledge Base Module
Simulates an IT self-service portal / FAQ system for Octopus Legacy.
Covers: article management, keyword search, category filtering, deflection tracking.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict


VALID_CATEGORIES = [
    "hardware", "software", "accounts", "networking",
    "google_workspace", "mdm", "security", "onboarding", "general"
]


@dataclass
class KBArticle:
    article_id: str
    title: str
    content: str
    category: str
    tags: List[str] = field(default_factory=list)
    views: int = 0
    helpful_votes: int = 0
    not_helpful_votes: int = 0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class DeflectionRecord:
    article_id: str
    user_email: str
    ticket_created: bool       # False = deflected (user solved via KB), True = still raised ticket
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class KnowledgeBase:
    """Self-service IT knowledge base with search, filtering, and deflection tracking."""

    def __init__(self):
        self.articles: Dict[str, KBArticle] = {}
        self.deflection_log: List[DeflectionRecord] = []
        self._counter = 1

    def _new_id(self) -> str:
        aid = f"KB-{self._counter:04d}"
        self._counter += 1
        return aid

    def add_article(self, title: str, content: str, category: str,
                    tags: List[str] = None) -> KBArticle:
        if category not in VALID_CATEGORIES:
            category = "general"
        if tags is None:
            tags = []
        aid = self._new_id()
        article = KBArticle(
            article_id=aid,
            title=title,
            content=content,
            category=category,
            tags=tags,
        )
        self.articles[aid] = article
        return article

    def search(self, query: str, category: str = None) -> List[KBArticle]:
        """Search articles by keyword in title, content, or tags."""
        query_lower = query.lower()
        results = []
        for article in self.articles.values():
            text = (article.title + " " + article.content + " " + " ".join(article.tags)).lower()
            if query_lower in text:
                if category is None or article.category == category:
                    results.append(article)
        # Sort by views descending (most popular first)
        results.sort(key=lambda a: a.views, reverse=True)
        return results

    def get_article(self, article_id: str) -> Optional[KBArticle]:
        article = self.articles.get(article_id)
        if article:
            article.views += 1
        return article

    def vote_helpful(self, article_id: str) -> dict:
        if article_id not in self.articles:
            return {"success": False, "error": f"Article {article_id} not found"}
        self.articles[article_id].helpful_votes += 1
        return {"success": True, "article_id": article_id, "helpful_votes": self.articles[article_id].helpful_votes}

    def vote_not_helpful(self, article_id: str) -> dict:
        if article_id not in self.articles:
            return {"success": False, "error": f"Article {article_id} not found"}
        self.articles[article_id].not_helpful_votes += 1
        return {"success": True, "article_id": article_id, "not_helpful_votes": self.articles[article_id].not_helpful_votes}

    def record_deflection(self, article_id: str, user_email: str, ticket_created: bool) -> DeflectionRecord:
        record = DeflectionRecord(
            article_id=article_id,
            user_email=user_email,
            ticket_created=ticket_created,
        )
        self.deflection_log.append(record)
        return record

    def deflection_rate(self) -> dict:
        total = len(self.deflection_log)
        if total == 0:
            return {"total_interactions": 0, "deflected": 0, "tickets_raised": 0, "deflection_rate_pct": 0}
        deflected = sum(1 for r in self.deflection_log if not r.ticket_created)
        tickets = total - deflected
        return {
            "total_interactions": total,
            "deflected": deflected,
            "tickets_raised": tickets,
            "deflection_rate_pct": round(deflected / total * 100, 1),
        }

    def list_by_category(self, category: str) -> List[KBArticle]:
        return [a for a in self.articles.values() if a.category == category]

    def top_articles(self, n: int = 5) -> List[KBArticle]:
        return sorted(self.articles.values(), key=lambda a: a.views, reverse=True)[:n]

    def update_article(self, article_id: str, content: str) -> dict:
        if article_id not in self.articles:
            return {"success": False, "error": f"Article {article_id} not found"}
        self.articles[article_id].content = content
        self.articles[article_id].updated_at = datetime.now().isoformat()
        return {"success": True, "article_id": article_id, "updated": True}

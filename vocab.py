import json
import os
import random
from datetime import datetime


TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def now_ts():
    return datetime.now().strftime(TIME_FORMAT)


class WordEntry:
    def __init__(
        self,
        word,
        meaning,
        level,
        tags=None,
        favorite=False,
        correct_count=0,
        wrong_count=0,
        created_at=None,
        updated_at=None,
    ):
        self.word = word
        self.meaning = meaning
        self.level = level
        self.tags = tags or []
        self.favorite = favorite
        self.correct_count = correct_count
        self.wrong_count = wrong_count
        self.created_at = created_at or now_ts()
        self.updated_at = updated_at or now_ts()

    def to_dict(self):
        return {
            "word": self.word,
            "meaning": self.meaning,
            "level": self.level,
            "tags": self.tags,
            "favorite": self.favorite,
            "correct_count": self.correct_count,
            "wrong_count": self.wrong_count,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @staticmethod
    def from_dict(data):
        return WordEntry(
            word=data.get("word", ""),
            meaning=data.get("meaning", ""),
            level=data.get("level", 1),
            tags=data.get("tags", []),
            favorite=data.get("favorite", False),
            correct_count=data.get("correct_count", 0),
            wrong_count=data.get("wrong_count", 0),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
        )


class VocabBook:
    def __init__(self, path=None, autosave=True):
        if path is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            path = os.path.join(base_dir, "vocab.json")
        self.path = path
        self.autosave = autosave
        self.words = {}

    def normalize_word(self, word):
        return word.strip().lower()

    def normalize_tags(self, tags):
        normalized = []
        seen = set()
        for tag in tags:
            t = tag.strip().lower()
            if not t or t in seen:
                continue
            normalized.append(t)
            seen.add(t)
        return normalized

    def load(self):
        if not os.path.exists(self.path):
            return True, None
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError) as exc:
            return False, str(exc)
        words = {}
        for item in data.get("words", []):
            entry = WordEntry.from_dict(item)
            norm = self.normalize_word(entry.word)
            words[norm] = entry
        self.words = words
        return True, None

    def save(self):
        data = {
            "version": 1,
            "words": [entry.to_dict() for entry in self.words.values()],
        }
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def add_or_update(self, word, meaning, level, tags=None, tags_mode="keep"):
        norm = self.normalize_word(word)
        tags = tags or []
        normalized_tags = self.normalize_tags(tags)
        existed = norm in self.words
        if existed:
            entry = self.words[norm]
            entry.word = word
            entry.meaning = meaning
            entry.level = level
            if tags_mode == "replace":
                entry.tags = normalized_tags
            elif tags_mode == "merge":
                merged = self.normalize_tags(entry.tags + normalized_tags)
                entry.tags = merged
            entry.updated_at = now_ts()
        else:
            entry = WordEntry(
                word=word,
                meaning=meaning,
                level=level,
                tags=normalized_tags,
                favorite=False,
                correct_count=0,
                wrong_count=0,
            )
            self.words[norm] = entry
        if self.autosave:
            self.save()
        return existed

    def get(self, word):
        return self.words.get(self.normalize_word(word))

    def toggle_favorite(self, word):
        entry = self.get(word)
        if not entry:
            return None
        entry.favorite = not entry.favorite
        entry.updated_at = now_ts()
        if self.autosave:
            self.save()
        return entry.favorite

    def update_tags(self, word, action, tags):
        entry = self.get(word)
        if not entry:
            return None
        tags = self.normalize_tags(tags)
        current = self.normalize_tags(entry.tags)
        if action == "add":
            entry.tags = self.normalize_tags(current + tags)
        elif action == "remove":
            remove_set = set(tags)
            entry.tags = [t for t in current if t not in remove_set]
        elif action == "replace":
            entry.tags = tags
        entry.updated_at = now_ts()
        if self.autosave:
            self.save()
        return entry.tags

    def delete_word(self, word):
        norm = self.normalize_word(word)
        if not norm or norm not in self.words:
            return False
        self.words.pop(norm, None)
        if self.autosave:
            self.save()
        return True

    def list_filtered(self, filter_type="all", value=None):
        entries = list(self.words.values())
        if filter_type == "level":
            entries = [e for e in entries if e.level == value]
        elif filter_type == "tag":
            tag = self.normalize_tags([value])[0] if value else ""
            entries = [e for e in entries if tag in self.normalize_tags(e.tags)]
        elif filter_type == "favorites":
            entries = [e for e in entries if e.favorite]
        elif filter_type == "wrong":
            entries = [e for e in entries if e.wrong_count >= 3]
        return entries

    def sort_entries(self, entries, sort_mode="alpha"):
        if sort_mode == "newest":
            return sorted(entries, key=lambda e: e.created_at, reverse=True)
        return sorted(entries, key=lambda e: e.word.lower())

    def meaning_search(self, query):
        q = query.strip().lower()
        return [e for e in self.words.values() if q in e.meaning.lower()]

    def spelling_search(self, query):
        q = query.strip().lower()
        if not q:
            return []
        if q.startswith("-") and len(q) > 1:
            suffix = q[1:]
            matches = [
                e for e in self.words.values() if e.word.lower().endswith(suffix)
            ]
            return sorted(matches, key=lambda e: (len(e.word), e.word.lower()))
        prefix_matches = []
        substring_matches = []
        for entry in self.words.values():
            w = entry.word.lower()
            idx = w.find(q)
            if idx == -1:
                continue
            if w.startswith(q):
                prefix_matches.append(entry)
            else:
                substring_matches.append(entry)
        prefix_sorted = sorted(
            prefix_matches, key=lambda e: (len(e.word), e.word.lower())
        )
        substring_sorted = sorted(
            substring_matches,
            key=lambda e: (e.word.lower().find(q), len(e.word), e.word.lower()),
        )
        return prefix_sorted + substring_sorted

    def select_quiz_words(self, mode, count, level=None, base=None):
        pool = list(self.words.values())
        if mode == "level":
            pool = [e for e in pool if e.level == level]
        elif mode == "wrong":
            pool = sorted(pool, key=lambda e: e.wrong_count, reverse=True)
        elif mode == "similar":
            if not base:
                return []
            q = base.strip().lower()
            prefix = [e for e in pool if e.word.lower().startswith(q)]
            if len(prefix) >= count:
                pool = prefix
            else:
                contains = [
                    e for e in pool if q in e.word.lower() and e not in prefix
                ]
                pool = prefix + contains
                if len(pool) < count:
                    return []
        if not pool:
            return []
        if len(pool) < count:
            count = len(pool)
        if mode == "wrong":
            return self.weighted_sample(pool, count)
        return random.sample(pool, count)

    def weighted_sample(self, entries, count):
        remaining = list(entries)
        chosen = []
        for _ in range(count):
            weights = [e.wrong_count + 1 for e in remaining]
            pick = random.choices(remaining, weights=weights, k=1)[0]
            chosen.append(pick)
            remaining.remove(pick)
            if not remaining:
                break
        return chosen

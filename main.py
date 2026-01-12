import sys

from vocab import VocabBook, now_ts


def prompt(text):
    return input(text).strip()


def prompt_non_empty(text):
    while True:
        value = input(text).strip()
        if value:
            return value
        print("Please enter a value.")


def prompt_level():
    while True:
        value = input("Level (1~3): ").strip()
        if value in {"1", "2", "3"}:
            return int(value)
        print("Invalid level. Please enter 1, 2, or 3.")


def prompt_tags(optional=True):
    text = "Tags (comma, optional): " if optional else "Tags (comma): "
    raw = input(text).strip()
    if not raw and optional:
        return None
    return [t for t in raw.split(",") if t.strip()]


def format_entry(entry):
    tags = ", ".join(entry.tags)
    tag_display = f"[{tags}]" if tags else "[]"
    star = " ★" if entry.favorite else ""
    return f"{entry.word} : {entry.meaning} (Lv{entry.level}) {tag_display}{star}"


def show_entries(entries):
    if not entries:
        print("No results.")
        return
    for entry in entries:
        print(format_entry(entry))


def add_word_flow(book, tags_mode="keep", auto_tag=None, silent_tags=False):
    word = prompt_non_empty("Word: ")
    meaning = prompt_non_empty("Meaning: ")
    level = prompt_level()
    tags = None
    if not silent_tags:
        tags = prompt_tags(optional=True)
    if auto_tag:
        tags = (tags or []) + [auto_tag]
        tags_mode = "merge"
    if tags is None:
        existed = book.add_or_update(word, meaning, level, tags=[], tags_mode="keep")
    else:
        existed = book.add_or_update(word, meaning, level, tags=tags, tags_mode=tags_mode)
    if auto_tag:
        if existed:
            print(
                f"=> Word exists. Updated the existing entry: {word}. "
                f"Tag '{auto_tag}' applied automatically."
            )
        else:
            print(f"=> Saved. Tag '{auto_tag}' applied automatically.")
    else:
        if existed:
            print(f"=> Word exists. Updated the existing entry: {word}")
        else:
            print(f"=> Saved: {word}")


def view_word_list(book):
    print("[View Word List]")
    print("Filter:")
    print("1) All 2) Level 3) Tag 4) Favorites 5) Wrong Note")
    choice = prompt("> ")
    filter_type = "all"
    value = None
    if choice == "2":
        level = prompt_level()
        filter_type = "level"
        value = level
    elif choice == "3":
        tag = prompt_non_empty("Tag: ")
        filter_type = "tag"
        value = tag
    elif choice == "4":
        filter_type = "favorites"
    elif choice == "5":
        filter_type = "wrong"
    print("Sort:")
    print("1) Alphabetical 2) Newest")
    sort_choice = prompt("> ")
    sort_mode = "alpha" if sort_choice != "2" else "newest"
    entries = book.list_filtered(filter_type=filter_type, value=value)
    entries = book.sort_entries(entries, sort_mode=sort_mode)
    print("--- Results ---")
    show_entries(entries)


def search_flow(book):
    print("[Search]")
    print("1) Meaning Search 2) Spelling Search")
    choice = prompt("> ")
    if choice == "1":
        query = prompt_non_empty("Query: ")
        results = book.meaning_search(query)
        print("--- Results ---")
        show_entries(results)
    else:
        query = prompt_non_empty("Query (use -suffix for suffix search): ")
        results = book.spelling_search(query)
        print("--- Results ---")
        show_entries(results)


def quiz_flow(book):
    print("[Quiz]")
    print("Mode: 1)Random 2)Level 3)Wrong-Heavy 4)Similar")
    choice = prompt("> ")
    mode = "random"
    level = None
    base = None
    if choice == "2":
        mode = "level"
        level = prompt_level()
    elif choice == "3":
        mode = "wrong"
    elif choice == "4":
        mode = "similar"
        base = prompt_non_empty("Base spelling: ")
    print("Questions (5/10/20):")
    count_raw = prompt("> ")
    if count_raw not in {"5", "10", "20"}:
        print("Invalid count. Using 5.")
        count = 5
    else:
        count = int(count_raw)
    words = book.select_quiz_words(mode, count, level=level, base=base)
    if mode == "similar" and not words:
        print("Not enough similar words. Try a shorter query.")
        return
    if not words:
        print("No words available for this quiz.")
        return
    total = len(words)
    correct = 0
    wrong = 0
    for idx, entry in enumerate(words, start=1):
        print(f"Q{idx}) {entry.word} meaning?")
        answer = input("> ").strip().lower()
        target = entry.meaning.strip().lower()
        is_correct = answer and (answer in target or target in answer)
        if is_correct:
            print("Correct!")
            correct += 1
            entry.correct_count += 1
        else:
            print(f"Wrong. Answer: {entry.meaning}")
            wrong += 1
            entry.wrong_count += 1
        entry.updated_at = now_ts()
    if book.autosave:
        book.save()
    print("--- Summary ---")
    print(f"Total {total} | Correct {correct} | Wrong {wrong}")
    print("(Progress saved internally.)")


def wrong_note_flow(book):
    print("[Wrong Note]")
    print("(words you missed 3+ times)")
    entries = book.list_filtered(filter_type="wrong")
    show_entries(entries)


def notebooks_flow(book):
    print("[My Notebooks]")
    print("1) Tag Notebook  2) Favorites Notebook")
    choice = prompt("> ")
    if choice == "1":
        tag = prompt_non_empty("Tag name: ")
        tag_menu(book, tag)
    else:
        favorites_menu(book)


def tag_menu(book, tag):
    while True:
        print(f"--- [{tag} Notebook] ---")
        print("1) List 2) Add Word (auto tag) 3) Edit Tags 4) Back")
        choice = prompt("> ")
        if choice == "1":
            entries = book.list_filtered(filter_type="tag", value=tag)
            show_entries(entries)
        elif choice == "2":
            add_word_flow(book, tags_mode="merge", auto_tag=tag, silent_tags=True)
        elif choice == "3":
            edit_tags_flow(book)
        elif choice == "4":
            return
        else:
            print("Invalid choice.")


def favorites_menu(book):
    print("[Favorites Notebook]")
    entries = book.list_filtered(filter_type="favorites")
    show_entries(entries)
    if entries:
        toggle = prompt("Toggle favorite for a word? (y/n): ").lower()
        if toggle == "y":
            word = prompt_non_empty("Word: ")
            state = book.toggle_favorite(word)
            if state is None:
                print("Word not found.")
            else:
                print(f"=> Favorite: {'ON' if state else 'OFF'}")


def toggle_favorite_flow(book):
    print("[Toggle Favorite]")
    word = prompt_non_empty("Word: ")
    state = book.toggle_favorite(word)
    if state is None:
        print("Word not found.")
    else:
        print(f"=> Favorite: {'ON' if state else 'OFF'}")


def edit_tags_flow(book):
    print("[Edit Tags]")
    word = prompt_non_empty("Word: ")
    entry = book.get(word)
    if not entry:
        print("Word not found.")
        return
    print(f"Current tags: {entry.tags}")
    print("1) Add 2) Remove 3) Replace")
    choice = prompt("> ")
    action = None
    if choice == "1":
        action = "add"
    elif choice == "2":
        action = "remove"
    elif choice == "3":
        action = "replace"
    else:
        print("Invalid choice.")
        return
    tags = prompt_tags(optional=False)
    updated = book.update_tags(word, action, tags)
    print(f"=> Updated tags: {updated}")


def delete_word_flow(book):
    print("[Delete Word]")
    word = prompt("Enter the word to delete: ")
    if not word:
        print("Word not found.")
        return
    entry = book.get(word)
    if not entry:
        print("Word not found.")
        return
    print(f"Found: {entry.word} - {entry.meaning} (Lv{entry.level})")
    confirm = prompt("Are you sure? (y/n): ").lower()
    if confirm == "y":
        if book.delete_word(word):
            print("Deleted successfully.")
        else:
            print("Word not found.")
    else:
        print("Canceled.")


def main():
    book = VocabBook()
    ok, err = book.load()
    if not ok:
        print("Could not read vocab.json. The file may be corrupt.")
        print(f"Error: {err}")
        choice = prompt("Start with empty data? (y/n): ").lower()
        if choice != "y":
            sys.exit(1)
    while True:
        print("\n[Main Menu]")
        print("1. Add Word")
        print("2. View Word List")
        print("3. Search")
        print("4. Quiz")
        print("5. Wrong Note (Auto)")
        print("6. My Notebooks")
        print("7. Toggle Favorite")
        print("8. Edit Tags")
        print("9. Delete Word")
        print("10. Save & Exit")
        choice = prompt("> ")
        if choice == "1":
            add_word_flow(book, tags_mode="replace")
        elif choice == "2":
            view_word_list(book)
        elif choice == "3":
            search_flow(book)
        elif choice == "4":
            quiz_flow(book)
        elif choice == "5":
            wrong_note_flow(book)
        elif choice == "6":
            notebooks_flow(book)
        elif choice == "7":
            toggle_favorite_flow(book)
        elif choice == "8":
            edit_tags_flow(book)
        elif choice == "9":
            delete_word_flow(book)
        elif choice == "10":
            book.save()
            print("Saved. Goodbye!")
            break
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()

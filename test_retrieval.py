"""
test_retrieval.py - Show that two users get different results for the same question.

Run: python test_retrieval.py
"""

from retrieval import retrieve

USERS = {
    "alice (all_employees)": ["all_employees"],
    "henry (all_employees, hr)": ["all_employees", "hr"],
}

QUESTIONS = [
    "What is the salary range for a Senior Engineer?",  # HR-only document
    "How is unused annual leave paid out when someone leaves?",  # HR-only section in a public doc
    "How many days of annual leave do I get?",  # public: both should match
]


def main() -> None:
    """Run each question for both users and check alice never gets restricted chunks."""
    all_passed = True
    for question in QUESTIONS:
        print("=" * 80)
        print(f"Question: {question}")
        for user, groups in USERS.items():
            print(f"\n  {user}:")
            for chunk in retrieve(question, groups):
                print(f"    score {chunk['score']:6.2f}  [{chunk['doc_title']} > {chunk['section']}]")
                # Safety check: every returned chunk must be allowed for this user
                if not any(chunk[f"allow_{group}"] for group in groups):
                    print(f"    FAIL: {chunk['id']} is not allowed for {user}!")
                    all_passed = False
        print()

    print("=" * 80)
    print("PASS: every user only got chunks they are allowed to see." if all_passed else "FAIL: see above.")


if __name__ == "__main__":
    main()

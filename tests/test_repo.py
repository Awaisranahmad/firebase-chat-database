"""Validation checks for the firebase-chat-database repo.

No Firebase project, network, or API key needed — these are static
checks over the files in this repo (run from the repo root):

    python3 -m unittest discover -s tests -v
"""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_json(name):
    with open(ROOT / name, encoding="utf-8") as f:
        return json.load(f)


class TestSchemaJson(unittest.TestCase):
    def test_schema_parses_and_has_all_collections(self):
        schema = load_json("DATABASE_SCHEMA.json")
        self.assertEqual(
            set(schema["collections"]), {"users", "messages", "chats"}
        )

    def test_schema_documents_match_guide_counts(self):
        schema = load_json("DATABASE_SCHEMA.json")
        self.assertEqual(len(schema["collections"]["users"]["documents"]), 2)
        for doc in schema["collections"]["users"]["documents"]:
            fields = doc["fields"]
            self.assertTrue(fields["name"])
            self.assertIn("@", fields["email"])
            self.assertIsInstance(fields["age"], int)


class TestFirestoreRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (ROOT / "firestore.rules").read_text(encoding="utf-8")
        # Strip // comments so prose mentioning an old rule can't
        # trip the checks on the actual allow statements.
        cls.rules = re.sub(r"//.*", "", raw)

    def test_rules_version_2(self):
        self.assertIn("rules_version = '2';", self.rules)

    def test_no_public_unauthenticated_read(self):
        # The old SECURITY_RULE.txt had `allow read: if true` on users,
        # exposing every profile (incl. emails) with no sign-in.
        self.assertNotIn("allow read: if true", self.rules)

    def test_every_allow_checks_auth(self):
        allows = re.findall(r"allow \w+.*?(?:;|(?=\n\s*allow))", self.rules, re.S)
        self.assertTrue(allows, "no allow statements found")
        for stmt in allows:
            self.assertIn(
                "request.auth",
                stmt,
                f"allow statement with no auth check: {stmt.strip()!r}",
            )

    def test_message_create_validates_sender_and_text(self):
        self.assertIn("request.auth.uid == request.resource.data.senderId",
                      self.rules)
        self.assertIn("request.resource.data.text.size() <= 5000", self.rules)
        self.assertIn("senderId != request.resource.data.receiverId",
                      self.rules)

    def test_message_create_cannot_arrive_already_read(self):
        # isRead is required on create and must start false, so a
        # sender cannot fake a read receipt.
        self.assertIn("'timestamp', 'isRead'", self.rules)
        self.assertIn("request.resource.data.isRead == false", self.rules)

    def test_message_update_cannot_rewrite_ids(self):
        # Sender edits only content fields; receiver only read state.
        self.assertIn(
            ".hasOnly(['text', 'isEdited', 'editedAt'])",
            self.rules,
        )
        self.assertIn(".hasOnly(['isRead', 'reaction'])", self.rules)

    def test_receiver_can_mark_read_but_not_edit_text(self):
        # Before 2026-12-19 only the sender could update a message,
        # so the receiver could never set isRead at all.
        self.assertIn(
            "request.auth.uid == resource.data.receiverId", self.rules
        )
        # isRead may move to true (or stay), never back to unread.
        self.assertIn("request.resource.data.isRead == true", self.rules)
        self.assertIn(
            "request.resource.data.isRead == resource.data.isRead",
            self.rules,
        )

    def test_sender_edit_validates_text_like_create(self):
        # The 1-5000 char check must appear on update too, not only
        # on create — editing used to bypass the length cap.
        self.assertEqual(
            self.rules.count("request.resource.data.text.size() <= 5000"), 2
        )
        self.assertEqual(
            self.rules.count("request.resource.data.text.size() > 0"), 2
        )

    def test_chats_require_participant(self):
        self.assertIn(
            "request.auth.uid in resource.data.participants", self.rules
        )
        self.assertIn(
            "request.auth.uid in request.resource.data.participants",
            self.rules,
        )


class TestIndexesAndDeployConfig(unittest.TestCase):
    def test_indexes_json_parses_with_three_indexes(self):
        indexes = load_json("firestore.indexes.json")
        self.assertEqual(len(indexes["indexes"]), 3)

    def test_indexes_cover_documented_queries(self):
        indexes = load_json("firestore.indexes.json")
        pairs = {
            tuple(f["fieldPath"] for f in idx["fields"])
            for idx in indexes["indexes"]
        }
        # The two indexes from Project_Guide.md, plus the isOnline + city
        # index Query 6 in QURIES.md said was still needed.
        self.assertIn(("language", "age"), pairs)
        self.assertIn(("age", "messagesCount"), pairs)
        self.assertIn(("isOnline", "city"), pairs)

    def test_firebase_json_points_at_real_files(self):
        config = load_json("firebase.json")
        rules_path = config["firestore"]["rules"]
        indexes_path = config["firestore"]["indexes"]
        self.assertTrue((ROOT / rules_path).is_file(), rules_path)
        self.assertTrue((ROOT / indexes_path).is_file(), indexes_path)


class TestReadmeLinks(unittest.TestCase):
    def test_files_named_in_readme_exist(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        named = set(re.findall(r"`([A-Za-z0-9_./-]+\.(?:md|txt|json|rules))`",
                               readme))
        named.discard("README.md")
        # SECURITY_RULE.txt is named in prose as the removed file; its
        # absence is asserted by test_old_insecure_rules_file_is_gone.
        named.discard("SECURITY_RULE.txt")
        missing = sorted(n for n in named if not (ROOT / n).exists())
        self.assertEqual(missing, [], f"README names missing files: {missing}")

    def test_old_insecure_rules_file_is_gone(self):
        # SECURITY_RULE.txt is superseded by firestore.rules; keeping it
        # would leave the vulnerable rules one copy-paste away from deploy.
        self.assertFalse((ROOT / "SECURITY_RULE.txt").exists())


if __name__ == "__main__":
    unittest.main()

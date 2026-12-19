# Firebase Chat App Database – Week 1 Project

## Overview
Complete Firestore database design for a WhatsApp-like chat application.

## Collections Created
- **users** (6 documents) – user profiles with name, email, age, city, online status, etc.
- **messages** (3 documents) – messages with sender/receiver names, timestamps, read status
- **chats** (2 documents) – conversation metadata with participants, last message, unread counts

## Key Features
- NoSQL database design
- CRUD operations via Firebase Console
- Compound queries with composite indexes
- Denormalization for performance (participantNames stored in chats)
- Authentication (Email/Password)
- Security rules (signed-in users only, participants only for messages/chats)

## How to View
1. Firebase Console: https://console.firebase.google.com
2. Open project: `chat_app_month1`
3. Firestore Database → browse collections

## Screenshots
See `Screenshots/` folder

## Security Rules
See `firestore.rules` — deployable Firestore rules with `firebase.json`.
The old `SECURITY_RULE.txt` was removed: it allowed public read of all user
profiles (`allow read: if true`, no sign-in needed, emails exposed) and its
message update/delete rules never checked `request.auth != null`. The new
rules require sign-in everywhere, only let the sender create/edit their own
messages (text capped at 5000 chars, sender/receiver/timestamp can never be
rewritten), and only let chat participants read or write a chat.

Message updates are split by person: the sender may edit the text (the
edited text must pass the same 1–5000 char check as a new message), and
the receiver may mark the message read or react — and nothing else.
`isRead` must start as `false` on create and can only move to `true`,
never back to unread, so read receipts cannot be faked by the sender.

## Deploy Rules & Indexes
```bash
npm install -g firebase-tools
firebase login
firebase deploy --only firestore
```
`firebase.json` wires up `firestore.rules` and `firestore.indexes.json`
(the 3 composite indexes: `language + age`, `age + messagesCount`, and
`isOnline + city` — the last one is the index Query 6 in `QURIES.md` said
was still needed).

## Queries Practiced
See `QURIES.md`

## Tests
Static validation checks — no Firebase project, network, or API key needed:

```bash
python3 -m unittest discover -s tests -v
```

Checks (16): `DATABASE_SCHEMA.json` parses and has all 3 collections, the
rules file has no public unauthenticated read and every `allow` checks
auth, message create validates sender + text length and cannot arrive
already read, message update can't rewrite ids, the receiver can mark
read but not edit text, sender edits re-validate text length, the
indexes cover the documented queries, `firebase.json` points at real
files, and every file named in this README exists.

## Next Steps
- Week 2: Node.js backend
- Week 4: Flutter integration

---

**Status:** Week 1 Complete ✅

## Changelog
- **2026-12-19** – Read receipts fixed in `firestore.rules`: only the
  sender could update a message before, so the receiver could never set
  `isRead`; now the receiver may update only `isRead`/`reaction` (and
  `isRead` can never go back to unread), sender edits must pass the same
  1–5000 char text check as create (editing used to bypass the cap), and
  create requires `isRead: false` so a message cannot arrive already
  read. Tests 13 → 16.
- **2026-11-28** – Security rules hardened + deployable: `SECURITY_RULE.txt`
  replaced by `firestore.rules` (auth required everywhere, message
  validation, no id-rewrite on update), `firestore.indexes.json` +
  `firebase.json` added so rules and indexes deploy with one command,
  `tests/test_repo.py` added (13 checks), README links fixed
  (old SECURITY_RULES.txt, QUERIES.md and SCREENSHOTS/ references
  corrected to the real filenames).

News Application — Design (M06T08)

Overview
- Purpose: a news platform where publishers and independent journalists publish articles and newsletters. Readers can subscribe to publishers and journalists. Editors review and approve articles before publishing.

Functional requirements
- Users have roles: Reader, Journalist, Editor (custom User and Groups with permissions)
- Publishers can have multiple editors and journalists
- Journalists can publish articles and newsletters (independently or under a publisher)
- Editors review and approve articles; approval triggers notifications (email + optional X/Twitter post)
- Readers can subscribe to publishers and journalists and receive articles/newsletters when published
- RESTful API to let third-party clients retrieve articles for publishers/journalists a reader subscribes to

Non-functional requirements
- Use Django (latest LTS) and Django REST Framework for API
- Tests: automated unit tests for models, signals, and API endpoints
- Security: Enforce group-based permissions (Editor/Journalist/Reader), do not leak credentials, disable external posting in tests
- Performance: Paging for large article lists, async/background processing suggested for external posting

Data model (high level)
- CustomUser (role: reader|journalist|editor)
  - reader fields: subscriptions_publishers (M2M), subscriptions_journalists (M2M)
  - journalist fields: independent_articles, independent_newsletters (reverse relations)
- Publisher: name, editors (M2M to User), journalists (M2M to User)
- Article: title, content, author (User), publisher (nullable), approved (bool), approved_at
- Newsletter: similar to Article but flagged as newsletter

UI/UX notes
- Dashboard for Editors: list pending articles, approve/reject, add notes
- Journalist editor: create/manage their articles and newsletters, indicate publisher if submitting to one
- Reader: browse publishers/journalists, subscribe/unsubscribe, list of subscribed feed
- Accessible templates and responsive layout; keep approval UI minimal and clear

Approval & notification flow
- When an Editor approves an Article, the system will:
  - Mark article.approved=True and set approved_at
  - Send emails to all readers subscribed to the article's publisher or the author (journalist)
  - Optional: Post article summary to a configured X (Twitter) account via HTTP API
  - Preferably run posting/emailing asynchronously (Celery) in production; use Django signals for separation of concerns

API endpoints (examples)
- GET /api/publishers/{id}/articles/         — list published articles for this publisher
- GET /api/journalists/{id}/articles/        — list published articles for this journalist
- POST /api/journalists/{id}/subscribe/      — API client subscribes (if authentication required)
- Support JSON and XML via content negotiation

Testing
- Unit tests for: model behaviors, permission checks, subscriber notification logic, API returns only subscribed content for reader
- Use mocking for external HTTP calls (X/Twitter) and email sending

Next: scaffold project files and implement models, signals, serializers, views, templates, and tests in `M06T08`.
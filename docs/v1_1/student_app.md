# Student Mobile Application Layout

This document describes the interface pages, screen elements, and functional flows for the Student Mobile App.

## 1. Dashboard Layout & Screen Mockup

The Student Dashboard is designed to be action-oriented:

```
+-------------------------------------------------+
| [Icon] Student OS              [Bell] [Profile] |
|                                                 |
| Hello, Amara!                                   |
| Class 10-B | Roll #23                           |
|                                                 |
| +---------------------------------------------+ |
| | Homework Due: 2 Assignments     [Submit]    | |
| | Attendance Index: 98%           [Active]    | |
| +---------------------------------------------+ |
|                                                 |
| Academic Tracks:                                |
| [Quiz Hub] [Class Timetable] [Library Account]  |
|                                                 |
| Scheduled Classes Today:                        |
| 09:00 AM - Mathematics (Calculus basics)        |
| 10:30 AM - Chemistry (Organic compounds)        |
+-------------------------------------------------+
```

## 2. Core Functional Flows

### A. Homework Submission
1.  Student clicks `Submit` on a homework card.
2.  Selects file upload (or captures photo via camera).
3.  Uploads file to `/api/v1/storage` (EXIF stripped and sanitized).
4.  Submits assignment payload to academics/students database and notifies the subject teacher.

### B. Library Catalog Search
1.  Student searches for book titles in the `Library` tab.
2.  Queries `/api/v1/library/books` (Inverted index search).
3.  If book is available, user reserves a copy. If on loan, shows the expected return date.

### C. AI Study Assistant Placeholder
*   **Design**: A chat interface in the app layout.
*   **Behavior**: Provides hints and guides based on textbook chapters.
*   **Status**: Placeholder endpoint for future LLM integration.

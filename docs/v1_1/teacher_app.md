# Teacher Mobile Application Layout

This document describes the interface pages, screen elements, and functional flows for the Teacher Mobile App.

## 1. Dashboard Layout & Screen Mockup

The Teacher Dashboard prioritizes quick classroom administration:

```
+-------------------------------------------------+
| [Icon] Teacher Portal          [Bell] [Profile] |
|                                                 |
| Good Morning, Prof. Alvi!                       |
| Class Teacher: Grade 10-B                       |
|                                                 |
| +---------------------------------------------+ |
| | Next Period: 10:30 AM (Chemistry Lab 2)     | |
| | Pending Grading: 14 problem sets            | |
| +---------------------------------------------+ |
|                                                 |
| Action Center:                                  |
| [Take Attendance] [Enter Marks] [Lesson Plan]   |
|                                                 |
| Active Notifications:                           |
| * Amara's parent submitted a leave request      |
| * Monthly staff meeting scheduled for 3:00 PM  |
+-------------------------------------------------+
```

## 2. Core Functional Flows

### A. Take Student Attendance
1.  Teacher clicks `Take Attendance`.
2.  Selects Grade (10-B) and Subject (Chemistry).
3.  App loads student roster checklist from the local SQLite cache.
4.  Teacher ticks absent students, then clicks `Save`.
5.  Data is saved locally and synced in the background to academics database.

### B. Student Marks Entry
1.  Teacher clicks `Enter Marks`.
2.  Selects Exam (Mid-term) and Class (Chemistry).
3.  App displays input list for student scores.
4.  Teacher fills in marks and clicks `Submit`.
5.  Updates student grade database records.

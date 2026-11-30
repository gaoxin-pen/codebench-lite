The meeting-room tool built on `Calendar` (`bookings.py`) has several complaints:

- Back-to-back meetings cannot be booked: with 10:00-11:00 (minutes 600-660) taken, booking 660-720 is rejected as a conflict.
- After cancelling a booking and making a new one, two bookings end up with the same id, and cancelling one of them removes the wrong meeting.
- `free_slots` returns wrong gaps when meetings were booked out of order, e.g. booking 600-660 first and 540-570 second, or when a meeting started before the day window or ended after it. Gaps that start before the day starts, or that are listed out of order, show up in the report.

Fix `bookings.py` so it behaves as documented.

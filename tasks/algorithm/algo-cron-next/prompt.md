Implement `next_fire(expr, after, utc_offset_minutes=0, dst=False)` in `cronnext.py`. `expr` is a 5-field cron expression (a string) that is evaluated in **local wall-clock time** of a time zone; `after` is a naive `datetime.datetime` in **UTC**. Return the earliest instant, as a naive UTC `datetime`, that matches `expr` and is **strictly later** than `after`, or `None` if there is none (see "Search horizon"). The result always has `second == 0` and `microsecond == 0`; `after` may have any seconds/microseconds (`10:00:30` UTC with `"0 10 * * *"` in UTC does not match 10:00 because that is earlier than `after`). Raise `ValueError` for an invalid `expr`, regardless of `after` (also when `after` is such that no match could exist). Use the proleptic Gregorian calendar of `datetime` (leap years follow the usual rules, 2100 is not a leap year).

## Time zone

The zone has the fixed standard offset `utc_offset_minutes` (an int, local = UTC + offset; may be negative, e.g. `-300`). If `dst` is true, daylight saving time (offset + 60 minutes) applies every year from the second Sunday of March to the first Sunday of November (local dates), with these exact transitions:

- DST starts at 02:00 local standard time on the second Sunday of March: the local clock jumps from 02:00 to 03:00 (local times 02:00-02:59 do not exist that day).
- DST ends at 02:00 local daylight time on the first Sunday of November: the local clock goes back from 02:00 to 01:00 (local times 01:00-01:59 occur twice that day, first in daylight time, then in standard time).

An instant matches `expr` if its **local wall-clock time**, truncated to the minute (in the offset in force at that instant), matches all five fields: minute, hour, day-of-month, month, day-of-week all refer to local time (weekday of the local date). Consequences: a job at a local time that does not exist on a spring-forward day does not run that day (it is not shifted); a job at a local time that occurs twice on a fall-back day runs twice, once per occurrence (two different UTC instants). With `dst=False` the offset is constant. Example: `utc_offset_minutes=-300, dst=True`: `"30 2 * * *"` has no match on 2024-03-10 (local 02:30 does not exist) and its next match after 2024-03-10 00:00 UTC is 2024-03-11 06:30 UTC (02:30 EDT); `"30 1 * * *"` matches both 2024-11-03 05:30 UTC (01:30 EDT) and 2024-11-03 06:30 UTC (01:30 EST).

## Expression syntax

Fields are separated by one or more spaces or tabs (leading/trailing whitespace is allowed). Exactly 5 fields, in this order and with these inclusive ranges: minute `0-59`, hour `0-23`, day-of-month `1-31`, month `1-12`, day-of-week `0-6` (0 = Sunday, 1 = Monday, ... 6 = Saturday; `7` is **not** accepted).

Month values may also be written as the names `JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC` (= 1..12) and day-of-week values as `SUN MON TUE WED THU FRI SAT` (= 0..6), case-insensitively. Names are accepted anywhere a number is (single values, range ends) in their own field only, and nowhere else.

A field is a comma-separated list of one or more items; the field matches the union of its items. An item is one of:

- `*`: every value in the field's range;
- `*/s`: every `s`-th value starting at the range minimum (`*/15` on minute = 0,15,30,45; `*/5` on day-of-month = 1,6,11,...);
- `a`: the single value `a`;
- `a-b`: every value from `a` to `b` inclusive. If `a > b` the range **wraps around** the field's range: `a, a+1, ..., max, min, ..., b` (hour `22-2` = 22,23,0,1,2; day-of-week `FRI-MON` = Fri,Sat,Sun,Mon; month `NOV-FEB`);
- `a-b/s`: take the values of `a-b` in the order listed above (for a wrapping range, in the wrapped order) and keep every `s`-th one starting with the first (`22-2/2` = 22,0,2; `MON-FRI/2` = Mon,Wed,Fri);

and, only in the day-of-month field, the item `L` (upper case only; alone, no range/step): the last day of the month (28, 29, 30 or 31 depending on month and year); and only in the day-of-week field, the items `d#n` (`d` a number or name, `n` a single digit `1`-`5`): the `n`-th occurrence of weekday `d` in the month (`FRI#2` is the second Friday; a 5th occurrence does not exist in every month, in that case it simply does not match), and `dL` (`d` a number or name directly followed by an upper-case `L`, e.g. `5L`, `FRIL`): the last occurrence of weekday `d` in the month.

`s` must be an integer `>= 1` (it may exceed the range width; `*/100` then matches only the range minimum). All numbers are plain decimal digits (no signs, no spaces, leading zeros allowed). Every number must lie inside the field's range. An empty item (`1,,2`, trailing comma), an empty field, `a/s` without a range, `L` outside the day-of-month field, `#`/`dL` outside the day-of-week field, `L-3`, `L/2`, `5#0`, `5#6`, `5#`, `#2`, `5L/2`, `5#2/2`, unknown names, names in a field that does not have them, and any other syntax are invalid.

## Day matching

A day matches when:

- both the day-of-month field and the day-of-week field are *restricted*, and **either** one matches (OR), or
- otherwise (at least one of the two fields is *unrestricted*), when **both** match (AND).

A field is *unrestricted* when its text starts with the character `*` (so `*`, `*/2` and `*,5` are unrestricted; `1-31`, `0-6` and `5,*` are restricted).
Day-of-month 29, 30, 31 simply never match in months without that day. "Matches" for a day-of-month field means the day belongs to the union of the items (including `L`); for a day-of-week field it means the weekday/occurrence rules of some item hold. The month field must always match (AND) in addition to the day rule, and then hour and minute must match.

## Search horizon

If no match exists with local year `<= Y + 8` (where `Y` is the local year of `after`, computed with the offset in force at `after`), return `None` (for example `"0 0 30 2 *"` never matches; `"0 0 29 2 *"` after 2096-03-01 gives 2104-02-29 00:00 because 2100 is not a leap year). If the matching UTC instant would be outside the range of `datetime` (year 1..9999), return `None`.

The tests call `next_fire` hundreds of times with rare expressions (such as Feb 29 on a given weekday) and a hard time limit, so stepping minute by minute is too slow.

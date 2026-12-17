# Research project research stage | Independent Backup backup
Sha Tin, 22 November 2026. Start with the Race 1 and Race 11 CSVs. Each has 14 racecard rows, including horse IDs and jockeys.

## What worked
Backup collected independently of Windows from the same public Hong Kong Jockey Club source. The Windows script and log were not altered or used to fill these tables. The exact Windows collector could not launch its browser on Backup. An alternate cloud collector captured numeric public feed snapshots before shell access to the feed stopped. After that, Backup sampled the public Win/Place page through the cloud browser. The browser samples do not replace a continuous log.

- Race 1: archived morning WINPre and PLAPre quotes, plus the regular Win/Place snapshot marked CLOSED and STOP_SELL with source time 12:31:29.360 HKT, captured at 12:33:58.430 HKT. No open regular Race 1 snapshot was verified for this table.
- Race 11: archived morning WINPre and PLAPre quotes plus the latest regular open API reading that Backup captured earlier in the day. The separate nearest pre-off browser observation is 2026-11-22T18:09:22.489+08:00 (14 runner rows). The separate post-scheduled-off browser observation with controls disabled is 2026-11-22T18:33:56.135+08:00 (14 runner rows). The browser display is not a verified timestamped API close; accordingly the API close columns remain blank.
- Additional browser coverage (saved observation counts): R2: 2, R3: 2, R4: 2, R5: 2, R6: 2, R7: 1, R8: 2, R9: 1, R10: 1, R11: 2. Race 2 is supplemental. Its 14 numbered rows include No. 2 WINNING MONEY, shown as SCR in both browser observations after the withdrawal; No. 8 is the replacement CURLING SWEET. Match runner identity as well as number, and don't treat SCR as a valid quote.

## How to compare
Morning PRE is a distinct pool and its archived update isn't proof of first publication. Compare the same date, race, horse number/ID, pool type, and source timestamp. Avoid matching regular Win/Place to PRE. For nearby snapshots, record the time gap before attributing odds differences to the collector.
Browser observation times use Backup's clock, shown in UTC and/or HKT. Page Last Update is transcribed literally: its timezone and whether it is specific to the race or pool were not verified. Scheduled off time is not the official pool close timestamp. Blanks are missing, not zero. A scratch (SCR) is a status.

Source pages:
- https://bet.hkjc.com/en/racing/wp/2026-11-22/ST/1
- https://bet.hkjc.com/en/racing/wp/2026-11-22/ST/11

The data folder includes timestamped API and browser records, plus original morning PRE JSON. The method folder contains reference copies of the early feed collector and table builder. No bets, account activity, or coursework submission were made.

# Technical process and limitations

1. Built a Playwright collector to read numeric Win/Place odds from JavaScript-rendered public pages, timestamp observations and preserve changes. Browser interruptions and missing intervals remain visible in event logs.
2. Collected a later meeting with a separate backup collector. Reconciled both sources with provenance labels rather than inventing observations during downtime. Morning preliminary pools and regular pools are distinct; a post-scheduled-off browser snapshot does not establish an official closing timestamp.
3. Grouped historical records by date, venue and race. Removed withdrawn runners and excluded races without complete positive odds or exactly one winner. Retained 972 of 983 races. Evaluated chronologically before refitting the final model. Horse identifiers, race numbers and runner numbers are distinct fields.
4. Combined an official-roster check with live odds and the fitted model. Saved nine race-level snapshots with capture times, runner IDs and probabilities. Runner identity changes must be checked against the official current roster.
5. An initial cloud scheduling failure required recovery. The first race snapshot came from a local collector; later snapshots were saved through cloud execution. Independent race jobs and validation were added for resilience. These records do not establish uninterrupted cloud collection from the original intended start.

This release preserves recorded values, missing data and observed timestamps. Text identifiers and filenames were normalized for privacy; it is not a byte-identical copy of private source files. A failed capture cannot be reconstructed as a true historical live observation. Raw conversations and unrelated administrative material are not published.

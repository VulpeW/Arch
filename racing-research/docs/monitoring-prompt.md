# Reconstructed technical monitoring prompt

Monitor the public HKJC Win/Place page for the specified meeting. Record observation time in UTC, displayed update time, race number, runner number, horse ID, numeric odds and withdrawal status. Preserve raw observations in JSON Lines, record collector errors and restarts, and never interpolate missing snapshots. Distinguish preliminary pools from regular pools and scheduled race time from confirmed pool closure. Reconcile a separate backup collector using timestamps and source labels. Train an odds-only conditional model on historical race outcomes, evaluate on a chronological holdout, and save pre-race probability snapshots with model parameters and roster identity checks. Report failures and limitations explicitly.

This is a privacy-safe reconstruction of the technical instructions, not an exact historical prompt transcript.

# To Be Done

## Critical

- [ ] Parsing cli string arguments into structure ('blocker' for recurring with no date provided)

## High

- [ ] Command factory inside CommandHandler
- [ ] Command: `history` / `his`, shows history of commands used
- [ ] Rename file record_... -> field_...

## Medium

- [ ] Allow recurring records without an explicit date Example: `add "pay rent" -m`
- [ ] Add `import` command: load records into the database from a file
- [ ] Add `export` command: dump the database to a file
- [ ] `scd log -i` should log everything about selected tasks
- [ ] `scd log -o` should log every overdue task
- [ ] Change `print`s into out_stream in every functions
- [ ] Change `input`s into in_stream in every functions
- [ ] GUI in `Bold Outline Flat Color Cel Shading` style
- [ ] TUI/GUI/CLI separate installers/deinstallers
- [ ] Daily/Weekly Habit tracker with option to change history
- [ ] DeepWork mode with focus progress tracking
- [ ] tab autocomplete/scroll/listing titles like in zsh

## Low

- [ ] REPL mode: keep the app open in a command loop instead of running one command and exiting
- [ ] Show a confirmation after `add` (e.g. `Added: X [ongoing]`) so the user knows the record was saved

## Done

- [x] Any invalid parameter combination should give helpful feedback instead of traceback
- [x] Marking 'done' recurring task should apply only to current time window and set ongoing on the next time window
- [x] Undo should not get additional arguments
- [x] Catch RecordSyntaxError in CommandHandler
- [x] Replacing date parses date but replaces the name
- [x] Creating task with 31th day in month with recurring monthy, for 30-day months `user_date` will shrink to 30th day
- [x] Change `print`s into out_stream in all commands
- [x] `rem <title>` deletes only that record; asks for confirmation when removing many/all or selecting among duplicate titles (1-based listing, spaces/commas/`-all`)
- [x] `add` help and implementation both accept `DD/MM/YYYY` in the recurring 4-param branch
- [x] `add` sets `_new_record` only when a record was actually appended
- [x] Incomplete `add` shows a helpful syntax message instead of a placeholder
- [x] `mod` help documents `mod name status`
- [x] Fixed user-facing typos (`Syntax`, `is not a valid RecordStatus`)
- [x] `print_and_pick` uses 1-based numbering and correct range validation
- [x] `filter_by(str)` returns all records with the title
- [x] Help mentions `rem all`; internal `command_builer` typo fixed
- [x] `rem all` / `REMOVE!` and category/status removals list records and ask for confirmation
- [x] `undo` on empty history prints a friendly message
- [x] `log` combines parameters (intersection, e.g. `log @health -w`)
- [x] Logging by category omits the redundant category suffix
- [x] `log` with no parameters logs all records (aligned with README)
- [x] Duplicate records are updated/removed one at a time; undo restores only actually changed records
- [x] Recurring count must be a positive number; zero/negative deltas no longer loop forever
- [x] Fix RecordDate.matches to recognize full and short date formats
- [x] Tests for commands
- [x] Resolved deprecation warning from datetime: parsing date without providing year
- [x] Add `utc_now()` factory and time provider protocol to common
- [x] Implement help command
- [x] Handling DD/MM/YYYY date format
- [x] Documentation in README
- [x] Implementing _undo_
- [x] Logging with date sorting
- [x] Logging with week/month time period
- [x] Removing records by title
- [x] Logging all
- [x] Logging by title
- [x] Logging by category
- [x] Adding with categories
- [x] Adding with dates
- [x] Adding with recurring dates
- [x] Removing all
- [x] Fixing log all
- [x] Prevent appending records with title that already exists in database
- [x] Setting status
- [x] Fix logging by parameter

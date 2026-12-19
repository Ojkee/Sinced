# To Be Done

## Critical

## High

- [ ] No argument parsing anywhere: raw `sys.argv[1:]` goes straight to `match`
  - Example: typos and bad input surface as raw tracebacks instead of friendly messages
  - `src/sinced/__main__.py`

## Medium

- [ ] Allow recurring records without an explicit date
  - Example: `add pay rent -m` should anchor the recurrence to the record's creation date; today `of_params` rejects the missing date
  - `src/sinced/record.py` (`of_params`, `next_appearance`)
- [ ] Add `import` command: load records into the database from a file
- [ ] Add `export` command: dump the database to a file

## Low

- [ ] REPL mode: keep the app open in a command loop instead of running one command and exiting
- [ ] Show a confirmation after `add` (e.g. `Added: X [ongoing]`) so the user knows the record was saved
- [ ] `help <cmd>` builds the command object from user-supplied args just to print help text
  - Example: `help add name 25/12` constructs an `AppendRecord` with those args; harmless today, but any future constructor side-effect (parsing, prompts) would be triggered
  - `src/sinced/commands/command_handler.py`
- [ ] Replace pickle-based undo history with a more robust format
  - Example: undo history can break across versions when `Record` structure changes
  - `src/sinced/commands/command_handler.py`

## Done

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
- [x] Fix RecordDate.valid to recognize full and short date formats
- [x] Tests for commands
- [x] resolved deprecation warning from datetime: parsing date without providing year
- [x] add `utc_now()` factory and time provider protocol to common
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

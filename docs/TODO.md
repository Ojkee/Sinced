# To Be Done

## Critical
- [ ] `rem <title>` deletes ALL matching records with no confirmation
  - Example: `rem Shopping` wipes every record whose title is "Shopping" in one shot
  - Inconsistent with `rem all` / `REMOVE!`, which DO ask "You sure [y/N]?"
  - `src/sinced/commands/remove_records.py`
- [ ] `RecordDate.valid` always returns `False`, so dates are never treated as dates
  - The check requires a string to pass BOTH `%d/%m/%Y` AND `%d/%m` at once (impossible)
  - Example: `mod name 25/12` renames the record to the literal "25/12" instead of rescheduling
  - `src/sinced/record.py` (`valid`) + `src/sinced/database/handler.py` (`option_of_param`)
- [ ] `add` help documents `DD/MM/YYYY`, but the 4-param branch parses with `fromisoformat`
  - Example: the documented syntax in the help text does not actually parse in that branch
  - `src/sinced/commands/append_record.py` (help) vs `src/sinced/record.py` (`of_params`)
- [ ] `add` sets `_new_record` unconditionally, even when a duplicate is rejected
  - Example: reject a duplicate title, then run `undo` -> it tries to delete a record that was never added
  - `src/sinced/commands/append_record.py`
- [ ] `drop_by(relativedelta)` is not implemented, so `rem -w`-style invocations fail
  - Example: `rem -w` raises `NotImplementedError`; `__exit__` swallows it, so the user sees a vague message and nothing is undoable
  - `src/sinced/database/handler.py` (`drop_by`) + `src/sinced/commands/command_handler.py` (`__exit__`)

## High
- [ ] Incomplete commands crash with a placeholder error instead of a helpful message
  - Example: `add @category` (no title) raises `ValueError: INVALID INPUT - TODO: make helper msg`
  - Show a friendly syntax hint instead
  - `src/sinced/record.py` (`of_params`)
- [ ] `mod` help documents `mod status`, but the grammar requires `[title, option_param, *_]`
  - Example: `mod status` is unreachable as documented; help and code disagree
  - `src/sinced/commands/modify_record.py`
- [ ] Typos in user-facing error messages
  - Examples: "Syntax for mod command", "in not a valid RecordStatus"
  - `src/sinced/commands/modify_record.py`, `src/sinced/record.py` (`RecordStatus.from_str`)
- [ ] No argument parsing anywhere: raw `sys.argv[1:]` goes straight to `match`
  - Example: typos and bad input surface as raw tracebacks instead of friendly messages
  - `src/sinced/__main__.py`
- [ ] `print_and_pick` numbers items from 0 but prompts "pick one (enter number)"
  - Example: a user typing `1` to pick the first item gets the second one instead
  - The range error message is also off-by-one: says `0-{len}` instead of `0-{len-1}`
  - `src/sinced/commands/commands_util.py`
- [ ] `filter_by(str)` uses `db.get` (max 1 result), so the multi-record `print_and_pick` branch is unreachable by title
  - Example: a user with two similarly-titled records never sees the disambiguation prompt
  - `src/sinced/database/handler.py`
- [ ] Help text omissions and naming issues
  - Example: `rem all` exists in code but is not listed in help; internal name typo `command_builer`
  - `src/sinced/commands/remove_records.py`, `src/sinced/commands/command_handler.py`

## Medium
- [ ] Allow recurring records without an explicit date
  - Example: `add pay rent -m` should anchor the recurrence to the record's creation date; today `of_params` rejects the missing date
  - `src/sinced/record.py` (`of_params`, `next_appearance`)
- [ ] Combine parameters in `log` (only the first one is used today)
  - Example: `log @birthdays -w` should show birthday records whose next appearance falls in the current week
  - `src/sinced/commands/log_records.py`
- [ ] Tests for commands
- [ ] Add `import` command: load records into the database from a file
- [ ] Add `export` command: dump the database to a file

## Low
- [ ] When logging a category, print only name + deadline per record (the `@category` suffix is redundant then)
- [ ] Default `log` to 'ongoing' when options other than status are given (e.g. `log -w`, `log @cat`), unless a status is passed explicitly
  - (The plain `log` with no options case is already done - see Done)
- [ ] REPL mode: keep the app open in a command loop instead of running one command and exiting
- [ ] Show a confirmation after `add` (e.g. `Added: X [ongoing]`) so the user knows the record was saved
- [ ] `undo` on empty history raises `IndexError`
  - Example: run `undo` twice -> second one crashes with a traceback instead of a friendly message
  - `src/sinced/commands/command_handler.py`
- [ ] `help <cmd>` builds the command object from user-supplied args just to print help text
  - Example: `help add name 25/12` constructs an `AppendRecord` with those args; harmless today, but any future constructor side-effect (parsing, prompts) would be triggered
  - `src/sinced/commands/command_handler.py`
- [ ] Replace pickle-based undo history with a more robust format
  - Example: undo history can break across versions when `Record` structure changes
  - `src/sinced/commands/command_handler.py`


# Done
- [x] log only 'ongoing' when no option provided
- [x] add `utc_now()` factory and time provider protocol to common
- [x] Implement help command
- [x] Handling DD/MM/YYYY date format
- [x] Documentation in README
- [x] Implementing *undo* 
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

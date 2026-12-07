# To Be Done
- [ ] log by category
  - [ ] log only name and deadline
  - [ ] log only 'ongoing'
- [ ] Nicer error handling
  - [ ] add @category
- [ ] Make recurring relative to creation date if user date is not provided
- [ ] REPL Mode
- [ ] Mix logging parameters (e.g. @birthdays -w should show birthdays in current week)
- [ ] Tests for commands


# Current


# Bugs


# Done
- [x] add `utc_now()` factory and time provider protocol to common
- [x] Bugfix: creating task with 31th day in month with recurring monthy, for 30-day months `user_date` will shrink to 30th day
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

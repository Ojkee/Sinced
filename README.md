# Sinced

CLI tool for simple task / record tracking with categories, deadlines and undo support.

The project is designed as a command-driven CLI application.

# Features

CLI task management

- categories
- deadlines
- recurring deadlines (-d/-w/-m/-y)
- statuses (ongoing/done/canceled)
- undo system
- local storage

# Commands

### HELP

```bash
help                                  # shows all commands
help cmd                              # shows help for certain command
```

### ADD

```bash
add name                              # adds record
add name @category                    # adds record that belongs to category
add name DD/MM/YYYY                   # adds record with deadline
add name DD/MM/YYYY -[d/w/m/y] number # adds recurring record, number is optional, eg. -w 8 => every 8 weeks, You can use @category
```

### LOG

```bash
log                                   # logs all
log name                              # logs records with name
log -[d/w/m/y]                        # logs records in day/week/month/year
log @category                         # logs records from category
log status                            # logs records with status
log @category -w                      # combines parameters (intersection)
```

### MODIFY

```bash
mod name new_name                     # modifies name
mod name @category                    # modifies category
mod name DD/MM/YYYY                   # modifies deadline
mod name status                       # modifies status
```

### REMOVE

```bash
REMOVE!                               # removes all (asks for confirmation)
rem all                               # removes all (asks for confirmation)
rem name                              # removes by name; asks which if titles repeat
rem @category                         # removes all from category (lists and confirms)
rem status                            # removes all by status (lists and confirms)
```

When multiple records share a title, they are listed as `[index] - record`.
Pick a single number, several numbers separated by spaces or commas, or `-all`.

### Undo

```bash
undo                                  # undo last undoable command, cannot undo 'undo', stackable
```

# Installation

### Download

```bash
git clone https://github.com/Ojkee/Sinced.git
cd Sinced
python -m venv .venv
```

### Activate Linux/MacOS

```bash
source .venv/bin/activate
```

### Activate Windows

```batch
.venv\Scripts\activate
```

### Install

```bash
pipx install .
```

# License

MIT License.

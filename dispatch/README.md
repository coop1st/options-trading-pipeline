# dispatch/

The cloud routine "Options snapshot dispatch" starts a snapshot by changing
one of these files and pushing:

- `mid.txt`      starts "Options snapshot fetch" (mid), about 14:10 New York
- `preclose.txt` starts "Options preclose fetch", about 15:10 New York
- `close.txt`    starts "Options snapshot fetch" (close), about 16:10 New York

Each file holds only the time of the last start request. The workflows
still apply every skip rule (time of day, holidays, never overwrite).

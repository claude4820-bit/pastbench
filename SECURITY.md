# Security

pastbench runs commands you configure: agent commands and your project's own
test and setup commands, against past versions of your code. Treat a
pastbench run like running those commands yourself, and use a container or
VM for agents you would not run unattended.

## Reporting a vulnerability

Please report security problems privately through the repository's Security
tab ("Report a vulnerability"), not in a public issue. Useful things to
include: the pastbench version, your operating system, the config you used
(with secrets removed) and what happened.

Examples of what counts: pastbench writing outside its temporary
directories, leaking the future fix into an agent's working copy, or
quoting a value so that it runs as an extra shell command.

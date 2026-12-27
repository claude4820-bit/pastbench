# Result sharing checklist

PastBench results can reveal a lot about a repository, even when the headline score looks harmless. Use this checklist before sharing a report outside the team that owns the code.

## Remove private material

- Remove source snippets, file paths, commit messages and issue text from private repositories.
- Check agent logs, prompts, test output and error messages for credentials, customer data and internal host names.
- Replace private project, customer and employee names with neutral labels.
- Review screenshots and attachments, not only the generated report.
- Confirm that shared archives do not include local configuration or environment files.

## Describe the run fairly

- State the repository revision, task set, agent version and date of the run.
- Report the number of tasks and the confidence interval, not only a single percentage.
- Say which tasks were excluded and why.
- Note time limits, tool access and whether the agent could run tests.
- Avoid comparing agents unless they used the same tasks, limits and scoring rules.

## Keep enough detail to reproduce

- Record the PastBench version and the command or configuration used.
- Keep the scoring rules and task selection criteria with the report.
- Save the raw result file in a private location when the public summary is redacted.
- Link to public tasks only when the repository and issue history are public.

## Before you publish

1. Search the report for tokens, email addresses, private URLs and absolute home directory paths.
2. Ask a second person to read the redacted report.
3. Check that charts and tables still make sense after names are removed.
4. Decide how long the shared report should stay available and who can request its removal.

# Support

Thanks for using Pastbench. This page explains where to get help and which details make a benchmark or installation problem reproducible.

## Before opening an issue

- Read the README quickstart and the guides in `docs/` for mining tasks, running agents and interpreting reports.
- Confirm the Pastbench version or commit, Python version, operating system and the agent or model provider you configured.
- Try the smallest repository or task set that still shows the problem.
- Remove API keys, private repository names, prompts, patches and logs that you are not allowed to share.

## Where to ask

- Use GitHub Issues for reproducible bugs, unclear documentation and concrete feature requests.
- Use a pull request for a focused documentation or code fix, following CONTRIBUTING.md.
- Follow SECURITY.md for vulnerabilities, credential exposure or unsafe command execution. Do not post exploit details in a public issue.

## Details that help

For a mining or scoring problem, include the command you ran, the relevant configuration with secrets removed, the number of candidate and verified tasks, and whether the result changes on a second run. For a statistics or report problem, include the input shape, the expected calculation and a small sanitised example.

For an agent runner problem, name the agent integration, say whether its command works outside Pastbench, and include the exit status and the first relevant error lines.
